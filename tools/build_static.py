"""정적 데모 빌더 — 실제 서재 데이터 + 목 API로 단독 HTML(docs/index.html)을 만든다.

GitHub Pages에는 Flask 백엔드가 없으므로, 이 스크립트가
  1) `index.html`(프론트 원본)을 읽어
  2) 폰트·나무 선반·책등/표지 아틀라스를 data URI로 내장하고
  3) `GET api/load` 응답(책 89권·메타·마지막 돌림판 결과)을 `window.initialData`로 심고
  4) fetch 를 목 API로 바꿔치기해
버튼·검색·돌림판이 화면 안에서만 동작하는 단일 HTML 한 장으로 만든다.

사용:
    python tools/build_static.py --data live_load.json --out docs/index.html
"""
import argparse
import base64
import io
import json
import os
import re

from PIL import Image

MOCK = r"""
(function(){
  if (window.__previewMock) return;
  window.__previewMock = true;
  var DB = window.initialData;
  var clone = function(o){ return JSON.parse(JSON.stringify(o)); };
  function selBooks(){ return DB.books.filter(function(b){ return b.status==='sel' && b.kind==='book'; }); }
  function nextNth(){
    return selBooks().reduce(function(m,b){ return Math.max(m, b.nth||0); }, 0) + 1;
  }
  function payload(extra){
    var books = DB.books;
    var sel = books.filter(function(b){ return b.status==='sel' && b.kind==='book'; });
    var cand = books.filter(function(b){ return b.status==='cand' && b.kind==='book'; });
    var out = books.filter(function(b){ return b.status==='out'; });
    var years = [];
    sel.forEach(function(b){ if(b.date){ var y=b.date.slice(0,4); if(years.indexOf(y)<0) years.push(y); } });
    var genres = [];
    cand.forEach(function(b){ if(b.genre && genres.indexOf(b.genre)<0) genres.push(b.genre); });
    var p = {
      books: clone(books),
      meta: { sel: sel.length, cand: cand.length, out: out.length,
              years: years.sort().reverse(), genres: genres.sort(),
              notion_genres: DB.meta.notion_genres, notion_pickers: DB.meta.notion_pickers },
      roulette: DB.roulette || null
    };
    if (extra) Object.keys(extra).forEach(function(k){ p[k] = extra[k]; });
    return p;
  }
  function reply(obj, status){
    return Promise.resolve(new Response(JSON.stringify(obj), {
      status: status || 200, headers: { "Content-Type": "application/json" }
    }));
  }
  function byId(id){
    for (var i=0;i<DB.books.length;i++) if (DB.books[i].id === +id) return DB.books[i];
    return null;
  }
  function demoCover(title, c1, c2){
    var t = String(title||'').replace(/[<>&"]/g, '');
    var svg = '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="285">' +
      '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0" stop-color="' + c1 + '"/><stop offset="1" stop-color="' + c2 + '"/>' +
      '</linearGradient></defs><rect width="200" height="285" fill="url(#g)"/>' +
      '<rect x="14" y="14" width="172" height="257" fill="none" stroke="rgba(255,255,255,.45)"/>' +
      '<text x="100" y="150" font-size="19" fill="#fff" text-anchor="middle" font-family="serif">' +
      t.slice(0, 12) + '</text></svg>';
    return 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svg)));
  }
  function demoItems(q){
    var base = String(q || '').trim() || '새 후보 도서';
    return [
      { item_id: '90001', title: base, author: '데모 예시 지은이', genre: '소설',
        pages: 280, height_mm: 200, cover: demoCover(base, '#4f6b8a', '#7fa3c4') },
      { item_id: '90002', title: base + ' (개정판)', author: '데모 예시 지은이', genre: '소설',
        pages: 312, height_mm: 210, cover: demoCover(base, '#8a5f4f', '#c49a7f') },
      { item_id: '90003', title: base + ' (큰글자도서)', author: '데모 예시 지은이', genre: '소설',
        pages: 420, height_mm: 262, cover: demoCover(base, '#5f6b4f', '#9fb08a') }
    ];
  }

  window.fetch = function(url, opts){
    var u = String(url);
    var body = {};
    try { body = (opts && opts.body) ? JSON.parse(opts.body) : {}; } catch (e) {}
    var i;

    if (u.indexOf('api/aladin/search') === 0) {
      var q = '';
      var m = u.match(/[?&]q=([^&]*)/);
      if (m) { try { q = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { q = m[1]; } }
      return reply({ ok: true, items: demoItems(q) });
    }
    if (u.indexOf('api/load') === 0) return reply(payload());
    if (u.indexOf('api/roulette/latest') === 0) return reply({ ok: true, result: DB.roulette || null });

    if (u.indexOf('api/move') === 0) {
      var b = byId(body.id);
      if (!b) return reply({ ok: false, error: '책을 찾을 수 없습니다.' }, 404);
      var st = body.status || b.status;
      if (b.status === 'sel' && (st === 'cand' || st === 'out') && (b.photos || []).length) {
        return reply({ ok: false, error: '활동 사진이 담긴 모임 도서는 상태를 바꿀 수 없어요' }, 400);
      }
      var nth = b.nth;
      if (st === 'sel') {
        var taken = selBooks().some(function(x){ return x.id !== b.id && x.nth === nth; });
        if (nth == null || taken) nth = nextNth();
      } else if (st === 'cand') { nth = null; b.date = null; }
      b.status = st; b.nth = nth;
      if ('date' in body) b.date = body.date || null;
      if ('place' in body) b.place = body.place || '';
      if ('picker' in body) b.picker = body.picker || '';
      if ('note' in body) b.note = body.note || '';
      if ('genre' in body) b.genre = body.genre || '';
      return reply(payload({ ok: true }));
    }

    if (u.indexOf('api/roulette/confirm') === 0) {
      var w = byId(body.winner_id);
      if (!w) return reply({ ok: false, error: '선정할 책을 찾을 수 없습니다.' }, 404);
      var n = nextNth();
      w.status = 'sel'; w.nth = n;
      w.date = body.date || null;
      w.place = body.place || w.place || '';
      w.picker = body.picker || '';
      var parts = [], bumped = [];
      (body.participant_ids || []).forEach(function(pid){
        var p = byId(pid);
        if (!p || p.id === w.id) return;
        parts.push(p);
        if (p.status === 'sel') return;
        p.tries = (p.tries || 0) + 1;
        var tags = (p.cand_rounds || '').split(',').map(function(s){ return s.trim(); })
          .filter(Boolean);
        var tag = '#' + n + ' 후보';
        if (tags.indexOf(tag) < 0) tags.push(tag);
        p.cand_rounds = tags.join(', ');
        bumped.push(p.id);
      });
      DB.roulette = { nth: n, round: n, winner: clone(w), participants: clone(parts),
                      bumped: bumped, date: w.date, place: w.place, picker: w.picker };
      return reply(payload({ ok: true, result: DB.roulette }));
    }

    var pm = u.match(/^api\/books\/(\d+)\/photos/);
    if (pm) {
      var pb = byId(pm[1]);
      if (!pb) return reply({ ok: false, error: '책을 찾을 수 없습니다.' }, 404);
      if (!(pb.status === 'sel' || pb.kind === 'event'))
        return reply({ ok: false, error: '선정된 모임 도서에만 활동 사진을 올릴 수 있어요.' }, 400);
      var imgs = (body.images || []).slice(0, 12);
      if (!imgs.length) return reply({ ok: false, error: '올릴 사진이 없습니다.' }, 400);
      pb.photos = (pb.photos || []).concat(imgs);
      return reply(payload({ ok: true, added: imgs }));
    }

    if (u.indexOf('api/books') === 0) {
      var title = (body.title || '').trim();
      var matched = false, pages = 280, height = 200, cover = null, author = '', genre = '';
      if (body.aladin_item_id) {
        var items = demoItems(title || '새 후보 도서');
        for (i = 0; i < items.length; i++) {
          if (items[i].item_id === String(body.aladin_item_id)) {
            title = items[i].title; author = items[i].author; genre = items[i].genre;
            pages = items[i].pages; height = items[i].height_mm; cover = items[i].cover;
            matched = true; break;
          }
        }
      } else {
        author = body.author || ''; genre = body.genre || '';
      }
      if (!title) return reply({ ok: false, error: '제목을 입력해 주세요.' }, 400);
      var nid = DB.books.reduce(function(m,x){ return Math.max(m, x.id); }, 0) + 1;
      var nb = { id: nid, notion_id: null, notion_url: null, title: title, author: author,
                 genre: genre, status: 'cand', kind: 'book', date: null, place: '', picker: '',
                 nth: null, tries: 0, note: '', pages: pages, height_mm: height,
                 spine: null, sw: 0.09, color: '#8a7f6d', ink: '#fff', cover: cover,
                 cand_rounds: null, photos: [] };
      DB.books.push(nb);
      return reply(payload({ ok: true, added: clone(nb), matched: matched }));
    }

    return reply({ ok: false, error: '데모에서는 지원하지 않는 기능이에요.' }, 404);
  };
})();
"""

NOTICE = (
    '<div style="margin:6px 0 2px;font-size:10.5px;line-height:1.5;color:var(--muted);'
    'border:1px dashed var(--line);border-radius:10px;padding:7px 10px;background:var(--card)">'
    '포트폴리오 데모예요 · 버튼과 저장은 이 화면 안에서만 동작하고 실제 서재에는 반영되지 않아요.'
    '</div>\n  <main>'
)


def data_uri(path, mime):
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode())


def photo_uri(root, path, max_side=560, quality=72):
    p = os.path.join(root, path)
    if not os.path.exists(p):
        return None
    try:
        im = Image.open(p).convert("RGB")
        w, h = im.size
        sc = min(1.0, max_side / max(w, h))
        if sc < 1.0:
            im = im.resize((max(1, round(w * sc)), max(1, round(h * sc))), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--data", required=True, help="GET api/load 응답 JSON")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    body = json.load(open(args.data, encoding="utf-8"))
    if isinstance(body, dict) and "data" in body and "books" not in body:
        body = json.loads(body["data"]["body"])
    books = body["books"]

    # 활동 사진은 한 번 더 줄여 담는다 (탭을 열 때 45장이 한꺼번에 뜨므로)
    for b in books:
        out = []
        for u in (b.get("photos") or []):
            if u.startswith("data:"):
                out.append(u)
                continue
            d = photo_uri(root, u)
            if d:
                out.append(d)
        b["photos"] = out

    initial = {
        "books": books,
        "meta": body.get("meta") or {},
        "roulette": body.get("roulette"),
    }

    html = open(os.path.join(root, "index.html"), encoding="utf-8").read()

    # 1) 손글씨 폰트
    font_re = re.compile(r'url\("(assets/fonts/[A-Za-z0-9._-]+\.(?:woff2|ttf))"\)')

    def embed_font(m):
        rel = m.group(1)
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            print("  ! font missing:", rel)
            return m.group(0)
        mime = "font/ttf" if rel.endswith(".ttf") else "font/woff2"
        print("  font", rel, round(os.path.getsize(p) / 1024), "KB")
        return 'url("%s")' % data_uri(p, mime)

    html = font_re.sub(embed_font, html)

    # 2) CSS가 부르는 그림(나무 선반 등)
    asset_re = re.compile(r'url\("(assets/[A-Za-z0-9._/-]+\.(?:png|jpg|jpeg|webp|svg))"\)')
    mimes = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
             ".webp": "image/webp", ".svg": "image/svg+xml"}

    def embed_asset(m):
        rel = m.group(1)
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            print("  ! asset missing:", rel)
            return m.group(0)
        print("  asset", rel, round(os.path.getsize(p) / 1024), "KB")
        return 'url("%s")' % data_uri(p, mimes[os.path.splitext(p)[1].lower()])

    html = asset_re.sub(embed_asset, html)

    # 3) 책등·표지 아틀라스(WebP 스프라이트 5장)
    atlas_re = re.compile(r'"(assets/(?:spines|covers)-atlas-\d+\.webp)"')

    def embed_atlas(m):
        rel = m.group(1)
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            print("  ! atlas missing:", rel)
            return m.group(0)
        print("  atlas", rel, round(os.path.getsize(p) / 1024), "KB")
        return '"%s"' % data_uri(p, "image/webp")

    html = atlas_re.sub(embed_atlas, html)

    # 4) 초기 데이터 + 목 API
    inject = ("<script>\nwindow.initialData = "
              + json.dumps(initial, ensure_ascii=False)
              + ";\n" + MOCK + "\n</script>\n")
    marker = "<script>\n(function(){"
    idx = html.rindex(marker)
    html = html[:idx] + inject + html[idx:]

    # 5) 데모 안내 띠
    html = html.replace("<main>", NOTICE, 1)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    open(args.out, "w", encoding="utf-8").write(html)
    print("written", args.out, round(len(html) / 1024 / 1024, 2), "MB", len(books), "books")


if __name__ == "__main__":
    main()
