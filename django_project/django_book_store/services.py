from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from .models import (
    AccountSetting,
    Like,
    MediaFile,
    Message,
    Order,
    OrderDetail,
    OrderNumbering,
    Post,
    Product,
    StockHistory,
    StoreNumbering,
)

Kind = StockHistory.Kind
Status = Order.Status


# 業務ルールに反する操作のときに出すエラー（メッセージをそのまま画面に表示する）
class ServiceError(Exception):
    pass


# ============================================================
# 採番
# ============================================================

# 明細の金額を計算する（割引後、1円未満切り捨て）
def calc_amount(unit_price, quantity, discount_rate):
    return unit_price * quantity * (100 - discount_rate) // 100


# 採番テーブルの番号を1つ進めて返す
def _next_number(numbering_model):
    # 1行目を取得（なければ作る）。select_for_update で他の処理が同時に使えないようにする
    numbering, _ = numbering_model.objects.select_for_update().get_or_create(pk=1)
    numbering.last_number += 1
    numbering.save()
    return numbering.last_number


# 書店を登録する（書店コードを自動採番）
@transaction.atomic
def create_store(store):
    number = _next_number(StoreNumbering)
    store.code = f'RA{number:04d}'
    store.save()
    return store


# 受注を登録する（受注番号を自動採番、担当者はログイン中の従業員）
@transaction.atomic
def create_order(order, employee):
    number = _next_number(OrderNumbering)
    order.order_no = f'{number:06d}'
    order.employee = employee
    order.discount_rate = order.store.discount_rate   # ← 追加
    order.save()
    return order


# ============================================================
# 受注
# ============================================================

# 受注が変更・削除できる状態か確認する
def _check_order_editable(order):
    if order.is_deleted:
        raise ServiceError('この受注は削除されています。')
    if order.status == Status.SHIPPED:
        raise ServiceError('出荷済みの受注は変更・削除できません。')


# 受注の内容（書店・担当・日付）を変更する
@transaction.atomic
def update_order(order):
    current = Order.objects.select_for_update().get(pk=order.pk)
    _check_order_editable(current)

    store_changed = current.store_id != order.store_id
    if store_changed:
        order.discount_rate = order.store.discount_rate
    order.save()

    # 書店が変わったら、新しい割引率で全明細の金額を計算し直す
    if store_changed:
        for detail in order.details.filter(is_deleted=False):
            detail.amount = calc_amount(detail.unit_price, detail.quantity, order.discount_rate)
            detail.save(update_fields=['amount'])
        update_order_summary(order)
    return order


# 受注の合計金額と明細件数を、明細から計算し直す
def update_order_summary(order):
    summary = order.details.filter(is_deleted=False).aggregate(
        count=Count('id'),
        total=Sum('amount'),
    )
    order.detail_count = summary['count']
    order.total_amount = summary['total'] or 0
    order.save(update_fields=['detail_count', 'total_amount'])


# 受注をキャンセルする（確保していた在庫をすべて戻す）
@transaction.atomic
def cancel_order(order, employee):
    order = Order.objects.select_for_update().get(pk=order.pk)
    _check_order_editable(order)

    for detail in order.details.filter(is_deleted=False).select_related('product'):
        _move_stock(detail.product, Kind.RELEASE, detail.quantity, order, employee, '受注キャンセル')

    order.is_deleted = True
    order.save(update_fields=['is_deleted'])


# ============================================================
# 受注明細
# ============================================================

# 明細を追加する（単価をコピーし、金額を計算し、在庫を確保する）
@transaction.atomic
def add_order_detail(order, detail, employee):
    order = Order.objects.select_for_update().get(pk=order.pk)
    _check_order_editable(order)

    if order.details.filter(product=detail.product, is_deleted=False).exists():
        raise ServiceError('この商品はすでに登録されています。')

    # 在庫を確保（足りなければ ServiceError）
    _move_stock(detail.product, Kind.RESERVE, detail.quantity, order, employee)

    detail.order = order
    detail.unit_price = detail.product.price
    detail.amount = calc_amount(detail.unit_price, detail.quantity, order.discount_rate)
    detail.save()

    update_order_summary(order)
    return detail


# 明細の数量を変更する（増えた分は確保、減った分は戻す）
@transaction.atomic
def update_order_detail(detail, employee):
    order = Order.objects.select_for_update().get(pk=detail.order_id)
    _check_order_editable(order)

    # フォームの値で書き換わる前の数量を DB から取り直す
    old_quantity = OrderDetail.objects.get(pk=detail.pk).quantity
    diff = detail.quantity - old_quantity

    if diff > 0:
        _move_stock(detail.product, Kind.RESERVE, diff, order, employee)
    elif diff < 0:
        _move_stock(detail.product, Kind.RELEASE, -diff, order, employee)

    # 単価は受注時のまま、金額だけ計算し直す
    detail.amount = calc_amount(detail.unit_price, detail.quantity, order.discount_rate)
    detail.save()

    update_order_summary(order)
    return detail


# 明細を削除する（確保していた在庫を戻す）
@transaction.atomic
def delete_order_detail(detail, employee):
    order = Order.objects.select_for_update().get(pk=detail.order_id)
    _check_order_editable(order)

    _move_stock(detail.product, Kind.RELEASE, detail.quantity, order, employee)

    detail.is_deleted = True
    detail.save(update_fields=['is_deleted'])

    update_order_summary(order)


# ============================================================
# 自動出荷
# ============================================================

# 出荷予定日を過ぎた受注をすべて出荷する（decorators.py から画面を開くたびに呼ばれる）
def ship_due_orders():
    today = timezone.localdate()
    due_ids = list(
        Order.objects.filter(
            is_deleted=False,
            status=Status.RECEIVED,
            ship_date__lte=today,
            detail_count__gt=0,  # 明細が1件もない受注は出荷しない
        ).values_list('id', flat=True)
    )
    for order_id in due_ids:
        _ship_order(order_id)


# 受注1件を出荷する（出荷待ち数を減らし、状態を出荷済みにする）
@transaction.atomic
def _ship_order(order_id):
    order = Order.objects.select_for_update().get(pk=order_id)
    # ロックを待っている間に、別の処理が先に出荷・削除していたら何もしない
    if order.is_deleted or order.status != Status.RECEIVED:
        return

    for detail in order.details.filter(is_deleted=False).select_related('product'):
        _move_stock(detail.product, Kind.SHIP, detail.quantity, order)

    order.status = Status.SHIPPED
    order.save(update_fields=['status'])


# ============================================================
# 在庫
# ============================================================

# 区分ごとの (在庫数の向き, 出荷待ち数の向き)。設計書C章「在庫の動き」の表そのもの
STOCK_EFFECTS = {
    Kind.RECEIVE: (+1, 0),   # 入庫
    Kind.RESERVE: (-1, +1),  # 引当
    Kind.RELEASE: (+1, -1),  # 引当解除
    Kind.SHIP:    (0, -1),   # 出荷
    Kind.RETURN:  (+1, 0),   # 返品
    Kind.ADJUST:  (+1, 0),   # 調整（冊数にマイナスも入る）
}


# 在庫を動かして、在庫履歴を1行記録する（必ず transaction.atomic の中から呼ぶ）
def _move_stock(product, kind, quantity, order=None, employee=None, note=''):
    product = Product.objects.select_for_update().get(pk=product.pk)
    stock_sign, reserved_sign = STOCK_EFFECTS[kind]

    new_stock = product.stock + stock_sign * quantity
    new_reserved = product.reserved + reserved_sign * quantity

    if new_stock < 0:
        raise ServiceError(f'{product.name} の在庫が足りません（在庫数：{product.stock}）。')
    if new_reserved < 0:
        raise ServiceError(f'{product.name} の出荷待ち数がマイナスになります。')

    product.stock = new_stock
    product.reserved = new_reserved
    product.save(update_fields=['stock', 'reserved'])

    StockHistory.objects.create(
        product=product,
        kind=kind,
        quantity=quantity,
        order=order,
        employee=employee,
        note=note,
    )


# 入庫
@transaction.atomic
def receive_stock(product, quantity, employee, note=''):
    if quantity <= 0:
        raise ServiceError('冊数は1以上で入力してください。')
    _move_stock(product, Kind.RECEIVE, quantity, employee=employee, note=note)


# 返品（返品元の受注は任意。選んだ場合は、その受注に含まれる商品か確認する）
@transaction.atomic
def return_stock(product, quantity, employee, note='', order=None):
    if quantity <= 0:
        raise ServiceError('冊数は1以上で入力してください。')
    if order is not None:
        if not order.details.filter(product=product, is_deleted=False).exists():
            raise ServiceError('選んだ受注に、この商品は含まれていません。')
    _move_stock(product, Kind.RETURN, quantity, order=order, employee=employee, note=note)


# 調整（棚卸しのずれの修正。理由を備考に必ず書く）
@transaction.atomic
def adjust_stock(product, quantity, employee, note):
    if quantity == 0:
        raise ServiceError('冊数は0以外で入力してください。')
    if not note:
        raise ServiceError('調整の理由を備考に入力してください。')
    _move_stock(product, Kind.ADJUST, quantity, employee=employee, note=note)


# ============================================================
# 論理削除（未出荷の受注に関わるものは削除できない）
# ============================================================

def _has_unshipped_orders(**filters):
    return Order.objects.filter(is_deleted=False, status=Status.RECEIVED, **filters).exists()


def delete_store(store):
    if _has_unshipped_orders(store=store):
        raise ServiceError('未出荷の受注がある書店は削除できません。')
    store.is_deleted = True
    store.save(update_fields=['is_deleted'])


def delete_employee(employee):
    if _has_unshipped_orders(employee=employee):
        raise ServiceError('未出荷の受注を担当している従業員は削除できません。')
    employee.is_deleted = True
    employee.save(update_fields=['is_deleted'])


def delete_product(product):
    in_use = OrderDetail.objects.filter(
        product=product,
        is_deleted=False,
        order__is_deleted=False,
        order__status=Status.RECEIVED,
    ).exists()
    if in_use:
        raise ServiceError('未出荷の受注に含まれている商品は削除できません。')
    product.is_deleted = True
    product.save(update_fields=['is_deleted'])


# ============================================================
# 集計（対象は出荷済みで、削除されていない受注）
# ============================================================

def _shipped_orders():
    return Order.objects.filter(is_deleted=False, status=Status.SHIPPED)


# 書店別の合計金額（month を省略すると年次集計）
def summary_by_store(year, month=None):
    orders = _shipped_orders().filter(order_date__year=year)
    if month is not None:
        orders = orders.filter(order_date__month=month)

    rows = list(
        orders.values('store__code', 'store__name')
        .annotate(total=Sum('total_amount'))
        .order_by('store__code')
    )
    grand_total = sum(row['total'] for row in rows)
    return rows, grand_total


# 特定の書店の、商品書籍別の合計数量・合計金額
def summary_by_product(store):
    rows = list(
        OrderDetail.objects.filter(
            is_deleted=False,
            order__in=_shipped_orders().filter(store=store),
        )
        .values('product__code', 'product__name', 'product__price')
        .annotate(total_quantity=Sum('quantity'), total_amount=Sum('amount'))
        .order_by('product__code')
    )
    grand_total = sum(row['total_amount'] for row in rows)
    return rows, grand_total

def delete_role(role):
    if role.employee_set.filter(is_deleted=False).exists():
        raise ServiceError('この役職の従業員がいるため削除できません。')
    role.is_deleted = True
    role.save(update_fields=['is_deleted'])

# ============================================================
# 役職管理の権限を自分から外す変更を防ぐ（誰も役職を管理できなくなる事故の防止）
# ============================================================

# 自分の役職を、役職管理の権限がない役職に変えようとしていないか
def check_self_role_change(login_employee, target_employee, new_role):
    if target_employee.pk != login_employee.pk:
        return
    if new_role is None or not new_role.has_permission('role_manage'):
        raise ServiceError('自分の役職を、「役職管理」の権限がない役職には変更できません。')


# 自分の役職から、役職管理の権限を外そうとしていないか
def check_self_permission_change(login_employee, role, new_permissions):
    if login_employee.role_id != role.pk:
        return
    if not any(permission.code == 'role_manage' for permission in new_permissions):
        raise ServiceError('自分の役職から「役職管理」の権限は外せません。')    




# ============================================================
# アカウント設定
# ============================================================

# アカウント設定を取得する（まだなければ作る）
def get_setting(employee):
    setting, _ = AccountSetting.objects.get_or_create(employee=employee)
    return setting


# ファイルの先頭のバイト列から、画像の形式を判定する（画像でなければ None）
def _detect_image_type(head):
    if head.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if head.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if head.startswith(b'GIF8'):
        return 'image/gif'
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return 'image/webp'
    return None


# アカウント設定を保存する（壁紙のアップロード・解除も行う）
def save_account_setting(setting, uploaded_file=None, remove_upload=False):
    old_file_id = setting.wallpaper_file_id

    if uploaded_file is not None:
        data = uploaded_file.read()
        content_type = _detect_image_type(data[:12])
        if content_type is None:
            raise ServiceError('画像ファイル（jpg・png・gif・webp）を選んでください。')
        media = MediaFile.objects.create(data=data, content_type=content_type, filename=uploaded_file.name)
        setting.wallpaper_file_id = media.pk
    elif remove_upload:
        setting.wallpaper_file_id = None

    setting.save()

    # 使わなくなった画像は media DB から消す（画像ファイルは論理削除の例外）
    if old_file_id and old_file_id != setting.wallpaper_file_id:
        MediaFile.objects.filter(pk=old_file_id).delete()


# 自分のパスワードを変更する
def change_password(employee, current_password, new_password):
    if not employee.check_password(current_password):
        raise ServiceError('今のパスワードが違います。')
    employee.set_password(new_password)
    employee.save(update_fields=['password'])


# ============================================================
# SNS：タイムライン
# ============================================================

def create_post(author, body, parent=None):
    if parent is not None and parent.is_deleted:
        raise ServiceError('削除された投稿には返信できません。')
    return Post.objects.create(author=author, body=body, parent=parent)


def edit_post(post, employee, body):
    if post.is_deleted:
        raise ServiceError('この投稿は削除されています。')
    if post.author_id != employee.pk:
        raise ServiceError('自分の投稿だけ編集できます。')
    post.body = body
    post.edited_at = timezone.now()
    post.save(update_fields=['body', 'edited_at'])


# 自分の投稿か、SNS管理の権限があれば削除できる
def delete_post(post, employee):
    if post.author_id != employee.pk and not employee.has_permission('sns_manage'):
        raise ServiceError('この投稿を削除する権限がありません。')
    post.is_deleted = True
    post.save(update_fields=['is_deleted'])


# いいねを付ける・外す（付けたら True、外したら False を返す）
def toggle_like(post, employee):
    if post.is_deleted:
        raise ServiceError('この投稿は削除されています。')
    like = Like.objects.filter(post=post, employee=employee).first()
    if like is not None:
        like.delete()
        return False
    Like.objects.create(post=post, employee=employee)
    return True


# ============================================================
# SNS：トーク（1対1のメッセージ）
# ============================================================

def send_message(sender, receiver, body):
    if receiver.pk == sender.pk:
        raise ServiceError('自分にはメッセージを送れません。')
    if receiver.is_deleted:
        raise ServiceError('この従業員にはメッセージを送れません。')
    return Message.objects.create(sender=sender, receiver=receiver, body=body)


def edit_message(message, employee, body):
    if message.is_deleted:
        raise ServiceError('このメッセージは取り消されています。')
    if message.sender_id != employee.pk:
        raise ServiceError('自分のメッセージだけ編集できます。')
    message.body = body
    message.edited_at = timezone.now()
    message.save(update_fields=['body', 'edited_at'])


def delete_message(message, employee):
    if message.sender_id != employee.pk:
        raise ServiceError('自分のメッセージだけ取り消せます。')
    message.is_deleted = True
    message.save(update_fields=['is_deleted'])


# 相手から届いた未読のメッセージを、まとめて既読にする
def mark_read(me, partner):
    Message.objects.filter(
        sender=partner,
        receiver=me,
        read_at__isnull=True,
        is_deleted=False,
    ).update(read_at=timezone.now())


# 自分あての未読メッセージの件数
def unread_count(employee):
    return Message.objects.filter(receiver=employee, read_at__isnull=True, is_deleted=False).count()