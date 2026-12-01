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
  "url": "https://link.coupang.com/a/xxxxx", // 쿠팡 파트너스 링크
  "tags": ["검색어", "키워드"],
  "emoji": "🔌"               // 이미지 없을 때 카드에 쓸 아이콘 (선택)
}
```

### 상품을 추가할 때
1. `products` 배열에 새 항목을 추가합니다. 예시(`sample`) 상품은 모두 지웠고 지금은 `001` 카누들 셰이프 이스케이프 한 개만 있습니다.
2. `code`는 `002`, `003`처럼 이어서 붙이고, 그 카테고리의 첫 상품이면 카테고리 칩이 자동으로 다시 나타납니다.
3. 잠시 화면에서 빼두고 싶은 상품은 항목을 지우지 않고 `"hidden": true`를 붙이면 됩니다. (개수·카테고리에 잡히지 않고 표시되지 않음)
4. `"updated": "2026-12-01"` 날짜를 갱신합니다.
5. `git add -A && git commit -m "상품 추가" && git push` (main 브랜치 → GitHub Pages 자동 배포)

`url`이 빈 상품은 클릭하면 "링크 준비 중" 안내만 뜨고, 외부로 나가지 않습니다.

## 구성

```
index.html            페이지 마크업 (헤더·검색·목록·하단 고지)
assets/css/style.css  디자인 (딥네이비 + 허니골드, 모바일 우선)
assets/js/app.js      검색·필터·렌더 로직
data/products.json    상품 데이터 (여기만 수정)
assets/img/           프로필·파비콘·공유 썸네일
```

## 배포 상태

- 저장소: `honeytem/honeytem.github.io` (public, 조직 사이트)
- 호스팅: GitHub Pages — **Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / Folder: `/ (root)`**
  (Pickle의 GitHub 앱 토큰에는 Pages 설정 권한이 없어서, 이 설정만 사람이 한 번 켜 두면 이후로는 push만으로 자동 배포됩니다.)
- 배포 확인: https://honeytem.github.io/ (HTTP 200, 2026-12-01 조직 사이트로 이전)
- 쿠팡 파트너스 링크는 `data/products.json`의 `url`에 넣어 관리합니다. (계정 정보는 저장소에 적지 않습니다)

## 수정 후 캐시 주의

`index.html`에서 CSS·JS를 불러올 때 `?v=20261201e` 같은 버전을 붙여 두었습니다. `style.css`나 `app.js`를 고치면 이 숫자를 한 글자 올려 주세요(예: `20261201e`). 그러지 않으면 방문자 브라우저가 예전 파일을 계속 쓸 수 있습니다. `products.json`은 캐시를 쓰지 않으므로 상품만 고칠 때는 그대로 두면 됩니다.
