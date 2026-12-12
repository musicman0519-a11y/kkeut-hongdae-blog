# 본사이트 시술 메뉴 동기화 (scripts/mainsite/)

본사이트 `https://www.kkeutclinic-hongdae.co.kr` 의 시술메뉴/이벤트(/clinicPrice, 카테고리 15개 · 시술 99개)를 우리 사이트에 같은 구조·썸네일·내용으로 넣는다. 명세·결정은 `docs/specs/treatment-menu-sync.md`.

## 파일
| 파일 | 역할 |
|---|---|
| `pull.py` | 본사이트 목록·상세 99쪽을 받아 `data/mainsite/products.json` 저장 + 이미지를 `kkeut_seo_site/assets/treatments/<slug>/` 에 WebP 로. 원본은 `data/mainsite/cache/`(git 제외). `--check` 는 비교만 |
| `build.py` | products.json → `treatments.html`(메뉴) + `t-<slug>.html` 99쪽(noindex) + 시술 11쪽의 `<!-- ts:cards -->` 격자 (`page-map.csv` 의 `label` 열은 빵부스러기·메뉴 링크의 우리 이름) 드롭다운. `--check` 는 바뀔 파일만 보고 |
| `data/mainsite/slugs.csv` | 상품 id → URL slug 고정표. 처음 생성 뒤 유지(손으로 고쳐도 됨, 고치면 build 가 옛 쪽을 지우고 새로 만든다) |
| `data/mainsite/page-map.csv` | 시술 11쪽 ↔ 본사이트 카테고리 매핑(한 쪽에 여러 카테고리 가능). 상세 쪽의 매거진 칸도 이 표로 11쪽 하나를 골라 그 시술의 글을 보여 준다 |

## 매달(이벤트가 바뀔 때) 절차 — 10분
1. `python -X utf8 -I scripts/mainsite/pull.py --check` → "변화 없음"이면 끝.
2. 바뀌었으면 `python -X utf8 -I scripts/mainsite/pull.py` (상세 99쪽 + 새 이미지만 내려받음, 2~5분)
3. `python -X utf8 -I scripts/mainsite/build.py` → 새 클래스가 생겼으면 `node scripts/theme/tailwind_extract.js` → (헤더·푸터 블록을 고쳤을 때만: `apply_theme.py` → `scripts/magazine/build.py`(허브 5쪽) → `scripts/sync_admin_template.py`
4. 새 Tailwind 클래스가 생겼을 수 있으니 `node scripts/theme/tailwind_extract.js` → `python -X utf8 -I scripts/check_theme.py check`(새 쪽·href 변화는 정상) → `baseline`
5. `python -X utf8 -I scripts/repo_check.py` → 커밋 → 사용자 "git push origin main"

## 규칙
- 공개 페이지만 1초 간격으로 읽는다. `/api` 는 robots.txt 가 막고 있으니 쓰지 않는다.
- 상세 99쪽은 `noindex`(본사이트와 같은 글이라 검색 중복 방지, 사용자 결정 2026-12-12). 검색은 기존 시술 11쪽과 매거진이 맡는다. `treatments.html` 만 색인·sitemap.
- 가격은 본사이트 기준. 페이지마다 "동기화 날짜"를 적고, 담기는 본사이트 상세 URL 로 보낸다(정적 사이트라 장바구니 없음).
- 환자·후기·전후 사진은 가져오지 않는다. 상세 이미지에 들어 있으면 `pull.py` 결과를 보고 그 장을 빼는 규칙을 추가한다.
- 생성 마크업에 브랜드 색 클래스(rose 등)를 쓰지 않는다. 페이지 뼈대(공통 head·헤더·푸터·플로팅)는 `jemo.html` 에서 떼어 쓰므로 테마를 바꾸면 apply_theme 뒤에 build.py 를 다시 돌린다.
