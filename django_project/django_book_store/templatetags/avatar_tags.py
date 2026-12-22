from django import template

from ..avatars import avatar_info
from ..models import Employee

register = template.Library()


# 使い方：{% load avatar_tags %} を書いてから {% avatar 従業員 %} / {% avatar 従業員 "lg" %}
# 従業員の代わりに従業員の id（m.sender_id など）を渡してもよい。
#   m.sender のように外部キーをたどると、メッセージ1件ごとにDBへ問い合わせが走るが、
#   id なら下の覚えておく仕組みで1人1回で済む
# 大きさは "sm"（28px）・"md"（36px、省略時）・"lg"（48px）
@register.inclusion_tag('django_book_store/avatar.html', takes_context=True)
def avatar(context, employee, size='md'):
    if employee is None:
        return {'av': None, 'size': size}

    # 同じ画面で同じ人のアイコンが何度も出てくる（タイムラインなど）ので、
    # 1回の表示の間だけ結果を覚えておき、DBへの問い合わせを1人1回にする
    request = context.get('request')
    cache = getattr(request, '_avatar_cache', None) if request is not None else None
    if request is not None and cache is None:
        cache = request._avatar_cache = {}

    pk = employee if isinstance(employee, int) else employee.pk
    if cache is not None and pk in cache:
        info = cache[pk]
    else:
        if isinstance(employee, int):
            employee = Employee.objects.filter(pk=pk).first()
            if employee is None:
                return {'av': None, 'size': size}
        info = avatar_info(employee)
        if cache is not None:
            cache[pk] = info

    return {'av': info, 'size': size}
