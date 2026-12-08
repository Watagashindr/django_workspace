from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..models import Employee

#ホーム画面
def index(request):

    #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
    user_id = request.session.get('employee_num','NoID')

    #UserIDがエラーの場合セッションをリセットしログインへ
    if user_id == 'NoID':
        return redirect('logout')

    if user_id == 'fuckyou':
         return redirect('core')

    #UserIDを使用してUserNameを取得
    employee = Employee.objects.get(employee_no = user_id)
    user_name = employee.employee_name

    params = {
        'title'      : 'HOME',
        'UserName'   : user_name,
        'msg'        : '',
    }

    return render(request, "django_book_store/index.html",params)

def core(request):

     #UserIDをsessionから取得(デフォルト値になった場合エラーとする)
         user_id = request.session.get('employee_num','NoID')
     
         #UserIDがエラーの場合セッションをリセットしログインへ
         if user_id == 'NoID':
             return redirect('logout')
     
         #UserIDを使用してUserNameを取得
         employee = Employee.objects.get(employee_no = user_id)
         user_name = employee.employee_name
     
         params = {
             'title'      : 'HOME',
             'UserName'   : user_name,
             'msg'        : '',
         }
     
         return render(request, "commonHTML/kore.html",params)
     
     