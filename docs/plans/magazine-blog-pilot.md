# 매거진 블로그형 시범 1편: "제모 전 면도, 왜 꼭 해야 할까?"

작성일: 2026-12-12 · 요청: "매거진 글은 블로그 형태(글 + 사진 여러 장)로. 사진은 폴더에서 골라서 '제모 전 면도' 주제로 먼저 완성해 보자" · 상태: **시범 1편 완성(2026-12-12, 권장안) — 사용자 화면 확인 대기, 미커밋**
본 계획: `docs/plans/magazine-launch.md` 2절(칼럼 한 편의 모양)·B1~B4 를 한 편으로 먼저 끝내는 시범. 여기서 확정된 틀을 나머지 21편에 그대로 적용한다.
붙여 주신 "제모 간격" 원고는 `drafts/magazine/src/jemo-interval.md` 로 이미 변환돼 있다(같은 틀로 다음 차례).

## 0. 지금 상태
| 재료 | 상태 |
|---|---|
| 글 | 발행본 `kkeut_seo_site/column-jemo-shaving.html`(글자만, 사진 0장, 원문 md 없음 — 어드민에서 만든 글) |
| 대표 사진 | `assets/magazine/jemo-shaving/jemo-shaving-01.webp` = 원장 제모 시술(6W9A4179), 시술 페이지·목록 썸네일에 이미 사용 |
| 본문 사진 | 0장. 11/28 촬영분에 **원장 레이저 제모 13장**(4178~4196, 아포지 플러스 원장 확인) + 상담·공간 컷 있음. **면도기·면도 안내문 사진은 없음**(2차 촬영 목록) |
| 변환기 | `new_column.py` 는 사진 줄(`![alt](경로 "캡션")`)을 아직 모름 → 문단으로 찍힘 |
| 스타일 | `site.css` 에 `<figure>`·캡션 규칙 없음 |

## 1. 완성된 글의 모양 (네이버 블로그 글처럼)
| 순서 | 내용 | 사진(원본 번호) | 캡션(안) |
|---|---|---|---|
| 1 | 카테고리 · 제목 · 날짜 줄 | — | |
| 2 | **대표 사진** 본문 폭 가득 | 4179 원장 시술(지금 썸네일) | 없음 |
| 3 | 도입 2문단: "시술 부위는 미리 면도하고 오세요" 왜? | — | |
| 4 | ## 레이저는 털의 어디를 겨냥하나 → 문단 → 사진 | 4191 핸드피스 클로즈업(장갑·거리 가이드 핀) | 아포지 플러스 핸드피스는 피부 표면이 아니라 모낭에 열을 전달합니다 |
| 5 | ## 긴 털이 남아 있으면 생기는 일 → 문단 → 사진 | 4193 시술 전신(보안경·쿨링 튜브) | 쿨링 장치를 대고 짧게 정리된 부위에만 조사합니다 |
| 6 | ## 면도는 언제, 어떻게 → 문단(전날 밤~당일 아침, 일반 면도기, 왁싱·족집게 금지) → 사진 | 4141 원장 상담(모델 뒷모습) | 시술 당일 원장이 면도 상태와 피부를 먼저 확인합니다 |
| 7 | ## 끗 한의원에서는 이렇게 진행합니다 → 문단 → 사진 | 3946 복도→시술실(공간 컷) | 홍대 끗 한의원 시술실 |
| 8 | 자주 묻는 질문 3개 · 마무리(개인차·주의) · 버튼 3개 · 원장 카드 · 다음 글 | — | |

- 사진 **5장**(대표 1 + 본문 4). 본문 사진은 760px 폭 가득, 모서리 10px, 캡션은 13px 회색 한 줄, `-m.webp` 로 모바일 자동 전환, width/height 로 밀림 0, 대표만 바로 로드.
- 면도기 사진이 없어서 "면도는 언제, 어떻게" 절은 상담 컷으로 채운다. 2차 촬영(폰, 면도기·안내문) 뒤 바꿔 끼운다.
- 글 문장은 발행본(원장 명의)을 그대로 쓰고, 사진이 들어갈 자리에 맞춰 **소제목 4개로 나누는 것만** 손본다. 새 사실을 넣지 않는다(검수 다시 받을 일 없게).
- 캡션·alt 에 "환자" 안 씀, 장비명은 확인된 아포지 플러스만, 전후 사진 없음(photo-guide).

## 2. 결정해 주실 것 (권장안으로 "계속" 하시면 그대로)
| 번호 | 질문 | 권장 |
|---|---|---|
| D1 | 사진 장수 | **5장**(대표 1 + 본문 4). 더 넣으면 제모 시술 컷이 비슷비슷해 보임 |
| D2 | 면도기 사진 없음 | 지금은 상담 컷으로 채우고, 2차 촬영 뒤 교체(계획에 적어 둠) |
| D3 | 글 내용 | 발행본 문장 유지 + 소제목만 손질(권장). 새로 다시 쓰면 원장 검수가 다시 필요 |
| D4 | 캡션 글씨 | 사진 아래 한 줄, 회색 13px(블로그 느낌). 사진 위 겹치는 글자는 안 씀 |

## 3. 작업 (4 조각, 약 2시간)
### 조각 1 — 변환기·스타일 (30분)
- [x] 1. `new_column.py`: `![alt](assets/magazine/<slug>/<slug>-NN.webp "캡션")` 한 줄 → `<figure class="mg-fig"><img src srcset(-m 800w, 1600w) sizes width height loading="lazy" decoding="async" alt><figcaption>캡션</figcaption></figure>`(크기는 파일에서 읽음, 파일 없으면 오류). 대표 사진은 머리말 `image_alt:` 로 → 날짜 줄 아래 `<figure class="mg-hero">`(fetchpriority high). og:image 는 `-01-og.jpg`
- [x] 2. `site.css`: `.post-body figure`·`figcaption`·`.mg-hero` 규칙. `sync_admin_template.py` 는 영향 없음(템플릿 블록만 동기화)
- [x] 3. 빈 사진 줄 검사: 경로 없는 사진·캡션 없는 본문 사진은 경고
### 조각 2 — 사진 고르기·변환 (20분)
- [x] 4. `drafts/photos/assign-20.csv` 에 jemo-shaving 본문 4줄 추가(n=2 4191 · 3 4193 · 4 4141 · 5 3946, role=body, 초점·보정은 보고 정함) → `python -X utf8 -I scripts/photo/webp.py drafts/photos/assign-20.csv jemo-shaving` → `assets/magazine/jemo-shaving/jemo-shaving-02~05(.webp, -m.webp)`
- [x] 5. 4장을 한 장짜리 미리보기로 붙여 사용자 확인(얼굴·모니터 노출 없음 확인)
### 조각 3 — 원고 (30분)
- [x] 6. 발행본 본문을 뽑아 `drafts/magazine/src/jemo-shaving.md` 작성: 머리말(title·category guide·concerns hair·treatments jemo.html·date·summary·keywords 홍대 레이저 제모, 제모 전 면도·image_alt) + 1절 순서대로 소제목 4개 + 사진 줄 4개 + FAQ 3개
- [x] 7. `new_column.py jemo-shaving` → `lint.py` 0건 → 초안 `drafts/magazine/column-jemo-shaving.html` 스크린샷(데스크톱 1280·모바일 390)
### 조각 4 — 발행·확인 (30분)
- [x] 8. `build.py --publish jemo-shaving`(발행본 덮어씀, posts.json 항목은 그대로) → `magazine/build.py` → `tailwind_extract.js` → `check_theme.py baseline` → `metrics.js`(모바일 LCP·CLS, 사진 5장 뒤에도 CLS 0 확인)
- [ ] 9. 브라우저로 사용자 확인 → 요청 시 커밋·푸시 → 카카오 og 캐시는 대표 사진이 같아 초기화 불필요
- [ ] 10. 확정된 틀을 `docs/magazine-editorial.md` 에 적고, 나머지 21편은 `magazine-launch.md` B2~C 로 진행(다음은 jemo-interval)

## 4. 안 바꾸는 것
- 글의 사실·문장(원장 명의), 제목·검색 메타·FAQ 스키마, posts.json 의 항목, 시술 페이지·목록의 썸네일(대표 사진 동일).
- 다른 칼럼 21편(틀 확정 뒤 일괄).

## 5. 공통: 병원 전경·시설 사진 (2026-12-12 추가 요청 "공통적으로 병원 전경이나 시설이 들어가면 좋겠다")
- **어디에**: 칼럼 22편 전부, 본문 버튼 3개 아래 · 원장 카드 위에 공통 블록 `<!-- mg:facility -->`("홍대 끗 한의원 둘러보기": 사진 4장 가로 띠 + "홍대입구역 도보 3분 · 일요일 진료 · 원장이 직접 상담하고 씁니다" + 병원 소개 링크). `scripts/magazine/build.py` 가 생성하므로 글마다 손댈 것 없음. 매거진 홈에서 지운 띠와 같은 재료를 글 안으로 옮긴 셈.
- **사진 4장**(`assets/magazine/_common/`, 4:3 800px): 로비(3956) · 시술실 복도(3943) · 원장 상담(4141) · 접수 키오스크(3978). `build.py` 의 `FACILITY` 표에서 바꾼다.
- **본문에도 1장**: 글마다 "끗 한의원에서는 이렇게 진행합니다"(또는 마지막 절)에 공간 컷 1장을 다르게 넣는다(복도 3946 · 로비 3956 · 상담실 4018 · 시술실 3943 · 파우더룸 3957).
- **없는 사진 → 2차 촬영(폰, 30분)**: 건물 외관·간판·입구·엘리베이터·4층 복도 안내판·대기 소파·파우더룸 정리 컷. 찍히면 `FACILITY` 첫 칸을 외관으로 바꾸고 `common.csv` 에 한 줄 추가 → `webp.py common.csv _common`.
- 규칙: 대기 중인 다른 환자·차트·모니터의 환자 정보가 찍히지 않게(photo-guide).

## 6. 구현 메모 (2026-12-12)
- `new_column.py`: 사진 줄 → `<figure class="mg-fig">`(width/height·srcset -m.webp·lazy), 대표 사진 → 구분선 아래 `<!-- mg:hero -->`(fetchpriority high), og:image → `<slug>-01-og.jpg`, `<!-- mg:facility -->` 마커를 원장 카드 앞에 둠. `site.css` 에 `.mg-hero/.mg-fig/figcaption`.
- `scripts/magazine/build.py`: `frag_facility()`(FACILITY 표 4장) 를 칼럼 전부의 `mg:facility` 에 생성, 마커 없는 옛 칼럼은 `apply()` 가 원장 카드 앞에 한 번 만들어 줌. `publish()` 는 posts.json 의 손으로 넣은 값(featured)을 유지.
- `webp.py` body 역할은 4:3 크롭으로 통일(세로 사진을 본문 폭 가득 넣으면 너무 길어짐). `_common/lobby.webp` 추가(common.csv 6행).
- 글: 발행본 문장 그대로 + 소제목 4개 + FAQ 3개(본문 문장을 Q/A 로 옮긴 것, 새 사실 없음) + 마무리에 개인차·예약·시술 링크 한 문장. title·description 은 발행본 값을 `seotitle/seodesc` 로 유지. JSON-LD 는 Article+FAQPage 로 바뀜(의도).
- 결과: 사진 5장 338KB, 모바일 LCP 1.2초, CLS 0.03, 가로 넘침 0, lint 0건, check_theme 기준선 재저장.
- 남은 것: 9(사용자 확인·푸시) · 10(editorial 문서는 아래 한 줄로 갈음 → 나머지 21편 `magazine-launch.md` B2~C). 면도기 컷·병원 외관은 2차 촬영.
