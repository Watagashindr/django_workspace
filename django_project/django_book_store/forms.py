from django import forms

from .models import Employee, Order, OrderDetail, Product, Role, StockHistory, Store


# 日付の入力欄（ブラウザのカレンダーで選べる形式）
DATE_WIDGET = forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})


# ============================================================
# 共通
# ============================================================

# ログイン
class LoginForm(forms.Form):
    employee_no = forms.CharField(label='従業員番号', max_length=6)
    password = forms.CharField(label='パスワード', max_length=6, widget=forms.PasswordInput)


# 一覧画面のキーワード検索
class SearchForm(forms.Form):
    search = forms.CharField(label='検索', required=False)


# ============================================================
# 権限・従業員
# ============================================================

# 役職
class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = ['name', 'permissions']
        labels = {
            'name': '役職名',
            'permissions': '権限',
        }
        # 権限はチェックボックスで複数選択
        widgets = {'permissions': forms.CheckboxSelectMultiple}


# 従業員
class EmployeeForm(forms.ModelForm):
    # 入力用のパスワード（DBの password 列とは別。保存するときにハッシュ化する）
    raw_password = forms.CharField(
        label='パスワード',
        max_length=6,
        required=False,
        widget=forms.PasswordInput,
    )

    class Meta:
        model = Employee
        fields = ['employee_no', 'name', 'role', 'background_image']
        labels = {
            'employee_no': '従業員番号',
            'name': '従業員名',
            'role': '役職',
            'background_image': '背景画像ファイル名',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 役職の選択肢から削除済みを外す
        self.fields['role'].queryset = Role.objects.filter(is_deleted=False)

        if self.instance.pk is None:
            # 新規登録：パスワード必須
            self.fields['raw_password'].required = True
        else:
            # 編集：従業員番号は変更不可、パスワードは空欄なら変更しない
            self.fields['employee_no'].disabled = True
            self.fields['raw_password'].help_text = '変更する場合のみ入力'

    def save(self, commit=True):
        employee = super().save(commit=False)
        raw_password = self.cleaned_data.get('raw_password')
        if raw_password:
            employee.set_password(raw_password)
        if commit:
            employee.save()
        return employee


# ============================================================
# 書店・商品
# ============================================================

# 書店（書店コードは自動採番なので入力させない）
class StoreForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = ['name', 'tel', 'postal_code', 'address', 'discount_rate']
        labels = {
            'name': '書店名',
            'tel': '電話番号',
            'postal_code': '郵便番号',
            'address': '住所',
            'discount_rate': '割引率(%)',
        }


# 商品書籍（在庫数・出荷待ち数は在庫履歴からのみ変わるので入力させない）
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['code', 'name', 'price']
        labels = {
            'code': '商品書籍コード',
            'name': '商品書籍名',
            'price': '単価(税込)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 編集のときはコードを変更不可
        if self.instance.pk is not None:
            self.fields['code'].disabled = True


# ============================================================
# 受注
# ============================================================

# 受注（受注番号・担当者・金額・件数・状態は自動）
class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['store', 'order_date', 'ship_date', 'delivery_date']
        labels = {
            'store': '書店',
            'order_date': '受注日',
            'ship_date': '出荷予定日',
            'delivery_date': '納入日',
        }
        widgets = {
            'order_date': DATE_WIDGET,
            'ship_date': DATE_WIDGET,
            'delivery_date': DATE_WIDGET,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 書店の選択肢から削除済みを外す
        self.fields['store'].queryset = Store.objects.filter(is_deleted=False)

    # 日付の前後関係をチェック（受注日 ≦ 出荷予定日 ≦ 納入日）
    def clean(self):
        cleaned_data = super().clean()
        order_date = cleaned_data.get('order_date')
        ship_date = cleaned_data.get('ship_date')
        delivery_date = cleaned_data.get('delivery_date')

        if order_date and ship_date and ship_date < order_date:
            self.add_error('ship_date', '出荷予定日は受注日以降にしてください。')
        if ship_date and delivery_date and delivery_date < ship_date:
            self.add_error('delivery_date', '納入日は出荷予定日以降にしてください。')

        return cleaned_data


# 受注明細（受注は URL から、単価・金額は自動）
class OrderDetailForm(forms.ModelForm):
    class Meta:
        model = OrderDetail
        fields = ['product', 'quantity']
        labels = {
            'product': '商品書籍',
            'quantity': '受注数量',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 商品の選択肢から削除済みを外す
        self.fields['product'].queryset = Product.objects.filter(is_deleted=False)
        # 編集のときは商品を変更不可（変えたいときは削除して追加し直す）
        if self.instance.pk is not None:
            self.fields['product'].disabled = True


# ============================================================
# 在庫
# ============================================================

# 入庫・返品・調整（区分は画面ごとにビューで決める）
class StockEntryForm(forms.ModelForm):
    class Meta:
        model = StockHistory
        fields = ['product', 'quantity', 'note']
        labels = {
            'product': '商品書籍',
            'quantity': '冊数',
            'note': '備考',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_deleted=False)


# ============================================================
# 集計
# ============================================================

# 月別受注集計の検索条件
class MonthlySummaryForm(forms.Form):
    year = forms.IntegerField(label='年', min_value=2000, max_value=2100)
    month = forms.IntegerField(label='月', min_value=1, max_value=12)


# 年次受注集計の検索条件
class YearlySummaryForm(forms.Form):
    year = forms.IntegerField(label='年', min_value=2000, max_value=2100)


# 商品書籍別受注集計の検索条件（課題どおり書店コードを入力。削除済みの書店も対象）
class ProductSummaryForm(forms.Form):
    store_code = forms.CharField(label='書店コード', max_length=6)

    # 入力されたコードの書店が存在するか確認し、書店オブジェクトに変換する
    def clean_store_code(self):
        code = self.cleaned_data['store_code']
        try:
            return Store.objects.get(code=code)
        except Store.DoesNotExist:
            raise forms.ValidationError('この書店コードは存在しません。')