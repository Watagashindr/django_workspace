/* ============================================================
   サイドバーのショートカット
   ① ショートカットゾーンを、何周でも回り続けるループ表示にする
   ② アカウント設定の「スロットを追加」の一覧を、入力した文字で絞り込む
   ============================================================ */
(function () {
    'use strict';

    /* ---------- ① ループ表示 ---------- */
    var zone = document.querySelector('[data-shortcuts]');
    if (zone) {
        var track = zone.querySelector('.rail-shortcuts-track');
        var originals = Array.prototype.slice.call(track.children);
        var period = 0;           // ショートカット1周分の高さ
        var STORAGE_KEY = 'shortcutScroll';

        // 元の並びをコピーする（コピーは Tab キーで移動しない・読み上げない）
        function makeCopies() {
            return originals.map(function (node) {
                var copy = node.cloneNode(true);
                copy.setAttribute('data-clone', '');
                copy.setAttribute('aria-hidden', 'true');
                copy.setAttribute('tabindex', '-1');
                return copy;
            });
        }

        function setup() {
            // 前回のコピーを消して、元の状態に戻す
            Array.prototype.forEach.call(track.querySelectorAll('[data-clone]'), function (node) {
                node.remove();
            });
            zone.classList.remove('is-looping');
            period = 0;

            // 入りきるときはループしない（普通に並べて止める）
            var height = track.scrollHeight;
            if (height <= zone.clientHeight) {
                return;
            }

            // 「コピー・元・コピー」の3周分を並べ、真ん中（元）を見せる
            makeCopies().forEach(function (copy) { track.appendChild(copy); });
            makeCopies().reverse().forEach(function (copy) { track.insertBefore(copy, track.firstChild); });
            zone.classList.add('is-looping');
            period = height;

            // 前の画面で見ていた位置を復元する（なければ1周目の先頭）
            var saved = 0;
            try { saved = Number(sessionStorage.getItem(STORAGE_KEY)) || 0; } catch (e) { saved = 0; }
            zone.scrollTop = period + (((saved % period) + period) % period);
        }

        // 端に近づいたら、同じ見た目の位置へ1周分ずらす（つなぎ目のないループ）
        zone.addEventListener('scroll', function () {
            if (!period) { return; }
            if (zone.scrollTop < period * 0.5) {
                zone.scrollTop += period;
            } else if (zone.scrollTop > period * 1.5) {
                zone.scrollTop -= period;
            }
            try { sessionStorage.setItem(STORAGE_KEY, String(zone.scrollTop - period)); } catch (e) { /* 保存できなくても動作には影響しない */ }
        }, { passive: true });

        // 画面の大きさが変わったら、入りきるかどうかを判定し直す
        var resizeTimer = null;
        window.addEventListener('resize', function () {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(setup, 150);
        });

        setup();
    }

    /* ---------- ② 候補の絞り込み ---------- */
    var search = document.querySelector('[data-shortcut-search]');
    var list = document.querySelector('[data-shortcut-list]');
    var empty = document.querySelector('[data-shortcut-empty]');
    if (search && list) {
        // 全角・半角、大文字・小文字の違いを無視して比べる
        var normalize = function (text) {
            return (text || '').normalize('NFKC').toLowerCase();
        };
        var rows = Array.prototype.slice.call(list.children);

        search.addEventListener('input', function () {
            var words = normalize(search.value).split(/\s+/).filter(Boolean);
            var shown = 0;
            rows.forEach(function (row) {
                var text = normalize(row.getAttribute('data-search'));
                var match = words.every(function (word) { return text.indexOf(word) !== -1; });
                row.hidden = !match;
                if (match) { shown += 1; }
            });
            if (empty) { empty.hidden = shown !== 0; }
        });
    }
})();
