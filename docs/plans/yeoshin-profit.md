# 여신티켓 광고비 대비 정산 계산 작업 계획   (명세: docs/specs/yeoshin-profit.md)

- [x] 1. (충전 내역 없음 → params.csv 에 ROAS 2.2·결제/포인트 1.078 가정, 2026-12-09) 원본 정리: `Downloads/티켓내역_20261201_153616.xlsx` → `data/kkeut/yeoshin/raw/`, 충전 내역을 `data/kkeut/yeoshin/charges.csv`(충전일,결제액,포인트,ROAS)로 입력, 파라미터 `params.csv`(본사율·팁 단가·원가율·PG율·취소 포함 여부).
      파일: data/kkeut/yeoshin/ / 확인: git status 에 안 보임(data/* 제외) / 의존: 사용자 충전 내역
- [x] 2. `scripts/kkeut/ys_load.py`: 티켓내역 → `tickets.csv`(구매일·사용일·상태·사용현황·티켓명·이벤트명·품목·샷수·티켓금액·결제금액·취소사유·취소구분·고객키 해시). 검산: 행 수 8,174, 사용 현황 분포가 원본과 같음.
      파일: scripts/kkeut/ys_load.py / 확인: 콘솔 검산 5개 OK / 의존: 1
- [x] 3. `scripts/kkeut/ys_profit.py` 계산부: 충전 구간 단가 배정, 행 단위 광고비·정산·팁, A/B/C 집계를 파이썬으로 먼저 계산해 콘솔에 만 원 단위로 출력(결론부터, 가정 표시).
      파일: scripts/kkeut/ys_profit.py / 확인: A 월별 3행 합계가 행 단위 합과 일치, B 비율 합 100% / 의존: 2
- [x] 4. 엑셀 출력: 입력_파라미터(노란 칸)·입력_티켓·A·B·C·요약 시트를 SUMIFS/INDEX-MATCH 수식으로. 파이썬 값과 수식 결과가 같은지 `expected-yeoshin.csv` 로 손검산.
      파일: scripts/kkeut/ys_profit.py, 끗한의원_여신티켓_손익_2026-10~11.xlsx / 확인: Excel 로 열어 노란 칸 바꾸면 남은 돈이 따라 바뀜 / 의존: 3
- [x] 5. (2026-12-09 완성, 차트 결제내역 10~11월 · 일치 884/1,716 · D 남는 돈 2,077만) D 절(닥터팔레트 결제 CSV 도착 뒤): 이름 첫 글자+전화 뒤 4자리 매칭, 기존 환자/첫 유입 구분, 월별 추가 결제 남는 돈, A 와 합친 표 2개.
      파일: scripts/kkeut/ys_chart_load.py, ys_profit.py --chart / 확인: 매칭률·전화 가려진 행 수 보고 / 의존: 닥터팔레트 결제 CSV
- [x] 6. README·메모리: `scripts/kkeut/README.md` 에 절차 추가, 산출물 OneDrive 사본.
      의존: 4

## 위험 요소
- 충전 구간 밖 구매(예: 9월 초 구매인데 첫 충전이 그 뒤)는 단가를 가정해야 한다 → 표에 "가정" 열.
- 티켓명 → 품목 분류는 키워드 규칙이라 "그 외"가 생긴다. 분류표를 CSV 로 두어 고칠 수 있게.
- 부분 취소(72건)는 티켓 금액이 음수 행으로 따로 있는지 확인 필요(절댓값 합 규칙 적용 전).
- 11월 대시보드·10월 분석표의 여신 판매액과 이 계산이 다를 수 있음 → 대조 한 줄.
