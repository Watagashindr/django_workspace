from functools import wraps

from django.http import HttpResponseForbidden
from django.shortcuts import redirect

from . import services
from .models import Employee


# セッションに保存するキー（ログインした従業員の id を入れる）
SESSION_KEY = 'employee_id'


# ログインチェック
# 使い方：ビュー関数の上に @login_required と書く
def login_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # セッションから従業員の id を取り出す
        employee_id = request.session.get(SESSION_KEY)
        if employee_id is None:
            return redirect('login')

        # 従業員を取得（削除済みならログイン無効）
        employee = (
            Employee.objects
            .select_related('role')
            .filter(id=employee_id, is_deleted=False)
            .first()
        )
        if employee is None:
            request.session.flush()
            return redirect('login')

        # ビューの中で request.employee としてログイン中の従業員を使えるようにする
        request.employee = employee

        # 出荷予定日を過ぎた受注を自動出荷する（画面を開いたときに判定する方式）
        services.ship_due_orders()

        # 本来のビュー関数を実行する
        return view_func(request, *args, **kwargs)

    return wrapper


# 権限チェック
# 使い方：@login_required の下に @permission_required('権限コード') と書く
def permission_required(code):

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.employee.has_permission(code):
                return HttpResponseForbidden('この機能を使う権限がありません。')
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator