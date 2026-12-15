from django.shortcuts import render

from ..decorators import login_required


# メニューの定義：(区分名, 必要な権限コード, [(画面名, URLの名前), ...])
# 画面を増やすときは、ここに1行足すだけでよい
MENU = [
    ('受注', 'order_manage', [
        ('受注一覧', 'order_list'),
        ('受注登録', 'order_create'),
    ]),
    ('書店', 'store_manage', [
        ('書店一覧', 'store_list'),
        ('書店コード検索', 'store_search'),
        ('書店登録', 'store_create'),
    ]),
    ('商品書籍', 'product_manage', [
        ('商品書籍一覧', 'product_list'),
        ('商品書籍登録', 'product_create'),
    ]),
    ('在庫', 'stock_manage', [
        ('入庫', 'stock_receive'),
        ('返品', 'stock_return'),
        ('在庫調整', 'stock_adjust'),
        ('在庫履歴', 'stock_history'),
    ]),
    ('集計', 'summary_view', [
        ('月別受注集計', 'summary_monthly'),
        ('年次受注集計', 'summary_yearly'),
        ('商品書籍別受注集計', 'summary_product'),
    ]),
    ('従業員', 'employee_manage', [
        ('従業員一覧', 'employee_list'),
        ('従業員登録', 'employee_create'),
    ]),
    ('役職・権限', 'role_manage', [
        ('役職一覧', 'role_list'),
        ('役職登録', 'role_create'),
    ]),
    ('SNS', 'sns_use', [
        ('タイムライン', 'timeline'),
        ('トーク', 'talk_list'),
    ]),
]


# ログイン中の従業員が持つ権限コードを、まとめて取得する
def _permission_codes(employee):
    if employee.role is None or employee.role.is_deleted:
        return set()
    return set(employee.role.permissions.values_list('code', flat=True))


# メニュー（全機能の一覧）
@login_required
def menu(request):
    codes = _permission_codes(request.employee)

    sections = []
    for title, permission, items in MENU:
        sections.append({
            'title': title,
            'enabled': permission in codes,
            'items': [{'label': label, 'url_name': url_name} for label, url_name in items],
        })

    params = {
        'title': 'メニュー',
        'sections': sections,
    }
    return render(request, 'django_book_store/menu.html', params)