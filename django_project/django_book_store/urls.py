from django.contrib.auth.views import LoginView

from django.urls import path

from .views.login import login,logout
from .views.index import index,core
from .views.employee import employeeList,employeeCreate,employeeDetails
from .views.order import orderReceipt,orderEdit,orderCreate
from .views.orderDetails import orderDetails,orderDetailsEdit,orderDetailsCreate
from .views.BookStore import BSManagement,BSManagementCreate,BSManagementDetails




urlpatterns = [
    path('', login, name='login'),
    path('logout/',logout, name='logout'),
    path('index/', index, name='index'),

    path('employeeList/',employeeList, name='employeeList'),
    path('employeeCreate/',employeeCreate, name='employeeCreate'),
    path('employeeDetails/<int:num>/',employeeDetails, name='employeeDetails'),

    path('orderReceipt/',orderReceipt, name='orderReceipt'),
    path('orderEdit/<int:num>/',orderEdit, name='orderEdit'),
    path('orderCreate/',orderCreate, name='orderCreate'),

    path('orderDetails/<str:Order_num>/',orderDetails,name='orderDetails'),
    path('orderDetails/<str:Order_num>/<int:num>/',orderDetailsEdit,name='orderDetailsEdit'),
    path('orderDetails/<str:Order_num>/create/',orderDetailsCreate,name='orderDetailsCreate'),


    path('BSManagement/',BSManagement, name='BSManagement'),
    path('BSManagementCreate/',BSManagementCreate, name='BSManagementCreate'),
    path('BSManagementDetails/<int:num>/',BSManagementDetails, name='BSManagementDetails'),

    path('core/',core,name='core'),

    path('test/',core, name='test'),
]
