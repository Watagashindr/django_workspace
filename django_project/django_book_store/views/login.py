from django.shortcuts import redirect, render

from ..decorators import SESSION_KEY
from ..forms import LoginForm
from ..models import Employee


# ログイン
def login(request):
    # すでにログインしているなら HOME へ
    if request.session.get(SESSION_KEY):
        return redirect('home')

    form = LoginForm(request.POST or None)
    msg = '従業員番号とパスワードを入力してください。'

    if request.method == 'POST' and form.is_valid():
        employee = Employee.objects.filter(
            employee_no=form.cleaned_data['employee_no'],
            is_deleted=False,
        ).first()

        if employee is not None and employee.check_password(form.cleaned_data['password']):
            # セッションIDを新しく発行し直してから、ログイン情報を保存する
            request.session.cycle_key()
            request.session[SESSION_KEY] = employee.id
            return redirect('home')

        msg = '従業員番号またはパスワードが違います。'

    params = {
        'title': 'ログイン',
        'form': form,
        'msg': msg,
    }
    return render(request, 'django_book_store/login.html', params)


# ログアウト
def logout(request):
    # セッションを全削除してログイン画面へ
    request.session.flush()
    return redirect('login')