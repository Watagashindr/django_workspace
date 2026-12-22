from datetime import date
from django.core.validators import MaxValueValidator, MinValueValidator

from django.contrib.auth import hashers
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


# ============================================================
# 権限・役職・従業員
# ============================================================

# 権限（例：code="employee_manage", name="従業員管理"）
class Permission(models.Model):
    # 権限コード（プログラムの中で使う名前。重複不可）
    code = models.CharField(max_length=50, unique=True)
    # 権限名（画面に表示する名前）
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name


# 役職（例：管理者、一般）
class Role(models.Model):
    # 役職名
    name = models.CharField(max_length=32)
    # この役職が持つ権限（複数持てる）
    permissions = models.ManyToManyField(Permission, blank=True)
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    # 背景画像のファイル名（static/django_book_store/img/ に置く。空欄なら背景なし）
    background_image = models.CharField(max_length=100, blank=True)
    

    # この役職が、指定した権限を持っているか
    def has_permission(self, code):
        return self.permissions.filter(code=code).exists()

    def __str__(self):
        return self.name

    

# 従業員
class Employee(models.Model):
    # 従業員番号（例：R20001）
    employee_no = models.CharField(max_length=6, unique=True)
    # 従業員名
    name = models.CharField(max_length=32)
    # パスワード（ハッシュ化して保存するので長めに取る。入力は6桁まで）
    password = models.CharField(max_length=128)
    # 役職（未設定も可）
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    # パスワードをセットする（今は平文で保存。ハッシュ化するときは hashers.make_password(raw_password) にする）
    def set_password(self, raw_password):
        self.password = raw_password

    # 入力されたパスワードが正しいか（ハッシュ化するときは hashers.check_password(raw_password, self.password) にする）
    def check_password(self, raw_password):
        return self.password == raw_password

    # この従業員が、指定した権限を持っているか
    def has_permission(self, code):
        if self.role is None or self.role.is_deleted:
            return False
        return self.role.has_permission(code)

    def __str__(self):
        return f'{self.employee_no} {self.name}'


# ============================================================
# 書店
# ============================================================

# 書店採番（1行だけ持つ。最後に使った番号）
class StoreNumbering(models.Model):
    # 最後に使った番号
    last_number = models.IntegerField(default=0)


# 書店
class Store(models.Model):
    # 書店コード（自動採番。例：RA0001）
    code = models.CharField(max_length=6, unique=True, editable=False)
    # 書店名
    name = models.CharField(max_length=32)
    # 電話番号
    tel = models.CharField(max_length=13)
    # 郵便番号
    postal_code = models.CharField(max_length=8)
    # 住所
    address = models.CharField(max_length=40)
    # 割引率（%。0〜99）
    discount_rate = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(99)],
    )
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.code} {self.name}'


# ============================================================
# 商品書籍
# ============================================================

# 商品書籍
class Product(models.Model):
    # 商品書籍コード（例：AR0001）
    code = models.CharField(max_length=6, unique=True)
    # 商品書籍名
    name = models.CharField(max_length=32)
    # 単価（税込み）
    price = models.IntegerField(validators=[MinValueValidator(0)])
    # 在庫数（新しい受注に使える冊数。在庫履歴からのみ変更する）
    stock = models.IntegerField(default=0, editable=False)
    # 出荷待ち数（受注で確保済みの冊数。在庫履歴からのみ変更する）
    reserved = models.IntegerField(default=0, editable=False)
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.code} {self.name}'


# ============================================================
# 受注
# ============================================================

# 受注採番（1行だけ持つ。最後に使った番号）
class OrderNumbering(models.Model):
    # 最後に使った番号
    last_number = models.IntegerField(default=0)


# 受注
class Order(models.Model):

    # 受注の状態
    class Status(models.TextChoices):
        RECEIVED = 'received', '受注済み'
        SHIPPED = 'shipped', '出荷済み'

    # 受注番号（自動採番。例：000001）
    order_no = models.CharField(max_length=6, unique=True, editable=False)
    # 書店
    store = models.ForeignKey(Store, on_delete=models.PROTECT)
    # 担当従業員
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    # 割引率（%。受注登録時の書店の割引率をコピー）
    discount_rate = models.IntegerField(default=0, editable=False)
    # 受注合計金額（明細から自動計算）
    total_amount = models.IntegerField(default=0, editable=False)
    # 受注明細件数（明細から自動計算）
    detail_count = models.IntegerField(default=0, editable=False)
    # 受注日
    order_date = models.DateField(default=date.today)
    # 出荷予定日（この日になったら自動出荷）
    ship_date = models.DateField()
    # 納入日
    delivery_date = models.DateField()
    # 状態（自動で変わる）
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.RECEIVED,
        editable=False,
    )
    # 削除フラグ（キャンセルもこれで表す）
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return self.order_no


# 受注明細
class OrderDetail(models.Model):
    # 受注
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='details')
    # 商品書籍
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    # 受注数量（1以上）
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    # 受注時単価（登録時の商品単価をコピー）
    unit_price = models.IntegerField(editable=False)
    # 受注金額（受注時単価 × 受注数量 × (100 − 割引率) ÷ 100、1円未満切り捨て）
    amount = models.IntegerField(editable=False)
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            # 同じ受注に同じ商品は1行まで（削除済みの行は数えない）
            models.UniqueConstraint(
                fields=['order', 'product'],
                condition=Q(is_deleted=False),
                name='unique_active_order_product',
            ),
        ]

    def __str__(self):
        return f'{self.order.order_no} {self.product.code}'


# ============================================================
# 在庫履歴
# ============================================================

# 在庫履歴（在庫が動くたびに1行追加する。変更・削除はしない）
class StockHistory(models.Model):

    # 区分（在庫数・出荷待ち数がどう動くかは設計書C章の表のとおり）
    class Kind(models.TextChoices):
        RECEIVE = 'receive', '入庫'
        RESERVE = 'reserve', '引当'
        RELEASE = 'release', '引当解除'
        SHIP = 'ship', '出荷'
        RETURN = 'return', '返品'
        ADJUST = 'adjust', '調整'

    # 記録した日時（自動）
    created_at = models.DateTimeField(auto_now_add=True)
    # 商品書籍
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    # 冊数（調整のときだけマイナスもあり）
    quantity = models.IntegerField()
    # 区分
    kind = models.CharField(max_length=10, choices=Kind.choices)
    # 関連する受注（引当・引当解除・出荷・返品のとき）
    order = models.ForeignKey(Order, on_delete=models.PROTECT, null=True, blank=True)
    # 操作した従業員（自動出荷のときは空）
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, null=True, blank=True)
    # 備考
    note = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d} {self.product.code} {self.get_kind_display()} {self.quantity}'



# ============================================================
# アカウント設定
# ============================================================

# アカウント設定（従業員1人につき1行）
class AccountSetting(models.Model):

    # テーマ
    class Theme(models.TextChoices):
        OS = 'os', 'OS標準'
        WHITE = 'white', '白'
        BLACK = 'black', '黒'

    # サブカラー
    class Accent(models.TextChoices):
        PURPLE = 'purple', '紫'
        BLUE = 'blue', '青'
        TEAL = 'teal', 'ティール'
        GREEN = 'green', '緑'
        YELLOW = 'yellow', '黄'
        ORANGE = 'orange', 'オレンジ'
        RED = 'red', '赤'
        PINK = 'pink', 'ピンク'
        GRAY = 'gray', 'グレー'

    # （employee、display_name、bio、theme はそのまま）

    # サブカラー
    accent_color = models.CharField(max_length=10, choices=Accent.choices, default=Accent.PURPLE)

    # 従業員（1対1）
    employee = models.OneToOneField(Employee, on_delete=models.PROTECT, related_name='setting')
    # 表示名（SNSで使う。空欄なら従業員名）
    display_name = models.CharField(max_length=32, blank=True)
    # 自己紹介
    bio = models.CharField(max_length=200, blank=True)
    # テーマ
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.OS)
    # 用意した壁紙のファイル名（static/django_book_store/img/wallpapers/ に置く）
    wallpaper_preset = models.CharField(max_length=100, blank=True)
    # アップロードした壁紙の id（media DB の MediaFile。別のDBなので外部キーにはできない）
    wallpaper_file_id = models.IntegerField(null=True, blank=True, editable=False)
    # アイコン：用意したアイコンのファイル名（img/avatars/ の中）。空なら名前の頭文字
    avatar_preset = models.CharField('用意したアイコン', max_length=100, blank=True, default='')
    # アップロードしたアイコン画像（別DB media の MediaFile の id。壁紙と同じく別DBなので外部キーにしない）
    avatar_file_id = models.IntegerField('アップロードしたアイコン', null=True, blank=True)
    # 切り取る位置（画像の左上を 0、右下を 100 とした %）と拡大率（%、100 = 等倍）
    avatar_x = models.PositiveSmallIntegerField('表示位置（横）', default=50)
    avatar_y = models.PositiveSmallIntegerField('表示位置（縦）', default=50)
    avatar_zoom = models.PositiveSmallIntegerField('拡大率', default=100)
    

    # SNSで表示する名前
    def get_display_name(self):
        return self.display_name or self.employee.name

    def __str__(self):
        return self.get_display_name()


# 画像ファイル（media DB に保存する）
class MediaFile(models.Model):
    # 画像のデータそのもの
    data = models.BinaryField()
    # 形式（例：image/png）
    content_type = models.CharField(max_length=50)
    # 元のファイル名
    filename = models.CharField(max_length=255)
    # 登録日時
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.filename

# ============================================================
# SNS
# ============================================================

# 投稿（タイムライン。返信も投稿として保存する）
class Post(models.Model):
    # 投稿者
    author = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='posts')
    # 本文
    body = models.TextField(max_length=1000)
    # 返信先の投稿（空なら最初の投稿）
    parent = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='replies')
    # 投稿日時
    created_at = models.DateTimeField(auto_now_add=True)
    # 編集日時（空なら未編集）
    edited_at = models.DateTimeField(null=True, blank=True, editable=False)
    # 削除フラグ
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.author.name}: {self.body[:20]}'


# いいね（取り消したら行ごと削除する。論理削除の例外）
class Like(models.Model):
    # 投稿
    post = models.ForeignKey(Post, on_delete=models.PROTECT, related_name='likes')
    # いいねした従業員
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    # いいねした日時
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # 同じ人が同じ投稿に2回いいねできない
            models.UniqueConstraint(fields=['post', 'employee'], name='unique_like'),
        ]


# メッセージ（1対1のトーク）
class Message(models.Model):
    # 送信者
    sender = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='sent_messages')
    # 受信者
    receiver = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='received_messages')
    # 本文
    body = models.TextField(max_length=1000)
    # 送信日時
    created_at = models.DateTimeField(auto_now_add=True)
    # 編集日時（空なら未編集）
    edited_at = models.DateTimeField(null=True, blank=True, editable=False)
    # 既読日時（空なら未読）
    read_at = models.DateTimeField(null=True, blank=True, editable=False)
    # 削除フラグ（送信の取り消し）
    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.sender.name} → {self.receiver.name}: {self.body[:20]}'


# サイドバーのショートカット（従業員ごとの設定。設定データなので物理削除）
class Shortcut(models.Model):
    class Kind(models.TextChoices):
        SCREEN = 'screen', '画面'
        TALK = 'talk', 'トーク相手'
        STORE = 'store', '書店'
        PRODUCT = 'product', '商品書籍'
        ORDER = 'order', '受注'

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='shortcuts')
    kind = models.CharField('種類', max_length=10, choices=Kind.choices)
    # 画面ならURLの名前、トーク相手なら従業員番号、書店・商品書籍ならコード、受注なら受注番号
    target = models.CharField('対象', max_length=50)
    sort_order = models.PositiveIntegerField('並び順', default=0)

    class Meta:
        ordering = ['sort_order', 'id']
        constraints = [
            # 同じ従業員が同じものを2回登録できないようにする
            models.UniqueConstraint(fields=['employee', 'kind', 'target'], name='unique_shortcut'),
        ]

    def __str__(self):
        return f'{self.employee} {self.get_kind_display()} {self.target}'