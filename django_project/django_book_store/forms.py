from django import forms

from .models import Employee,BookStore,Order,OrderDetails

#ログイン用Form
class LoginForm(forms.Form):
    login_id = forms.CharField(label = 'loginID')
    password = forms.CharField(label = 'password')

#検索用Form
class SearchForm(forms.Form):
    search = forms.CharField(label='search',required=False)

#employee用ModelForm
class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['employee_no',
                  'employee_name',
                  'password'
                  ]
        
        labels = {'employee_no' : '従業員番号',
                  'employee_name' : '従業員名',
                  'password' : 'パスワード',
                }

#BookStore用ModelForm
class BSManagementForm(forms.ModelForm):
    class Meta:
        model = BookStore
        fields = ['BookStore_code',
                  'BookStore_name',
                  'BookStore_tel',
                  'BookStore_mall',
                  'BookStore_add',
                  'BookStore_dis',
                  'BookStore_flag'
                  ]

        labels = {'BookStore_code':'書店コード',
                  'BookStore_name':'書店名',
                  'BookStore_tel':'電話番号',
                  'BookStore_mall':'郵便番号',
                  'BookStore_add':'住所',
                  'BookStore_dis':'割引率',
                  'BookStore_flag':'削除フラグ',
                  }
        
#Order用ModelForm
class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['Order_num',
                 'Order_store',
                 'Order_employee',
                 'Order_amount',
                 'Order_detail',
                 'Order_delivery',
                 'Order_receipt',
        ]

        labels = {'Order_num':'受注番号',
                 'Order_store':'書店コード',
                 'Order_employee':'従業員番号',
                 'Order_amount':'受注合計金額',
                 'Order_detail':'受注明細件数',
                 'Order_delivery':'納入日',
                 'Order_receipt':'受注日',
        }

#OrderDetails用Form
class OrderDetailsForm(forms.ModelForm):
    class Meta:
        model = OrderDetails
        fields = ['OrderDetails_num',
                 'OrderDetails_code',
                 'OrderDetails_quantity',
                 'OrderDetails_Amount',
        ]
        labels = {'OrderDetails_num':'受注番号',
                  'OrderDetails_code':'商品書籍コード',
                  'OrderDetails_quantity':'受注数量',
                  'OrderDetails_Amount':'受注金額',
        }