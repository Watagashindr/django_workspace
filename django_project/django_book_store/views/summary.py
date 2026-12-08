from django.shortcuts import render
from django.utils import timezone

from .. import services
from ..decorators import login_required, permission_required
from ..forms import MonthlySummaryForm, ProductSummaryForm, YearlySummaryForm

# この画面群に必要な権限
PERMISSION = 'summary_view'


# 月別受注集計
@login_required
@permission_required(PERMISSION)
def summary_monthly(request):
    today = timezone.localdate()
    form = MonthlySummaryForm(request.GET or None, initial={'year': today.year, 'month': today.month})
    rows, grand_total = [], 0

    if form.is_valid():
        rows, grand_total = services.summary_by_store(form.cleaned_data['year'], form.cleaned_data['month'])

    params = {
        'title': '月別受注集計',
        'form': form,
        'rows': rows,
        'grand_total': grand_total,
        'searched': form.is_bound and form.is_valid(),
    }
    return render(request, 'django_book_store/summary_store.html', params)


# 年次受注集計
@login_required
@permission_required(PERMISSION)
def summary_yearly(request):
    today = timezone.localdate()
    form = YearlySummaryForm(request.GET or None, initial={'year': today.year})
    rows, grand_total = [], 0

    if form.is_valid():
        rows, grand_total = services.summary_by_store(form.cleaned_data['year'])

    params = {
        'title': '年次受注集計',
        'form': form,
        'rows': rows,
        'grand_total': grand_total,
        'searched': form.is_bound and form.is_valid(),
    }
    return render(request, 'django_book_store/summary_store.html', params)


# 商品書籍別受注集計
@login_required
@permission_required(PERMISSION)
def summary_product(request):
    form = ProductSummaryForm(request.GET or None)
    store = None
    rows, grand_total = [], 0

    if form.is_valid():
        # clean_store_code() で書店オブジェクトに変換済み
        store = form.cleaned_data['store_code']
        rows, grand_total = services.summary_by_product(store)

    params = {
        'title': '商品書籍別受注集計',
        'form': form,
        'store': store,
        'rows': rows,
        'grand_total': grand_total,
    }
    return render(request, 'django_book_store/summary_product.html', params)