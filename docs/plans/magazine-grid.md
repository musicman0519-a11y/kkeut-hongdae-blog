# 매거진 목록 카드 격자 작업 계획   (명세: docs/specs/magazine-thumbnails.md 2절 "매거진 홈·허브 목록" 줄을 이 계획이 대체)

요청(2026-12-12): "매거진을 누르면 시술 메뉴 같은 레이아웃으로 나오면 좋겠다." 첫 화면 시술메뉴 카드(분홍 머리 + 영문 라벨 + 헤드라인 2줄 → 사진 → 제목 → 설명, 4열)를 매거진 홈 columns.html 과 허브 5쪽의 글 목록 `mg:list` 에 그대로 가져온다.

## 카드 한 장의 구성(시술메뉴 카드 ↔ 매거진 카드)
| 시술메뉴 카드 | 매거진 카드 | 출처 |
|---|---|---|
| 분홍 머리(bg-pinksoft, min-h 104px) | 같은 색·높이의 머리 | site.css `.mg-card-head`(#FDEEF3) — build.py 생성 마크업은 브랜드 색 클래스를 못 쓰므로 site.css 에 의미 클래스로 둔다(`.post-body blockquote` 가 같은 방식) |
| 영문 라벨 "Diet"(Marcellus, rose 테두리) | 카테고리 영문 "TREATMENT GUIDE" | posts.json categories `en`, site.css `.mg-card-label`(#E0507A) |
| 헤드라인 2줄 "요요 없는 체계적인…" | 글 제목(`line-clamp-2`, 높이 고정) | posts `title` |
| 4:3 사진 | 글 썸네일 `<slug>-01.webp` | posts `image`(결정 ① 비율) |
| 시술명 "다이어트" | (없음 — 제목이 머리에 있음) | |
| 설명 2~3줄 | 요약(`line-clamp-3`) + 고민 칩 + 날짜·카테고리 | posts `summary`·`concerns`·`date` |

격자는 시술메뉴와 같은 `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-7 gap-y-12`. 고민 칩 거르기(해시 `#tag=`)는 지금 JS 그대로 — `li[hidden]` 은 격자에서도 사라진다.

- [x] 1. `build.py` 의 `list_item` 을 카드 마크업으로 바꾸고(`thumb(p, w, eager)` 에 sizes·eager 인자 추가, 첫 줄 4장만 eager), site.css 에 `.mg-card-head`·`.mg-card-label` 을 넣고, columns.html 의 `<ul id="mg-list">`(마커 밖) 클래스를 `divide-y` → 격자로, `#mg-none`·`EMPTY_NOTE` 에 `col-span-full` 을 붙인다. `build.py` → `node scripts/theme/tailwind_extract.js`(line-clamp·col-span-full 등 새 클래스).
      파일: scripts/magazine/build.py, kkeut_seo_site/assets/site.css, kkeut_seo_site/columns.html, assets/tailwind.css / 확인: `shot.js columns.html 1280` 에서 카드 2장이 격자로 보이고 머리 색·라벨이 시술메뉴와 같음, `#tag=hair` 로 1장만 남고 `#tag=diet` 는 안내 문구가 전체 폭 / 의존: 없음
- [ ] 2. 매거진 홈 폭을 시술메뉴와 맞춘다: 바깥 컨테이너 `max-w-[860px] px-4` → `max-w-[1400px] px-4 sm:px-6 lg:px-10`, 제목 블록은 시술메뉴 머리(`border-b-2`, h1 28/32px)와 같은 모양 유지, 상단 병원 사진 띠 `#mg-intro` 는 결정 ② 대로 처리. 탭·칩은 그대로. `build.py` 로 허브 5쪽 재생성.
      파일: kkeut_seo_site/columns.html, magazine-*.html 5쪽 / 확인: `shot.js` 1280·390 두 장에서 가로 넘침 0, 허브 5쪽에 같은 격자(`build.py --check` 가 허브 5쪽만 보고 → 실행), 모바일은 1열 / 의존: 1
- [ ] 3. 측정과 기준선: `metrics.js columns.html`(1번 전에 먼저 한 번 찍어 둔다) 전후 비교 — 첫 줄 4장 eager 로 LCP 가 0.3s 넘게 나빠지면 첫 1장만 eager. `check_theme.py check` → `baseline`, `repo_check.py`.
      파일: data/theme-baseline.json / 확인: metrics 표 2줄(전·후), check·repo_check 통과 / 의존: 2
- [ ] 4. 문서: CLAUDE.md 매거진 구조 줄(목록이 카드 격자, site.css `.mg-card-*`), `docs/magazine-editorial.md`(글마다 `image` 가 있어야 카드에 사진이 들어감 — 없으면 빈 회색 칸), `docs/plans/magazine-thumbnails.md` 5번에서 "목록(list_item)" 부분을 "magazine-grid.md 로 대체" 로 표시, 명세 2절 표도 같은 한 줄.
      파일: CLAUDE.md, docs/magazine-editorial.md, docs/plans/magazine-thumbnails.md, docs/specs/magazine-thumbnails.md / 확인: 네 파일 diff 에 격자 언급 / 의존: 3
- [ ] 5. (선택) 시술 11쪽 하단 "<시술명> 매거진"(`frag_related`)도 같은 카드 조각으로 3열 격자 — 썸네일 계획 4번이 원래 "카드 격자" 였고, 1번에서 만든 카드를 `cols` 인자만 달리해 재사용. 사용자가 원할 때만.
      파일: scripts/magazine/build.py, 시술 11쪽 / 확인: jemo.html 스크린샷에 카드 2장 / 의존: 1

사용자 확인 지점: 1번 끝(카드 모양) → 2번 끝(폭·띠 처리된 전체 화면).

## 결정(2026-12-12, 사용자 "진행해줘" = 추천안 채택): ① 16:9 ② 띠 제거 ③ 강조 카드 없음

## 결정 선택지(기록용)
1. **사진 비율**: 썸네일은 16:9(1600×900) 한 장뿐이다. (a) 카드도 16:9 로 — 사진이 조금 납작하지만 자르지 않음(**추천**, 파일 추가 없음) / (b) 시술메뉴처럼 4:3 로 `object-cover` 크롭 — 좌우 25% 가 잘려 인물이 밀릴 수 있음 / (c) `webp.py` 에 4:3 변형 추가 — 22편×3장 파일 늘고 배정표의 focus 를 다시 봐야 함.
2. **상단 병원 사진 띠(`#mg-intro`)**: 사진 카드 격자 위에 사진 띠가 또 있으면 겹쳐 보인다. 뺀다(**추천**, 썸네일 명세 2절과 같음, 허브 5쪽 자동) / 유지.
3. **강조 카드**: 시술메뉴는 리프팅 1장만 rose 머리다. 매거진은 전부 분홍 머리로 통일(**추천**, 글 사이에 우열이 없고 의료광고상 특정 글 띄우기도 피함) / `featured: 1` 글 1장만 rose 머리.

## 위험 요소
- 지금 발행 글이 2편뿐이라 4열 격자의 첫 줄 절반이 비어 보인다. 완성 모습은 `publish-1-10.md` 진행 뒤(10편이면 2.5줄). 2편일 때 어색하면 2번에서 `lg:grid-cols-3` 으로 잠시 낮추는 선택지를 둔다.
- 글 제목이 긴 편(최대 30자 안팎)이라 머리 안에서 2줄을 넘는다 → `line-clamp-2` 로 자르고 `title` 속성에 전체 제목. 요약도 `line-clamp-3`.
- `image` 가 없는 글(초안 전환 과정에서 생길 수 있음)은 사진 칸이 빈 회색으로 남는다. 깨지지 않게 `thumb` 이 빈 문자열이면 `aspect` 칸만 둔다.
- 허브 5쪽은 columns.html 전체를 템플릿으로 쓰므로 `<ul>` 클래스·폭 변경이 자동으로 따라간다. 단 `hub_html` 이 치환하는 정규식(영문 라벨 `<p class="text-[12px] tracking-[0.2em] …">KKEUT MAGAZINE</p>`, h1, 부제 `<p class="kr text-[13px] … text-right">`)과 맞는 마크업을 2번에서 유지해야 한다. 바꾸면 `assert` 가 바로 알려 준다.
- 새 Tailwind 클래스(`line-clamp-2/3`, `col-span-full`, `lg:px-10` 은 이미 있음)를 쓰고 `tailwind_extract.js` 를 빠뜨리면 그 클래스만 스타일이 없다. 1번 확인 항목에 포함.
- 첫 줄 사진 4장을 eager 로 하면 매거진 홈 LCP 가 글자→사진으로 바뀐다(모바일 -m.webp 32KB 안팎). 3번에서 수치로 확인.
- index 의 매거진 표지 `mg:cover`·헤더 드롭다운은 이번 범위 밖(바꾸지 않음).
