/* ============================================================
   アカウント設定：アイコンの切り取り位置を決める
   ・プレビューをドラッグ（マウス・タッチ）で、表示する部分を動かす
   ・スライダーで拡大率を変える
   ・決めた値は hidden の avatar_x / avatar_y / avatar_zoom に入れて送る
   ============================================================ */
(function () {
    'use strict';

    var form = document.querySelector('[data-avatar-editor]');
    if (!form) { return; }

    var preview = form.querySelector('[data-avatar-preview]');
    var img = form.querySelector('[data-avatar-img]');
    var initial = form.querySelector('[data-avatar-initial]');
    var zoomInput = form.querySelector('[data-avatar-zoom]');
    var fileInput = form.querySelector('[data-avatar-file]');
    var removeInput = form.querySelector('[data-avatar-remove]');
    var inputX = form.querySelector('input[name="avatar_x"]');
    var inputY = form.querySelector('input[name="avatar_y"]');
    var inputZoom = form.querySelector('input[name="avatar_zoom"]');
    var uploadUrl = form.getAttribute('data-upload-url');
    var fileUrl = '';   // 選んだばかりのファイルを、送信前に表示するための一時的なURL

    var state = {
        x: Number(inputX.value) || 50,
        y: Number(inputY.value) || 50,
        zoom: Number(inputZoom.value) || 100
    };

    function clamp(value, min, max) {
        return Math.min(max, Math.max(min, value));
    }

    // 値をプレビューと hidden の入力欄に反映する（サイト内の表示と同じ計算）
    function render() {
        var pos = state.x + '% ' + state.y + '%';
        img.style.objectPosition = pos;
        img.style.transformOrigin = pos;
        img.style.transform = 'scale(' + (state.zoom / 100) + ')';
        inputX.value = Math.round(state.x);
        inputY.value = Math.round(state.y);
        inputZoom.value = Math.round(state.zoom);
        zoomInput.value = state.zoom;
    }

    // 今の選択で、どの画像を表示するかを決める（優先順：選んだファイル → アップロード済み → 用意したアイコン）
    function currentSource() {
        if (fileUrl) { return fileUrl; }
        if (uploadUrl && !(removeInput && removeInput.checked)) { return uploadUrl; }
        var preset = form.querySelector('input[name="preset"]:checked');
        return preset ? (preset.getAttribute('data-url') || '') : '';
    }

    function updateSource() {
        var src = currentSource();
        img.hidden = !src;
        initial.hidden = !!src;
        preview.classList.toggle('is-draggable', !!src);
        if (src && img.getAttribute('src') !== src) {
            img.src = src;
        }
    }

    // 画像を変えたら、位置と拡大率は最初の状態に戻す
    function reset() {
        state.x = 50;
        state.y = 50;
        state.zoom = 100;
        render();
    }

    /* ---------- ドラッグで位置を動かす ---------- */
    var dragging = null;

    preview.addEventListener('pointerdown', function (event) {
        if (img.hidden) { return; }
        dragging = { px: event.clientX, py: event.clientY, x: state.x, y: state.y };
        preview.setPointerCapture(event.pointerId);
        event.preventDefault();
    });

    preview.addEventListener('pointermove', function (event) {
        if (!dragging) { return; }
        var size = preview.clientWidth;
        // 画像をつかんで動かす感覚にするため、指の動きと逆向きに注目位置を動かす。
        // 拡大しているほど、同じ動きで動く量を小さくする
        var rate = 100 / size / (state.zoom / 100);
        state.x = clamp(dragging.x - (event.clientX - dragging.px) * rate, 0, 100);
        state.y = clamp(dragging.y - (event.clientY - dragging.py) * rate, 0, 100);
        render();
    });

    function endDrag() { dragging = null; }
    preview.addEventListener('pointerup', endDrag);
    preview.addEventListener('pointercancel', endDrag);

    /* ---------- 拡大率 ---------- */
    zoomInput.addEventListener('input', function () {
        state.zoom = clamp(Number(zoomInput.value), 100, 400);
        render();
    });

    // プレビューの上でホイールを回しても拡大・縮小できる
    preview.addEventListener('wheel', function (event) {
        if (img.hidden) { return; }
        event.preventDefault();
        state.zoom = clamp(state.zoom - Math.sign(event.deltaY) * 10, 100, 400);
        render();
    }, { passive: false });

    form.querySelector('[data-avatar-reset]').addEventListener('click', reset);

    /* ---------- 画像の選択が変わったとき ---------- */
    fileInput.addEventListener('change', function () {
        if (fileUrl) { URL.revokeObjectURL(fileUrl); }
        var file = fileInput.files && fileInput.files[0];
        fileUrl = file ? URL.createObjectURL(file) : '';
        updateSource();
        reset();
    });

    Array.prototype.forEach.call(form.querySelectorAll('input[name="preset"]'), function (radio) {
        radio.addEventListener('change', function () {
            updateSource();
            // アップロード画像を使っているときは、表示が変わらないので位置も戻さない
            if (!fileUrl && !(uploadUrl && !(removeInput && removeInput.checked))) { reset(); }
        });
    });

    if (removeInput) {
        removeInput.addEventListener('change', function () {
            updateSource();
            reset();
        });
    }

    updateSource();
    render();
})();
