# 시술 메뉴 썸네일 카드 축소 작업 계획

작성일: 2026-12-12 · 요청: "메뉴 배너(시술 메뉴 썸네일 격자)가 너무 커서 사이즈를 줄이면 좋겠다" · 상태: **계획, 승인 대기**
명세: 따로 없음(요청 한 줄). 앞 작업: `docs/plans/treatment-menu-nav.md`(2차, 구현 완료·미커밋)

## 0. 지금 상태
- 격자는 `scripts/mainsite/build.py` 의 `cards_grid()` 한 함수가 만들고, 시술 11쪽의 `<!-- ts:cards -->` 와 `treatments.html`(99장) 양쪽에 같은 마크업으로 들어간다.
- 클래스: `grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-x-5 gap-y-8`, 컨테이너 1240px → 데스크톱 카드 한 변 **약 295px**(1240 − 20×3 ÷ 4). 썸네일 원본은 800×800 WebP(약 29KB).
- 카드 이름 글자 14px(`text-[14px]`), 모바일(390px)은 2열 ≈ 170px.

## 1. 결정해 주실 것 (권장안으로 "계속" 하시면 그대로)
| 번호 | 질문 | 권장 |
|---|---|---|
| D1 | 데스크톱 열 수 | **5열(카드 약 232px, 지금의 78%)**. 6열(약 193px, 65%)도 가능하지만 썸네일에 박힌 문구("마이크로웨이브로 비대칭까지…")가 작아져 읽기 어려워진다. 리프팅 쪽은 5시술+상담 1 = 6장이라 5열이면 2줄(5+1), 6열이면 1줄. |
| D2 | 태블릿·모바일 | 768~1023px 4열(지금 3열), 640~767px 3열, 모바일(<640) **2열 유지**. 모바일은 카드가 이미 170px 라 더 줄이면 이름이 세 줄로 접힌다. |
| D3 | 간격·글자 | 열이 늘어나는 만큼 간격 `gap-x-5 gap-y-8` → `gap-x-4 gap-y-6`, 이름 글자 14px → 13px. |
| D4 | 적용 범위 | 시술 11쪽 + `treatments.html` **둘 다**(같은 함수). 첫 화면(index) 시술 카드 11개와 시술 상세 99쪽의 큰 썸네일은 손대지 않음. |

## 2. 작업 (조각 셋, 합쳐 약 40분)
- [ ] 1. `cards_grid()`·`card()` 클래스를 바꾸고 build.py 로 12쪽 재생성
      파일: `scripts/mainsite/build.py` 91행(격자 `grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-x-4 gap-y-6`), 88행(이름 `text-[13px]`) → `python -X utf8 -I scripts/mainsite/build.py`
      확인: `git diff --stat` 이 build.py + 시술 11쪽 + treatments.html 만, diff 내용이 격자 `<div class="grid …">` 줄과 `<p class="kr mt-2.5 …">` 글자 크기뿐(href·alt·width·height 불변). 줄바꿈 LF 유지
      의존: 없음
- [ ] 2. 정적 Tailwind 재생성 + 테마 검사
      파일: `node scripts/theme/tailwind_extract.js` → `assets/tailwind.css` 에 `sm:grid-cols-3`·`lg:grid-cols-5`·`gap-y-6` 가 새로 들어가는지 grep → `python -X utf8 -I scripts/check_theme.py check`(href·메타 불변이라 통과 예상, 바뀐 것이 있으면 사유 확인 후 `baseline`)
      확인: tailwind.css 에 세 클래스 있음, check_theme 통과
      의존: 1
- [ ] 3. 스크린샷으로 크기 확인 → 사용자 브라우저 확인
      파일: 로컬 서버(8787) 띄우고 `node scripts/theme/shot.js` 로 `lifting.html`·`treatments.html` 데스크톱 1280 + 모바일 390(가로 넘침 0 확인)
      확인: 데스크톱 카드 한 변 약 230px, 리프팅 격자가 5+1 로 보임, 모바일 2열 그대로·넘침 0 → 사용자가 화면 보고 OK
      의존: 2

## 3. 위험 요소
- `lg:grid-cols-5` 등 새 클래스는 정적 tailwind.css 에 없으므로(확인함: 0건) 2번을 빠뜨리면 데스크톱에서 4열 그대로 보인다.
- `treatments.html` 은 카테고리 15개·99장이라 열이 늘면 마지막 줄 빈 칸이 생기는 카테고리가 바뀐다(모양만, 기능 영향 없음).
- 썸네일은 800px 그대로 두어도 232px 칸의 2배 해상도(464px)를 넉넉히 넘으므로 다시 만들 필요 없음. 용량 절감(800→480px)은 이번 범위 밖, 필요하면 `pull.py` 에서 따로.
- 커밋은 앞 작업(2차 메뉴 구조)과 함께 사용자 요청 시.

## 4. 안 바꾸는 것
- 격자 밖 마크업(제목 띠·"전체 시술 메뉴" 링크), 시술 11쪽의 title·description·canonical·JSON-LD·h1, 첫 화면 카드, 상세 99쪽.
