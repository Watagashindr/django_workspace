from django.shortcuts import redirect, render
from django.urls import reverse

from .. import avatars, services, shortcuts
from ..decorators import login_required
from ..forms import AccountSettingForm, PasswordChangeForm

# ショートカットの操作（ボタンの action の値）
SHORTCUT_ACTIONS = ('shortcut_add', 'shortcut_up', 'shortcut_down', 'shortcut_delete')


# アカウント設定（全従業員が使える。自分の設定だけ変更できる）
@login_required
def account_settings(request):
    employee = request.employee
    setting = services.get_setting(employee)
    codes = shortcuts.permission_codes(employee)
    form = AccountSettingForm(instance=setting)
    password_form = PasswordChangeForm()
    avatar_form = avatars.AvatarForm(initial=avatars.initial_data(setting))
    shortcut_error = ''

    if request.method == 'POST':
        action = request.POST.get('action')

        # 表示名・自己紹介・テーマ・サブカラー・壁紙
        if action == 'setting':
            # ファイルは request.POST ではなく request.FILES に入って届く
            form = AccountSettingForm(request.POST, request.FILES, instance=setting)
            if form.is_valid():
                try:
                    services.save_account_setting(
                        form.save(commit=False),
                        uploaded_file=form.cleaned_data['upload'],
                        remove_upload=form.cleaned_data['remove_upload'],
                    )
                    return redirect('account_settings')
                except services.ServiceError as e:
                    form.add_error('upload', str(e))

        # アイコン（用意したアイコン・アップロード画像・切り取る位置）
        elif action == 'avatar':
            avatar_form = avatars.AvatarForm(request.POST, request.FILES)
            if avatar_form.is_valid():
                try:
                    avatars.save_avatar(setting, avatar_form.cleaned_data)
                    return redirect(reverse('account_settings') + '#avatar')
                except services.ServiceError as e:
                    avatar_form.add_error('upload', str(e))

        # パスワード
        elif action == 'password':
            password_form = PasswordChangeForm(request.POST)
            if password_form.is_valid():
                try:
                    services.change_password(
                        employee,
                        password_form.cleaned_data['current_password'],
                        password_form.cleaned_data['new_password'],
                    )
                    return redirect(reverse('account_settings') + '?password=changed')
                except services.ServiceError as e:
                    password_form.add_error('current_password', str(e))

        # ショートカット（追加・並び替え・削除）
        elif action in SHORTCUT_ACTIONS:
            shortcut_id = request.POST.get('shortcut_id')
            try:
                if action == 'shortcut_add':
                    shortcuts.add_shortcut(
                        employee, request.POST.get('kind', ''), request.POST.get('target', ''), codes,
                    )
                elif action == 'shortcut_up':
                    shortcuts.move_shortcut(employee, shortcut_id, -1)
                elif action == 'shortcut_down':
                    shortcuts.move_shortcut(employee, shortcut_id, +1)
                else:
                    shortcuts.delete_shortcut(employee, shortcut_id)
                # 操作が終わったら、ショートカットの欄に戻る
                return redirect(reverse('account_settings') + '#shortcuts')
            except services.ServiceError as e:
                shortcut_error = str(e)

    params = {
        'title': 'アカウント設定',
        'form': form,
        'password_form': password_form,
        'avatar_form': avatar_form,
        'avatar_now': avatars.avatar_info(employee, setting),
        'avatar_has_upload': setting.avatar_file_id is not None,
        'avatar_presets': [(name, avatars.preset_url(name)) for name in avatars.preset_names()],
        'has_upload': setting.wallpaper_file_id is not None,
        'password_changed': request.GET.get('password') == 'changed',
        'shortcut_rows': shortcuts.describe_all(employee, codes),
        'shortcut_candidates': shortcuts.candidates(employee, codes),
        'shortcut_error': shortcut_error,
    }
    return render(request, 'django_book_store/account_settings.html', params)
