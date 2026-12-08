from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import OrderDetailForm
from ..models import Order, OrderDetail

# この画面群に必要な権限
PERMISSION = 'order_manage'


# URL の受注番号から、削除されていない受注を取得する（なければ 404）
def _get_order(order_no):
    return get_object_or_404(
        Order.objects.select_related('store', 'employee'),
        order_no=order_no,
        is_deleted=False,
    )


# 受注明細一覧
@login_required
@permission_required(PERMISSION)
def order_detail_list(request, order_no):
    order = _get_order(order_no)
    details = (
        order.details
        .filter(is_deleted=False)
        .select_related('product')
        .order_by('id')
    )

    params = {
        'title': f'受注明細（{order.order_no}）',
        'order': order,
        'details': details,
        'readonly': order.status == Order.Status.SHIPPED,
    }
    return render(request, 'django_book_store/order_detail_list.html', params)


# 受注明細の追加（受注は URL から、単価・金額・在庫の確保は services で）
@login_required
@permission_required(PERMISSION)
def order_detail_create(request, order_no):
    order = _get_order(order_no)
    form = OrderDetailForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        detail = form.save(commit=False)
        try:
            services.add_order_detail(order, detail, request.employee)
            return redirect('order_detail_list', order_no=order.order_no)
        except services.ServiceError as e:
            form.add_error(None, str(e))

    params = {
        'title': f'受注明細の追加（{order.order_no}）',
        'data': form,
        'msg': '単価と金額は自動で計算されます。',
        'form_action': reverse('order_detail_create', args=[order.order_no]),
        'back_url': reverse('order_detail_list', args=[order.order_no]),
    }
    return render(request, 'commonHTML/Create.html', params)


# 受注明細の詳細（数量の変更・削除。出荷済みは表示のみ）
@login_required
@permission_required(PERMISSION)
def order_detail_edit(request, order_no, pk):
    order = _get_order(order_no)
    # URL の受注に属する明細だけを取得する（別の受注の明細は開けない）
    detail = get_object_or_404(
        OrderDetail.objects.select_related('product'),
        pk=pk,
        order=order,
        is_deleted=False,
    )
    form = OrderDetailForm(request.POST or None, instance=detail)

    readonly = order.status == Order.Status.SHIPPED
    if readonly:
        for field in form.fields.values():
            field.disabled = True

    msg = f'受注時単価：{detail.unit_price}円　受注金額：{detail.amount}円'

    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'save' and form.is_valid():
                services.update_order_detail(form.save(commit=False), request.employee)
                return redirect('order_detail_list', order_no=order.order_no)
            if action == 'delete':
                services.delete_order_detail(detail, request.employee)
                return redirect('order_detail_list', order_no=order.order_no)
        except services.ServiceError as e:
            msg = str(e)

    params = {
        'title': f'受注明細の詳細（{order.order_no} / {detail.product.code}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('order_detail_edit', args=[order.order_no, detail.pk]),
        'back_url': reverse('order_detail_list', args=[order.order_no]),
        'readonly': readonly,
    }
    return render(request, 'commonHTML/Details.html', params)