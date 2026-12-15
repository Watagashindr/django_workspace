from django.shortcuts import render

from ..decorators import login_required
from ..forms import BodyForm
from .sns import recent_posts, talk_rows


# HOME（よく使う機能への入口と、SNSの最新情報）
@login_required
def home(request):
    employee = request.employee
    can_sns = employee.has_permission('sns_use')

    params = {
        'title': 'HOME',
        'can_order': employee.has_permission('order_manage'),
        'can_store': employee.has_permission('store_manage'),
    }

    if can_sns:
        params['post_form'] = BodyForm()
        params['recent_posts'] = recent_posts(5)
        # やり取りがある相手だけ、新しい順に5件
        params['recent_talks'] = [row for row in talk_rows(employee) if row['last_message']][:5]

    return render(request, 'django_book_store/home.html', params)