from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..forms import SearchForm,OrderForm
from ..models import Employee,Product,Order,OrderDetails


#受注管理画面
def orderReceipt(request):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
    
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')
    
        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name

        listdata = Order.objects.all()
    
        params = {
            'title'      : '受注管理画面',
            'UserName'   : user_name,
            'id'         : user_id,
            'listdata'   : listdata,
            'msg'        : '',
            'search'     : SearchForm(),
        }


        #検索機能を実装
        if ('search' in request.POST):
            keyword = request.POST.get('search','').strip()
            listdataitem = Order.objects.filter(Q(Order_num__icontains=keyword) | Q(Order_store__BookStore_code__icontains=keyword) | Q(Order_employee__employee_no__icontains=keyword))
            params['listdata'] = listdataitem
            
        return render(request, "django_book_store/order.html",params)


#受注新規登録
def orderCreate(request):

    params = {
        'title'      : '受注新規登録',
        'data'       : OrderForm(),
        'msg'        : '受注新規登録です。',
        'form_action': reverse('orderCreate'),
    }

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
    user_id = request.session.get('employee_num','NoID')

    #UserIDがエラーの場合セッションをリセットしログインへ
    if user_id == 'NoID':
        return redirect('logout')

    #POST送信で値が来たとき
    if(request.method == 'POST'):

        obj = Order()
        form = OrderForm(request.POST, instance=obj)


        #バリテーションを用いて受注の重複防止を実装
        if form.is_valid():
            Order_num   = form.cleaned_data['Order_num']
            Order_store   = form.cleaned_data['Order_store']

            # 重複をチェック
            list = Order.objects.filter(Q(Order_num = Order_num) |  Q(Order_store = Order_store) ).exists()

            #データが存在していた場合重複になるので却下
            if list :
                params['msg'] = 'すでに存在しているデータです。'
            else :
                obj.save()
                return redirect('orderReceipt')

    return render(request, "commonHTML/Create.html",params)


#Order詳細＆編集
def orderEdit(request,num):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
        
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')
    
        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name
    
        obj = Order.objects.get(id=num)
    
        params = {
            'title'      : '詳細&編集削除',
            'id'         : user_id,
            'UserName'   : user_name,
            'msg'        : '',
            'choiceid'   : num,
            'data'       : OrderForm(instance=obj),
            'form_action': reverse('orderEdit',args=[num]),
        }
    
        if request.method == 'POST':
            action = request.POST.get('action')
    
            if action == 'save':
                saveForm = OrderForm(request.POST, instance=obj)
                saveForm.save()
                return redirect('orderReceipt')
            if action == 'delete':
                obj.delete()
                return redirect('orderReceipt')
    
        return render(request, "commonHTML/Details.html",params)
     

