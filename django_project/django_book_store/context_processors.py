from urllib.parse import quote

from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse

from . import services, shortcuts


# アプリアイコン（全員共通。画面からは変更できず、ファイルを置き換えて変える）
APP_ICON = 'django_book_store/img/app/app_icon.jpg'

# サブカラーの色（style.css の [data-accent] と同じ値。ファビコンは CSS の変数を使えないため）
ACCENT_HEX = {
    'purple': '#5b5fc7', 'blue': '#0078d4', 'teal': '#038387',
    'green': '#107c10', 'yellow': '#986f0b', 'orange': '#ca5010',
    'red': '#d13438', 'pink': '#c239b3', 'gray': '#69797e',
}


# アプリアイコンの画像があればそのURL、なければ空
def _app_icon_url():
    return static(APP_ICON) if finders.find(APP_ICON) else ''


# 画像がないときのファビコン（サブカラーの角丸に「S」）を、その場で SVG として作る
def _fallback_favicon(accent):
    color = ACCENT_HEX.get(accent, ACCENT_HEX['purple'])
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f'<rect width="64" height="64" rx="14" fill="{color}"/>'
        '<text x="32" y="46" font-family="Segoe UI,Arial,sans-serif" font-size="40" '
        'font-weight="700" fill="#fff" text-anchor="middle">S</text></svg>'
    )
    return 'data:image/svg+xml,' + quote(svg)


def _app_icon(accent):
    url = _app_icon_url()
    return {'app_icon_url': url, 'favicon_url': url or _fallback_favicon(accent)}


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
            **_app_icon('purple'),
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
        **_app_icon(setting.accent_color),
    }
