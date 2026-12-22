from django.templatetags.static import static
from django.urls import reverse

from . import services, shortcuts


# 今開いている画面が、左のアイコン列のどれに当たるかを決める
def _nav_section(request):
    match = getattr(request, 'resolver_match', None)
    url_name = match.url_name if match and match.url_name else ''

    if url_name == 'home':
        return 'home'
    if url_name == 'timeline' or url_name.startswith('post_'):
        return 'timeline'
    if url_name.startswith('talk_') or url_name.startswith('message_'):
        return 'talk'
    if url_name == 'account_settings':
        return 'settings'
    return 'menu'


# すべての画面のテンプレートに、ログイン中の従業員・壁紙・テーマ・サブカラー・未読件数・ショートカットなどを渡す
def current_employee(request):
    employee = getattr(request, 'employee', None)

    # ログインしていないとき（ログイン画面など）
    if employee is None:
        return {
            'current_employee': None,
            'background_url': '',
            'theme': 'os',
            'accent': 'purple',
            'unread_count': 0,
            'can_sns': False,
            'nav_section': '',
            'avatar_initial': '',
            'shortcuts': [],
        }

    setting = services.get_setting(employee)

    # アップロードした壁紙を優先し、なければ用意した壁紙
    background_url = ''
    if setting.wallpaper_file_id:
        background_url = reverse('media_file', args=[setting.wallpaper_file_id])
    elif setting.wallpaper_preset:
        background_url = static(f'django_book_store/img/wallpapers/{setting.wallpaper_preset}')

    # 権限コードは1回だけ取得して、SNSの判定とショートカットの両方に使う
    codes = shortcuts.permission_codes(employee)
    can_sns = 'sns_use' in codes

    return {
        'current_employee': employee,
        'background_url': background_url,
        'theme': setting.theme,
        'accent': setting.accent_color,
        'unread_count': services.unread_count(employee) if can_sns else 0,
        'can_sns': can_sns,
        'nav_section': _nav_section(request),
        'avatar_initial': employee.name[:1],
        'shortcuts': shortcuts.rail_items(request, employee, codes),
    }
