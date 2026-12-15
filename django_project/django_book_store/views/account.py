from django.shortcuts import redirect, render
from django.urls import reverse

from .. import services
from ..decorators import login_required
from ..forms import AccountSettingForm, PasswordChangeForm


# アカウント設定（全従業員が使える。自分の設定だけ変更できる）
@login_required
def account_settings(request):
    employee = request.employee
    setting = services.get_setting(employee)
    form = AccountSettingForm(instance=setting)
    password_form = PasswordChangeForm()

    if request.method == 'POST':
        action = request.POST.get('action')

        # 表示名・自己紹介・テーマ・壁紙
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

    params = {
        'title': 'アカウント設定',
        'form': form,
        'password_form': password_form,
        'has_upload': setting.wallpaper_file_id is not None,
        'password_changed': request.GET.get('password') == 'changed',
    }
    return render(request, 'django_book_store/account_settings.html', params)