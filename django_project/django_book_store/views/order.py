from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import OrderEditForm, OrderForm, SearchForm
from ..models import Order

# この画面群に必要な権限
PERMISSION = 'order_manage'


# 受注一覧（キーワードと状態で絞り込み）
@login_required
@permission_required(PERMISSION)
def order_list(request):
    form = SearchForm(request.GET or None)
    status = request.GET.get('status', '')

    orders = (
        Order.objects
        .select_related('store', 'employee')
        .filter(is_deleted=False)
        .order_by('-order_no')
    )

    if form.is_valid():
        keyword = form.cleaned_data['search'].strip()
        if keyword:
            orders = orders.filter(
                Q(order_no__icontains=keyword)
                | Q(store__code__icontains=keyword)
                | Q(store__name__icontains=keyword)
                | Q(employee__employee_no__icontains=keyword)
                | Q(employee__name__icontains=keyword)
            )
    if status:
        orders = orders.filter(status=status)

    params = {
        'title': '受注一覧',
        'search': form,
        'status': status,
        'status_choices': Order.Status.choices,
        'orders': orders,
    }
    return render(request, 'django_book_store/order_list.html', params)


# 受注登録（設定画面側。登録後は明細一覧へ）
@login_required
@permission_required(PERMISSION)
def order_create(request):
    form = OrderForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        order = form.save(commit=False)
        services.create_order(order, request.employee)
        return redirect('order_detail_list', order_no=order.order_no)

    params = {
        'title': '受注登録',
        'data': form,
        'msg': '受注番号と担当者は自動で設定されます。',
        'form_action': reverse('order_create'),
        'back_url': reverse('order_list'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 受注詳細（変更・キャンセル。出荷済みは表示のみ）
@login_required
@permission_required(PERMISSION)
def order_edit(request, order_no):
    order = get_object_or_404(
        Order.objects.select_related('store', 'employee'),
        order_no=order_no,
        is_deleted=False,
    )
    form = OrderEditForm(request.POST or None, instance=order)   # ← OrderForm から変更

    # 出荷済みなら全項目を変更不可にする
    readonly = order.status == Order.Status.SHIPPED
    if readonly:
        for field in form.fields.values():
            field.disabled = True

    msg = (
        f'状態：{order.get_status_display()}　'
        f'割引率：{order.discount_rate}%　'                      # ← 追加
        f'明細件数：{order.detail_count}　'
        f'合計金額：{order.total_amount}円'
    )

    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'save' and form.is_valid():
                services.update_order(form.save(commit=False))
                return redirect('order_list')
            if action == 'delete':
                services.cancel_order(order, request.employee)
                return redirect('order_list')
        except services.ServiceError as e:
            msg = str(e)

    params = {
        'title': f'受注詳細（{order.order_no}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('order_edit', args=[order.order_no]),
        'back_url': reverse('order_list'),
        'readonly': readonly,
        'links': [
            {'label': '明細を見る', 'url': reverse('order_detail_list', args=[order.order_no])},
        ],
    }
    return render(request, 'commonHTML/Details.html', params)