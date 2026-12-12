# 매거진 공통 도입 블록 작업 계획   (명세: docs/specs/magazine-intro.md)

결정(2026-12-08): A 매거진 홈·허브 상단 띠 + C 칼럼 하단 원장 카드. 로비 컷으로 먼저 올리고 외관은 2차 촬영 뒤 교체. 팀은 3~4명 컷. 카드에 원장 이름·사진.

- [x] 1. 공통 사진 6장을 WebP 로 만든다: 띠 4장(3943 유리 복도 · 4343 소파 팀 · 4141 상담 · 3978 키오스크, 4:3 800px + 모바일 480px) + 원장 프로필(4241 정사각 320px) → `kkeut_seo_site/assets/magazine/_common/`. `drafts/photos/assign-20.csv` 와 같은 CSV 형식으로 `drafts/photos/common.csv` 를 두고 `webp.py` 에 role=band(4:3)·square 를 추가해 멱등으로.
      파일: scripts/photo/webp.py, drafts/photos/common.csv, assets/magazine/_common/ / 확인: 6장 생성, 띠 4장 합계 ≤ 150KB / 의존: 없음
- [x] 2. columns.html 제목 아래(마커 밖, `<nav aria-label="매거진 카테고리">` 앞)에 띠 마크업을 넣는다: 사진 4장(`width/height` 명시, 첫 2장 eager·나머지 lazy) + 사실 한 줄 + `about.html` 링크. 문구는 사이트에 이미 있는 사실(about.html 주소·진료시간)만 쓰고 역 출구·도보 시간은 [검수] 표시로 둔다. 새 Tailwind 클래스가 생기면 `node scripts/theme/tailwind_extract.js`.
      파일: kkeut_seo_site/columns.html, assets/tailwind.css / 확인: `shot.js columns.html` 1280·390 스크린샷에서 띠가 제목과 탭 사이에 보이고 가로 넘침 0 / 의존: 1
- [x] 3. `build.py` 로 허브 5쪽을 재생성한다(columns.html 이 템플릿이므로 자동). `check_theme.py check` 가 title·canonical 불변을 확인한 뒤 `baseline`.
      파일: magazine-*.html, data/theme-baseline.json / 확인: `build.py --check` 가 허브 5쪽만 보고, check 통과 / 의존: 2
- [x] 4. 칼럼 템플릿에 `<!-- mg:author --><!-- /mg:author -->` 자리를 만든다: 발행 칼럼 2쪽(`mg:next` 바로 앞, 버튼 묶음 위), 어드민 buildPage, 초안 21쪽(`new_column.py` 재실행으로 템플릿에서 다시 생성). `sync_admin_template.py` 로 어드민 동기화.
      파일: column-jemo-shaving.html, column-summer-skin-care.html, kkeut_admin.html, drafts/magazine/column-*.html / 확인: `grep -c "mg:author"` 가 발행 2·초안 21·어드민 1 전부 2줄, `lint.py` 0건 유지 / 의존: 없음(1~3 과 병렬 가능)
- [x] 5. `build.py` 에 `frag_author(d)` 와 targets 의 `"author"` 항목을 추가한다: 원장 프로필(`_common/doctor.webp`) + "이 글을 쓴 곳" + 병원·원장 이름(posts.json 의 author) + 위치 한 줄 + 네이버 예약·`about.html` 버튼. 브랜드 색 클래스 없이 기존 칼럼 버튼 클래스 재사용. `new_column.py` 의 render 도 같은 조각을 넣게 한 줄 추가.
      파일: scripts/magazine/build.py, scripts/magazine/new_column.py / 확인: `build.py --check` 가 칼럼 2쪽을 보고 → 실행 → `column-jemo-shaving.html` 에 카드가 보임(스크린샷) / 의존: 4
- [x] 6. 측정과 기준선: `metrics.js columns.html`(넣기 전 수치는 2번 전에 먼저 찍어 둔다) 전후 비교, LCP 가 0.3s 이상 나빠지면 띠 사진을 480px 로 낮춘다. `check_theme.py baseline`, `repo_check.py`.
      파일: data/theme-baseline.json / 확인: metrics 표 2줄(전·후), check 통과 / 의존: 3·5
- [x] 7. 문서: `docs/magazine-editorial.md` 에 "칼럼 템플릿에 mg:author 자리가 있어야 한다", CLAUDE.md 매거진 구조 줄에 `mg:author` 추가, 명세 7절 결정 반영 확인. `_preview-intro.html`·`_preview-intro/` 삭제.
      파일: docs/magazine-editorial.md, CLAUDE.md / 확인: `git status` 에 미리보기 없음 / 의존: 6

사용자 확인 지점: 2번 끝(띠 화면) → 5번 끝(카드 화면).

## 위험 요소
- 띠 문구의 역 출구·도보 시간은 원장 확인 전이라 [검수] 또는 생략. 사이트 about.html 에 있는 주소·시간만 쓴다.
- 허브 5쪽은 columns.html 전체를 템플릿으로 쓰므로 띠가 자동으로 5쪽에 들어가지만, hub_html 이 제목 영역을 치환한다면 띠가 사라질 수 있다 → 3번에서 눈으로 확인.
- `new_column.py` 가 발행본 column-jemo-shaving.html 을 템플릿으로 쓰므로 4번 순서(발행본 먼저 → 초안 재생성)를 지킨다. 초안 재생성은 src/*.md 에서 다시 만드는 것이라 손으로 고친 초안 HTML 이 있으면 덮인다(현재 없음, 전부 md 에서 생성).
- 매거진 홈 LCP: 지금은 글자(빠름). 띠 사진 4장이 LCP 요소가 될 수 있어 6번에서 수치로 확인.
- 팀 사진 속 직원이 퇴사하면 교체해야 한다 → 띠 사진 파일명을 역할명(`space-1.webp`, `team.webp`)으로 두어 교체가 파일 덮어쓰기로 끝나게.

## 진행 기록
- 2026-12-08 1~7 완료. 공통 사진 `assets/magazine/_common/`(space-1·team·consult·reception 4:3 800/480, doctor 320²), columns.html `#mg-intro` 띠(4장 eager, 모바일 sizes 160px) → 허브 5쪽 자동. 칼럼 `mg:author` 카드: build.py `frag_author`, posts.json `author_line`, new_column.py 초안 21쪽, 어드민 마커. check_theme 에서 `_preview-*` 제외. metrics(390·4G): 매거진 홈 LCP 전 1.29s → 후 1.27/1.65/1.51s(요소 consult-m.webp, 편차 ±0.3s), CLS 0 / 칼럼 LCP 1.18s CLS 0.03. 기준선 재저장, lint 0건. `_preview-intro` 삭제(`_preview-photos.html` 은 사진 삽입 끝날 때까지 둠).
