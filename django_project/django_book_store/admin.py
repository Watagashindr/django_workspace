from django.contrib import admin

from .models import (
    Employee,
    Order,
    OrderDetail,
    OrderNumbering,
    Permission,
    Product,
    Role,
    StockHistory,
    Store,
    StoreNumbering,
)

# Django 管理画面（/admin/）でデータを確認できるようにする
admin.site.register([
    Permission,
    Role,
    Employee,
    StoreNumbering,
    Store,
    Product,
    OrderNumbering,
    Order,
    OrderDetail,
    StockHistory,
])