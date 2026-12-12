# 끗한의원 마케팅 분석표 — 월간 재실행 절차

산출물: `끗한의원_마케팅분석표_<YYYY년M월>.xlsx` (프로젝트 루트 · OneDrive `01_클라이언트/끗한의원/` 사본).
입력은 `data/kkeut/<YYYY-MM>/`, 스크립트는 `scripts/kkeut/`. 프로젝트 루트에서 Git Bash 로 실행, Python 은 `-X utf8 -I`.

## 1. 원자료 넣기 — `data/kkeut/<월>/raw/`
- 차트 프로그램 `매출자료(세무)_<월>.xlsx` (시트: 매출 요약(세무) · 결제수단별 · 거래 상세 · 회원권 판매).
- 네이버 플레이스 리포트 · 네이버 검색광고 · 여신티켓 광고관리 화면을 `raw/screenshots/` 에. 다운로드(CSV)가 되면 그것을 우선.

## 2. 입력 CSV 만들기 — `data/kkeut/<월>/`
| 파일 | 내용 | 만드는 법 |
|---|---|---|
| `sales-<월>.csv` | 거래 상세 정규화(환자키 해시, 실수납·회계매출·충전 분리) | `python -X utf8 -I scripts/kkeut/sales_load.py "data/kkeut/<월>/raw/매출자료(세무)_<월>.xlsx" data/kkeut/<월>/sales-<월>.csv` → 5개 검산 전부 OK 여야 함 |
| `summary-<월>.csv` | 매출 요약(세무) 시트의 헤드라인 12개 | 전월 파일 복사 후 값만 교체 (항목명은 그대로) |
| `channel-<월>.csv` | 플레이스·검색광고·여신티켓 지표 (월, 채널, 지표, 값, 전월값, 기간, 출처) | 화면에서 전사. 지표명은 전월과 같게(수식이 `월|채널|지표` 키로 찾음) |
| `unni-events-<월>.csv` | 여신티켓 이벤트별 상위 20건 | 화면에서 전사 |
| `findings-<월>.csv` | 대시보드 '핵심 발견 [초안]' (구분, 내용) | 숫자 확인 후 작성 |
| `sources.csv` | 자료 출처·확보 상태 | 갱신 |

## 3. 생성
```bash
python -X utf8 -I scripts/kkeut/build_report.py --month 2026-10 --data data/kkeut/2026-10 --out "끗한의원_마케팅분석표_2026년10월.xlsx"
```
- 시트 12개: 대시보드 · 요약 · 매출 구조 · 채널 퍼널 · 비용·효율 · 여신티켓 이벤트 · 환자 지표 · 자료 출처 · 입력_매출 · 입력_환자 · 입력_채널 · 입력_가정.
- 집계는 전부 수식(SUMIFS·COUNTIFS·AVERAGEIFS·INDEX/MATCH·MAXIFS). **LibreOffice 가 없어 자동 재계산 검증은 못 한다** → Excel 로 열어 `expected-<월>.csv`(기대값 목록)와 대조한다. 기대값은 빌드 후 아래로 만든다.
- 가정값(내원율·여신티켓 정산율·광고비·운영비)은 `입력_가정` 노란 칸. 바꾸면 채널 퍼널·ROAS 가 따라 바뀐다.

## 4. 검증 (손검산)
빌드 때 쓴 스크립트는 세션 기록에 있으며, 핵심은: `sales-<월>.csv` 로 실수납 합·회계매출 합·결제 건수·고유 환자·재방문·객단가·영업일수·요일 평균·결제수단·수납자·금액 분포·ROAS·귀속 매출·파레토·여신티켓 카테고리를 계산해 `expected-<월>.csv` 에 저장하고, Excel 에서 같은 셀을 읽어 비교한다.

## 알려진 한계 (2026-11-04)
- 시술 항목별 매출·신규/재진·내원 경로는 차트 출력에 없어 제외. 채널 귀속 매출은 가정값 기반 '추정'.
- 여신티켓은 집계 기간(10.07~11.03)이 달력월과 다르고, 광고비·정산서 미확보. 차트 수납에 포함되는지 미확인 → 순매출과 합산하지 않음.
- 환불은 거래 행 기준(10,451,760)·세무 처리일 기준(9,497,840)·회계 기준(8,913,650)이 서로 다르다. 헤드라인은 요약 시트 값.
- 결과 파일에 환자명·ID 없음(해시). `data/kkeut/` 는 공유 금지.

## 여신티켓 광고비 대비 정산(남는 돈) — `ys_load.py` → `ys_profit.py`
명세 `docs/specs/yeoshin-profit.md`, 첫 회차 2026-10~11(2026-12-09, 사용자 결정: 9월 제외).
1. 여신티켓 파트너 → 티켓내역 xlsx 내려받아 `data/kkeut/yeoshin/raw/` 에. `python -X utf8 -I scripts/kkeut/ys_load.py <xlsx> data/kkeut/yeoshin/tickets.csv` — 품목(키워드 규칙)·샷수·행방·취소구분을 붙이고 고객키는 해시(이름 첫 글자+전화 뒤 4자리, 전화가 다 가려진 행은 빈 키).
2. `data/kkeut/yeoshin/params.csv` 의 가정값 확인: ROAS·결제/포인트 비율(충전 내역이 오면 교체), 본사율 0.10, PG율 0.02409(7월 정산서), 팁 단가(슈링크 132·볼뉴머 625·올타이트 275), 원가율 0.09, 기준일(내려받은 날).
3. `python -X utf8 -I scripts/kkeut/ys_profit.py data/kkeut/yeoshin/tickets.csv data/kkeut/yeoshin/params.csv --from YYYY-MM-01 --to YYYY-MM-30 --out 끗한의원_여신티켓_손익_<기간>.xlsx` → 콘솔(결론부터, 만 원)·`*_expected.csv`(→ `data/kkeut/yeoshin/expected-<기간>.csv` 로 옮김)·엑셀(요약·입력_파라미터 노란 칸·입력_티켓·A_월별손익·B_판매행방·C_품목별, 전부 SUMIFS 수식).
4. 검산: Excel COM 으로 열어 오류 셀 0, A 시트 값 = expected csv. 산출물은 OneDrive `01_클라이언트/끗한의원/` 에 사본.
- 규칙: 판매액=|티켓 금액|(취소 포함), 광고비=판매액×(결제액÷포인트÷ROAS), 정산=사용 티켓의 (티켓 금액−결제 금액×2.409%), 팁=샷×단가(슈링크·볼뉴머·올타이트만), 부가세=(정산−광고비−본사−팁)÷11. A 는 사용한 달(광고비만 판매한 달), B·C 는 판매한 달 기준.
- D 절(여티 손님의 병원 추가 결제, 2026-12-09 완성): 다른 AI 가 닥터팔레트 '통계 > 결제 > 결제내역' 에서 항목 행으로 내려받은 `raw/차트_결제내역_<기간>.xlsx`(환자명·전화 뒤 4자리 포함, 지시문 `docs/specs/chart-payment-export-prompt.md`) → `python -X utf8 -I scripts/kkeut/ys_chart_load.py <xlsx> data/kkeut/yeoshin/tickets.csv data/kkeut/yeoshin/chart-<기간>.csv`(개인정보 버리고 고객키 해시 + 여신 첫 구매일 대비 매칭·시점·구분) → `ys_profit.py ... --chart data/kkeut/yeoshin/chart-<기간>.csv` 가 입력_차트·D_추가결제 시트와 요약 D 절을 추가한다.
  규칙: 포함 = 결제완료 · '여신' 항목 제외 · 회원권 충전(선수금) 제외 · 매칭 · 여티 첫 구매일 이후. 공급가 = 항목 금액 ÷ (1+부가세율), 남는 돈 = 공급가 × (1 − 원가율 − 차감률 11%). 첫 유입/기존 환자는 차트 기간 안에서만 판정(그 전 내원 모름). 키 중복(동명·뒤 4자리 같음)은 표시만.
- 엑셀 비고 칸 글이 `=` 로 시작하면 Excel 이 수식으로 읽어 오류 셀이 된다(2026-12-09 수정).

## 전체 매출·채널 기여표 — `clinic_profit.py` (닥터팔레트 기준, 2026-12-09)
명세 `docs/specs/clinic-profit.md`. 여신 파일과 분리된 두 번째 파일 `끗한의원_전체매출_<기간>.xlsx`.
1. 위 여신 절차로 `tickets.csv` · `expected-<기간>.csv`(여신 A·D 검산값) 를 만들고, `ys_chart_load.py ... --sales raw/차트_티켓판매_<기간>.xlsx` 로 `chart-<기간>.csv`(시술그룹 포함) 를 만든다.
2. `python -X utf8 -I scripts/kkeut/clinic_profit.py data/kkeut/yeoshin/chart-<기간>.csv data/kkeut/yeoshin/expected-<기간>.csv data/kkeut/yeoshin/params.csv --from YYYY-MM-01 --to YYYY-MM-30 --out 끗한의원_전체매출_<기간>.xlsx` → 콘솔 + `*_expected.csv`(→ `expected-clinic-<기간>.csv`) + 엑셀(요약 · 입력_파라미터 · 입력_여신(여신 결과를 값으로, 노란 칸) · 입력_차트 · 고객 · E_전체매출 · F_시술그룹 · G_고객구분 · H_채널기여).
3. 기준: 매출 = 결제완료 시술권 항목(VAT 포함), 회원권 충전은 선수금으로 분리, 환불 별도. 전체 = 시술 매출 + 여신 정산. 여티 손님 = 여신 매칭(884명). 그 외 손님은 매출·공급가까지만(남는 돈 공식 없음, 네이버 광고비 미포함 — 사용자 결정). 결제 건수 = 대표행, 고객 수 = 매출 > 0.
4. 검산: Excel COM 오류 셀 0, E 월별 매출·건수·고객 수 = expected-clinic csv.

## 간단 손익표 — `pnl_simple.py` (2026-12-11)
사용자 요청 "간단하게 우리 손익이 얼마인지". 한 장짜리 `끗한의원_손익_간단_<기간>.xlsx`(손익 · 입력 · 계획).
`python -X utf8 -I scripts/kkeut/pnl_simple.py data/kkeut/yeoshin/expected-clinic-<기간>.csv data/kkeut/yeoshin/expected-<기간>.csv data/kkeut/yeoshin/params.csv data/kkeut/<월>/channel-<월>.csv ... --out 끗한의원_손익_간단_<기간>.xlsx`
- 매출(시술 + 여신 정산) − 변동 비용(여신 광고·본사·팁, 네이버 광고, 원가율 9%, 부가세 ÷11) = 광고·수수료·원가·부가세 뺀 이익 − 고정비(노란 칸: 임대·인건비·장비·공과금·세무·마케팅 용역·카드 수수료) = 영업이익. 고정비는 자료가 없어 비어 있음(0) → '계획' 시트의 자료 목록대로 채운다.
- 앞 두 파일(전체매출·여신 손익)의 검산 csv 를 입력으로 쓰므로 그 둘을 먼저 만든다.
