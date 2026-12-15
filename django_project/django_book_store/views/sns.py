from collections import defaultdict

from django.db.models import Count, Max, Q
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .. import services
from ..decorators import login_required, permission_required
from ..forms import BodyForm
from ..models import AccountSetting, Employee, Like, Message, Post

# この画面群に必要な権限
PERMISSION = 'sns_use'


# 従業員の id → 表示名 の辞書を作る（表示名が空なら従業員名）
def _display_names(employees):
    names = {e.pk: e.name for e in employees}
    for setting in AccountSetting.objects.filter(employee_id__in=names.keys()):
        if setting.display_name:
            names[setting.employee_id] = setting.display_name
    return names


# SNSを使える（sns_use の権限を持つ）、削除されていない従業員
def _sns_members():
    return (
        Employee.objects
        .filter(
            is_deleted=False,
            role__is_deleted=False,
            role__permissions__code=PERMISSION,
        )
        .distinct()
    )


# HOMEなどで使う：最新の投稿（返信を除く）を指定件数だけ取得する
def recent_posts(limit=5):
    posts = list(
        Post.objects
        .filter(parent__isnull=True, is_deleted=False)
        .select_related('author')
        .annotate(
            like_count=Count('likes', distinct=True),
            reply_count=Count('replies', filter=Q(replies__is_deleted=False), distinct=True),
        )
        .order_by('-created_at')[:limit]
    )
    names = _display_names({post.author for post in posts})
    for post in posts:
        post.author_name = names[post.author_id]
    return posts


# トーク一覧と HOME で使う：相手ごとの最後のメッセージと未読件数
def talk_rows(me):
    members = list(_sns_members().exclude(pk=me.pk))
    names = _display_names(members)

    my_messages = Message.objects.filter(Q(sender=me) | Q(receiver=me))

    last_times = {}
    for row in my_messages.values('sender_id', 'receiver_id').annotate(last=Max('created_at')):
        partner_id = row['receiver_id'] if row['sender_id'] == me.pk else row['sender_id']
        if partner_id not in last_times or row['last'] > last_times[partner_id]:
            last_times[partner_id] = row['last']

    unread = dict(
        my_messages.filter(receiver=me, read_at__isnull=True, is_deleted=False)
        .values('sender_id')
        .annotate(count=Count('id'))
        .values_list('sender_id', 'count')
    )

    rows = []
    for member in members:
        last_message = (
            my_messages.filter(Q(sender=member) | Q(receiver=member))
            .order_by('-created_at')
            .first()
        )
        rows.append({
            'employee': member,
            'name': names[member.pk],
            'last_message': last_message,
            'last_time': last_times.get(member.pk),
            'unread': unread.get(member.pk, 0),
        })

    rows.sort(key=lambda r: (r['last_time'] is None, -(r['last_time'].timestamp()) if r['last_time'] else 0, r['employee'].employee_no))
    return rows

# ============================================================
# タイムライン
# ============================================================

# 投稿の一覧を、返信のつながりに沿った木の形にする
def _build_tree(posts):
    children = defaultdict(list)
    roots = []
    for post in posts:
        if post.parent_id is None:
            roots.append(post)
        else:
            children[post.parent_id].append(post)

    # 削除済みで、返信も残っていない投稿は表示しない（下の階層から順に判定する）
    def prune(post_list):
        kept = []
        for post in post_list:
            post.children = prune(children.get(post.pk, []))
            if not post.is_deleted or post.children:
                kept.append(post)
        return kept

    # 最初の投稿は新しい順、返信は古い順（会話の流れどおり）に並べる
    return prune(list(reversed(roots)))


@login_required
@permission_required(PERMISSION)
def timeline(request):
    me = request.employee
    form = BodyForm(request.POST or None)

    # 新しい投稿
    if request.method == 'POST' and form.is_valid():
        post = services.create_post(me, form.cleaned_data['body'])
        # HOME から投稿したときは HOME に戻る
        if request.POST.get('from') == 'home':
            return redirect('home')
        return redirect(reverse('timeline') + f'#post-{post.pk}')

    posts = list(
        Post.objects
        .select_related('author')
        .annotate(like_count=Count('likes'))
        .order_by('created_at')
    )
    names = _display_names({post.author for post in posts})
    for post in posts:
        post.author_name = names[post.author_id]

    params = {
        'title': 'タイムライン',
        'form': form,
        'posts': _build_tree(posts),
        'liked_ids': set(Like.objects.filter(employee=me).values_list('post_id', flat=True)),
        'can_manage': me.has_permission('sns_manage'),
    }
    return render(request, 'django_book_store/timeline.html', params)


# 返信
@login_required
@permission_required(PERMISSION)
@require_POST
def post_reply(request, pk):
    parent = get_object_or_404(Post, pk=pk)
    form = BodyForm(request.POST)
    if form.is_valid():
        try:
            reply = services.create_post(request.employee, form.cleaned_data['body'], parent=parent)
            return redirect(reverse('timeline') + f'#post-{reply.pk}')
        except services.ServiceError:
            pass
    return redirect(reverse('timeline') + f'#post-{pk}')


# 投稿の編集（自分の投稿だけ）
@login_required
@permission_required(PERMISSION)
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk, is_deleted=False)
    if post.author_id != request.employee.pk:
        return HttpResponseForbidden('自分の投稿だけ編集できます。')

    form = BodyForm(request.POST or None, initial={'body': post.body})
    if request.method == 'POST' and form.is_valid():
        services.edit_post(post, request.employee, form.cleaned_data['body'])
        return redirect(reverse('timeline') + f'#post-{post.pk}')

    params = {
        'title': '投稿の編集',
        'data': form,
        'msg': '',
        'form_action': reverse('post_edit', args=[post.pk]),
        'back_url': reverse('timeline') + f'#post-{post.pk}',
    }
    return render(request, 'commonHTML/Create.html', params)


# 投稿の削除（自分の投稿か、SNS管理の権限があれば）
@login_required
@permission_required(PERMISSION)
@require_POST
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk, is_deleted=False)
    try:
        services.delete_post(post, request.employee)
    except services.ServiceError as e:
        return HttpResponseForbidden(str(e))
    return redirect(reverse('timeline') + f'#post-{post.pk}')


# いいねを付ける・外す
@login_required
@permission_required(PERMISSION)
@require_POST
def post_like(request, pk):
    post = get_object_or_404(Post, pk=pk, is_deleted=False)
    services.toggle_like(post, request.employee)
    return redirect(reverse('timeline') + f'#post-{post.pk}')


# ============================================================
# トーク
# ============================================================

# トーク一覧（最後にやり取りした相手から順に並べる）
@login_required
@permission_required(PERMISSION)
def talk_list(request):
    params = {
        'title': 'トーク',
        'rows': talk_rows(request.employee),
    }
    return render(request, 'django_book_store/talk_list.html', params)


# トーク画面（1対1）
@login_required
@permission_required(PERMISSION)
def talk_room(request, employee_no):
    me = request.employee
    partner = _sns_members().filter(employee_no=employee_no).exclude(pk=me.pk).first()
    if partner is None:
        raise Http404

    form = BodyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.send_message(me, partner, form.cleaned_data['body'])
            return redirect(reverse('talk_room', args=[partner.employee_no]) + '#bottom')
        except services.ServiceError as e:
            form.add_error(None, str(e))

    # 相手から届いた未読を既読にする
    services.mark_read(me, partner)

    messages_list = (
        Message.objects
        .filter(Q(sender=me, receiver=partner) | Q(sender=partner, receiver=me))
        .order_by('created_at')
    )

    params = {
        'title': _display_names([partner])[partner.pk],
        'partner': partner,
        'form': form,
        'messages_list': messages_list,
    }
    return render(request, 'django_book_store/talk_room.html', params)


# メッセージの編集（自分のメッセージだけ）
@login_required
@permission_required(PERMISSION)
def message_edit(request, pk):
    message = get_object_or_404(Message, pk=pk, is_deleted=False)
    if message.sender_id != request.employee.pk:
        return HttpResponseForbidden('自分のメッセージだけ編集できます。')

    room_url = reverse('talk_room', args=[message.receiver.employee_no]) + '#bottom'
    form = BodyForm(request.POST or None, initial={'body': message.body})
    if request.method == 'POST' and form.is_valid():
        services.edit_message(message, request.employee, form.cleaned_data['body'])
        return redirect(room_url)

    params = {
        'title': 'メッセージの編集',
        'data': form,
        'msg': '',
        'form_action': reverse('message_edit', args=[message.pk]),
        'back_url': room_url,
    }
    return render(request, 'commonHTML/Create.html', params)


# メッセージの送信取り消し（自分のメッセージだけ）
@login_required
@permission_required(PERMISSION)
@require_POST
def message_delete(request, pk):
    message = get_object_or_404(Message, pk=pk, is_deleted=False)
    try:
        services.delete_message(message, request.employee)
    except services.ServiceError as e:
        return HttpResponseForbidden(str(e))
    return redirect(reverse('talk_room', args=[message.receiver.employee_no]) + '#bottom')