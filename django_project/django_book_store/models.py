from django.db import models
from django.core.validators import MaxValueValidator

#従業員テーブル
class Employee(models.Model):
    employee_no     = models.CharField(max_length = 10, unique=True)
    employee_name   = models.CharField(max_length = 100 )
    password        = models.CharField(max_length = 100)

    def __str__(self):
        return "<Employee:no=" + str(self.employee_no) + "name" + str(self.employee_name) + ">"

#書店採番テーブル
class BSNumbering(models.Model):
    BSNumbering_no  = models.IntegerField()

    def __str__(self):
        return "<no:" + str(self.BSNumbering_no) + ">"

#書店テーブル
class BookStore(models.Model):
    BookStore_code  = models.CharField(max_length = 6, unique=True)
    BookStore_name  = models.CharField(max_length = 32)
    BookStore_tel   = models.CharField(max_length = 13)
    BookStore_mall  = models.CharField(max_length = 8)
    BookStore_add   = models.CharField(max_length = 40)             #住所
    BookStore_dis   = models.IntegerField()                         #割引率
    BookStore_flag  = models.BooleanField(default = False)          #削除フラグ

    def __str__(self):
        return "<code:" + str(self.BookStore_code) + "," + "name:" + str(self.BookStore_name) + ">"

#商品書籍テーブル
class Product(models.Model):
    Product_code    = models.CharField(max_length = 6, unique= True)
    Product_name    = models.CharField(max_length = 32)
    Product_price   = models.IntegerField()
    Product_stock   = models.IntegerField()

    def __str__(self):
        return "<code:" + str(self.Product_code) + "," + "name:" + str(self.Product_name) + ">"

#受注テーブル
class Order(models.Model):
    Order_num       = models.CharField(max_length = 6, unique = True)
    Order_store     = models.ForeignKey(BookStore, to_field="BookStore_code",on_delete = models.SET_NULL, null = True)
    Order_employee  = models.ForeignKey(Employee, to_field="employee_no",on_delete = models.SET_NULL, null = True)
    Order_amount    = models.IntegerField()
    Order_detail    = models.IntegerField()
    Order_delivery  = models.DateField()
    Order_receipt   = models.DateField()

    def __str__(self):
        return "<num:" + str(self.Order_num) + "," + "store:" + str(self.Order_store) + "," + "employee:" + str(self.Order_employee) + ">"

#受注明細テーブル
class OrderDetails(models.Model):
    OrderDetails_num    = models.ForeignKey(Order,to_field="Order_num",on_delete=models.SET_NULL, null = True)
    OrderDetails_code   = models.ForeignKey(Product,to_field="Product_code",on_delete=models.SET_NULL, null = True)
    OrderDetails_quantity = models.IntegerField()
    OrderDetails_Amount = models.IntegerField()

    def __str__(self):
        return "<num:" + str(self.OrderDetails_num) + "," + "code:" + str(self.OrderDetails_code) + ">"