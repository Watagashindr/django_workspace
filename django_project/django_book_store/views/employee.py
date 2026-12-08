from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..forms import SearchForm,EmployeeForm
from ..models import Employee

#従業員一覧画面
def employeeList(request):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
    
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')
    
        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name

        listdata = Employee.objects.all()
    
        params = {
            'title'      : '従業員一覧',
            'UserName'   : user_name,
            'id'         : user_id,
            'listdata'   : listdata,
            'msg'        : '',
            'search'     : SearchForm(),
        }

        #検索機能を実装
        if ('search' in request.POST):
              keyword = request.POST.get('search','').strip()
              listdataitem = Employee.objects.filter(Q(employee_no__icontains=keyword) | Q(employee_name__icontains=keyword))
              params['listdata'] = listdataitem
    
        return render(request, "django_book_store/employee.html",params)

#従業員新規登録
def employeeCreate(request):

    params = {
        'title'      : '従業員新規登録',
        'data'       : EmployeeForm(),
        'msg'        : '従業員新規登録です。',
        'form_action': reverse('employeeCreate'),
    }

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
    user_id = request.session.get('employee_num','NoID')

    #POST送信で値が来たとき
    if(request.method == 'POST'):

        obj = Employee()
        employee = EmployeeForm(request.POST, instance=obj)

        #バリテーションを用いて従業員の重複防止を実装
        if employee.is_valid():
            employee_no     = employee.cleaned_data['employee_no']
            employee_name   = employee.cleaned_data['employee_name']

            list = Employee.objects.filter(Q(employee_no = employee_no) |  Q(employee_name = employee_name) ).exists()

            #データが存在していた場合重複になるので却下
            if list :
                params['msg'] = 'すでに存在しているデータです。'
            else :
                employee.save()
                #UserIDがエラーの場合セッションをリセットしログインへ
                if user_id == 'NoID':
                    return redirect('logout')
                return redirect('employeeList')

    return render(request, "commonHTML/Create.html",params)

#従業員情報詳細表示&編集削除
def employeeDetails(request,num):
    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
        user_id = request.session.get('employee_num','NoID')
    
        #UserIDがエラーの場合セッションをリセットしログインへ
        if user_id == 'NoID':
            return redirect('logout')

        #UserIDを使用してUserNameを取得
        employee = Employee.objects.get(employee_no = user_id)
        user_name = employee.employee_name

        obj = Employee.objects.get(id=num)

        params = {
            'title'      : '詳細&編集削除',
            'id'         : user_id,
            'UserName'   : user_name,
            'msg'        : '',
            'choiceid'   : num,
            'data'       : EmployeeForm(instance=obj),
            'form_action': reverse('employeeDetails',args=[num]),
        }

        if request.method == 'POST':
            action = request.POST.get('action')

            if action == 'save':
                saveForm = EmployeeForm(request.POST, instance=obj)
                saveForm.save()
                return redirect('employeeList')
            if action == 'delete':
                obj.delete()
                return redirect('employeeList')

        return render(request, "commonHTML/Details.html",params)

