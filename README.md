# 북숭이 서재 · Booksoong Shelf

> 10년 넘게 이어 온 독서 모임의 기록을, **손으로 만질 수 있는 책장**으로 옮긴 웹앱.

독서 모임 `북숭이`가 노션 활동일지에 쌓아 온 89행(선정 37권 · 후보 39권 · 탈락 11권 · 기념행사 2건)과
모임 사진 45장을 실제 책장처럼 보여 줍니다. 책등 높이는 책의 실제 세로 길이, 두께는 페이지 수를 비율로 따라가고,
후보 책을 책장 위로 끌어다 놓으면 그 자리에서 선정 도서가 됩니다.

- **정적 데모(GitHub Pages)**: <https://bon9bon9.github.io/booksoong-shelf/>
- **스택**: Flask · SQLite · Vanilla JS (빌드 도구 없음) · Pillow(이미지 파이프라인)
- **프론트엔드**: `index.html` **한 파일**(204KB)에 HTML·CSS·JS 전부

| 전체 서재 | 활동 일지 | 통계 |
| --- | --- | --- |
| ![전체 서재](docs/screenshots/shelf-mobile.jpg) | ![활동 일지](docs/screenshots/journal-polaroid.jpg) | ![통계](docs/screenshots/stats.jpg) |

| 돌림판 | 데스크톱(넓은 화면) |
| --- | --- |
| ![돌림판](docs/screenshots/roulette.jpg) | ![데스크톱](docs/screenshots/shelf-desktop.jpg) |

---

## 1. 무엇을 하는 앱인가

한 달에 한 권, 다음 책을 뽑고 → 읽고 → 사진을 남기는 모임의 흐름을 그대로 화면으로 옮겼습니다.

### 전체 서재
- **선정 서재**(위 책장)와 **후보 서재**(아래 책장)가 한 화면에 이어집니다.
- 후보 책을 **길게 눌러 위 책장으로 끌어다 놓으면** 선정됩니다(회차 자동 부여).
- 선정 도서를 아래로 당기면 후보로 되돌아갑니다. 활동 사진이 붙은 책은 기록 보존을 위해 잠깁니다.
- 오른쪽 **원형 돋보기(216px)** 를 책장 위로 끌어다 대면 그 자리가 1.55배로 확대됩니다. 손가락 아래를 정확히 비추도록 렌즈 중심 좌표를 따로 계산합니다.

### 후보 서재
- 제목으로 **알라딘 검색** → "이 책이 맞나요?" 후보 5건 중 선택 → 표지·쪽수·세로 길이·장르를 자동으로 채워 등록.
- 검색이 안 되는 책은 직접 입력. 제목이 알라딘과 정확히 일치하면 빈 저자·장르만 채웁니다.
- 장르 칩으로 필터, 여러 권을 골라 한 번에 옮기기.

### 선정 서재
- 연도별 책장(2026 / 2025 / 2024 / 미정)으로 나뉘고, 책등에 날짜를 붙여 볼 수 있습니다.
- 카드를 당겨 빼면 **집게가 톡 튕겨 나가며** 사진이 떨어지는 제스처로 상세를 엽니다.

### 활동 일지
- 노션 페이지 본문의 모임 사진 45장을 **폴라로이드 5열 빨랫줄**로 걸었습니다.
- 사진을 당겨 빼면 집게가 튕겨 나가고 카드가 살짝 내려앉은 뒤 확대 모달이 열립니다.
- 폴라로이드형 / 그리드형 전환.

### 통계
- **선정자별 당첨 순위** 막대그래프(림 8 · 봉 6 · 빅 6 · 포 6 · 빈 3 · 롱 1).
- 사람별 책장에서 그 사람이 고른 책만 모아 봅니다. 책등을 누르면 상세로.

### 돌림판
- 후보 중 최대 16권을 담아 캔버스로 회전. 3~5바퀴 돌고 3.2~3.8초에 감속 정지.
- 회차를 확정하면 당첨 책이 선정 서재로 올라가고, **참가한 후보들의 `tries`가 1씩 오르며 `cand_rounds`에 `#37 후보` 태그**가 남습니다. "몇 번 밀린 책인지"가 데이터로 쌓입니다.

---

## 2. 아키텍처

```mermaid
flowchart LR
  subgraph Browser["브라우저 · 390px 우선 / data-wide 확장"]
    UI["index.html<br/>HTML+CSS+JS 한 파일<br/>책장 렌더 · 캔버스 돌림판 · 폴라로이드"]
  end
  subgraph Flask["Flask · app.py"]
    API["REST API<br/>api/load · move · books · roulette"]
    SRV["정적 서빙<br/>/ · /assets · /api/img · /api/photo"]
    INLINE["보기전용 인라인<br/>cover_data · spine_data<br/>(175KB 예산)"]
  end
  DB[("SQLite<br/>data/books.db<br/>books · kv · sync_queue")]
  ALADIN["알라딘<br/>(HTML 검색)"]
  NOTION["노션 활동일지"]
  PAGES["GitHub Pages<br/>docs/index.html<br/>데이터·폰트·아틀라스 인라인"]

  UI -- "fetch('api/...')" --> API
  API --> DB
  API --> INLINE
  UI -- "<img> · 아틀라스" --> SRV
  API -- "제목 검색" --> ALADIN
  API -- "변경 적재" --> DB
  DB -. "매일 00:00 동기화(저장소 밖 배치)" .-> NOTION
  UI -. "tools/build_static.py" .-> PAGES
```

```
 ┌───────────────────────────────┐         ┌────────────────────────────────┐
 │ 브라우저 (모바일 우선)         │  fetch  │ Flask  app.py                  │
 │  index.html                   │ ──────► │  /api/load  /api/move ...      │
 │   · 책등 = 실제 높이·두께 비율 │ ◄────── │  /api/img   /assets   /         │
 │   · 캔버스 돌림판              │  JSON   │            │                   │
 │   · 폴라로이드 활동 일지       │         │            ▼                   │
 └───────────────────────────────┘         │  SQLite  data/books.db         │
              ▲                            │  books · kv · sync_queue       │
              │ 정적 빌드                   └───────────┬────────────────────┘
              │                                        │ sync_queue
 ┌────────────┴──────────────┐                         ▼
 │ docs/index.html (Pages)   │             매일 00:00 노션 동기화 배치
 │ 폰트·아틀라스·데이터 인라인 │             (이 저장소 밖의 예약 작업)
 └───────────────────────────┘
```

### 폴더 구조

```
booksoong-shelf/
├─ app.py                      Flask 백엔드 (API + 정적 파일 서빙, 알라딘 검색)
├─ index.html                  프론트엔드 전체 (HTML + CSS + JS, 빌드 없음)
├─ assets/
│  ├─ spines-atlas-0.webp       책등 85종 스프라이트 시트
│  ├─ covers-atlas-0..3.webp    앞표지 84종 스프라이트 시트
│  ├─ wood-shelf.png            나무 선반 텍스처
│  ├─ fonts/
│  │  └─ OwnglyphHaewonny-Regular.ttf   온글잎 해원 (손글씨)
│  └─ photos/                   모임 활동 사진 45장
├─ data/
│  └─ books.db                  SQLite — 서재 데이터 전부
├─ docs/                        GitHub Pages (main /docs)
│  ├─ index.html                정적 단일 HTML 데모 (12.7MB)
│  ├─ .nojekyll
│  └─ screenshots/
├─ tools/
│  └─ build_static.py           정적 데모 빌더
├─ requirements.txt
└─ README.md
```

### 데이터 모델

`books` — 한 행이 한 권(또는 기념행사 한 건)

| 컬럼 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER PK | |
| `notion_id`, `notion_url` | TEXT | 노션 페이지 연결 |
| `title`, `author` | TEXT | |
| `genre` | TEXT | 노션 장르 enum 우선, 없으면 알라딘 분류 |
| `status` | TEXT | `sel` 선정 · `cand` 후보 · `out` 탈락 |
| `kind` | TEXT | `book` · `event`(기념행사) |
| `date`, `place`, `picker` | TEXT | 모임 날짜 · 장소 · 선정자 |
| `nth` | INTEGER | 회차(선정 순번) |
| `tries` | INTEGER | 후보로 몇 번 올랐는지 |
| `cand_rounds` | TEXT | `#36 후보, #37 후보` 처럼 밀린 회차 누적 |
| `pages`, `height_mm` | INTEGER | 책등 두께·높이 계산의 근거 |
| `spine`, `cover` | TEXT | 아틀라스 키 또는 `api/img/...` |
| `sw` | REAL | 페이지 수로 계산한 책등 두께 비율 |
| `color`, `ink` | TEXT | 표지 이미지가 없을 때 그려 쓰는 책등 색·글자색 |
| `photos` | TEXT(JSON) | 활동 사진 경로 배열 |
| `note` | TEXT | 한 줄 메모 |

`kv` — `(k, v)` JSON 저장소. `latest_roulette_result`(마지막 회차 확정 결과)를 담습니다.
`sync_queue` — `(id, action_type, book_id, payload_json, created_at, synced_at)`. 앱에서 생긴 변경을 쌓아 두면 매일 00:00 배치가 읽어 노션에 반영하고 `synced_at`을 채웁니다.

### API

| 메서드 · 경로 | 하는 일 |
| --- | --- |
| `GET /api/load` | 전체 스냅샷 `{books, meta, roulette}` + 보기전용 인라인 이미지 |
| `GET /api/aladin/search?q=` | 알라딘 제목 검색 → 후보 5건(표지·쪽수·높이·장르) |
| `POST /api/books` | 후보 추가(알라딘 item_id 또는 직접 입력) |
| `POST /api/move` | 상태 이동 + 날짜·장소·선정자·메모 수정 |
| `POST /api/roulette/confirm` | 회차 확정(당첨 sel, 참가 후보 `tries`+1, `cand_rounds` 태그) |
| `GET /api/roulette/latest` | 마지막 회차 결과 |
| `POST /api/books/<id>/photos` | 활동 사진 등록(한 번에 12장까지, Pillow로 900px 축소) |
| `GET /api/sync/pending` · `POST /api/sync/ack` · `POST /api/sync/link` | 노션 동기화 큐 |
| `GET /` · `/assets/<path>` · `/api/img/<name>` · `/api/photo/<name>` | 정적 서빙 |

---

## 3. 엔지니어링 노트

### ① 파일 80개 제한과 `.woff2` 미지원을 아틀라스로 우회

이 앱은 원래 "미니앱"이라는 실행 환경에서 돌아갑니다. 그 환경은 폴더당 **파일 80개**, 파일당 5MB, 합계 30MB까지만 허용하고,
허용 확장자에 **`.woff2`가 없습니다**. 그런데 책장에는 표지 84장 + 책등 85장, 합계 169장의 개별 이미지가 필요했습니다.

- 169장을 **WebP 스프라이트 시트 5장**으로 병합했습니다. 책등은 한 장(817×4016), 표지는 네 장.
  각 조각의 `[시트번호, x, y, w, h]`를 `window.BOOKART`에 심고, `<span class="sprart">` + `background-position`으로 잘라 씁니다.
  개별 `<img>` 169개가 사라져 요청 수와 메모리가 함께 줄었습니다.
- 폰트는 woff2 대신 **TTF(1.2MB)** 를 그대로 번들했습니다. 1종(Regular)뿐이라
  `font-weight: 100 900` + `font-synthesis-weight: none`으로 굵기 합성을 끄고, 위계는 **크기·색·자간**으로만 만듭니다.
  (합성을 켜면 손글씨 획이 뭉개집니다.)

### ② 보기 전용 링크에서 새 책 표지가 깨지던 문제

"보기 전용 링크"는 백엔드를 부를 수 없는 정적 스냅샷입니다. 아틀라스에 들어간 책은 잘 보이지만,
**나중에 알라딘에서 새로 받은 책**(예: 『어떻게 죽을 것인가』)의 표지·책등은 `api/img/...`에만 있어서 전부 깨졌습니다.

- `GET /api/load`가 그런 책에 한해 **`cover_data`(긴 변 160px, JPEG q64)** 와 **`spine_data`(28×240, q65)** 를 data URI로 동봉합니다.
- 만든 결과는 `data/inline/`에 캐시하고, 원본 파일의 mtime이 바뀔 때만 다시 만듭니다.
- 응답 전체(`json.dumps`)가 **175,000바이트**를 넘으면 **오래된 책부터 data를 떼고 경로만 남깁니다**. 링크는 계속 열리고, 최근에 추가한 책부터 우선 보입니다.
- 프론트는 `IMGDATA[path]`에 등록해 두고 `imgURL()`이 data가 있으면 그것을, 없으면 원래 경로를 씁니다.

### ③ 돌림판이 멈추는 순간 각도가 휙 튀던 버그

증상: 회전이 끝나고 결과가 뜨는 프레임에서 바늘이 몇 도 튀었습니다.

- 원인은 **소수점 바퀴 수**였습니다. `total = 2π × turns + delta`에서 `turns`가 소수면 마지막 `requestAnimationFrame` 프레임의 각도와
  `settle()`이 잡는 최종 각도가 어긋납니다. 거기에 `scrollIntoView`가 스크롤을 건드리며 시각적 점프를 더했습니다.
- 해결: `turns = 3 + floor(random × 3)`으로 **정수 바퀴만** 돌리고 방향 보정은 `delta(0~2π)`로만 합니다.
  `settle()`이 최종 상태(각도·당첨 강조)를 직접 그리고, `finish()`는 다시 그리지 않습니다 — 멈춘 화면에서 1픽셀도 바뀌지 않습니다.
- 프레임이 끊기는 경우를 대비해 `setTimeout(finish, dur + 900)` 안전장치를 두고, 회전 중 목록이 바뀌어도 그림과 당첨이 어긋나지 않도록 `spinItems`를 고정합니다.

### ④ 모바일 제스처와 레이아웃 다듬기

- **돋보기 216px**: 테두리를 `border` 대신 바깥 `box-shadow` 링으로 그려 **유리 지름이 정확히 216px**, 중심이 108px가 되게 했습니다. 확대 배율 1.55, 렌즈 좌표는 포인터 위치에서 반지름만큼 보정합니다.
- **폴라로이드 5열 빨랫줄**: 줄은 종이 뒤로 지나가고 집게에서만 다시 보입니다. 집게가 무는 지점을
  `--jaw = clip-h × 6.4 / 22`로 계산해, 화면 폭이나 집게 크기가 달라져도 줄과 집게가 소수점까지 겹칩니다.
  카드를 당기면 `clipOff` 키프레임으로 집게가 위로 튕겨 나가고 카드가 내려앉은 뒤 사진이 떠납니다.
- **당겨 빼기 vs 세로 스크롤**: `pointer` 이벤트의 이동 방향을 먼저 판정해, 세로 스크롤이면 제스처를 포기하고 스크롤에 넘깁니다.
  `touch-action`과 `passive: false` 조합을 화면별로 다르게 두어, 책장 스크롤과 카드 당기기가 서로를 잡아먹지 않게 했습니다.

### ⑤ GitHub Pages 정적 데모

Flask 없이도 링크 하나로 열리도록 `tools/build_static.py`가 단일 HTML을 만듭니다.

1. `index.html`을 읽어 폰트·나무 선반·아틀라스 5장을 **data URI로 내장**
2. `GET /api/load` 응답(책 89권·메타·마지막 돌림판 결과)을 `window.initialData`로 심고, 사진 45장은 560px JPEG로 다시 압축
3. `fetch`를 **목 API**로 교체 — 상태 이동·검색·회차 확정이 화면 안에서만 동작
4. 상단에 "포트폴리오 데모" 안내 띠를 넣어, 실제 서재에 반영되지 않는다는 점을 명시

결과물은 `docs/index.html` **12.7MB 단일 파일**입니다. 파일 하나라 경로 문제가 없고, Pages의 Jekyll 처리를 끄려고 `docs/.nojekyll`을 둡니다.
백엔드에 닿지 않는 자리에서 저장을 누르면 앱은 "보기 전용 링크에서는 구경만 가능해요" 토스트로 안내합니다.

---

## 4. 로컬에서 실행

```bash
git clone https://github.com/bon9bon9/booksoong-shelf.git
cd booksoong-shelf
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python app.py          # http://127.0.0.1:8765
```

- `data/books.db`에 실제 서재 데이터(89행)가 들어 있어 바로 뜹니다.
- 새 책을 알라딘에서 검색하려면 `requests`와 외부 네트워크가 필요합니다. 없으면 "직접 입력"으로 등록하면 됩니다.
- 정적 데모를 다시 만들 때:

```bash
curl -s http://127.0.0.1:8765/api/load > /tmp/load.json
python tools/build_static.py --data /tmp/load.json --out docs/index.html
```

---

## 5. 데이터에 대하여

이 저장소에는 **실제 모임의 기록**이 그대로 들어 있습니다. 책 목록·회차·선정자·모임 장소, 그리고 모임 사진 45장입니다.
포트폴리오에서 동작을 보여 주기 위해 넣은 것이며, `notion_url`은 모임 노션의 비공개 페이지를 가리킵니다.

- 비밀 값(API 키·토큰·비밀번호·DB 인증정보)은 코드와 데이터에 없습니다. 알라딘은 공개 검색 HTML만 읽습니다.
- 사진과 기록의 사용 범위는 모임 안에서 정한 것을 따릅니다.
