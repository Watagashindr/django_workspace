from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import RoleForm
from ..models import Role

# この画面群に必要な権限
PERMISSION = 'role_manage'


# 役職一覧
@login_required
@permission_required(PERMISSION)
def role_list(request):
    roles = Role.objects.filter(is_deleted=False).prefetch_related('permissions').order_by('id')

    params = {
        'title': '役職一覧',
        'roles': roles,
    }
    return render(request, 'django_book_store/role_list.html', params)


# 役職登録
@login_required
@permission_required(PERMISSION)
def role_create(request):
    form = RoleForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('role_list')

    params = {
        'title': '役職登録',
        'data': form,
        'msg': '',
        'form_action': reverse('role_create'),
        'back_url': reverse('role_list'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 役職詳細（権限の付け外し・削除）
@login_required
@permission_required(PERMISSION)
def role_edit(request, pk):
    role = get_object_or_404(Role, pk=pk, is_deleted=False)
    form = RoleForm(request.POST or None, instance=role)
    msg = ''

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save' and form.is_valid():
            try:
                services.check_self_permission_change(request.employee, role, form.cleaned_data['permissions'])
                form.save()
                return redirect('role_list')
            except services.ServiceError as e:
                msg = str(e)

        if action == 'delete':
            try:
                services.delete_role(role)
                return redirect('role_list')
            except services.ServiceError as e:
                msg = str(e)

    params = {
        'title': f'役職詳細（{role.name}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('role_edit', args=[role.pk]),
        'back_url': reverse('role_list'),
        'readonly': False,
    }
    return render(request, 'commonHTML/Details.html', params)