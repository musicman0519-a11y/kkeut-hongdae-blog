# 매거진 썸네일 고정 작업 계획   (명세: docs/specs/magazine-thumbnails.md)

전제: 썸네일 = `assets/magazine/<slug>/<slug>-01.webp`(배정표 hero). 5절 결정 전에는 1~3 만 진행 가능.

- [ ] 1. 매거진 홈 상단 띠를 뺀다: columns.html 의 `#mg-intro` 블록 삭제 → `build.py`(허브 5쪽 자동) → `tailwind_extract.js` → `check_theme baseline`. `_common/` 사진은 원장 카드(doctor.webp)만 남기고 띠 4장은 `common.csv` 에서 band 행 삭제·파일 삭제.
      파일: columns.html, magazine-*.html, assets/magazine/_common/, drafts/photos/common.csv / 확인: 스크린샷에서 제목 바로 아래 탭, check 통과 / 의존: 없음
- [ ] 2. 발행 2편 썸네일: `assign-20.csv` 에 jemo-shaving(4179, focus 0.5,0.4)·summer-skin-care(4094) hero 행 추가 → `webp.py` → 2폴더 생성. `photo-assign-20.md` 2절에 두 줄 추가.
      파일: drafts/photos/assign-20.csv, assets/magazine/{jemo-shaving,summer-skin-care}/, docs/marketing/photo-assign-20.md / 확인: 각 폴더에 -01.webp·-01-m.webp·-01-og.jpg / 의존: 없음
- [ ] 3. 데이터: posts.json 2편에 `image`·`image_alt` 추가. `new_column.py` 가 머리말 `image_alt:` 를 읽고 `assets/magazine/<slug>/<slug>-01.webp` 가 있으면 entries 항목에 `image`·`image_alt` 를 넣게. 원문 20편 머리말에 `image_alt:` 한 줄씩(배정표 대표 사진 설명, "환자" 금지).
      파일: data/magazine/posts.json, scripts/magazine/new_column.py, drafts/magazine/src/*.md, drafts/magazine/entries.json / 확인: entries.json 20편 전부 image 있음, lint 0건 / 의존: 2
- [ ] 4. `build.py` 에 썸네일 조각 `thumb_img(p, size, eager)`(srcset·width/height·lazy) 를 만들고 `frag_related` 를 카드 격자로 바꾼다: 그 시술의 글 전부, 제목 "<시술명> 매거진", 3열/1열. `treatments: all` 지원(결정 ① 채택 시). 시술 11쪽 재생성.
      파일: scripts/magazine/build.py, kkeut_seo_site/<시술>.html 11쪽 / 확인: jemo.html 스크린샷(1280·390)에 카드 격자, 글 0편 페이지는 칸 없음 / 의존: 3
- [ ] 5. 목록·표지·다음 글에 썸네일: `list_item`(왼쪽 220px, 모바일 위), `cover_card`(index), `compact_item`(NEXT READ 96px). columns.html·허브 5쪽·index·칼럼 재생성.
      파일: scripts/magazine/build.py / 확인: columns.html·index.html 스크린샷, 가로 넘침 0 / 의존: 3
- [ ] 6. 칼럼 상단 썸네일 + og:image: 템플릿(발행 2쪽·어드민·초안)의 `mg:byline` 뒤에 `<!-- mg:hero --><!-- /mg:hero -->` 자리 → `frag_hero(p)`(16:9 eager, image 없으면 빈 칸). og:image 는 `new_column.py`·`build.py apply` 가 `<slug>-01-og.jpg` 로 치환(없으면 공통 로고 유지). 초안 21쪽 재생성, 어드민 동기화.
      파일: build.py, new_column.py, column-*.html, kkeut_admin.html, drafts/magazine/column-*.html / 확인: column-jemo-shaving.html 상단에 사진, og:image 경로가 -01-og.jpg, metrics LCP 전후 +0.3s 이내 / 의존: 3
- [ ] 7. 마무리: `tailwind_extract.js` → `check_theme check/baseline` → `repo_check` → CLAUDE.md·magazine-editorial.md(썸네일 규칙·image 필드·mg:hero) → `_preview-photos.html` 삭제. 카카오 og 캐시 초기화는 배포 뒤.
      파일: CLAUDE.md, docs/magazine-editorial.md / 확인: check·repo_check 통과, git status 에 미리보기 없음 / 의존: 4·5·6

사용자 확인 지점: 1번 끝(띠 제거 화면) → 4번 끝(시술 페이지 카드) → 6번 끝(칼럼 상단).

## 위험 요소
- 20편 미발행: 시술 페이지 카드는 발행된 2편만 보인다. 완성 모습은 `publish-1-10.md` 진행 뒤.
- 썸네일이 세로 원본인 글(toning-pico·lifting-devices·lifting-body·toning-aftercare)은 16:9 크롭이 이미 정해져 있다(assign-20.csv focus). 카드에서도 같은 파일을 쓰므로 추가 크롭 없음.
- og:image 를 글마다 바꾸면 `og_image.py`("이미 있으면 그대로")와 충돌하지 않지만, 재실행해도 덮지 않는지 7번에서 `--check` 로 확인.
- 칼럼 상단에 사진이 들어가면 LCP 요소가 글자→사진으로 바뀐다. 대표 webp 최대 118KB(jemo-facial)·모바일 32KB 라 허용 범위로 예상, 6번에서 측정.
- 블러본 썸네일(lifting-jawline 등 6편)은 작은 카드에서는 블러가 거의 안 보이지만 모니터 블러(pigment-types 3991)는 눈에 띈다 → 카드에서 어색하면 배정표에서 3968 마크뷰로 교체 검토.
