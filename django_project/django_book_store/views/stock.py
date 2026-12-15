from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import StockEntryForm, StockReturnForm
from ..models import StockHistory

# この画面群に必要な権限
PERMISSION = 'stock_manage'


# 入庫・返品・調整の共通処理（呼ぶ services の関数と、使うフォームが違う）
def _stock_entry(request, title, url_name, service_func, msg, form_class=StockEntryForm):
    form = form_class(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        # 返品フォームのときだけ、返品元の受注も渡す
        extra = {}
        if 'order' in form.cleaned_data:
            extra['order'] = form.cleaned_data['order']
        try:
            service_func(
                form.cleaned_data['product'],
                form.cleaned_data['quantity'],
                request.employee,
                form.cleaned_data['note'],
                **extra,
            )
            return redirect('stock_history')
        except services.ServiceError as e:
            form.add_error(None, str(e))

    params = {
        'title': title,
        'data': form,
        'msg': msg,
        'form_action': reverse(url_name),
        'back_url': reverse('stock_history'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 入庫
@login_required
@permission_required(PERMISSION)
def stock_receive(request):
    return _stock_entry(
        request, '入庫', 'stock_receive', services.receive_stock,
        '印刷工場から入った冊数を登録します。',
    )


# 返品
@login_required
@permission_required(PERMISSION)
def stock_return(request):
    return _stock_entry(
        request, '返品', 'stock_return', services.return_stock,
        '書店から返品された冊数を登録します。返品元の受注が分かる場合は選んでください。',
        form_class=StockReturnForm,
    )


# 在庫調整
@login_required
@permission_required(PERMISSION)
def stock_adjust(request):
    return _stock_entry(
        request, '在庫調整', 'stock_adjust', services.adjust_stock,
        '棚卸しでずれていた冊数を登録します。足りない場合はマイナスで入力し、理由を備考に書いてください。',
    )


# 在庫履歴（新しい順。商品と区分で絞り込み、50件ずつ表示）
@login_required
@permission_required(PERMISSION)
def stock_history(request):
    keyword = request.GET.get('search', '').strip()
    kind = request.GET.get('kind', '')

    histories = (
        StockHistory.objects
        .select_related('product', 'order', 'employee')
        .order_by('-created_at', '-id')
    )
    if keyword:
        histories = histories.filter(
            Q(product__code__icontains=keyword) | Q(product__name__icontains=keyword)
        )
    if kind:
        histories = histories.filter(kind=kind)

    page = Paginator(histories, 50).get_page(request.GET.get('page'))

    params = {
        'title': '在庫履歴',
        'page': page,
        'search': keyword,
        'kind': kind,
        'kind_choices': StockHistory.Kind.choices,
    }
    return render(request, 'django_book_store/stock_history.html', params)