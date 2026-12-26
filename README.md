# SeoulFinds — `yousc0412-lgtm.github.io`

**K-Beauty · Buy It For Life · Tech & Everyday** 를 다루는 영문 아마존 어소시에이트 허브 사이트입니다.

- 라이브 주소: <https://yousc0412-lgtm.github.io/>
- 저장소: <https://github.com/yousc0412-lgtm/yousc0412-lgtm.github.io>
- 정적 사이트(HTML + CSS + JS, 빌드 도구 불필요) — GitHub Pages 가 `main` 브랜치 루트에서 그대로 서빙합니다 (`.nojekyll` 포함).
- 문의 메일: `yousc0412@gmail.com`

---

## 1. 아마존 태그 바꾸기 — `assets/js/config.js` 한 곳만

```js
// assets/js/config.js
window.SEULFIND_CONFIG = {
  AMAZON_TAG: "seungchul20-20",   // ← 이 값만 바꾸면 사이트 전체 링크에 자동 반영
  AMAZON_DOMAIN: "www.amazon.com",
  ...
};
```

- 글 안의 아마존 링크는 `data-amazon="검색어"` 속성으로만 적혀 있습니다.
  ```html
  <a class="btn" data-amazon="Lodge 10.25 inch pre-seasoned cast iron skillet">Check price on Amazon</a>
  ```
- 페이지가 열리면 `assets/js/affiliate.js` 가 모든 링크를
  `https://www.amazon.com/s?k=<검색어>&tag=<AMAZON_TAG>` 로 완성합니다. (검색 링크 방식)
- 나중에 상품 직링크(ASIN)로 바꾸고 싶으면 `data-amazon` 대신 `data-amazon-asin="B0XXXXXXXX"` 를 쓰면
  `https://www.amazon.com/dp/B0XXXXXXXX?tag=<AMAZON_TAG>` 가 됩니다.
- `AMAZON_TAG` 를 `""` 로 비우면 태그 없는 클린 링크로 동작합니다.
- Amazon 어소시에이트에서 **Tracking ID 변경/재발급**이 되면 `config.js` 한 줄만 고치고 커밋하면 끝입니다.

## 2. 폴더 구조

```
index.html                 홈 (카테고리 필터: All / K-Beauty / Buy It For Life / Tech & Everyday)
articles/<slug>.html       글 10편
about.html                 About (편집 원칙)
contact.html               Contact
privacy.html               Privacy Policy
affiliate-disclosure.html  Affiliate Disclosure (FTC)
404.html                   GitHub Pages 404
feed.xml                   RSS 피드
sitemap.xml / robots.txt   검색엔진용
assets/css/style.css       스타일 (Fraunces + Inter, 라이트 테마, 반응형)
assets/js/config.js        ★ AMAZON_TAG 설정
assets/js/affiliate.js     아마존 링크 빌더
assets/js/site.js          모바일 메뉴 · 카테고리 필터 · 읽기 진행바
assets/img/og/*.jpg        1200×630 Open Graph / 카드 이미지
assets/img/pins/*.jpg      1000×1500 Pinterest 핀 이미지
assets/img/favicon-*.png   아이콘
tools/                     사이트 생성기 (재빌드할 때만 사용)
  build.py                 HTML · sitemap · feed 생성
  covers.py                OG·핀·아이콘 이미지 생성 (Pillow)
  articles.json            글 메타데이터
  content/<slug>.html      글 본문 (HTML 조각)
  pages/<name>.html        정적 페이지 본문 (HTML 조각)
  fonts/                   커버 이미지용 Fraunces / Inter TTF
```

## 3. 글 추가 · 수정 방법

1. `tools/content/<slug>.html` 에 본문(HTML)을 씁니다.
   - `<h2 id="...">제목</h2>` 마다 목차(TOC)와 FAQ 스키마가 자동으로 만들어집니다.
   - 아마존 CTA: `<a class="btn" data-amazon="검색어">Check price on Amazon</a>`
   - 상품 카드(.product), 장단점(.proscons), 표(.table-wrap > .compare), FAQ(.faq details/summary > .faq-a) 클래스 사용.
2. `tools/articles.json` 에 메타데이터를 추가합니다.
   - `category`: `k-beauty` | `buy-it-for-life` | `tech-everyday`
   - `cover`: 커버 이미지 배경색/글자색/강조색, 번호, 카테고리 라벨, 헤드라인
3. 저장소 루트에서 재빌드:
   ```bash
   python3 tools/build.py      # HTML + sitemap.xml + feed.xml + robots.txt
   python3 tools/covers.py     # OG / Pinterest 이미지 + 아이콘 (필요: pip install pillow)
   ```
4. `git add -A && git commit -m "..." && git push` → GitHub Pages 자동 반영 (보통 1~2분).

## 4. 약관 · 고지 (이미 반영됨)

- 푸터 · 각 글 상단 disclosure 박스 · 상품 CTA 옆 · 사이드바 · Affiliate Disclosure 페이지에
  **“As an Amazon Associate, I earn from qualifying purchases.”** 문구가 들어 있습니다.
- Amazon Associates Program 고지, 가격·재고 면책(“Prices and availability are accurate as of the date/time indicated and are subject to change…”), Amazon 상표 고지 포함.
- 모든 아마존 링크는 `rel="sponsored nofollow noopener"` + 새 탭(`target="_blank"`).
- 가격은 2026-12-26 기준 Amazon US 가격으로 표기되어 있고, 변동 가능성을 글마다 명시합니다.

## 5. SEO · 배포 체크리스트 (적용된 것)

- `<link rel="canonical">`, meta description, Open Graph(이미지 1200×630, `article:*` 메타), Twitter 카드, Pinterest `data-pin-media`(핀 이미지 1000×1500).
- JSON-LD: WebSite / Organization / ItemList(홈), Article + BreadcrumbList + FAQPage(글), AboutPage / ContactPage / WebPage.
- `sitemap.xml` (글별 `image:image` 포함), `robots.txt`, `feed.xml`.
- GitHub Pages 설정: **Settings → Pages → Deploy from a branch → main / (root)**.
- 검색엔진 등록 후 확인: Google Search Console · Bing Webmaster Tools 에 `sitemap.xml` 제출, Pinterest 계정에 사이트 인증.

## 6. 주의

- 글의 가격·수치는 2026-12-26 기준으로 확인한 스냅샷입니다. 시간이 지나면 최신 가격으로 갱신하세요.
- 의학·피부과학 내용은 “research, not medical advice” 로 명시되어 있습니다. 의료 주장을 새로 넣지 마세요.
- 이 사이트는 브랜드와 제휴 관계가 없고, 유료 기고·링크 삽입을 받지 않는다고 About/Contact 에 명시되어 있습니다.
