from django.urls import path

from .views import (
    account, employee, home, login, media, menu, order, order_detail,
    order_entry, product, role, sns, stock, store, summary,
)

urlpatterns = [
    # 共通
    path('', login.login, name='login'),
    path('logout/', login.logout, name='logout'),
    path('home/', home.home, name='home'),
    path('menu/', menu.menu, name='menu'),

    # 受注（業務用）
    path('order/entry/', order_entry.order_entry, name='order_entry'),
    path('order/entry/<str:order_no>/', order_entry.order_workspace, name='order_workspace'),

    # 受注（設定）
    path('order/', order.order_list, name='order_list'),
    path('order/create/', order.order_create, name='order_create'),
    path('order/<str:order_no>/', order.order_edit, name='order_edit'),
    path('order/<str:order_no>/details/', order_detail.order_detail_list, name='order_detail_list'),
    path('order/<str:order_no>/details/create/', order_detail.order_detail_create, name='order_detail_create'),
    path('order/<str:order_no>/details/<int:pk>/', order_detail.order_detail_edit, name='order_detail_edit'),

    # 書店
    path('store/', store.store_list, name='store_list'),
    path('store/search/', store.store_search, name='store_search'),
    path('store/create/', store.store_create, name='store_create'),
    path('store/<str:code>/', store.store_edit, name='store_edit'),

    # 商品書籍
    path('product/', product.product_list, name='product_list'),
    path('product/create/', product.product_create, name='product_create'),
    path('product/<str:code>/', product.product_edit, name='product_edit'),

    # 在庫
    path('stock/', stock.stock_history, name='stock_history'),
    path('stock/receive/', stock.stock_receive, name='stock_receive'),
    path('stock/return/', stock.stock_return, name='stock_return'),
    path('stock/adjust/', stock.stock_adjust, name='stock_adjust'),

    # 集計
    path('summary/monthly/', summary.summary_monthly, name='summary_monthly'),
    path('summary/yearly/', summary.summary_yearly, name='summary_yearly'),
    path('summary/product/', summary.summary_product, name='summary_product'),

    # 従業員
    path('employee/', employee.employee_list, name='employee_list'),
    path('employee/create/', employee.employee_create, name='employee_create'),
    path('employee/<str:employee_no>/', employee.employee_edit, name='employee_edit'),

    # 役職・権限
    path('role/', role.role_list, name='role_list'),
    path('role/create/', role.role_create, name='role_create'),
    path('role/<int:pk>/', role.role_edit, name='role_edit'),

    # アカウント設定・画像
    path('account/', account.account_settings, name='account_settings'),
    path('media/<int:pk>/', media.media_file, name='media_file'),

    # SNS：タイムライン
    path('sns/', sns.timeline, name='timeline'),
    path('sns/post/<int:pk>/reply/', sns.post_reply, name='post_reply'),
    path('sns/post/<int:pk>/edit/', sns.post_edit, name='post_edit'),
    path('sns/post/<int:pk>/delete/', sns.post_delete, name='post_delete'),
    path('sns/post/<int:pk>/like/', sns.post_like, name='post_like'),

    # SNS：トーク
    path('talk/', sns.talk_list, name='talk_list'),
    path('talk/message/<int:pk>/edit/', sns.message_edit, name='message_edit'),
    path('talk/message/<int:pk>/delete/', sns.message_delete, name='message_delete'),
    path('talk/<str:employee_no>/', sns.talk_room, name='talk_room'),
]