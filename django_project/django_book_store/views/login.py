from django.shortcuts import render,redirect
from django.http import HttpResponse
import requests
from django.db.models import Q
from django.urls import reverse

from ..forms import LoginForm
from ..models import Employee

#ログイン
def login(request):

    params = {
        'title'      : 'Login',
        'msg'        : '',
        'form'       : None,
    }
    
    
    #POST送信で値が来たとき
    if request.method == 'POST':
        loginform = LoginForm(request.POST)
        params['form'] = loginform

        #バリテーションチェックを用いてログイン機能を実装
        if loginform.is_valid():
            employee_num = loginform.cleaned_data['login_id']
            password = loginform.cleaned_data['password']

            list = Employee.objects.filter(employee_no = employee_num,password = password).exists()

            #データが存在していたら
            if list :
                #sessionを使用しIDを保持
                request.session['employee_num'] = employee_num
                return redirect('index')
            else:
                params['msg'] = '従業員番号が間違っています'

    #ログイン画面を開くとき
    else :

        loginform = LoginForm()
        params['form'] = loginform
        params['msg'] = '従業員番号とパスワードを入力してください。'

    return render(request, "django_book_store/login.html",params)

#ログアウト
def logout(request):
    #session全削除後loginに移動
    request.session.flush()
    return redirect('login')