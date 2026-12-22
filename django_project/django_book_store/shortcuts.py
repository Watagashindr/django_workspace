from collections import defaultdict

from django.db.models import Max
from django.urls import NoReverseMatch, reverse

from .models import Employee, Order, Product, Shortcut, Store
from .services import ServiceError
from .views.menu import MENU
from .views.sns import _display_names, _sns_members

Kind = Shortcut.Kind

# 区分ごとのアイコン（img/pageimage/ に置く）
ICON_DIR = 'django_book_store/img/pageimage/'
SECTION_ICONS = {
    '受注': 'icon_order.svg',
    '書店': 'icon_store.svg',
    '商品書籍': 'icon_product.svg',
    '在庫': 'icon_stock.svg',
    '集計': 'icon_summary.svg',
    '従業員': 'icon_employee.svg',
    '役職・権限': 'icon_role.svg',
    'SNS': 'icon_sns.svg',
}
DEFAULT_ICON = 'icon_menu.svg'

# 画面のURLの名前 → (区分, 必要な権限, 画面名)。メニューの一覧（MENU）から自動で作る
SCREENS = {
    url_name: (section, permission, label)
    for section, permission, items in MENU
    for label, url_name in items
}

# 個別に登録できる種類 → (区分, 必要な権限)
KIND_SECTIONS = {
    Kind.TALK: ('SNS', 'sns_use'),
    Kind.STORE: ('書店', 'store_manage'),
    Kind.PRODUCT: ('商品書籍', 'product_manage'),
    Kind.ORDER: ('受注', 'order_manage'),
}


def _icon(section):
    return ICON_DIR + SECTION_ICONS.get(section, DEFAULT_ICON)


# ログイン中の従業員が持つ権限コードを、1回の問い合わせでまとめて取得する
def permission_codes(employee):
    if employee.role is None or employee.role.is_deleted:
        return set()
    return set(employee.role.permissions.values_list('code', flat=True))


# ============================================================
# 登録済みのショートカットを、表示用の形にする
# ============================================================

# 種類ごとに対象をまとめて取得する（ショートカットの数だけ問い合わせないように）
def _load_targets(shortcut_list):
    wanted = defaultdict(set)
    for shortcut in shortcut_list:
        wanted[shortcut.kind].add(shortcut.target)

    members = {e.employee_no: e for e in Employee.objects.filter(employee_no__in=wanted[Kind.TALK])}
    return {
        'members': members,
        'member_names': _display_names(members.values()),
        'sns_members': set(
            _sns_members().filter(employee_no__in=wanted[Kind.TALK]).values_list('employee_no', flat=True)
        ),
        'stores': {s.code: s for s in Store.objects.filter(code__in=wanted[Kind.STORE])},
        'products': {p.code: p for p in Product.objects.filter(code__in=wanted[Kind.PRODUCT])},
        'orders': {
            o.order_no: o
            for o in Order.objects.select_related('store').filter(order_no__in=wanted[Kind.ORDER])
        },
    }


# ショートカット1件を、表示に必要な情報にする
def _describe(shortcut, codes, targets):
    kind, target = shortcut.kind, shortcut.target
    deleted = False
    url = None

    if kind == Kind.SCREEN:
        section, permission, label = SCREENS.get(target, (None, None, '不明な画面'))
        title = label
        try:
            url = reverse(target)
        except NoReverseMatch:
            deleted = True

    else:
        section, permission = KIND_SECTIONS[kind]

        if kind == Kind.TALK:
            member = targets['members'].get(target)
            deleted = member is None or member.is_deleted
            label = targets['member_names'].get(member.pk, target) if member else target
            title = f'{label}とのトーク'
            # SNS を使えなくなった相手とはトークできないので、押せない表示にする
            if not deleted and target not in targets['sns_members']:
                permission = None
            url = reverse('talk_room', args=[target])

        elif kind == Kind.STORE:
            store = targets['stores'].get(target)
            deleted = store is None or store.is_deleted
            label = store.name if store else target
            title = f'{target} {label}'
            url = reverse('store_edit', args=[target])

        elif kind == Kind.PRODUCT:
            product = targets['products'].get(target)
            deleted = product is None or product.is_deleted
            label = product.name if product else target
            title = f'{target} {label}'
            url = reverse('product_edit', args=[target])

        else:  # Kind.ORDER
            order = targets['orders'].get(target)
            deleted = order is None or order.is_deleted
            label = target
            title = f'{target} {order.store.name}' if order else target
            url = reverse('order_workspace', args=[target])

    return {
        'id': shortcut.pk,
        'kind': kind,
        'kind_label': shortcut.get_kind_display(),
        'section': section or '－',
        'icon_path': _icon(section),
        'label': label,
        'title': title,
        'url': url,
        'deleted': deleted,
        'enabled': (not deleted) and permission in codes,
    }


# 従業員のショートカットを、並び順に表示用の形にする
def describe_all(employee, codes):
    shortcut_list = list(employee.shortcuts.order_by('sort_order', 'id'))
    targets = _load_targets(shortcut_list)
    return [_describe(shortcut, codes, targets) for shortcut in shortcut_list]


# サイドバー用（今開いている画面のショートカットには active を付ける）
def rail_items(request, employee, codes):
    items = describe_all(employee, codes)
    for item in items:
        item['active'] = item['enabled'] and item['url'] == request.path
    return items


# ============================================================
# 追加できる候補の一覧（設定画面の「スロットを追加」で使う）
# ============================================================

def candidates(employee, codes):
    registered = set(employee.shortcuts.values_list('kind', 'target'))
    rows = []

    def add(kind, target, section, title):
        if (kind, target) in registered:
            return
        rows.append({
            'kind': kind,
            'target': target,
            'section': section,
            'title': title,
            'icon_path': _icon(section),
            'search_text': f'{section} {title} {target}',
        })

    # 画面（権限のある区分だけ）
    for section, permission, items in MENU:
        if permission in codes:
            for label, url_name in items:
                add(Kind.SCREEN, url_name, section, label)

    # トークの相手
    if 'sns_use' in codes:
        members = list(_sns_members().exclude(pk=employee.pk).order_by('employee_no'))
        names = _display_names(members)
        for member in members:
            add(Kind.TALK, member.employee_no, 'SNS', f'{names[member.pk]}とのトーク')

    # 書店・商品書籍・受注（削除されていないもの）
    if 'store_manage' in codes:
        for store in Store.objects.filter(is_deleted=False).order_by('code'):
            add(Kind.STORE, store.code, '書店', f'{store.code} {store.name}')
    if 'product_manage' in codes:
        for product in Product.objects.filter(is_deleted=False).order_by('code'):
            add(Kind.PRODUCT, product.code, '商品書籍', f'{product.code} {product.name}')
    if 'order_manage' in codes:
        for order in Order.objects.select_related('store').filter(is_deleted=False).order_by('-order_no'):
            add(Kind.ORDER, order.order_no, '受注', f'{order.order_no} {order.store.name}')

    return rows


# ============================================================
# 追加・並び替え・削除
# ============================================================

def add_shortcut(employee, kind, target, codes):
    # 候補の一覧にあるものだけ追加できる（権限のないものや、存在しないものは追加させない）
    allowed = {(row['kind'], row['target']) for row in candidates(employee, codes)}
    if (kind, target) not in allowed:
        raise ServiceError('このショートカットは追加できません。')

    last = employee.shortcuts.aggregate(last=Max('sort_order'))['last']
    Shortcut.objects.create(
        employee=employee,
        kind=kind,
        target=target,
        sort_order=0 if last is None else last + 1,
    )


# direction：-1 で上へ、+1 で下へ
def move_shortcut(employee, shortcut_id, direction):
    shortcut_list = list(employee.shortcuts.order_by('sort_order', 'id'))
    index = next((i for i, s in enumerate(shortcut_list) if str(s.pk) == str(shortcut_id)), None)
    if index is None:
        raise ServiceError('ショートカットが見つかりません。')

    other = index + direction
    if 0 <= other < len(shortcut_list):
        shortcut_list[index], shortcut_list[other] = shortcut_list[other], shortcut_list[index]

    # 並び順を 0, 1, 2… に振り直す
    for order, shortcut in enumerate(shortcut_list):
        if shortcut.sort_order != order:
            shortcut.sort_order = order
            shortcut.save(update_fields=['sort_order'])


# 自分のショートカットだけ削除できる（設定データなので物理削除）
def delete_shortcut(employee, shortcut_id):
    employee.shortcuts.filter(pk=shortcut_id).delete()
