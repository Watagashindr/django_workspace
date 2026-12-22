from pathlib import Path

from django import forms
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse

from .models import AccountSetting, MediaFile
from .services import ServiceError

# 用意したアイコンの置き場所（ここに画像を置くと、設定画面の選択肢に出てくる）
AVATAR_STATIC = 'django_book_store/img/avatars/'
AVATAR_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg')

# アップロードできる大きさの上限（5MB）
AVATAR_MAX_BYTES = 5 * 1024 * 1024

# 表示位置・拡大率の範囲（拡大率は % で持つ。100 = 等倍）
ZOOM_MIN, ZOOM_MAX = 100, 400


def preset_names():
    # static の置き場所を Django 自身に探してもらう（フォルダの場所を決め打ちしない）
    found = finders.find(AVATAR_STATIC.rstrip('/'))
    if not found or not Path(found).is_dir():
        return []
    return sorted(p.name for p in Path(found).iterdir() if p.suffix.lower() in AVATAR_EXTENSIONS)


def preset_url(name):
    return static(AVATAR_STATIC + name)


# ============================================================
# 表示用の情報
# ============================================================

# 従業員1人分のアイコン表示に必要な情報（画像がなければ頭文字で表示する）
def avatar_info(employee, setting=None):
    if setting is None:
        setting = AccountSetting.objects.filter(employee=employee).first()

    url = ''
    x, y, zoom = 50, 50, 100
    if setting is not None:
        # アップロードした画像を優先し、なければ用意したアイコン
        if setting.avatar_file_id:
            url = reverse('media_file', args=[setting.avatar_file_id])
        elif setting.avatar_preset and setting.avatar_preset in preset_names():
            url = preset_url(setting.avatar_preset)
        x, y, zoom = setting.avatar_x, setting.avatar_y, setting.avatar_zoom

    return {
        'url': url,
        'x': x,
        'y': y,
        'scale': f'{zoom / 100:.2f}',
        'initial': employee.name[:1],
        'name': employee.name,
    }


# ============================================================
# 設定画面のフォーム
# ============================================================

class AvatarForm(forms.Form):
    preset = forms.ChoiceField(label='用意したアイコン', required=False, widget=forms.RadioSelect)
    # ImageField は Pillow が必要なので、FileField にして中身は自分で確認する
    upload = forms.FileField(label='画像をアップロード', required=False)
    remove_upload = forms.BooleanField(label='アップロードした画像を使わない', required=False)
    # 切り取る位置（0〜100%）と拡大率（100〜400%）。画面のプレビューを動かすと自動で入る
    avatar_x = forms.IntegerField(min_value=0, max_value=100, widget=forms.HiddenInput)
    avatar_y = forms.IntegerField(min_value=0, max_value=100, widget=forms.HiddenInput)
    avatar_zoom = forms.IntegerField(min_value=ZOOM_MIN, max_value=ZOOM_MAX, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['preset'].choices = [('', 'なし（名前の頭文字）')] + [(n, n) for n in preset_names()]

    def clean_upload(self):
        upload = self.cleaned_data.get('upload')
        if upload and upload.size > AVATAR_MAX_BYTES:
            raise forms.ValidationError('画像は5MBまでです。')
        return upload


def initial_data(setting):
    return {
        'preset': setting.avatar_preset,
        'avatar_x': setting.avatar_x,
        'avatar_y': setting.avatar_y,
        'avatar_zoom': setting.avatar_zoom,
    }


# 画像の種類を、ファイルの先頭のバイト列で判定する（拡張子は書き換えられるので信用しない）
def _detect_image_type(head):
    if head.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if head.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if head[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return 'image/webp'
    return None


# ============================================================
# 保存
# ============================================================

# MediaFile は別のDB（media）にあるので、transaction.atomic ではまとめて取り消せない。
# そのため「新しい画像を保存 → 設定を保存 → 古い画像を消す」の順にして、途中で失敗しても設定が壊れないようにしている
def save_avatar(setting, cleaned):
    upload = cleaned.get('upload')
    old_file_id = setting.avatar_file_id

    setting.avatar_preset = cleaned.get('preset') or ''
    setting.avatar_x = cleaned['avatar_x']
    setting.avatar_y = cleaned['avatar_y']
    setting.avatar_zoom = cleaned['avatar_zoom']

    if upload:
        data = upload.read()
        content_type = _detect_image_type(data[:16])
        if content_type is None:
            raise ServiceError('PNG・JPEG・GIF・WebP の画像を選んでください。')
        media = MediaFile.objects.create(data=data, content_type=content_type, filename=upload.name)
        setting.avatar_file_id = media.pk
    elif cleaned.get('remove_upload'):
        setting.avatar_file_id = None

    setting.save()

    # 使わなくなった画像は、別DBから消す（設定データなので物理削除）
    if old_file_id and old_file_id != setting.avatar_file_id:
        MediaFile.objects.filter(pk=old_file_id).delete()
