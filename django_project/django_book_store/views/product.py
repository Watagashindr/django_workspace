from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import ProductForm, SearchForm
from ..models import Product

# この画面群に必要な権限
PERMISSION = 'product_manage'


# 商品書籍一覧（在庫数・出荷待ち数つき）
@login_required
@permission_required(PERMISSION)
def product_list(request):
    form = SearchForm(request.GET or None)
    products = Product.objects.filter(is_deleted=False).order_by('code')

    if form.is_valid():
        keyword = form.cleaned_data['search'].strip()
        if keyword:
            products = products.filter(Q(code__icontains=keyword) | Q(name__icontains=keyword))

    params = {
        'title': '商品書籍一覧',
        'search': form,
        'products': products,
    }
    return render(request, 'django_book_store/product_list.html', params)


# 商品書籍登録（在庫は 0 から始まり、入庫で増やす）
@login_required
@permission_required(PERMISSION)
def product_create(request):
    form = ProductForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        product = form.save()
        return redirect('product_edit', code=product.code)

    params = {
        'title': '商品書籍登録',
        'data': form,
        'msg': '登録後、在庫は「入庫」で追加してください。',
        'form_action': reverse('product_create'),
        'back_url': reverse('product_list'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 商品書籍詳細（変更・削除）
@login_required
@permission_required(PERMISSION)
def product_edit(request, code):
    product = get_object_or_404(Product, code=code, is_deleted=False)
    form = ProductForm(request.POST or None, instance=product)
    msg = f'在庫数：{product.stock}　出荷待ち数：{product.reserved}'

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save' and form.is_valid():
            form.save()
            return redirect('product_list')

        if action == 'delete':
            try:
                services.delete_product(product)
                return redirect('product_list')
            except services.ServiceError as e:
                msg = str(e)

    params = {
        'title': f'商品書籍詳細（{product.code}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('product_edit', args=[product.code]),
        'back_url': reverse('product_list'),
        'readonly': False,
    }
    return render(request, 'commonHTML/Details.html', params)