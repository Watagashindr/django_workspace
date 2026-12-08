from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import OrderDetailForm, OrderForm
from ..models import Order

# この画面群に必要な権限
PERMISSION = 'order_manage'


# 受注登録（業務用。HOME から使う。登録したら受注画面へ）
@login_required
@permission_required(PERMISSION)
def order_entry(request):
    form = OrderForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        order = form.save(commit=False)
        services.create_order(order, request.employee)
        return redirect('order_workspace', order_no=order.order_no)

    params = {
        'title': '受注登録',
        'data': form,
        'msg': '書店と日付を入力してください。次の画面で商品を追加します。',
        'form_action': reverse('order_entry'),
        'back_url': reverse('home'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 受注画面（業務用。明細の追加・数量変更・削除と、受注のキャンセルを1画面で行う）
@login_required
@permission_required(PERMISSION)
def order_workspace(request, order_no):
    order = get_object_or_404(
        Order.objects.select_related('store', 'employee'),
        order_no=order_no,
        is_deleted=False,
    )
    readonly = order.status == Order.Status.SHIPPED
    add_form = OrderDetailForm()
    msg = ''

    if request.method == 'POST' and not readonly:
        action = request.POST.get('action')
        try:
            # 明細を追加
            if action == 'add':
                add_form = OrderDetailForm(request.POST)
                if add_form.is_valid():
                    services.add_order_detail(order, add_form.save(commit=False), request.employee)
                    return redirect('order_workspace', order_no=order.order_no)

            # 明細の数量を変更
            elif action == 'update':
                detail = _get_detail(order, request.POST.get('detail_id'))
                detail.quantity = _parse_quantity(request.POST.get('quantity'))
                services.update_order_detail(detail, request.employee)
                return redirect('order_workspace', order_no=order.order_no)

            # 明細を削除
            elif action == 'delete':
                detail = _get_detail(order, request.POST.get('detail_id'))
                services.delete_order_detail(detail, request.employee)
                return redirect('order_workspace', order_no=order.order_no)

            # 受注をキャンセル
            elif action == 'cancel':
                services.cancel_order(order, request.employee)
                return redirect('home')

        except services.ServiceError as e:
            msg = str(e)

    details = (
        order.details
        .filter(is_deleted=False)
        .select_related('product')
        .order_by('id')
    )

    params = {
        'title': f'受注（{order.order_no}）',
        'order': order,
        'details': details,
        'add_form': add_form,
        'msg': msg,
        'readonly': readonly,
    }
    return render(request, 'django_book_store/order_workspace.html', params)


# この受注に属する、削除されていない明細を取得する
def _get_detail(order, detail_id):
    detail = order.details.filter(pk=detail_id, is_deleted=False).select_related('product').first()
    if detail is None:
        raise services.ServiceError('明細が見つかりません。')
    return detail


# 入力された数量を整数に変換する（1以上でなければエラー）
def _parse_quantity(value):
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        raise services.ServiceError('数量は数字で入力してください。')
    if quantity < 1:
        raise services.ServiceError('数量は1以上で入力してください。')
    return quantity