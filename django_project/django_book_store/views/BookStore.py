from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..forms import SearchForm,BSManagementForm
from ..models import Employee,BookStore

#書店管理画面
def BSManagement(request):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
    
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')
    
        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name

        listdata = BookStore.objects.all()
    
        params = {
            'title'      : '書店管理画面',
            'UserName'   : user_name,
            'id'         : user_id,
            'listdata'   : listdata,
            'msg'        : '',
            'search'     : SearchForm(),
        }

        #検索機能を実装
        if ('search' in request.POST):
            keyword = request.POST.get('search','').strip()
            listdataitem = BookStore.objects.filter(Q(BookStore_code__icontains=keyword) | Q(BookStore_name__icontains=keyword))
            params['listdata'] = listdataitem
    
        return render(request, "django_book_store/BSManagement.html",params)

#書店新規登録
def BSManagementCreate(request):

    params = {
        'title'      : '書店新規登録',
        'data'       : BSManagementForm(),
        'msg'        : '書店新規登録です。',
        'form_action': reverse('BSManagementCreate'),
    }

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
    user_id = request.session.get('employee_num','NoID')

    #UserIDがエラーの場合セッションをリセットしログインへ
    if user_id == 'NoID':
        return redirect('logout')

    #POST送信で値が来たとき
    if(request.method == 'POST'):

        obj = BookStore()
        form = BSManagementForm(request.POST, instance=obj)


        #バリテーションを用いて従業員の重複防止を実装
        if form.is_valid():
            BookStore_code     = form.cleaned_data['BookStore_code']
            BookStore_name   = form.cleaned_data['BookStore_name']

            list = BookStore.objects.filter(Q(BookStore_code = BookStore_code) |  Q(BookStore_name = BookStore_name) ).exists()

            #データが存在していた場合重複になるので却下
            if list :
                params['msg'] = 'すでに存在しているデータです。'
            else :
                obj.save()
                return redirect('BSManagement')

    return render(request, "commonHTML/Create.html",params)

#書店情報詳細表示&編集削除
def BSManagementDetails(request,num):
    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
    
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')

        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name

        obj = BookStore.objects.get(id=num)

        params = {
            'title'      : '詳細&編集削除',
            'id'         : user_id,
            'UserName'   : user_name,
            'msg'        : '',
            'choiceid'   : num,
            'data'       : BSManagementForm(instance=obj),
            'form_action': reverse('BSManagementDetails',args=[num]),
        }

        if request.method == 'POST':
            action = request.POST.get('action')

            if action == 'save':
                saveForm = BSManagementForm(request.POST, instance=obj)
                saveForm.save()
                return redirect('BSManagement')
            if action == 'delete':
                obj.delete()
                return redirect('BSManagement')

        return render(request, "commonHTML/Details.html",params)
