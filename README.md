# 꿀템공략 링크 페이지

인스타그램·스레드 `@honeytem_target` 프로필 링크용 상품 페이지입니다.
GitHub Pages로 배포되며 주소는 **https://honeytem.github.io/** 입니다.

- 상품 검색: 방문자가 제품번호(`001`)나 제품명(`보조배터리`)을 입력하면 바로 걸러집니다.
- 카테고리: 전체 / 디지털·IT / 생활·수납 / 완구·퍼즐 / 차량·캠핑 (상품이 하나도 없는 카테고리 칩은 자동으로 숨겨집니다)
- 상단 안내 문구: "원하는 번호나 제품명을 검색하면 쿠팡 링크로 바로 연결돼요."
- 공유 링크로 바로 검색되게 할 수도 있습니다: `https://honeytem.github.io/?q=003`
- 하단에 쿠팡 파트너스 고지 문구가 고정으로 표시됩니다.

## 상품 추가·수정 방법

`data/products.json`만 고치면 됩니다. 저장 후 커밋·푸시하면 1~2분 안에 사이트에 반영됩니다.

```json
{
  "code": "008",
  "title": "상품 이름",
  "category": "it",           // it | living | toy | car
  "summary": "한 줄 평 (30~45자 권장)",
  "price": "1~2만 원대",
  "image": "assets/img/products/008.jpg",  // 없으면 빈 문자열 (카테고리 아이콘으로 표시)
  "url": "https://link.coupang.com/a/xxxxx", // 쿠팡 파트너스 링크 (기본값·fallback)
  "channels": {                            // 채널별 쿠팡 파트너스 링크 (선택)
    "instagram": "https://link.coupang.com/a/igxxxxx",
    "threads": "https://link.coupang.com/a/thxxxxx",
    "tiktok": "https://link.coupang.com/a/ttxxxxx"
  },
  "tags": ["검색어", "키워드"],
  "emoji": "🔌",              // 이미지 없을 때 카드에 쓸 아이콘 (선택)
  "priceValue": 15900,       // 확인된 가격(원, 숫자) — Product/Offer 구조화 데이터의 price (선택이지만 모든 상품에 넣기)
  "faq": [                    // 상품별 실무 FAQ 2~3문 — 본문 FAQ 섹션과 FAQPage JSON-LD로 그대로 출력 (선택)
    { "q": "용량은 얼마인가요?", "a": "350ml입니다." }
  ]
}
```

최상위 `data.popular`에는 첫 화면 추천 카드의 **인기 상품 2개** 코드를 넣습니다(현재 `["017", "012"]`).
첫 화면 추천 카드의 큰 카드는 **코드가 가장 큰 상품(최신 상품)** 이 자동으로 들어가므로, 새 상품을 추가해 `build_seo.py`를 돌리면 자동으로 새 상품이 메인 카드가 됩니다.
`priceValue`·`faq`가 없는 상품도 페이지는 만들어지지만 해당 구조화 데이터 항목만 빠집니다.


### 상품을 추가할 때
1. `products` 배열에 새 항목을 추가합니다. 예시(`sample`) 상품은 모두 지웠고 지금은 `001` 카누들 셰이프 이스케이프 한 개만 있습니다.
2. `code`는 `002`, `003`처럼 이어서 붙이고, 그 카테고리의 첫 상품이면 카테고리 칩이 자동으로 다시 나타납니다.
3. 잠시 화면에서 빼두고 싶은 상품은 항목을 지우지 않고 `"hidden": true`를 붙이면 됩니다. (개수·카테고리에 잡히지 않고 표시되지 않음)
4. `"updated": "2026-12-01"` 날짜를 갱신합니다.
5. `python3 scripts/build_seo.py`로 검색용 정적 페이지·사이트맵을 다시 만듭니다.
6. `git add -A && git commit -m "상품 추가" && git push` (main 브랜치 → GitHub Pages 자동 배포)

`url`이 빈 상품은 클릭하면 "링크 준비 중" 안내만 뜨고, 외부로 나가지 않습니다.

## 채널별 쿠팡 링크 (채널 아이디)

방문자가 어느 SNS에서 왔는지에 따라 **다른 쿠팡 파트너스 링크**로 보내, 쿠팡 파트너스 리포트의
**채널 ID별 실적**에서 인스타·스레드·틱톡 수익이 따로 잡히게 하는 구조입니다.

- 쿠팡 파트너스 → 마이 페이지 → **채널 아이디 관리**에서 채널 ID를 만듭니다. (계정당 10개까지, 영문·숫자 8~20자)
  현재 사용 중: `instagram01` · `threads01` · `tiktok01` (2026-12-17 생성)
- 그 채널 ID를 고른 상태에서 **간편 링크 만들기**로 상품 URL의 단축 링크를 발급합니다. 채널마다 단축 링크가 따로 나옵니다.
- 발급한 링크를 `products.json`의 `channels`에 넣습니다. (리다이렉트 주소의 `subid=` 값이 채널 ID입니다 — `curl -I` 로 확인 가능)
- `app.js`의 `channelFromUrl()` 규칙: `utm_source` → `ref` → `src` → `source` 순서로 읽고
  `instagram`(insta·ig) / `threads`(th) / `tiktok`(tt) 로 정규화합니다.
  해당 채널 링크가 없으면 `url`(기본값)로 연결되므로, 채널 링크를 아직 발급하지 않은 상품도 그대로 동작합니다.
- **파트너스 링크 생성이 제한된 상품**(법적·판매자 요청)은 채널 링크를 만들 수 없어 기본 `url`로 남겨 둡니다.
  (2026-12-17 기준 005번·006번이 여기 해당)

## 유입·클릭 추적 (GoatCounter)

방문 통계는 [GoatCounter](https://honeytem.goatcounter.com/)에서 봅니다(무료, 쿠키 없음).
`index.html`의 `data-goatcounter` 스크립트가 페이지뷰를 보내고, `app.js`가 상품 클릭과 딥링크 방문을 이벤트로 남깁니다.

- 페이지뷰 경로: 항상 `/` (예: `?q=001` 같은 쿼리는 경로에 섞이지 않음)
- 상품 클릭 이벤트: `click-001` (제목 `상품클릭 001 상품명`)
- 딥링크 방문 이벤트: `view-001` (`?q=001`로 들어온 방문)
- 유입 채널: `utm_source`(`ref`/`src`/`source`도 동일) 값이 "Referrers"에 캠페인 출처로 잡히고, `utm_campaign`을 넣으면 "Campaigns"에 따로 묶입니다. 인스타·틱톡 인앱 브라우저는 Referer를 안 보내므로 꼬리표를 꼭 붙입니다.

### SNS에 링크를 달 때 (복사해서 쓰기)

| 채널 | 링크 |
| --- | --- |
| 인스타 릴스 | `https://honeytem.github.io/?q=001&utm_source=instagram&utm_campaign=reels001` |
| 인스타 스토리 | `https://honeytem.github.io/?q=001&utm_source=instagram&utm_campaign=story001` |
| 스레드 | `https://honeytem.github.io/?q=001&utm_source=threads&utm_campaign=threads001` |
| 틱톡 | `https://honeytem.github.io/?q=001&utm_source=tiktok&utm_campaign=tiktok001` |
| 인스타 프로필 | `https://honeytem.github.io/?ref=instagram` |
| 스레드 프로필 | `https://honeytem.github.io/?ref=threads` |
| 틱톡 프로필 | `https://honeytem.github.io/?ref=tiktok` |

- `q=번호`는 필수는 아니지만 넣어 두면 그 상품으로 바로 열리고 `view-번호`로 남습니다.
- 상품이 002면 `q=002`, 캠페인 이름은 `reels002`처럼 번호만 바꿉니다.
- `utm_campaign` 없이 `?q=001&ref=threads`처럼 짧게 써도 출처는 잡힙니다(캠페인 묶음만 빠짐).
- **프로필 링크는 채널마다 다르게** 둡니다. 세 채널의 프로필 링크가 같으면 프로필로 들어온 방문은 어느 채널인지 알 수 없습니다
  (2026-12-16 002번 구매가 이 경우였습니다). 각 채널 프로필의 링크 칸에 위 표의 해당 줄을 넣어 두세요.

## 검색 노출 (SEO) — 상품별 정적 페이지

검색 로봇(네이버 Yeti 등)이 자바스크립트 없이도 `꿀템공략 017` 같은 번호·상품명·설명을 읽을 수 있도록 정적 파일을 둡니다. 모두 `data/products.json`에서 자동 생성됩니다.

- `p/{번호}/index.html` — 상품별 정적 상세 페이지 (제목 `꿀템공략 017 - 상품명 | 꿀템공략`, 설명·OG·canonical, 쿠팡 링크·메인 `?q=017` 링크, 본문 FAQ 섹션)
- `sitemap.xml` — 메인 `/` + 모든 `p/{번호}/` URL
- `robots.txt` — `Allow: /` + `Sitemap: https://honeytem.github.io/sitemap.xml`
- `llms.txt` — AI 챗봇·검색용 사이트 요약(사이트 정보 + 001~020 상품 코드·이름·카테고리·가격대·요약·상세/쿠팡 링크, https://llmstxt.org 형식)
- `index.html`의 `<!-- SEO:QUICK:START -->` ~ `<!-- SEO:QUICK:END -->` — 첫 화면 추천 카드(최신 상품 1개 + 인기 상품 2개, 카드 전체가 쿠팡 단축 링크로 가는 앵커). JS가 채널 꼬리표(`?ref=instagram` 등)에 맞게 링크를 바꿉니다.
- `index.html`의 `<head>` `<!-- SEO:MAINLD:START -->` ~ `<!-- SEO:MAINLD:END -->` — 메인 JSON-LD(`WebSite` + `Organization`(sameAs 인스타·스레드·틱톡) + `ItemList` 17개)
- `index.html`의 `<noscript>` 안(`<!-- SEO:LIST:START -->` ~ `<!-- SEO:LIST:END -->`) — 전체 상품 목록 요약. JS가 켜진 브라우저에서는 보이지 않고 기존 검색·UTM 분기·GoatCounter 추적에 영향이 없습니다.

**구조화 데이터(GEO)**
- 상세 페이지: `BreadcrumbList` + `Product`(name·sku·category·description·image·url + `offers`: `url`=쿠팡 단축 URL, `price`=priceValue, `priceCurrency`=KRW) + `FAQPage`(상품별 faq 3문, 본문 FAQ와 같은 내용)
- 메인 페이지: `WebSite` + `Organization`(sameAs 3채널) + `ItemList`(전체 상품)
- 확인된 데이터만 씁니다. 평점·리뷰 수(`aggregateRating`)나 없는 스펙은 지어내지 않습니다.

**상품을 추가·수정한 뒤에는** 저장소 루트에서 아래를 실행하고 결과(`p/`, `sitemap.xml`, `robots.txt`, `index.html`)를 `data/products.json`과 함께 커밋·푸시합니다.

```bash
python3 scripts/build_seo.py          # 정적 페이지·사이트맵·llms.txt·noscript 목록·추천 카드·JSON-LD 다시 생성
python3 scripts/build_seo.py --check  # 갱신이 필요한 파일만 확인 (최신이면 종료코드 0)
```

- `hidden: true`로 뺀·삭제한 상품의 `p/{번호}/` 폴더는 스크립트가 정리합니다(이 스크립트가 만든 페이지에 한함).
- 상품 페이지 주소는 `https://honeytem.github.io/p/017/` 이고, 메인의 `https://honeytem.github.io/?q=017`도 그대로 동작합니다.
- **네이버 검색 노출**은 [네이버 서치어드바이저](https://searchadvisor.naver.com)에 `https://honeytem.github.io`를 등록하고 `sitemap.xml`을 제출해야 시작됩니다. 소유확인용 HTML 파일(`naver*.html`)을 사이트 루트에 올리거나, `<meta name="naver-site-verification" content="...">` 메타태그를 `index.html` `<head>`에 넣는 방식입니다.

## 구성

```
index.html            페이지 마크업 (헤더·첫 화면 추천 카드·검색·목록·하단 고지, SEO 마커)
assets/css/style.css  디자인 (딥네이비 + 허니골드, 모바일 우선)
assets/js/app.js      검색·필터·렌더 로직, 추천 카드 채널 링크 분기
assets/img/           프로필·파비콘·공유 썸네일
data/products.json    상품 데이터 (여기만 수정)
p/{번호}/index.html   상품별 검색용 정적 페이지 (scripts/build_seo.py가 생성)
sitemap.xml           사이트맵 (scripts/build_seo.py가 생성)
robots.txt            검색 로봇 안내 (scripts/build_seo.py가 생성)
llms.txt              AI 챗봇·검색용 사이트 요약 (scripts/build_seo.py가 생성)
scripts/build_seo.py  정적 페이지·사이트맵·llms.txt 생성 스크립트
```

## 배포 상태

- 저장소: `honeytem/honeytem.github.io` (public, 조직 사이트)
- 호스팅: GitHub Pages — **Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / Folder: `/ (root)`**
  (Pickle의 GitHub 앱 토큰에는 Pages 설정 권한이 없어서, 이 설정만 사람이 한 번 켜 두면 이후로는 push만으로 자동 배포됩니다.)
- 배포 확인: https://honeytem.github.io/ (HTTP 200, 2026-12-01 조직 사이트로 이전)
- 통계: https://honeytem.goatcounter.com/ (2026-12-02 추적 연동)
- 쿠팡 파트너스 링크는 `data/products.json`의 `url`(기본)·`channels`(채널별)에 넣어 관리합니다. (계정 정보는 저장소에 적지 않습니다)

## 수정 후 캐시 주의

`index.html`에서 CSS·JS를 불러올 때 `?v=20261202b` 같은 버전을 붙여 두었습니다. `style.css`나 `app.js`를 고치면 이 숫자를 한 글자 올려 주세요(예: `20261202c`). 그러지 않으면 방문자 브라우저가 예전 파일을 계속 쓸 수 있습니다. `products.json`은 캐시를 쓰지 않으므로 상품만 고칠 때는 그대로 두면 됩니다.
