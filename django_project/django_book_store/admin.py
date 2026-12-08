from django.contrib import admin
from .models import Employee,BSNumbering,BookStore,Product,Order,OrderDetails


admin.site.register(Employee)
admin.site.register(BSNumbering)
admin.site.register(BookStore)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderDetails)