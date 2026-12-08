from django.shortcuts import render

from ..decorators import login_required


# HOME（よく使う機能への入口）
@login_required
def home(request):
    employee = request.employee

    params = {
        'title': 'HOME',
        # 権限がない機能は、表示はするが押せないようにする
        'can_order': employee.has_permission('order_manage'),
        'can_store': employee.has_permission('store_manage'),
    }
    return render(request, 'django_book_store/home.html', params)