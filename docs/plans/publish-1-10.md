# 매거진 1~10번 홈페이지 게재 계획

작성일: 2026-11-23 · 대상: `drafts/magazine/` 원문 10편(jemo-interval·jemo-pain·lifting-jawline·lifting-devices·pigment-types·toning-pico·acne-demodex·acne-care·jemo-brazilian·jemo-permanent) · 관련: `docs/plans/blog-1-10.md`, `docs/magazine-editorial.md`, 검수 문서 `drafts/review/2026-11-22-jemo.md`·`2026-11-23-3-10.md`

## 지금 상태 (게재 가능 여부)
- 기술적으로는 **바로 가능**. 변환본 `column-<slug>.html` 10개가 사이트 템플릿 그대로이고, `build.py --publish <slug>` 한 줄이면 복사 + posts.json + 매거진 홈·허브·첫 화면·시술 페이지 관련 칼럼·sitemap·드롭다운이 전부 자동 생성된다. 사진은 없어도 된다(도착하면 추가).
- 막는 것은 두 가지뿐.
  1. **[검수] 표시 8곳**(7편)이 본문에 글자 그대로 들어 있다 → 게재 전 반드시 지워야 한다.
  2. 글마다 "검토 홍대 끗 한의원 원장 강민구 · 최종 검토일"이 붙어 있고 원장 명의 의료 정보다 → 원장이 보지 않은 글에 이 줄을 달면 안 된다(사용자 결정 2026-11-05: 감수 전 게재 안 함).

## 사용자 결정 필요
| 번호 | 결정 | 권장 |
|---|---|---|
| D1 | 원장 감수 범위 | **원장에게 워드 2개를 보내고 축별 "확인" 한 줄만 받으면 게재.** [검수] 6+2곳은 답이 안 와도 범위 표현으로 바꿔 먼저 올리고, 답이 오면 수치로 보강(재변환·재게재 5분). 검토일은 원장이 확인한 날짜로. |
| D2 | 게재 순서 | **축별로 2편씩 5회, 2~3일 간격**(제모 → 리프팅 → 토닝 → 여드름 → 제모 세부). 한 번에 10편도 문제는 없지만, 네이버·구글이 "꾸준히 갱신되는 사이트"로 보게 하려면 나눠 올리는 쪽이 낫고 블로그판 주 2편 리듬과도 맞는다. 급하면 한 번에. |
| D3 | 사진 | 없이 게재, 도착하는 축부터 추가(대표 1 + H2 아래 2~3). |

## 작업 목록 (축마다 반복, 한 축 = 약 30분)
- [ ] 0. **[검수] 정리**: 원장 답이 온 곳은 확정 문장으로, 안 온 곳은 범위 표현으로 치환(예: "다리 전체는 30분 안팎" → "부위에 따라 몇 분에서 수십 분"; "인중·앞턱은 쿨링만으로 받는 분이 많습니다 [검수]" → 그 문장 삭제; 모낭충 "같은 자리에서 확인 [검수]" → 삭제). `reviewed:` 를 원장 확인일로 → `new_column.py` 재변환 → `lint.py` 0건 → `grep 검수 drafts/magazine/column-*.html` 0건
      파일: drafts/magazine/src/*.md / 확인: 변환 경고 없음(글자 수 1,200~1,800, 키워드) / 의존: D1
- [ ] 1. **스타일 확인 한 번만**: 10편이 쓰는 클래스가 정적 tailwind.css 에 다 있는지 — `node scripts/theme/tailwind_extract.js` 돌려 diff 0 이면 통과(FAQ h3·검토 줄·JSON-LD 는 기존 클래스만 씀)
      파일: kkeut_seo_site/assets/tailwind.css / 확인: git diff 없음 / 의존: 없음
- [ ] 2. **게재(축별)**: `python -X utf8 -I scripts/magazine/build.py --publish <slug1> <slug2>` → 매거진 홈·허브·index 표지·시술 페이지 관련 칼럼·sitemap·header 드롭다운 자동 갱신 → `check_theme.py check`(새 쪽이라 실패가 정상) → `check_theme.py baseline` → 로컬 서버에서 `shot.js` 로 칼럼 1쪽·매거진 홈 데스크톱+모바일 캡처 확인(넘침 0)
      파일: kkeut_seo_site/column-*.html, data/magazine/posts.json, data/theme-baseline.json / 확인: 허브에 글 노출, 시술 페이지 "관련 칼럼"에 노출, sitemap 에 URL / 의존: 0, 1
- [ ] 3. **배포**: `repo_check.py` 통과 → 커밋(한국어 메시지) → 사용자 "git push origin main" → Vercel 자동 배포 1~2분 → `https://hongdaekkeutclinic.com/column-<slug>.html` 200 확인 + 카카오톡 미리보기(og:image)
      확인: 실제 URL 열림, JSON-LD 가 구글 리치 결과 테스트에서 FAQ 로 인식 / 의존: 2
- [ ] 4. **검색엔진 알림**: 네이버 서치어드바이저 "웹 페이지 수집" 요청(칼럼 2 URL + columns.html), 구글 서치콘솔 URL 검사 → 색인 요청. sitemap 은 이미 등록돼 있어 재제출 불필요
      확인: 네이버 수집 요청 접수, 구글 "색인 생성 요청됨" / 의존: 3
- [ ] 5. **블로그판 게시(사용자)**: 게재 1~2일 뒤 `drafts/blog/<slug>.md` 2편을 공식 블로그에(사진 자리는 있는 사진으로, 없으면 공간 컷), 홈페이지 링크 살아 있는지 확인, 플레이스 소식 2줄. 심의 번호 표기 여부는 병원에 확인
      의존: 3
- [ ] 6. **사진 도착 시**: WebP 변환(긴 변 1,600px)·alt·캡션 → 원문 md 에 이미지 삽입 → 재변환 → `--publish` 재실행(덮어씀) → baseline → 커밋
      의존: 사진 전달
- [ ] 7. **(선택) sitemap lastmod**: 칼럼 URL 에 `reviewed` 날짜를 lastmod 로 넣도록 build.py 보강. 10편이 올라간 뒤 한 번
      파일: scripts/magazine/build.py / 의존: 2

## 순서 제안 (D2 기준)
| 회차 | 게재 | 블로그판 | 비고 |
|---|---|---|---|
| 1 | jemo-interval · jemo-pain | +2일 | 첫 회라 2·3번(스타일·배포 확인)을 꼼꼼히 |
| 2 | lifting-jawline · lifting-devices | +2일 | |
| 3 | pigment-types · toning-pico | +2일 | pigment-types 는 기존 초안 교체 |
| 4 | acne-demodex · acne-care | +2일 | 모낭충 [검수] 답 없으면 "병원에서 확인" 문장 삭제한 채 |
| 5 | jemo-brazilian · jemo-permanent | +2일 | 1번(jemo-interval)을 링크하므로 1회차 뒤 |

## 위험 요소
- [검수] 글자가 그대로 올라가는 것 → 0번에서 grep 으로 0건 확인을 게재 조건으로 둔다.
- 원장 확인 없이 "검토 원장" 줄 → D1 에서 "확인" 한 줄이라도 받는다. 못 받으면 검토 줄을 빼고 올리는 대신 원장 명의 표기도 빼야 하므로, 사실상 받는 것이 빠르다.
- 10편이 한꺼번에 올라가면 첫 화면 "최신 글" 표지가 전부 바뀐다 → 축별 게재면 자연스럽게 순환.
- 블로그판이 원문보다 먼저 올라가면 링크가 끊긴다 → 항상 홈페이지 먼저.
