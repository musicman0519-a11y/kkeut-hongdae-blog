# 매거진 20편을 시술 안내 아래에 올리는 통합 계획

작성일: 2026-12-11 · 요청: "홈페이지에 매거진을 넣을 건데 시술 안내 밑에 들어가면 좋겠다. 매거진 파일이 있고 사진도 있다. 계획을 세워 보자" · 상태: **진행 중 — A 완료, 2026-12-12 재계획(칼럼을 블로그 글 모양으로: 글 + 사진 여러 장) → 시범 1편은 `docs/plans/magazine-blog-pilot.md`(제모 전 면도)**
묶는 문서: `docs/plans/publish-1-10.md`(게재 절차) · `docs/specs/magazine-thumbnails.md` + `docs/plans/magazine-thumbnails.md`(시술 페이지 썸네일 카드) · `docs/plans/photo-anonymize.md` 6·7번(사진 넣기·2차 촬영) · `docs/marketing/photo-assign-20.md`(글별 사진 배정)

## 0. 지금 상태 (2026-12-11 확인)
| 재료 | 상태 | 근거 |
|---|---|---|
| 글 원문 20편 + 변환본 | 완료. `lint.py` 0건. **[검수: …] 표시 16곳(14편)** 이 본문에 남아 있음 | `drafts/magazine/src/*.md`, `column-*.html` |
| 원장 검수 | **답 없음.** 워드 2권(1-10편·11-20편) 11/23 발송. `01_클라이언트/끗한의원/` 의 12/05 사본은 11/23 판과 글자 차이 0, "원장 확인 항목" 표(26항목) 비어 있음 | markitdown 변환 후 diff |
| 사진 | 11/28 촬영 100장 분류·블러(20장)·배정표·WebP 변환 **완료**: `assets/magazine/<slug>/` 20폴더(대표 16:9 + og.jpg + 본문 + 모바일) | `drafts/photos/assign-20.csv`, `assets/magazine/` |
| 사진을 글에 넣기 | **미착수.** 초안 HTML 에 본문 사진 0장(원장 카드만) | photo-anonymize 6번 |
| 사이트 자리 | 시술 11쪽 하단 `mg:related` = "관련 칼럼" 글자 목록(최대 3편). 발행 2편뿐이라 제모 쪽에만 1줄 보임 | `scripts/magazine/build.py` frag_related |
| 썸네일 카드 명세 | 12/08 초안, 결정 3개 대기 | `docs/specs/magazine-thumbnails.md` 5절 |
| 발행 | 2편(jemo-shaving·summer-skin-care) | `data/magazine/posts.json` |

## 시술 페이지별로 들어갈 글 수 (posts.json `treatments` 기준)
| 시술 페이지 | 글 | 편수 |
|---|---|---|
| 레이저 제모 jemo | jemo-interval · jemo-pain · jemo-facial · jemo-brazilian · jemo-permanent (+발행 jemo-shaving) | 6 |
| 리프팅 lifting | lifting-devices · lifting-jawline · lifting-aftercare · lifting-body | 4 |
| 토닝·색소 toning | toning-pico · toning-aftercare · pigment-types · why-hanuiwon | 4 |
| 여드름 acne | acne-care · acne-demodex · pores | 3 |
| 스킨케어 skincare | clinic-vs-esthetic · barrier-signs · pores | 3 |
| 안티에이징 antiaging | constitution-skin · why-hanuiwon | 2 |
| 다이어트 diet | constitution-skin · lifting-body | 2 |
| 스킨부스터 skinbooster | barrier-signs | 1 |
| 흉터재생센터 scar-center | acne-care | 1 |
| **윤곽·쁘띠 face-contour** | — | **0** |
| **안티에이징센터 antiaging-center** | — | **0** |
| (시술 묶음 없음) | first-consult · how-cost-works · summer-skin-care | 3 |

윤곽·쁘띠(스크린샷의 그 페이지)와 안티에이징센터는 묶인 글이 없어 매거진 칸이 아예 안 보인다. 1절 D4 로 정한다.

## 1. 결정 (2026-12-12 사용자)
| 번호 | 결정 | 결과 |
|---|---|---|
| D1 | 시술 페이지 칸 제목 | "<시술명> 매거진" (예: "레이저 제모 매거진") |
| D2 | 시술 묶음 없는 글 3편 | 11쪽 전부 맨 끝에 붙임(`treatments: all`) |
| D3 | 칼럼 하단 원장 카드 | 유지 |
| D4 | 윤곽·쁘띠, 안티에이징센터 빈 페이지 | 새 글 1편씩 추가 |
| D5 | 검수 | **원장 검수를 기다리지 않는다. 사용자가 직접 보고 유지·수정한다.** [검수: …] 16곳은 범위 표현으로 바꿔 올리고, 사용자가 수정하면 반영 |
| D6 | 게재 | **한 번에 전부** |
| 칸 모양 | 썸네일 카드 격자로 바꾸지 않는다 | 지금의 목록 모양 그대로, 글마다 작은 썸네일(128px)만 왼쪽에 붙이고 그 시술 글 전부(3편 제한 없음) |

## 2. 칼럼 한 편의 모양 (2026-12-12 추가 요청: "블로그 글처럼, 글과 사진 여러 장")
지금 칼럼 페이지는 글자만 있다(초안 21쪽 전부, 발행 2쪽도). 아래 순서로 바꾼다. 네이버 블로그 글을 읽는 느낌이 목표.

| 순서 | 내용 | 사진 |
|---|---|---|
| 1 | 카테고리 · 제목 · 날짜 · 검토 줄 | — |
| 2 | **대표 사진** 1장(16:9, 본문 폭 가득, 캡션 없음, 바로 로드) | `<slug>-01.webp` = 시술 페이지·목록 썸네일·공유 미리보기(og:image)와 같은 사진 |
| 3 | 도입 문단 2개 | — |
| 4 | 소제목 ① + 문단 → **사진** + 캡션 한 줄 | `<slug>-02.webp` |
| 5 | 소제목 ② + 문단 → **사진** + 캡션 | `<slug>-03.webp` |
| 6 | 소제목 ③~④ + 문단 → **사진** + 캡션(있으면) | `<slug>-04.webp`(·05) |
| 7 | "끗 한의원에서는 이렇게 진행합니다" → **공간·원장 사진** | 공용 컷(복도 3943 · 로비 3956 · 상담 4141 · 접수 3978 · 원장 4241) 중 글마다 다른 1장 |
| 8 | 자주 묻는 질문 · 마무리 문단 · 버튼 3개 · 원장 카드 · 다음 글(썸네일) | — |

- 한 편에 **사진 4~6장**(대표 1 + 본문 3~5). 지금 배정표는 대표 1 + 본문 2~3이라, 7번 공용 컷과 2차 촬영 전까지는 공용 컷으로 4장을 채운다.
- 사진은 본문 폭(760px) 가득, 모서리 10px, 위아래 여백, 캡션은 작은 회색 글씨 한 줄. 모바일은 `-m.webp`(800px)로 자동 전환(`srcset`), `width/height` 를 넣어 글이 밀리지 않게(CLS 0). 대표만 바로 로드, 나머지는 지연 로드.
- 캡션·alt 규칙: 글 키워드 + 장면("홍대 레이저 제모 아포지 플러스 핸드피스"). "환자" 금지 → 상담 장면·시술 장면·관리 장면. 장비명은 확인본만(아포지 플러스·인모드·크라이오·피코플러스·마크뷰·온다·포텐자·아쿠아필·크라이오 더마쿨). 전후 사진 없음.
- 원문 쓰는 법(마크다운): 소제목 아래 문단 뒤에 `![alt](assets/magazine/<slug>/<slug>-02.webp "캡션")` 한 줄. 변환기가 `<figure>` 로 바꾼다. 대표는 머리말 `image_alt:` 한 줄로 끝(파일은 자동).

## 3. 작업 목록 (순서대로, 조각마다 보고하고 "계속")
- [x] A. **시술 페이지 매거진 칸** (2026-12-12) — 목록 모양 유지 + 작은 썸네일 + 그 시술 글 전부 + `all` 묶음 맨 끝 + 제목 "<시술명> 매거진". `build.py` thumb/related_item/frag_related, `load()` 가 `all`·`image` 검증, `new_column.py` 가 `assets/magazine/<slug>/<slug>-01.webp` 있으면 entries 에 `image`·`image_alt` 기록. 발행 2편 썸네일(4179·4094) `assign-20.csv` 추가 → `webp.py`. 11쪽 전부 칸 생김. tailwind 재생성, check_theme baseline, repo_check 통과.
- [ ] B1. **변환기가 사진을 넣을 수 있게** — `new_column.py`: 본문의 `![alt](경로 "캡션")` 줄 → `<figure class="post-fig"><img src srcset(-m.webp 800w, 원본 1600w) sizes="(max-width:800px) 100vw, 760px" width height loading="lazy" decoding="async" alt><figcaption>캡션</figcaption></figure>`(크기는 PIL 로 읽음). 대표 사진: 칼럼 템플릿(발행 2쪽·어드민 buildPage·초안)의 `mg:byline` 뒤에 `<!-- mg:hero --><!-- /mg:hero -->` 자리 → `build.py` `frag_hero(p)`(16:9, eager, `fetchpriority="high"`), `new_column.py` 도 같은 조각을 넣음. og:image → `<slug>-01-og.jpg`(없으면 공통 로고 유지; `og_image.py --check` 가 안 덮는지 확인). `site.css` 에 `.post-body figure/figcaption` 스타일. `sync_admin_template.py` 로 어드민 동기화. 경로에 파일이 없으면 변환 중단(깨진 사진 방지).
      파일: scripts/magazine/new_column.py, build.py, kkeut_seo_site/assets/site.css, column-jemo-shaving.html·column-summer-skin-care.html(마커 자리), kkeut_admin.html / 확인: 시험 글 1편(jemo-interval) 변환 → `_preview-column.html` 로 데스크톱·모바일 스크린샷, 넘침 0, metrics LCP 전후 +0.3s 이내 / 의존: 없음 / 예상 반나절
- [ ] B2. **배정표 보강 → 글마다 사진 4장 이상** — `assign-20.csv`: 본문 2장뿐인 글에 공용 컷(복도·로비·상담·접수·원장 중 글과 맞는 것, 글마다 다르게) 1장 추가; 발행 2편(jemo-shaving·summer-skin-care)에 본문 2~3장(제모 4178·4186·4196, 관리 4209·4219·3957) 추가; 블러본 대표 6편은 16:9 크롭 결과를 보고 어색하면 교체(pigment-types 3991 → 3968 마크뷰 검토). `webp.py` 재실행 → `photo-assign-20.md` 2절 갱신.
      파일: drafts/photos/assign-20.csv, kkeut_seo_site/assets/magazine/<slug>/, docs/marketing/photo-assign-20.md / 확인: 22폴더 전부 -01 + 본문 3장 이상 / 의존: 없음 / 예상 1시간
- [ ] B3. **원문 22편에 사진 줄·캡션 넣기 + [검수] 정리** — 20편 `src/*.md`: 머리말 `image_alt:` + 소제목 아래 `![…](… "캡션")` 3~5줄(2절 표 순서). 발행 2편은 원문 md 가 없으므로 HTML 에서 `src/jemo-shaving.md`·`src/summer-skin-care.md` 를 만들어 같은 흐름에 태운다(본문 글자는 그대로). 본문 [검수: …] 16곳은 범위 표현으로 바꾸거나 삭제(사용자가 뒤에 직접 보고 고침, D5). `lint.py` 에 "환자"·미확인 장비명·"전후" 를 사진 캡션에서도 검사하도록 단어 추가.
      파일: drafts/magazine/src/*.md(22), scripts/magazine/lint.py / 확인: `grep -c "!\[" src/*.md` 전부 3 이상, `grep "\[검수" column-*.html` 0건, lint 0건 / 의존: B1, B2 / 예상 반나절
- [ ] B4. **재변환·확인** — `new_column.py`(경고 0) → 초안 22쪽 → 축별 1편씩 6쪽을 `_preview-*.html` 로 데스크톱 1280·모바일 390 스크린샷(사진 위치·캡션·넘침) → `metrics.js` 칼럼 1쪽 → 사용자 확인("이 모양으로 전부 간다").
      확인: 사용자 OK / 의존: B3 / 예상 1시간
- [ ] C. **한 번에 게재(22편)** — `build.py --publish <20 slug>`(발행 2편은 새 변환본으로 덮어씀) → 매거진 홈·허브 5쪽·첫 화면 표지·시술 11쪽 매거진 칸·sitemap·드롭다운 자동 → `tailwind_extract.js` → `check_theme baseline` → `shot.js` 로 columns.html·index.html·jemo.html 데스크톱+모바일 → `repo_check` → 커밋 → 사용자 "git push origin main" → 실제 URL 몇 개 200 확인 → 카카오 og 캐시 초기화(developers.kakao.com/tool/clear/og) → 네이버 수집 요청(columns.html + 칼럼 URL)·구글 URL 검사.
      확인: 시술 11쪽 칸에 글 전부, 허브 5쪽 노출, sitemap 22 URL / 의존: B4 / 예상 1시간 + 배포
- [ ] D. **사용자 검토·수정 반영** — 사용자가 사이트에서 읽고 고칠 곳을 알려 주면 `src/<slug>.md` 수정 → 재변환 → `--publish <slug>` 덮어씀 → baseline → 커밋. 원장 확인 항목 26줄은 사용자가 원장과 직접 정리.
      의존: C
- [ ] E. **빈 페이지 2쪽 새 글** — 윤곽·쁘띠("쁘띠 시술 전 알아 둘 것 — 양보다 균형"), 안티에이징센터("30대·40대·50대 피부 노화, 먼저 보는 곳이 다르다"): 사실표 행 추가 → 원문(같은 틀, 사진 4장: 상담 4083·4097·3934 + 공용) → 변환 → 게재.
      파일: docs/specs/magazine-facts.md, drafts/magazine/src/{petit-balance,aging-by-age}.md / 의존: C / 예상 반나절
- [ ] F. **2차 폰 촬영 → 끼워 넣기** — `photo-assign-20.md` 3절 빈 자리 24개 요청서 1장(사용자 전달). 도착하면 B2·B3 같은 방법으로 추가 → 재게재.
      의존: 없음
- [ ] G. **마무리** — CLAUDE.md·`docs/magazine-editorial.md`(사진 줄 쓰는 법, `image_alt:`, `treatments: all`, mg:hero, 시술 칸 규칙), `docs/specs/magazine-thumbnails.md` 상태를 "A 로 대체(카드 격자 안 함)"로, `_preview-*.html` 삭제, 메모리 갱신.
      의존: C

## 4. 일정
| 때 | 할 일 |
|---|---|
| 12/12~13 | B1 변환기 → B2 배정 보강 → B3 사진 줄 넣기 → B4 확인 |
| B4 OK 직후 | C 한 번에 게재 → 푸시 → 수집 요청 |
| 그 뒤 | D 사용자 검토 반영(수시) · E 새 글 2편 · F 2차 촬영 · G 마무리 |

## 5. 위험 요소
- 사진이 들어가면 칼럼 LCP 가 글자→대표 사진으로 바뀐다 → 대표 WebP 최대 118KB, 모바일 32KB. B1 에서 metrics 전후 비교(+0.3s 허용).
- 22편을 한 번에 올리면 첫 화면 "최신 글" 과 매거진 홈이 전부 새 글로 바뀐다(사용자 결정 D6). 표지 2장은 `featured` 로 고정 가능.
- [검수: …] 글자가 그대로 올라가는 것 → C 의 게재 조건(grep 0건).
- 블러본 사진이 큰 본문 폭에서는 블러가 눈에 띈다(lifting-jawline 등 10장) → B4 스크린샷에서 어색하면 배정 교체.
- 캡션·alt 의 "환자"·미확인 장비명 → lint 자동 검사.
- 발행 2편은 원문 md 가 없어 B3 에서 역변환 → 본문 글자가 바뀌지 않았는지 diff 로 확인.
