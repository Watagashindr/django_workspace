from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ...models import Employee, Permission, Role

# 権限の一覧（権限を増やすときはここに1行足して、もう一度 seed を実行する）
PERMISSIONS = [
    ('order_manage', '受注管理'),
    ('store_manage', '書店管理'),
    ('product_manage', '商品管理'),
    ('stock_manage', '在庫管理'),
    ('summary_view', '集計閲覧'),
    ('employee_manage', '従業員管理'),
    ('role_manage', '役職管理'),
    ('sns_use', 'SNS利用'),
    ('sns_manage', 'SNS管理'),
]


class Command(BaseCommand):
    help = '権限の一覧・管理者の役職・最初の従業員を登録します'

    def add_arguments(self, parser):
        parser.add_argument('employee_no', help='従業員番号（6桁まで）')
        parser.add_argument('name', help='従業員名')
        parser.add_argument('password', help='パスワード（6桁まで）')

    @transaction.atomic
    def handle(self, *args, **options):
        employee_no = options['employee_no']
        password = options['password']

        if len(employee_no) > 6 or len(password) > 6:
            raise CommandError('従業員番号とパスワードは6桁までです。')

        # 権限を登録（すでにあれば名前だけ更新）
        for code, name in PERMISSIONS:
            Permission.objects.update_or_create(code=code, defaults={'name': name})

        # 管理者の役職に、すべての権限を付ける
        admin_role, _ = Role.objects.get_or_create(name='管理者', is_deleted=False)
        admin_role.permissions.set(Permission.objects.all())

        # 最初の従業員を登録
        if Employee.objects.filter(employee_no=employee_no).exists():
            self.stdout.write(f'従業員 {employee_no} はすでに登録されているので、従業員の登録は省略しました。')
        else:
            employee = Employee(employee_no=employee_no, name=options['name'], role=admin_role)
            employee.set_password(password)
            employee.save()
            self.stdout.write(f'従業員 {employee_no} を管理者として登録しました。')

        self.stdout.write(self.style.SUCCESS('初期データの登録が完了しました。'))