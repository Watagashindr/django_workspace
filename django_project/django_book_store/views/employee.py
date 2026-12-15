from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required, permission_required
from ..forms import EmployeeForm, SearchForm
from ..models import Employee

# この画面群に必要な権限
PERMISSION = 'employee_manage'


# 従業員一覧
@login_required
@permission_required(PERMISSION)
def employee_list(request):
    form = SearchForm(request.GET or None)
    employees = (
        Employee.objects
        .select_related('role')
        .filter(is_deleted=False)
        .order_by('employee_no')
    )

    if form.is_valid():
        keyword = form.cleaned_data['search'].strip()
        if keyword:
            employees = employees.filter(Q(employee_no__icontains=keyword) | Q(name__icontains=keyword))

    params = {
        'title': '従業員一覧',
        'search': form,
        'employees': employees,
    }
    return render(request, 'django_book_store/employee_list.html', params)


# 従業員登録
@login_required
@permission_required(PERMISSION)
def employee_create(request):
    form = EmployeeForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('employee_list')

    params = {
        'title': '従業員登録',
        'data': form,
        'msg': '従業員番号は、削除した従業員のものも含めて重複できません。',
        'form_action': reverse('employee_create'),
        'back_url': reverse('employee_list'),
    }
    return render(request, 'commonHTML/Create.html', params)


# 従業員詳細（変更・削除）
@login_required
@permission_required(PERMISSION)
def employee_edit(request, employee_no):
    employee = get_object_or_404(Employee, employee_no=employee_no, is_deleted=False)
    form = EmployeeForm(request.POST or None, instance=employee)
    msg = ''

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save' and form.is_valid():
            try:
                services.check_self_role_change(request.employee, employee, form.cleaned_data['role'])
                form.save()
                return redirect('employee_list')
            except services.ServiceError as e:
                msg = str(e)

        if action == 'delete':
            if employee.pk == request.employee.pk:
                msg = '自分自身は削除できません。'
            else:
                try:
                    services.delete_employee(employee)
                    return redirect('employee_list')
                except services.ServiceError as e:
                    msg = str(e)

    params = {
        'title': f'従業員詳細（{employee.employee_no}）',
        'data': form,
        'msg': msg,
        'form_action': reverse('employee_edit', args=[employee.employee_no]),
        'back_url': reverse('employee_list'),
        'readonly': False,
    }
    return render(request, 'commonHTML/Details.html', params)