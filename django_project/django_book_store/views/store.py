from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import SearchForm, StoreForm
from ..models import Store

# この画面群に必要な権限
PERMISSION = 'store_manage'


# 書店一覧（キーワードで部分一致検索）
@login_required
@permission_required(PERMISSION)
def store_list(request):
    form = SearchForm(request.GET or None)
    stores = Store.objects.filter(is_deleted=False).order_by('code')

    if form.is_valid():
        keyword = form.cleaned_data['search'].strip()
        if keyword:
            stores = stores.filter(Q(code__icontains=keyword) | Q(name__icontains=keyword))

    params = {
        'title': '書店一覧',
        'search': form,
        'stores': stores,
    }
    return render(request, 'django_book_store/store_list.html', params)


# 書店コード検索（コードが完全に一致する1件を表示）
@login_required
@permission_required(PERMISSION)
def store_search(request):
    code = request.GET.get('code', '').strip()
    store = None
    msg = ''

    if code:
        store = Store.objects.filter(code=code, is_deleted=False).first()
        if store is None:
            msg = '該当する書店はありません。'

    params = {
        'title': '書店コード検索',
        'code': code,
        'store': store,
        'msg': msg,
    }
    return render(request, 'django_book_store/store_search.html', params)


# 書店登録（書店コードは自動採番）
@login_required
@permission_required(PERMISSION)
def store_create(request):
    form = StoreForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        store = form.save(commit=False)
        services.create_store(store)
        return redirect('store_edit', code=store.code)

    params = {
        'title': '書店登録',
        'data': form,
        'msg': '',
        'form_action': reverse('store_create'),
        'back_url': reverse('store_list'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 書店詳細（変更・削除）
@login_required
@permission_required(PERMISSION)
def store_edit(request, code):
    store = get_object_or_404(Store, code=code, is_deleted=False)
    form = StoreForm(request.POST or None, instance=store)
    msg = ''

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save' and form.is_valid():
            form.save()
            return redirect('store_list')

        if action == 'delete':
            try:
                services.delete_store(store)
                return redirect('store_list')
            except services.ServiceError as e:
                msg = str(e)

    params = {
        'title': f'書店詳細（{store.code}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('store_edit', args=[store.code]),
        'back_url': reverse('store_list'),
        'readonly': False,
    }
    return render(request, 'commonHTML/Details.html', params)