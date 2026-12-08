from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..forms import SearchForm,OrderDetailsForm
from ..models import Employee,Product,Order,OrderDetails

#受注詳細一覧画面
def orderDetails(request,Order_num):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
            user_id = request.session.get('employee_num','NoID')
        
            #UserIDがエラーの場合セッションをリセットしログインへ
            if user_id == 'NoID':
                return redirect('logout')
        
            #UserIDを使用してUserNameを取得
            employee = Employee.objects.get(employee_no = user_id)
            user_name = employee.employee_name

            search_form = SearchForm(request.POST or None)
            listdata = OrderDetails.objects.filter(OrderDetails_num__Order_num=Order_num)
        
            params = {
                'title'      : '受注明細管理画面',
                'UserName'   : user_name,
                'id'         : user_id,
                'listdata'   : listdata,
                'msg'        : '',
                'ordernum'   : Order_num,
                'search'     : search_form,
            }
    
    
            #検索機能を実装
            if request.method == 'POST' and search_form.is_valid():
                keyword = search_form.cleaned_data['search'].strip()

                if keyword:
                    
                    listdataitem = listdata.filter(
                        Q(OrderDetails_num__Order_num__icontains=keyword) | 
                        Q(OrderDetails_code__Product_code__icontains=keyword) 
                    )
                    params['listdata'] = listdataitem
            
            return render(request, "django_book_store/orderDetails.html",params)

#受注詳細新規登録
def orderDetailsCreate(request,Order_num):

    #POST送信で値が来たとき
    order = Order.objects.get(Order_num=Order_num)
    
    form = OrderDetailsForm(request.POST or None)
    form.fields.pop('OrderDetails_num')

    params = {
        'title'      : '受注新規登録',
        'data'       : form,
        'msg'        : '受注新規登録です。',
        'form_action': reverse('orderDetailsCreate',args=[Order_num]),
    }

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
    user_id = request.session.get('employee_num','NoID')

    #UserIDがエラーの場合セッションをリセットしログインへ
    if user_id == 'NoID':
        return redirect('logout')

    
    if(request.method == 'POST'):

        #バリテーションを用いて受注詳細の重複防止を実装
        if form.is_valid():
            order_detail = form.save(commit=False)

            # URLの注文番号に紐付ける
            order_detail.OrderDetails_num = order

            duplicate = OrderDetails.objects.filter(
                OrderDetails_num=order,
                OrderDetails_code=order_detail.OrderDetails_code,
            ).exists()

            if duplicate:
                params['msg'] = 'この商品はすでに登録されています。'
            else:
                order_detail.save()
                return redirect(
                    'orderDetails',
                    Order_num=Order_num
                )

    return render(request,'commonHTML/Create.html',params)



#受注詳細編集
def orderDetailsEdit(request,Order_num,num):
    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
            user_id = request.session.get('employee_num','NoID')
        
            #UserIDがエラーの場合セッションをリセットしログインへ
            if user_id == 'NoID':
                return redirect('logout')
    
            #UserIDを使用してUserNameを取得
            employee = Employee.objects.get(employee_no = user_id)
            user_name = employee.employee_name
    
            obj = OrderDetails.objects.get(id=num)
    
            params = {
                'title'      : '受注明細の詳細＆編集削除',
                'id'         : user_id,
                'UserName'   : user_name,
                'msg'        : '',
                'choiceid'   : num,
                'data'       : OrderDetailsForm(instance=obj),
                'form_action': reverse('orderDetailsEdit',args=[Order_num, num]),
            }
    
            if request.method == 'POST':
                action = request.POST.get('action')
    
                if action == 'save':
                    saveForm = OrderDetailsForm(request.POST, instance=obj)
                    saveForm.save()
                    return redirect('orderDetails', Order_num = Order_num)
                if action == 'delete':
                    obj.delete()
                    return redirect('orderDetails', Order_num = Order_num)
    
            return render(request, "commonHTML/Details.html",params)