from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from ..decorators import login_required
from ..models import MediaFile


# media DB に保存した画像を返す（壁紙の表示に使う）
@login_required
def media_file(request, pk):
    media = get_object_or_404(MediaFile, pk=pk)
    response = HttpResponse(bytes(media.data), content_type=media.content_type)
    # ブラウザに1日キャッシュさせて、画面を開くたびに画像を送り直さないようにする
    response['Cache-Control'] = 'private, max-age=86400'
    return response