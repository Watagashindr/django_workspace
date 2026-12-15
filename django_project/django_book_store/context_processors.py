from django.templatetags.static import static
from django.urls import reverse

from . import services


# すべての画面のテンプレートに、ログイン中の従業員・壁紙・テーマ・未読件数を渡す
def current_employee(request):
    employee = getattr(request, 'employee', None)

    if employee is None:
        return {
            'current_employee': None,
            'background_url': '',
            'theme': 'os',
            'unread_count': 0,
            'can_sns': False,
        }

    setting = services.get_setting(employee)

    # アップロードした壁紙を優先し、なければ用意した壁紙
    background_url = ''
    if setting.wallpaper_file_id:
        background_url = reverse('media_file', args=[setting.wallpaper_file_id])
    elif setting.wallpaper_preset:
        background_url = static(f'django_book_store/img/wallpapers/{setting.wallpaper_preset}')

    can_sns = employee.has_permission('sns_use')

    return {
        'current_employee': employee,
        'background_url': background_url,
        'theme': setting.theme,
        'unread_count': services.unread_count(employee) if can_sns else 0,
        'can_sns': can_sns,
    }