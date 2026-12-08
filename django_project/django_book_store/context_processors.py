from django.templatetags.static import static


# すべての画面のテンプレートに、ログイン中の従業員と背景画像のURLを渡す
def current_employee(request):
    # @login_required を通った画面なら request.employee がある。ログイン画面などにはない
    employee = getattr(request, 'employee', None)

    background_url = ''
    if employee is not None and employee.background_image:
        background_url = static(f'django_book_store/img/{employee.background_image}')

    return {
        'current_employee': employee,
        'background_url': background_url,
    }