# 끗한의원(홍대) 마케팅 작업 저장소

마케팅 담당(이경세 마케팅 연구소)이 끗한의원 홍대점을 위해 돌리는 세 갈래 작업이 한 폴더에 있다. 대화는 한국어로.

**git**: 원격 https://github.com/musicman0519-a11y/kkeut-hongdae-blog (비공개, `main` 하나). `.gitignore` 는 허용 목록 방식이라 `captures/`·`data/kkeut/`·루트 xlsx·pdf·gif 는 자동으로 빠진다. 커밋 전 `python -X utf8 -I scripts/repo_check.py`(환자·매출·캡처·토큰 검사) 통과가 필수. 커밋·푸시는 사용자가 요청할 때만, 메시지는 한국어 + Co-Authored-By. 도메인은 `https://hongdaekkeutclinic.com`(2026-11-05 구매, 기준 주소; 바꿀 때는 `scripts/set_domain.py <url>` → new_column → build → baseline). 호스팅은 Vercel(Root Directory `kkeut_seo_site`, 빌드 없음) — 연결 절차는 `docs/specs/domain-connect.md`.

| 갈래 | 코드 | 데이터·산출물 |
|---|---|---|
| SEO 사이트 (hongdaekkeutclinic.com) | `kkeut_seo_site/` (정적 HTML 21쪽, 배포되는 유일한 폴더), `kkeut_admin.html`(칼럼 발행 어드민, 루트), `scripts/magazine/build.py`(매거진 목록 생성) | `kkeut_seo_site/assets/`, `data/magazine/posts.json`(글 목록 원본) |
| 의료광고 월간 모니터링(경쟁 의원 27곳) | `scripts/admon/` | `data/admon/`, `captures/<YYYY-MM>/`, 루트의 `의료광고_병원별분석_*.xlsx` |
| 끗한의원 월간 마케팅 분석표 | `scripts/kkeut/` | `data/kkeut/<월>/`(환자 정보, 공유 금지), 루트의 `끗한의원_마케팅분석표_*.xlsx` |
| 피부 진료 Q&A (AEO) | `scripts/faq/` (`extract.py` 원고 1회 추출 → `build.py` 생성) | `aeo/`(외부 작성 원고·리서치), `data/faq/faq.json`(게시 여부·채운 문장), `kkeut_seo_site/faq.html`, 원장 확인 목록 `docs/marketing/faq-clinic-inputs.md` |
| 본사이트 시술 메뉴 동기화(카테고리 15·시술 99) | `scripts/mainsite/` (`pull.py` 수집 → `build.py` 생성) | `data/mainsite/products.json`·`slugs.csv`·`page-map.csv`, `kkeut_seo_site/treatments.html`·`t-*.html`(noindex)·`assets/treatments/` |

명세는 `docs/specs/<기능>.md`, 작업 계획은 `docs/plans/<기능>.md` (/spec → /plan → /build 한 조각씩, 조각마다 보고하고 "계속" 을 기다린다). 루트의 PDF·md 는 의료광고법 자료.

## 사이트 (kkeut_seo_site/)
- 빌드 없음. Tailwind 는 **정적 CSS**(`assets/tailwind.css`, 2026-11-05 CDN 에서 전환): 색·글꼴 토큰은 `scripts/theme/tailwind.config.js`, 새 클래스를 쓰는 마크업을 추가했으면 `node scripts/theme/tailwind_extract.js` 로 재생성(Play CDN 을 헤드리스 크롬에서 돌려 21쪽+초안+어드민 템플릿의 클래스 합집합을 뽑음, 22KB). 재생성을 빠뜨리면 그 클래스만 스타일이 없다. Pretendard, Iconify 는 CDN. 공통 블록 원본은 `scripts/theme/{head,header,footer,floating}.html` 이고 21쪽에 같은 바이트로 들어가 있다. 블록을 고치면 **이 순서로**: `python -X utf8 -I scripts/apply_theme.py`(index 포함 16쪽 치환 + 옛 색 매핑, 드롭다운을 먼저 채움, 멱등, `--check`) → `scripts/magazine/build.py`(허브 5쪽을 columns.html 로 재생성) → `scripts/sync_admin_template.py`(어드민 buildPage 동기화) → `check_theme.py check` → `baseline`. 공통 스타일은 `kkeut_seo_site/assets/site.css`.
- 로고: 원본 .ai(바탕 화면 `01_클라이언트/끗한의원/끗_LOGO_원본.ai`, 세로형 심볼+한글만)에서 뽑은 벡터 `assets/logo-mark.svg`(심볼 769B)·`logo-kr.svg`(끗 한의원)·`logo-vertical.svg`. 헤더는 심볼 + Marcellus "KKEUT CLINIC"(HTML 텍스트) + 한글 SVG, 푸터는 심볼 + 한글. 옛 `logo.png`(440×84, 흐림)는 더 이상 참조하지 않는다.
- 공유 미리보기: `assets/og-image.png`(1200×630 로고). 페이지·어드민 템플릿의 og:image 는 `python -X utf8 -I scripts/theme/og_image.py` 가 넣는다(멱등). 카카오톡은 캐시가 남으므로 바꾸면 developers.kakao.com/tool/clear/og 로 초기화.
- 임시 미리보기는 `kkeut_seo_site/_preview-*.html`(색 후보 비교 등, .gitignore 로 제외). 끝나면 지운다.
- 배너 사진 교체: `python -X utf8 -I scripts/theme/banner_photo.py <사진> --slot hero|find [--focus "68% center"]` → `assets/home/{hero,find}.webp/.jpg`(+hero-m.webp 모바일) 생성과 index.html 의 `<picture data-slot>` 교체까지 한 번에(멱등). 원본은 `drafts/photos/` 에 보관. 첫 화면 시술 카드의 안티에이징센터·흉터재생센터 사진은 11/28 실사 `assets/home/card-*.webp`(4:3, 800px; 2026-12-12 스톡 kkeut-left/right.jpg 삭제).
- 색 토큰: rose `#E0507A`(강조) · pink · blush · pinksoft(배경) · ink `#181818`(글자) · kakao · naver. 첫 화면 시술·이벤트 카드 머리는 pinksoft(강조 칸만 rose), 떠 있는 버튼·예약 버튼은 흰 바탕+선에 rose 포인트 하나(사용자 결정 2026-11-05: 원색·검정은 결에 안 맞음). 글꼴: 본문 Pretendard, h1·h2 는 site.css 전역으로 Gowun Batang, 영문 장식은 `font-display`(Marcellus). 옛 클래스(`brandorange`, `card*`, `kpink*`)는 쓰지 않는다.
- 줄바꿈: 21쪽 전부 LF(기준선 확인). 스크립트로 고칠 때는 바이너리로 읽어 파일별 줄바꿈을 보존한다.
- 로컬 확인: `kkeut_seo_site/` 에서 `python -X utf8 -m http.server 8787 --bind 127.0.0.1` 을 백그라운드로 띄우고, 브라우저는 PowerShell `Start-Process "http://127.0.0.1:8787/index.html"` 로 연다. 새 세션이면 서버가 죽어 있으니 먼저 응답을 확인한다.
- 검증 도구(프로젝트 루트에서):
  - `python -X utf8 -I scripts/check_theme.py check` — 전 쪽 title·description·canonical·JSON-LD·내부 href·줄바꿈 불변, 공통 블록 md5 일치, 옛 색 클래스 0개, sitemap·robots 불변. 기준선은 `data/theme-baseline.json`(`baseline` 모드로 재저장).
  - `node scripts/theme/shot.js <url> <out.png> [폭=1280] [mobile=0|1] [fullPage=0|1]` — CDP 에뮬레이션 스크린샷 + 가로 넘침 요소 수 + 로드된 글꼴. 모바일은 반드시 이것으로(헤드리스 `--window-size` 는 가짜 넘침).
  - `node scripts/theme/metrics.js <url> [폭=390] [mobile=1]` — 4G·CPU 4배 느리게 해서 LCP·CLS·요청·KB. `npx lighthouse` 는 권한에 막혀 못 쓰므로 이것으로 전후 비교.
- 어드민 `kkeut_admin.html` 은 칼럼 템플릿(head·헤더·푸터)을 문자열로 품고 있다. `scripts/sync_admin_template.py` 가 buildPage 를 theme 블록과 같게 맞춘다(멱등). 칼럼 본문 스타일 `.post-body` 는 site.css 에 있다.
- **매거진 구조**: 글 목록의 원본은 `data/magazine/posts.json` 하나(카테고리 5 · 고민 태그 8 · 시술 태그 = 시술 파일명 · 글 목록). `python -X utf8 -I scripts/magazine/build.py` 가 HTML 안의 `<!-- mg:이름 --> … <!-- /mg:이름 -->` 영역만 다시 쓴다(columns.html=매거진 홈, 허브 `magazine-*.html` 5쪽은 columns.html 을 템플릿으로 통째 생성, index 표지, 시술 11쪽 관련 칼럼, 칼럼의 메타·하단 원장 카드(`mg:author`, posts.json `author_line`)·다음 글, sitemap, header.html 드롭다운). 매거진 홈 제목 아래 병원 사진 띠(`#mg-intro`)는 2026-12-12 사용자 요청으로 삭제. `--check` 는 바뀔 파일만 보고. 마커 밖은 손으로, 마커 안은 절대 손으로 고치지 않는다. 생성 마크업에는 브랜드 색 클래스를 쓰지 않는다. 글 0편 카테고리는 자동으로 noindex·숨김. 새 글 절차와 분류 기준은 `docs/magazine-editorial.md`(어드민 → posts.json 에 항목 붙임 → build.py → check_theme baseline).
- **매거진 사진**: 배정은 `docs/marketing/photo-assign-20.md` + `drafts/photos/assign-20.csv`(글별)·`common.csv`(공통 띠·원장) → `python -X utf8 -I scripts/photo/webp.py <csv> [slug]` 가 `assets/magazine/<slug>/` 에 WebP(대표 16:9+og.jpg, 본문, 모바일)를 만든다. 원본·블러본(`drafts/photos/*/raw|processed/`)은 git 제외, 여성 모델 얼굴·모니터는 `scripts/photo/anonymize.py` 블러본을 자동 선택. 사진 규칙(환자라 쓰지 않기, 전후·후기 금지)은 `docs/marketing/photo-guide.md`.
- **감수 전 초안**은 `drafts/magazine/`(배포 안 됨): `src/<slug>.md` → `python -X utf8 -I scripts/magazine/new_column.py` → `column-*.html` + `entries.json`. `scripts/magazine/lint.py` 로 의료광고 금지 표현 검사(0건이어야 함). 감수된 글만 `build.py --publish <slug>` 로 사이트에 넣는다(`--unpublish` 로 되돌림). 원장 명의 의료 정보라 감수 전에는 올리지 않는다.
- **AI 검색 장치(AEO)**: `python -X utf8 -I scripts/seo/aeo.py`(멱등, `--check`) 가 `robots.txt`(AI 크롤러 명시 허용)·`llms.txt`(사이트 요약: 기본 정보·시술·Q&A·칼럼)·첫 화면/소개/시술 11쪽의 `<!-- aeo:ld -->` JSON-LD(한의원·주소·진료시간·대표·공식 채널)를 만든다. 칼럼·Q&A 를 발행하거나 title/description·진료시간을 바꾼 뒤 다시 돌리고 `check_theme baseline`. 넣는 사실은 화면에 적힌 것만(가격·학력·"피부과" 진료과목 표기 금지). 2026-12-13 연오재한의원 사이트 비교에서 나온 조치.
- 지켜야 할 것: 페이지별 SEO 메타·JSON-LD·본문 문구는 디자인 작업에서 건드리지 않는다. 의료광고 규제상 후기(치료경험담)·전후 사진·"최고" 류 문구를 넣지 않는다. 본사이트(www) 문구·사진을 그대로 복사하지 않는다.

## 본사이트 시술 메뉴 동기화 (scripts/mainsite/)
- 절차는 `scripts/mainsite/README.md`(매달 `pull.py --check` → 바뀌면 `pull.py` → `build.py` → tailwind_extract → check_theme baseline). 결정 기록은 `docs/specs/treatment-menu-sync.md`.
- 시술 상세 `t-*.html` 99쪽은 본사이트와 같은 글이라 **noindex**, `treatments.html` 만 색인. 가격은 본사이트 기준이고 페이지에 동기화 날짜가 찍힌다. 담기는 본사이트 상세 URL 로.
- 마커: 시술 11쪽 `<!-- ts:cards -->`(그 쪽에 매핑된 카테고리 상품 격자, `page-map.csv`), 헤더 "시술 안내" 는 `treatments.html` 링크 하나(2026-12-12 드롭다운 제거). 시술 11쪽은 빵부스러기·h1·한 문장 → `ts:cards` 격자(`#menu`) → 소개 글 `<article>` → 매거진 순(`scripts/mainsite/reorder_pages.py` 로 바꿈, 멱등). 마커 안은 손으로 고치지 않는다. 페이지 뼈대는 `jemo.html` 에서 떼어 쓰므로 테마 변경 뒤에는 `build.py` 재실행.

## 피부 Q&A (scripts/faq/)
- `faq.html` 하나에 문항을 접힘(`<details>`)으로 싣고 FAQPage JSON-LD 를 함께 만든다. 원본은 `data/faq/faq.json`, 생성은 `python -X utf8 -I scripts/faq/build.py`(내용이 같으면 검토일 유지). 뼈대는 `scripts/mainsite/build.py` 의 skeleton() 이라 테마 블록을 바꾼 뒤에는 이것도 다시 돌린다.
- 2026-12-12 1차 20문항 게시. 아토피·지루성·두드러기·건선 10문항은 홍대점 진료 여부를 원장이 확인할 때까지 `publish: false`. 〔원내 입력〕 은 본문에 넣지 않고 원장 답을 `fill` 에 문장으로 넣는다. 검수 한의사 이름(`reviewed_by`)은 원장 검수 뒤에만.
- 원고 문장·수치는 그대로 둔다. 바꾸는 것은 디자인·링크뿐. 다른 병원 링크 금지(공공기관·대학병원만).

## 의료광고 모니터링 (scripts/admon/)
- 매달 절차는 `scripts/admon/README.md` 순서대로. 추출 JSON 스키마는 `docs/admon-extract-schema.md`.
- 봇 차단 사이트는 우회하지 않고 `captures/<월>/blocked.csv` 로만 전달한다. 폐업·제외 사유는 `data/admon/clinics.csv` 의 포함=N 행.
- 판정(위반 소지·심각도)은 `data/admon/rules.csv` 기반 **[초안]** 이며 "일괄 신고용 아님". 엑셀·문서에 그 표시를 유지한다.

## 마케팅 분석표 (scripts/kkeut/)
- 절차는 `scripts/kkeut/README.md`. 환자 이름·번호는 `sales_load.py` 에서 해시하고, `data/kkeut/` 와 원자료는 밖으로 내보내지 않는다.
- 플랫폼명은 여신티켓(강남언니 아님). 매출은 회계 순매출(주지표)과 세무 순 수납 두 기준을 함께 둔다.
- LibreOffice 가 없어 수식 재계산은 못 한다. 검산은 `expected-<월>.csv` 와 손으로.

## 환경
- Windows 10, PowerShell 5.1 + Git Bash. 파이썬은 `python -X utf8 -I`, 노드는 내장 fetch·WebSocket 사용(외부 패키지 없음). Chrome 은 `C:\Program Files\Google\Chrome\Application\chrome.exe`.
- 브라우저 도구가 없으므로 화면 확인은 스크린샷 파일을 읽거나 사용자에게 브라우저를 열어 준다.
