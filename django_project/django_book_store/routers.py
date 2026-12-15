# 画像ファイル（MediaFile）だけを media DB に入れ、それ以外は default DB に入れる

MEDIA_DB = 'media'
APP_LABEL = 'django_book_store'
MEDIA_MODELS = {'mediafile'}  # モデル名は小文字で書く


class MediaRouter:

    def _is_media(self, model):
        return model._meta.app_label == APP_LABEL and model._meta.model_name in MEDIA_MODELS

    # 読み込むときに使うDB（None を返すと default）
    def db_for_read(self, model, **hints):
        return MEDIA_DB if self._is_media(model) else None

    # 書き込むときに使うDB
    def db_for_write(self, model, **hints):
        return MEDIA_DB if self._is_media(model) else None

    # マイグレーションで、どのDBにテーブルを作るか
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == APP_LABEL and model_name in MEDIA_MODELS:
            return db == MEDIA_DB   # MediaFile は media DB にだけ作る
        if db == MEDIA_DB:
            return False            # それ以外のテーブルは media DB に作らない
        return None                 # それ以外は Django の標準どおり（default に作る）