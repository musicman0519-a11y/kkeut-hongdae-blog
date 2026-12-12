"""여신티켓 광고비 대비 정산(남는 돈) — 계산 + 수식 살아 있는 엑셀.

사용법: python -X utf8 -I scripts/kkeut/ys_profit.py data/kkeut/yeoshin/tickets.csv data/kkeut/yeoshin/params.csv --from 2026-09-01 --to 2026-11-30 --out <xlsx>

규칙(사용자 프롬프트 2026-12-09):
 1. 판매액 = |티켓 금액| 합(취소 포함 — 취소·재구매도 광고 포인트에서 차감). params 의 취소포함=N 이면 취소 행 제외.
 2. 판매 1원당 광고비 = 충전 결제액 ÷ 받은 포인트 ÷ ROAS. 충전 내역이 없어 **단일 ROAS 가정**(params: ROAS, 결제포인트비율).
 3. 정산 = 사용된 티켓의 (티켓 금액 − 결제 금액 × PG율 2.409%). 할인분은 여신이 예치금으로 보전하므로 정가 기준.
 4. 팁 = 사용된 티켓의 샷 수 × 샷당 팁(올타이트·슈링크·볼뉴머).
 5. 부가세 = (정산 − 광고비 − 본사 − 팁) ÷ 11.   6. 남은 돈 = 정산 − 광고비 − 본사 − 팁 − 부가세.
 A. 월별 손익은 '사용한 달' 기준: 정산·팁·본사는 그 달에 쓰인 티켓, 광고비는 그 달 판매분.
 B. 판매 행방은 '판매한 달' 기준, 실결제(|결제 금액|) 비율.   C. 품목별 판매·취소율·팁.
엑셀: 입력_파라미터(노란 칸) · 입력_티켓 · A_월별손익 · B_판매행방 · C_품목별 · 요약(민감도). 집계는 전부 SUMIFS/COUNTIFS 수식.
"""
import sys, csv, argparse, datetime, collections
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as L

FONT = "맑은 고딕"
HEAD = PatternFill("solid", fgColor="1F4E78"); INPUT = PatternFill("solid", fgColor="FFFF00"); KPI = PatternFill("solid", fgColor="E2EFDA"); NOTE = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="BFBFBF"); BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WON = '#,##0"원";[Red]-#,##0"원"'; MAN = '#,##0"만";[Red]-#,##0"만"'; NUM = "#,##0"; PCT = "0.0%"; DEC = "0.0000"
TIP_ITEMS = ["올타이트", "슈링크", "볼뉴머"]
FATES = ["사용", "예약중", "미사용 3주 안", "미사용 3주 넘음", "취소"]
CANCELS = ["재구매·결제수단 변경", "현장 결제 예정", "그 외(진짜 취소)"]


def f(size=10, bold=False, color="000000"): return Font(name=FONT, size=size, bold=bold, color=color)


class Sheet:
    def __init__(self, wb, title, widths, head, note=""):
        self.ws = wb.create_sheet(title); self.r = 1
        for i, w in enumerate(widths, 1): self.ws.column_dimensions[L(i)].width = w
        self.ws.cell(1, 1, head).font = f(13, True); self.r = 2
        if note: self.ws.cell(2, 1, note).font = f(9, color="595959"); self.r = 3
        self.r += 1

    def header(self, labels):
        for i, l in enumerate(labels, 1):
            c = self.ws.cell(self.r, i, l); c.font = f(10, True, "FFFFFF"); c.fill = HEAD; c.border = BORDER; c.alignment = Alignment(wrap_text=True, vertical="center")
        self.r += 1

    def row(self, vals, fmts=None, bold=False, fill=None):
        for i, v in enumerate(vals, 1):
            if v is None: continue
            c = self.ws.cell(self.r, i, v); c.font = f(10, bold); c.border = BORDER
            if fmts and i - 1 < len(fmts) and fmts[i - 1]: c.number_format = fmts[i - 1]
            if fill: c.fill = fill
        self.r += 1; return self.r - 1

    def text(self, s, bold=False):
        self.ws.cell(self.r, 1, s).font = f(10, bold); self.r += 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tickets"); ap.add_argument("params"); ap.add_argument("--from", dest="d0", required=True); ap.add_argument("--to", dest="d1", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--chart", default="", help="ys_chart_load.py 가 만든 차트 결제 CSV (D 절). 없으면 D 절 생략")
    a = ap.parse_args()
    P = {r["키"]: r["값"] for r in csv.DictReader(open(a.params, encoding="utf-8-sig"))}
    PN = {k: float(v) for k, v in P.items() if k not in ("취소포함", "비고", "기준일")}
    PN.setdefault("부가세율", 0.10); PN.setdefault("차감률", 0.11)
    chart = list(csv.DictReader(open(a.chart, encoding="utf-8-sig"))) if a.chart else []
    rows_all = list(csv.DictReader(open(a.tickets, encoding="utf-8-sig")))
    months = []
    d = datetime.date.fromisoformat(a.d0)
    while d <= datetime.date.fromisoformat(a.d1):
        months.append(d.strftime("%Y-%m")); d = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    rows = [r for r in rows_all if r["구매월"] in months or r["사용월"] in months]
    inc_cancel = P.get("취소포함", "Y").upper() == "Y"
    unit = PN["결제포인트비율"] / PN["ROAS"]          # 판매 1원당 광고비
    tip_of = {"올타이트": PN["팁_올타이트"], "슈링크": PN["팁_슈링크"], "볼뉴머": PN["팁_볼뉴머"]}

    # ── 파이썬 계산(검산용·콘솔)
    def calc(r):
        sale = int(r["판매액"]) if (inc_cancel or r["행방"] != "취소") else 0
        ad = sale * unit
        used = r["사용현황"] == "사용"
        settle = (int(r["티켓금액"]) - int(r["결제금액"]) * PN["PG율"]) if used else 0.0
        tip = int(r["샷수"]) * tip_of.get(r["품목"], 0) if used else 0.0
        return sale, ad, settle, tip
    A = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in rows:
        sale, ad, settle, tip = calc(r)
        if r["구매월"] in months: A[r["구매월"]]["판매액"] += sale; A[r["구매월"]]["광고비"] += ad
        if r["사용월"] in months: A[r["사용월"]]["정산"] += settle; A[r["사용월"]]["팁"] += tip
    tot = collections.defaultdict(float)
    print(f"== 여신티켓 손익 {a.d0}~{a.d1} (가정: ROAS {PN['ROAS']:.0%}, 결제÷포인트 {PN['결제포인트비율']}, 단가 {unit:.4f}원/원, 본사 {PN['본사율']:.0%}, 취소 {'포함' if inc_cancel else '제외'})")
    print(f"{'월':8}{'정산':>10}{'광고비':>10}{'본사':>8}{'팁':>7}{'부가세':>8}{'남은돈':>9}  광고비100만당")
    for m in months:
        x = A[m]; hq = x["정산"] * PN["본사율"]; vat = (x["정산"] - x["광고비"] - hq - x["팁"]) / 11; net = x["정산"] - x["광고비"] - hq - x["팁"] - vat
        for k, v in (("정산", x["정산"]), ("광고비", x["광고비"]), ("본사", hq), ("팁", x["팁"]), ("부가세", vat), ("남은돈", net), ("판매액", x["판매액"])): tot[k] += v
        print(f"{m:8}{x['정산']/1e4:10,.0f}{x['광고비']/1e4:10,.0f}{hq/1e4:8,.0f}{x['팁']/1e4:7,.0f}{vat/1e4:8,.0f}{net/1e4:9,.0f}  {net/x['광고비']*1e6/1e4 if x['광고비'] else 0:,.0f}만")
    print(f"{'합계':8}{tot['정산']/1e4:10,.0f}{tot['광고비']/1e4:10,.0f}{tot['본사']/1e4:8,.0f}{tot['팁']/1e4:7,.0f}{tot['부가세']/1e4:8,.0f}{tot['남은돈']/1e4:9,.0f}  {tot['남은돈']/tot['광고비']*1e6/1e4:,.0f}만  (단위 만원)")
    # 민감도
    for roas in (2.0, 2.2, 2.5, 3.0):
        u = PN["결제포인트비율"] / roas; ad = tot["판매액"] * u; hq = tot["정산"] * PN["본사율"]
        net = (tot["정산"] - ad - hq - tot["팁"]) * 10 / 11
        print(f"  ROAS {roas:.0%}: 광고비 {ad/1e4:,.0f}만 → 남은 돈 {net/1e4:,.0f}만")
    # D 절(파이썬 검산): 매칭 손님의 첫 구매 이후 병원 결제(결제완료 · 여신 항목 제외 · 회원권 충전 제외)
    D = collections.defaultdict(lambda: collections.defaultdict(float))
    d_margin = 1 - PN["원가율"] - PN["차감률"]
    def included(r): return r["매칭"] == "Y" and r["시점"] == "이후" and r["상태"] == "결제완료" and r["여신항목"] == "N" and r["항목유형"] != "회원권"
    for r in chart:
        if included(r) and r["결제월"] in months:
            sup = int(r["항목금액"]) / (1 + PN["부가세율"])
            D[r["결제월"]]["공급가"] += sup
            if r["구분"] == "첫 유입": D[r["결제월"]]["첫유입공급가"] += sup
    if chart:
        print(f"== D. 여티 손님의 병원 추가 결제 (공급가 = 항목 금액 ÷ {1+PN['부가세율']:.2f}, 남는 돈 = 공급가 × {d_margin:.0%})")
        print(f"{'월':8}{'공급가':>10}{'남는돈D':>10}{'A남은돈':>10}{'합계':>10}  첫유입만 남는돈/합계")
        tD = collections.defaultdict(float)
        for m in months:
            x = A[m]; hq = x["정산"] * PN["본사율"]; netA = (x["정산"] - x["광고비"] - hq - x["팁"]) * 10 / 11
            netD = D[m]["공급가"] * d_margin; netF = D[m]["첫유입공급가"] * d_margin
            for k, v in (("공급가", D[m]["공급가"]), ("D", netD), ("A", netA), ("F", netF)): tD[k] += v
            print(f"{m:8}{D[m]['공급가']/1e4:10,.0f}{netD/1e4:10,.0f}{netA/1e4:10,.0f}{(netA+netD)/1e4:10,.0f}  {netF/1e4:,.0f} / {(netA+netF)/1e4:,.0f}")
        print(f"{'합계':8}{tD['공급가']/1e4:10,.0f}{tD['D']/1e4:10,.0f}{tD['A']/1e4:10,.0f}{(tD['A']+tD['D'])/1e4:10,.0f}  {tD['F']/1e4:,.0f} / {(tD['A']+tD['F'])/1e4:,.0f}  (단위 만원)")
    # 검산 저장
    with open(a.out.rsplit(".", 1)[0] + "_expected.csv", "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp); w.writerow(["월", "정산", "광고비", "본사", "팁", "부가세", "남은돈", "D공급가", "D남는돈", "D첫유입남는돈"])
        for m in months:
            x = A[m]; hq = x["정산"] * PN["본사율"]; vat = (x["정산"] - x["광고비"] - hq - x["팁"]) / 11
            w.writerow([m, round(x["정산"]), round(x["광고비"]), round(hq), round(x["팁"]), round(vat), round(x["정산"] - x["광고비"] - hq - x["팁"] - vat),
                        round(D[m]["공급가"]), round(D[m]["공급가"] * d_margin), round(D[m]["첫유입공급가"] * d_margin)])

    # ── 엑셀
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    # 입력_파라미터
    G = Sheet(wb, "입력_파라미터", [30, 16, 70], "입력 · 가정값 (노란 칸만 고치면 전체 수식이 따라 바뀝니다)", "충전 내역이 없어 ROAS 하나로 가정했습니다. 충전 구간별 단가를 쓰려면 B6 단가를 구간 평균으로 바꾸거나 입력_티켓의 '단가' 열을 구간별로 채우세요.")
    G.header(["항목", "값", "설명"])
    cell = {}
    def prow(key, val, desc, fmt=None):
        r = G.row([key, val, desc], [None, fmt, None]); G.ws.cell(r, 2).fill = INPUT; cell[key] = f"입력_파라미터!$B${r}"
    prow("ROAS(가정)", PN["ROAS"], "여신티켓 약정 ROAS. 끗 지점은 광고비 3천만 이상 220% 보장(11월 리포트 기준) → 2.2 로 가정", "0%")
    prow("충전 결제액 ÷ 받은 포인트", PN["결제포인트비율"], "부가세 포함 결제액 ÷ 포인트. 예시 3,300만 ÷ 3,060만 = 1.078 (가정)", DEC)
    r = G.row(["판매 1원당 광고비(단가)", f"={cell['충전 결제액 ÷ 받은 포인트'].split('!')[1]}/{cell['ROAS(가정)'].split('!')[1]}", "결제액 ÷ 포인트 ÷ ROAS. 입력_티켓의 광고비 = 판매액 × 이 값"], [None, DEC, None]); cell["단가"] = f"입력_파라미터!$B${r}"
    prow("본사 수수료율", PN["본사율"], "정산액 × 이 비율", "0%")
    prow("PG 수수료율", PN["PG율"], "결제 금액 × 2.409% (7월 정산서로 검증)", "0.000%")
    prow("팁_올타이트(샷당, VAT 포함)", PN["팁_올타이트"], "우리 티켓에는 올타이트 없음(0건)", WON)
    prow("팁_슈링크(샷당)", PN["팁_슈링크"], "슈링크 'N샷' 티켓만", WON)
    prow("팁_볼뉴머(샷당)", PN["팁_볼뉴머"], "볼뉴머 'N샷' 티켓만", WON)
    prow("병원 시술 원가율", PN["원가율"], "D 절(병원 추가 결제)에서 씀. 남는 돈 = 공급가 × (1 − 원가율 − 차감률)", "0%")
    prow("D 차감률(부가세 등)", PN["차감률"], "프롬프트 기본값 11%. 남는 돈 = 공급가 × (1 − 원가율 − 이 값)", "0%")
    prow("부가세율(공급가 환산)", PN["부가세율"], "병원 결제 공급가 = 항목 금액 ÷ (1 + 부가세율). 차트 공급가액과 1,928/1,950 건 일치 확인", "0%")
    prow("취소 포함(1=포함, 0=제외)", 1 if inc_cancel else 0, "취소·재구매 행도 광고 포인트에서 차감된다는 전제(규칙 1). 0 이면 취소 행 광고비 0", "0")
    G.row(["분석 기간", f"{a.d0} ~ {a.d1}", "월별 표는 이 기간의 달만"], [None, None, None])
    G.row(["기준일(미사용 3주 판정)", P.get("기준일", "2026-12-01"), "티켓내역 내려받은 날"], [None, None, None])

    # 입력_티켓
    T = Sheet(wb, "입력_티켓", [13, 11, 9, 9, 11, 9, 13, 14, 22, 34, 11, 7, 12, 12, 12, 12, 12, 12, 10, 8, 8], "입력 · 티켓 행 (여신 티켓내역, 개인정보 없음 · 분석 기간에 판매되거나 사용된 행)", "회색 열은 원본값, 흰 열(단가·광고비·정산·팁)은 수식. 고객키는 이름 첫 글자+전화 뒤 4자리의 해시(D 절용).")
    cols = ["구매ID", "구매일", "구매월", "사용월", "사용현황", "행방", "취소구분", "품목", "이벤트명", "티켓명", "샷수", "언어", "티켓금액", "판매액", "결제금액", "단가", "광고비", "정산", "팁", "기간판매", "기간사용"]
    T.header(cols)
    t0 = T.r
    for r in rows:
        rr = T.r
        sale = int(r["판매액"])
        T.row([r["구매ID"], r["구매일"], r["구매월"], r["사용월"], r["사용현황"], r["행방"], r["취소구분"], r["품목"], r["이벤트명"], r["티켓명"], int(r["샷수"]), r["언어"], int(r["티켓금액"]), sale, int(r["결제금액"]),
               f"={cell['단가']}", f'=IF(OR({cell["취소 포함(1=포함, 0=제외)"]}=1,F{rr}<>"취소"),N{rr}*P{rr},0)',
               f'=IF(E{rr}="사용",M{rr}-O{rr}*{cell["PG 수수료율"]},0)',
               f'=IF(E{rr}="사용",K{rr}*IF(H{rr}="올타이트",{cell["팁_올타이트(샷당, VAT 포함)"]},IF(H{rr}="슈링크",{cell["팁_슈링크(샷당)"]},IF(H{rr}="볼뉴머",{cell["팁_볼뉴머(샷당)"]},0))),0)',
               "Y" if r["구매월"] in months else "N", "Y" if r["사용월"] in months else "N"],
              [None, None, None, None, None, None, None, None, None, None, NUM, None, WON, WON, WON, DEC, WON, WON, WON, None, None])
    t1 = T.r - 1
    def rng(col): return f"입력_티켓!${col}${t0}:${col}${t1}"
    C_ = {c: L(i + 1) for i, c in enumerate(cols)}
    T.ws.freeze_panes = T.ws.cell(t0, 1); T.ws.auto_filter.ref = f"A{t0-1}:{L(len(cols))}{t1}"

    # 입력_차트 (D 절) — 병원 차트 결제 항목 행, 개인정보 없음
    if chart:
        Hc = Sheet(wb, "입력_차트", [9, 11, 9, 9, 8, 44, 7, 12, 12, 12, 7, 11, 6, 6, 9, 6],
                   "입력 · 병원 차트 결제 항목 행 (통계 > 결제 > 결제내역, 항목마다 1행 · 개인정보 없음)",
                   "고객키 = 이름 첫 글자 + 전화 뒤 4자리의 해시(여신 입력_티켓과 같은 규칙). 매칭·시점·구분은 여신 첫 구매일(취소 제외)과 비교해 미리 채움. 포함 = 결제완료 · 여신 항목 아님 · 회원권 충전 아님 · 매칭 · 첫 구매 이후.")
        dcols = ["결제ID", "결제일", "결제월", "상태", "항목유형", "항목명", "여신항목", "항목금액", "공급가", "고객키", "키중복", "여티첫구매일", "매칭", "시점", "구분", "포함"]
        Hc.header(dcols)
        h0 = Hc.r
        for r in chart:
            rr = Hc.r
            Hc.row([r["결제ID"], r["결제일"], r["결제월"], r["상태"], r["항목유형"], r["항목명"], r["여신항목"], int(r["항목금액"]),
                    f'=H{rr}/(1+{cell["부가세율(공급가 환산)"]})', r["고객키"], r["키중복"], r["여티첫구매일"], r["매칭"], r["시점"], r["구분"],
                    f'=IF(AND(D{rr}="결제완료",G{rr}="N",E{rr}<>"회원권",M{rr}="Y",N{rr}="이후"),"Y","N")'],
                   [None, None, None, None, None, None, None, WON, WON, None, None, None, None, None, None, None])
        h1 = Hc.r - 1
        def rngD(col): return f"입력_차트!${col}${h0}:${col}${h1}"
        D_ = {c: L(i + 1) for i, c in enumerate(dcols)}
        Hc.ws.freeze_panes = Hc.ws.cell(h0, 1); Hc.ws.auto_filter.ref = f"A{h0-1}:{L(len(dcols))}{h1}"

    # A_월별손익
    S = Sheet(wb, "A_월별손익", [10, 14, 14, 12, 10, 12, 14, 16, 14], "A. 월별 손익 — 사용한 달 기준 (정산·팁·본사 = 그 달에 쓰인 티켓, 광고비 = 그 달 판매분)", "남은 돈 = 정산 − 광고비 − 본사 − 팁 − 부가세, 부가세 = (정산 − 광고비 − 본사 − 팁) ÷ 11. 단위 원.")
    S.header(["월", "정산", "광고비", "본사", "팁", "부가세", "남은 돈", "광고비 100만 원당 남은 돈", "판매액(참고)"])
    a0 = S.r
    for m in months:
        rr = S.r
        S.row([m, f'=SUMIFS({rng(C_["정산"])},{rng(C_["사용월"])},A{rr})', f'=SUMIFS({rng(C_["광고비"])},{rng(C_["구매월"])},A{rr})', f'=B{rr}*{cell["본사 수수료율"]}', f'=SUMIFS({rng(C_["팁"])},{rng(C_["사용월"])},A{rr})',
               f"=(B{rr}-C{rr}-D{rr}-E{rr})/11", f"=B{rr}-C{rr}-D{rr}-E{rr}-F{rr}", f"=IFERROR(G{rr}/C{rr}*1000000,0)", f'=SUMIFS({rng(C_["판매액"])},{rng(C_["구매월"])},A{rr})'],
              [None, WON, WON, WON, WON, WON, WON, WON, WON])
    a1 = S.r - 1
    S.row(["합계"] + [f"=SUM({L(c)}{a0}:{L(c)}{a1})" for c in range(2, 8)] + [f"=IFERROR(G{S.r}/C{S.r}*1000000,0)", f"=SUM(I{a0}:I{a1})"], [None] + [WON] * 8, bold=True, fill=KPI)
    S.r += 1; S.text("※ 정산은 사용된 티켓의 정가 기준(할인분은 여신이 예치금으로 보전). 광고비는 충전 내역이 없어 ROAS 하나로 가정한 값 — 입력_파라미터 B4·B5 를 실제 충전 내역으로 바꾸면 전부 따라 바뀝니다.")

    # B_판매행방
    B = Sheet(wb, "B_판매행방", [10, 13, 12, 12, 13, 13, 12, 14, 12, 13, 12], "B. 판매가 어디로 갔나 — 판매한 달 기준, 실결제(결제 금액) 비율", "미사용 3주 = 기준일 기준 구매 21일 이내. '미사용 3주 넘음'에는 기간만료 포함. 취소는 취소 사유로 셋으로 나눔.")
    B.header(["월", "실결제 합"] + FATES + CANCELS)
    b0 = B.r
    for m in months:
        rr = B.r
        vals = [m, f'=SUMIFS({rng(C_["결제금액"])},{rng(C_["구매월"])},A{rr})']
        vals += [f'=IFERROR(SUMIFS({rng(C_["결제금액"])},{rng(C_["구매월"])},$A{rr},{rng(C_["행방"])},"{ft}")/$B{rr},0)' for ft in FATES]
        vals += [f'=IFERROR(SUMIFS({rng(C_["결제금액"])},{rng(C_["구매월"])},$A{rr},{rng(C_["취소구분"])},"{cg}")/$B{rr},0)' for cg in CANCELS]
        B.row(vals, [None, WON] + [PCT] * 8)
    b1 = B.r - 1
    rr = B.r
    B.row(["합계", f"=SUM(B{b0}:B{b1})"] + [f'=IFERROR(SUMIFS({rng(C_["결제금액"])},{rng(C_["기간판매"])},"Y",{rng(C_["행방"])},"{ft}")/$B{rr},0)' for ft in FATES]
          + [f'=IFERROR(SUMIFS({rng(C_["결제금액"])},{rng(C_["기간판매"])},"Y",{rng(C_["취소구분"])},"{cg}")/$B{rr},0)' for cg in CANCELS], [None, WON] + [PCT] * 8, bold=True, fill=KPI)
    B.r += 1; B.text("건수 기준:", True)
    B.header(["월", "판매 건수"] + FATES + CANCELS)
    for m in months:
        rr = B.r
        B.row([m, f'=COUNTIFS({rng(C_["구매월"])},A{rr})'] + [f'=COUNTIFS({rng(C_["구매월"])},$A{rr},{rng(C_["행방"])},"{ft}")' for ft in FATES] + [f'=COUNTIFS({rng(C_["구매월"])},$A{rr},{rng(C_["취소구분"])},"{cg}")' for cg in CANCELS], [None] + [NUM] * 9)

    # C_품목별
    items = [k for k, _ in collections.Counter(r["품목"] for r in rows if r["구매월"] in months).most_common()]
    Cs = Sheet(wb, "C_품목별", [14, 10, 14, 10, 10, 14, 14, 12, 12, 14], "C. 품목별 — 판매한 달 기준 판매·취소율, 사용된 티켓의 정산·팁", "취소율 = 취소 행 ÷ 판매 행(건수). 팁은 올타이트·슈링크·볼뉴머 'N샷' 티켓만.")
    Cs.header(["품목", "판매 건수", "판매액(|티켓 금액|)", "취소 건수", "취소율", "실결제 합", "광고비", "사용 건수", "정산(사용분)", "팁(사용분)"])
    c0 = Cs.r
    mc = f'{rng(C_["기간판매"])},"Y"'; mu = f'{rng(C_["기간사용"])},"Y"'
    for it in items:
        rr = Cs.r
        Cs.row([it, f'=COUNTIFS({rng(C_["품목"])},A{rr},{mc})', f'=SUMIFS({rng(C_["판매액"])},{rng(C_["품목"])},A{rr},{mc})', f'=COUNTIFS({rng(C_["품목"])},A{rr},{mc},{rng(C_["행방"])},"취소")', f"=IFERROR(D{rr}/B{rr},0)",
                f'=SUMIFS({rng(C_["결제금액"])},{rng(C_["품목"])},A{rr},{mc})', f'=SUMIFS({rng(C_["광고비"])},{rng(C_["품목"])},A{rr},{mc})',
                f'=COUNTIFS({rng(C_["품목"])},A{rr},{rng(C_["사용현황"])},"사용",{mu})',
                f'=SUMIFS({rng(C_["정산"])},{rng(C_["품목"])},A{rr},{mu})',
                f'=SUMIFS({rng(C_["팁"])},{rng(C_["품목"])},A{rr},{mu})'],
               [None, NUM, WON, NUM, PCT, WON, WON, NUM, WON, WON])
    c1 = Cs.r - 1
    Cs.row(["합계", f"=SUM(B{c0}:B{c1})", f"=SUM(C{c0}:C{c1})", f"=SUM(D{c0}:D{c1})", f"=IFERROR(D{Cs.r}/B{Cs.r},0)", f"=SUM(F{c0}:F{c1})", f"=SUM(G{c0}:G{c1})", f"=SUM(H{c0}:H{c1})", f"=SUM(I{c0}:I{c1})", f"=SUM(J{c0}:J{c1})"], [None, NUM, WON, NUM, PCT, WON, WON, NUM, WON, WON], bold=True, fill=KPI)

    # D_추가결제
    if chart:
        Dz = Sheet(wb, "D_추가결제", [10, 16, 14, 14, 14, 14, 16, 16, 18],
                   "D. 여티 손님의 병원 추가 결제 — 결제한 달 기준 (여신 티켓과 이름 첫 글자 + 전화 뒤 4자리로 맞춘 손님)",
                   "추가 결제 = 여티 첫 구매일 이후 병원 결제 중 결제완료 · '여신' 항목 제외 · 회원권 충전 제외. 공급가 = 항목 금액 ÷ (1+부가세율). 남는 돈(D) = 공급가 × (1 − 원가율 − 차감률). 단위 원.")
        Dz.header(["월", "추가 결제(VAT 포함)", "공급가", "남는 돈(D)", "A 남은 돈(여티)", "합계(A+D)", "첫 유입만: 공급가", "첫 유입만: 남는 돈", "첫 유입만 합계(A+D)"])
        dz0 = Dz.r
        marg = f'(1-{cell["병원 시술 원가율"]}-{cell["D 차감률(부가세 등)"]})'
        for k, m in enumerate(months):
            rr = Dz.r
            Dz.row([m, f'=SUMIFS({rngD(D_["항목금액"])},{rngD(D_["결제월"])},A{rr},{rngD(D_["포함"])},"Y")',
                    f'=SUMIFS({rngD(D_["공급가"])},{rngD(D_["결제월"])},A{rr},{rngD(D_["포함"])},"Y")', f"=C{rr}*{marg}", f"=A_월별손익!G{a0 + k}", f"=D{rr}+E{rr}",
                    f'=SUMIFS({rngD(D_["공급가"])},{rngD(D_["결제월"])},A{rr},{rngD(D_["포함"])},"Y",{rngD(D_["구분"])},"첫 유입")', f"=G{rr}*{marg}", f"=E{rr}+H{rr}"],
                   [None] + [WON] * 8)
        dz1 = Dz.r - 1; dzs = Dz.r
        Dz.row(["합계"] + [f"=SUM({L(c)}{dz0}:{L(c)}{dz1})" for c in range(2, 10)], [None] + [WON] * 8, bold=True, fill=KPI)
        Dz.r += 1; Dz.text("매칭 상태:", True)
        Dz.header(["항목", "값", "설명"])
        ykeys = {r["고객키"] for r in rows_all if r["고객키"] and r["행방"] != "취소"}
        ckeys = {r["고객키"] for r in chart if r["고객키"]}
        mkeys = {r["고객키"] for r in chart if r["매칭"] == "Y"}
        for lab, val, desc, fmt in (("여신 구매 고객(취소 제외, 전화 보이는 행)", len(ykeys), "티켓내역 전체 기간(6월 말~12월 1일) 기준", NUM),
                                    ("차트 결제 고객(10~11월)", len(ckeys), "결제내역에 나온 고유 고객키", NUM),
                                    ("일치한 고객", len(mkeys), "두 쪽에 같은 키가 있는 사람", NUM),
                                    ("일치율(여신 고객 기준)", "RATIO", "나머지는 10~11월에 차트 결제가 없거나(6~9월 손님 등) 키가 다름", PCT),
                                    ("그중 첫 유입", len({r["고객키"] for r in chart if r["구분"] == "첫 유입"}), "10~11월 차트에 여티 첫 구매 전 결제가 없는 사람", NUM),
                                    ("그중 기존 환자", len({r["고객키"] for r in chart if r["구분"] == "기존 환자"}), "여티 첫 구매 전에 병원 결제가 있는 사람 (차트가 10~11월만이라 그 전 내원은 못 봄)", NUM),
                                    ("키 중복 고객(동명·뒤 4자리 같음)", len({r["고객키"] for r in chart if r["키중복"] == "Y"}), "차트 안에서 같은 키에 환자번호 2개 이상. 제외하지 않고 표시만", NUM),
                                    ("포함된 항목 행", f'=COUNTIFS({rngD(D_["포함"])},"Y")', "입력_차트 포함 = Y", NUM),
                                    ("전화 가려진 행", sum(1 for r in chart if not r["고객키"]), "차트 쪽은 뒤 4자리가 전부 보임", NUM)):
            if val == "RATIO": val = f"=B{Dz.r - 1}/B{Dz.r - 3}"
            Dz.row([lab, val, desc], [None, fmt, None])
        Dz.r += 1; Dz.text("※ 차트 자료가 10~11월만이라 '기존 환자' 판정은 그 기간 안에서만 가능. 6~9월에 여티로 처음 온 뒤 10~11월에 추가 결제한 손님은 '첫 유입'에 들어 있음.")

    # 요약 (보고용 한 장: 결론 → 월별 → 민감도 → B → C → D → 가정)
    Y = Sheet(wb, "요약", [26, 12, 12, 12, 12, 12, 12, 12, 12, 12], f"여신티켓 광고비 대비 정산 — {a.d0} ~ {a.d1}", "값은 전부 A·B·C 시트와 입력_파라미터를 참조하는 수식. 금액은 만 원 단위, 비율은 %.")
    sumrow = a1 + 1; n = len(months)
    Y.ws.cell(Y.r, 1, "결론").font = f(12, True); Y.r += 1
    rr = Y.r
    Y.row([f"{n}개월 남은 돈", f"=A_월별손익!G{sumrow}/10000", "만 원", None, "정산 − 광고비 − 본사 − 팁 − 부가세. ROAS 가정값 기준"], [None, MAN], bold=True, fill=KPI)
    Y.row(["광고비 100만 원당 남은 돈", f"=A_월별손익!H{sumrow}/10000", "만 원"], [None, MAN], bold=True, fill=KPI)
    Y.row(["광고비 단가(판매 1원당)", f"={cell['단가']}", "원", None, "결제액 ÷ 포인트 ÷ ROAS (가정)"], [None, DEC])
    if chart:
        Y.row(["병원 추가 결제 남는 돈(D, 여티 손님)", f"=D_추가결제!D{dzs}/10000", "만 원", None, "공급가 × (1 − 원가율 − 차감률). 여신 항목·회원권 충전 제외"], [None, MAN], bold=True, fill=KPI)
        Y.row([f"여티 + 병원 추가 결제 합계(A+D, {n}개월)", f"=D_추가결제!F{dzs}/10000", "만 원"], [None, MAN], bold=True, fill=KPI)
        Y.row(["그중 첫 유입 손님만 합계", f"=D_추가결제!I{dzs}/10000", "만 원", None, "여티 첫 구매 전 병원 결제가 없는 손님"], [None, MAN])
    Y.r += 1; Y.ws.cell(Y.r, 1, "1. 월별 손익 (사용한 달 기준, 만 원)").font = f(12, True); Y.r += 1
    Y.header(["월", "정산", "광고비", "본사", "팁", "부가세", "남은 돈", "광고비 100만당", "판매액(참고)"])
    for k in range(n + 1):
        src = a0 + k
        lab = f"=A_월별손익!A{src}"
        Y.row([lab] + [f"=A_월별손익!{L(c)}{src}/10000" for c in range(2, 10)], [None] + [MAN] * 8, bold=(k == n), fill=KPI if k == n else None)
    Y.text("※ 광고비는 판매한 달, 정산·팁·본사는 사용한 달에 잡힌다. 지난달 판 티켓이 이달 쓰이면 정산은 이달, 광고비는 지난달에 있다.")
    Y.r += 1; Y.ws.cell(Y.r, 1, "2. ROAS 가정 민감도 (기간 합, 다른 가정은 그대로)").font = f(12, True); Y.r += 1
    Y.header(["ROAS", "광고비", "남은 돈", "광고비 100만당"])
    for roas in (2.0, 2.2, 2.5, 3.0):
        rr = Y.r
        Y.row([roas, f"=A_월별손익!I{sumrow}*{cell['충전 결제액 ÷ 받은 포인트']}/A{rr}/10000", f"=(A_월별손익!B{sumrow}-B{rr}*10000-A_월별손익!D{sumrow}-A_월별손익!E{sumrow})*10/11/10000", f"=IFERROR(C{rr}/B{rr}*100,0)"], ["0%", MAN, MAN, MAN])
    Y.r += 1; Y.ws.cell(Y.r, 1, "3. 판매가 어디로 갔나 (판매한 달 기준, 실결제 비율)").font = f(12, True); Y.r += 1
    Y.header(["월", "실결제 합"] + FATES + CANCELS)
    for k in range(n + 1):
        src = b0 + k
        Y.row([f"=B_판매행방!A{src}", f"=B_판매행방!B{src}/10000"] + [f"=B_판매행방!{L(c)}{src}" for c in range(3, 11)], [None, MAN] + [PCT] * 8, bold=(k == n), fill=KPI if k == n else None)
    Y.text("※ 취소 = 재구매·결제수단 변경 + 현장 결제 예정 + 그 외(진짜 취소). 앞의 둘은 매출이 다른 형태로 남은 것.")
    Y.r += 1; Y.ws.cell(Y.r, 1, "4. 품목별 (판매한 달 기준)").font = f(12, True); Y.r += 1
    Y.header(["품목", "판매 건수", "판매액", "취소 건수", "취소율", "실결제 합", "광고비", "사용 건수", "정산(사용분)", "팁(사용분)"])
    for k in range(len(items) + 1):
        src = c0 + k
        Y.row([f"=C_품목별!A{src}", f"=C_품목별!B{src}", f"=C_품목별!C{src}/10000", f"=C_품목별!D{src}", f"=C_품목별!E{src}", f"=C_품목별!F{src}/10000", f"=C_품목별!G{src}/10000", f"=C_품목별!H{src}", f"=C_품목별!I{src}/10000", f"=C_품목별!J{src}/10000"],
              [None, NUM, MAN, NUM, PCT, MAN, MAN, NUM, MAN, MAN], bold=(k == len(items)), fill=KPI if k == len(items) else None)
    if chart:
        Y.r += 1; Y.ws.cell(Y.r, 1, "5. 여티 손님의 병원 추가 결제 (D, 결제한 달 기준, 만 원)").font = f(12, True); Y.r += 1
        Y.header(["월", "추가 결제(VAT 포함)", "공급가", "남는 돈(D)", "A 남은 돈", "합계(A+D)", "첫 유입: 공급가", "첫 유입: 남는 돈", "첫 유입 합계"])
        for k in range(n + 1):
            src = dz0 + k
            Y.row([f"=D_추가결제!A{src}"] + [f"=D_추가결제!{L(c)}{src}/10000" for c in range(2, 10)], [None] + [MAN] * 8, bold=(k == n), fill=KPI if k == n else None)
        Y.text(f"※ 여신 고객 {len(ykeys):,}명 중 {len(mkeys):,}명이 10~11월 차트 결제와 일치({len(mkeys)/len(ykeys):.0%}). 첫 유입 {len({r['고객키'] for r in chart if r['구분'] == '첫 유입'}):,} · 기존 환자 {len({r['고객키'] for r in chart if r['구분'] == '기존 환자'}):,}(차트가 10~11월만이라 그 안에서 판정). 자세한 건 D_추가결제 시트.")
    Y.r += 1; Y.ws.cell(Y.r, 1, f"{6 if chart else 5}. 가정한 것 (노란 칸을 바꾸면 전부 따라 바뀜)").font = f(12, True); Y.r += 1
    for s in (f"① 충전 내역이 없어 광고비 단가 = {PN['결제포인트비율']} ÷ ROAS {PN['ROAS']} (판매 1원당 약 {unit:.2f}원). 실제 충전 내역(날짜·결제액·포인트·ROAS)을 받으면 입력_파라미터에서 교체.",
              "② 취소·재구매 행도 광고 포인트에서 차감된다는 전제로 판매액에 포함(입력_파라미터에서 끌 수 있음).",
              f"③ 본사 {PN['본사율']:.0%}, 슈링크 샷당 {PN['팁_슈링크']:.0f}원, 볼뉴머 {PN['팁_볼뉴머']:.0f}원, PG {PN['PG율']:.3%}(7월 정산서 검증)는 확인값.",
              "④ 정산은 사용 티켓의 정가 − 결제 금액 × PG율. 할인분은 여신이 예치금으로 보전.",
              ("⑤ D 절: 차트 결제내역(10~11월, 항목 행)과 이름 첫 글자 + 전화 뒤 4자리로 맞춤. 공급가 = 항목 금액 ÷ 1.1(차트 공급가액과 1,928/1,950건 일치). 회원권 충전은 선수금이라 제외하고, 충전금으로 낸 시술은 결제 시점에 포함. 환불 결제 제외. 차트가 10~11월만이라 그 전 내원 여부는 모름." if chart else
               "⑤ D 절(여티 손님의 병원 추가 결제)은 닥터팔레트 결제 내역(이름·전화·결제일·품목·공급가)이 와야 계산 가능 — 이 파일에 없음."),
              "⑥ 10월 분석표·11월 대시보드의 여신 판매액(이벤트 화면값)과 이 파일(티켓 단위)은 기간·정의가 달라 수치가 다를 수 있음."):
        Y.text(s)
    Y.r += 1; Y.ws.cell(Y.r, 1, f"{7 if chart else 6}. 다음에 필요한 자료").font = f(12, True); Y.r += 1
    Y.text("· 여신티켓 충전 내역(날짜·결제액·포인트·ROAS) → 입력_파라미터 노란 칸 교체")
    if chart: Y.text("· 10월 이전 차트 결제 내역(6~9월) → '기존 환자' 판정 정확도 개선")
    else: Y.text("· 닥터팔레트 결제 CSV(이름·전화 포함) → D 절(여티 손님 추가 결제 남는 돈) 추가")
    Y.ws.freeze_panes = "A4"
    Y.ws.page_setup.orientation = "landscape"; Y.ws.page_setup.fitToWidth = 1; Y.ws.page_setup.fitToHeight = 0; Y.ws.sheet_properties.pageSetUpPr.fitToPage = True
    Y.ws.print_options.horizontalCentered = True; Y.ws.page_margins.left = Y.ws.page_margins.right = 0.4
    wb.move_sheet("요약", offset=-(len(wb.sheetnames) - 1))
    wb.save(a.out)
    print("saved", a.out, "| 입력_티켓", len(rows), "행")


if __name__ == "__main__":
    main()
