"""끗한의원 전체 매출·채널 기여표 (닥터팔레트 결제내역 기준) — 계산 + 수식 살아 있는 엑셀.

사용법: python -X utf8 -I scripts/kkeut/clinic_profit.py data/kkeut/yeoshin/chart-2026-10~11.csv data/kkeut/yeoshin/expected-2026-10~11.csv data/kkeut/yeoshin/params.csv --from 2026-10-01 --to 2026-11-30 --out 끗한의원_전체매출_2026-10~11.xlsx

명세: docs/specs/clinic-profit.md (결정 2026-12-09: 10~11월 · 여신 광고비는 ROAS 220% 가 실제값 · 비여티 매출은 공급가까지만 · 네이버 광고비 미포함 · 여신 파일과 분리)
 - chart csv: ys_chart_load.py 산출(항목 행, 개인정보 없음, 시술그룹·매칭·시점·구분 포함).
 - expected csv: ys_profit.py 가 여신 파일을 만들 때 저장한 월별 검산값(정산·광고비·본사·팁·부가세·남은돈·D공급가·D남는돈·D첫유입남는돈) → 입력_여신 시트에 값으로.
시트: 요약 · 입력_파라미터 · 입력_여신 · 입력_차트 · 고객 · E_전체매출 · F_시술그룹 · G_고객구분 · H_채널기여. 집계는 전부 SUMIFS/COUNTIFS 수식.
"""
import csv, argparse, datetime, collections
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as L

FONT = "맑은 고딕"
HEAD = PatternFill("solid", fgColor="1F4E78"); INPUT = PatternFill("solid", fgColor="FFFF00"); KPI = PatternFill("solid", fgColor="E2EFDA")
THIN = Side(style="thin", color="BFBFBF"); BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WON = '#,##0"원";[Red]-#,##0"원"'; MAN = '#,##0"만";[Red]-#,##0"만"'; NUM = "#,##0"; PCT = "0.0%"; DEC = "0.00"
KINDS = ["첫 유입", "기존 환자", "비여티"]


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

    def title(self, s):
        self.r += 1; self.ws.cell(self.r, 1, s).font = f(12, True); self.r += 1


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("chart"); ap.add_argument("yeoshin"); ap.add_argument("params")
    ap.add_argument("--from", dest="d0", required=True); ap.add_argument("--to", dest="d1", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    P = {r["키"]: r["값"] for r in csv.DictReader(open(a.params, encoding="utf-8-sig"))}
    vat = float(P.get("부가세율", 0.10))
    months = []
    d = datetime.date.fromisoformat(a.d0)
    while d <= datetime.date.fromisoformat(a.d1):
        months.append(d.strftime("%Y-%m")); d = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    n = len(months)
    chart = [r for r in csv.DictReader(open(a.chart, encoding="utf-8-sig")) if r["결제월"] in months]
    ys = {r["월"]: r for r in csv.DictReader(open(a.yeoshin, encoding="utf-8-sig"))}
    for m in months: assert m in ys, f"여신 검산 csv 에 {m} 없음"

    # ── 파이썬 계산(검산·콘솔)
    ok = lambda r: r["상태"] == "결제완료" and r["항목유형"] == "시술권"
    E = {m: collections.defaultdict(float) for m in months}
    cust = {m: set() for m in months}
    for r in chart:
        m = r["결제월"]; amt = int(r["항목금액"])
        if r["상태"] == "결제완료" and r["항목유형"] == "회원권": E[m]["충전"] += amt
        if r["상태"] == "환불" and r["항목유형"] == "시술권": E[m]["환불"] += amt
        if not ok(r): continue
        E[m]["매출"] += amt
        if amt > 0: cust[m].add(r["고객키"])
        if r["매칭"] == "Y":
            E[m]["여티손님"] += amt
            if r["시점"] == "이후": E[m]["여티추가"] += amt
        else: E[m]["그외"] += amt
    pays = {m: {r["결제ID"] for r in chart if r["결제월"] == m and r["상태"] == "결제완료" and r["대표행"] == "1"} for m in months}
    print(f"== 끗한의원 전체 매출 {a.d0}~{a.d1} (닥터팔레트 결제내역, 결제완료 시술권 항목, VAT 포함)")
    print(f"{'월':8}{'시술매출':>10}{'공급가':>10}{'결제건':>7}{'고객':>6}{'객단가':>8}{'여티손님':>9}{'그외':>9}{'여신정산':>9}{'전체':>9}  여티비중")
    tot = collections.defaultdict(float)
    for m in months:
        x = E[m]; ysum = float(ys[m]["정산"]); whole = x["매출"] + ysum; ytot = x["여티추가"] + ysum
        for k, v in (("매출", x["매출"]), ("여티손님", x["여티손님"]), ("여티추가", x["여티추가"]), ("그외", x["그외"]), ("정산", ysum), ("전체", whole), ("여티합", ytot), ("충전", x["충전"]), ("환불", x["환불"])): tot[k] += v
        print(f"{m:8}{x['매출']/1e4:10,.0f}{x['매출']/(1+vat)/1e4:10,.0f}{len(pays[m]):7,}{len(cust[m]):6,}{x['매출']/max(len(cust[m]),1)/1e4:8,.1f}{x['여티손님']/1e4:9,.0f}{x['그외']/1e4:9,.0f}{ysum/1e4:9,.0f}{whole/1e4:9,.0f}  {ytot/whole:.1%}")
    print(f"{'합계':8}{tot['매출']/1e4:10,.0f}{tot['매출']/(1+vat)/1e4:10,.0f}{'':13}{'':8}{tot['여티손님']/1e4:9,.0f}{tot['그외']/1e4:9,.0f}{tot['정산']/1e4:9,.0f}{tot['전체']/1e4:9,.0f}  {tot['여티합']/tot['전체']:.1%}  (단위 만원; 회원권 충전 {tot['충전']/1e4:,.0f}만은 선수금으로 별도, 환불 {tot['환불']/1e4:,.0f}만)")
    grp = collections.defaultdict(float)
    for r in chart:
        if ok(r): grp[r["시술그룹"]] += int(r["항목금액"])
    print("시술 그룹(만):", {k: round(v / 1e4) for k, v in sorted(grp.items(), key=lambda kv: -kv[1])})
    with open(a.out.rsplit(".", 1)[0] + "_expected.csv", "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp); w.writerow(["월", "시술매출", "결제건수", "고객수", "여티손님", "여티추가", "그외", "여신정산", "전체", "충전", "환불"])
        for m in months:
            x = E[m]; w.writerow([m, round(x["매출"]), len(pays[m]), len(cust[m]), round(x["여티손님"]), round(x["여티추가"]), round(x["그외"]), round(float(ys[m]["정산"])), round(x["매출"] + float(ys[m]["정산"])), round(x["충전"]), round(x["환불"])])

    # ── 엑셀
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    G = Sheet(wb, "입력_파라미터", [30, 16, 70], "입력 · 기준값 (노란 칸)", "이 파일은 매출·공급가까지만 본다(비용 자료 없음). 여신 채널 수치는 입력_여신 시트(여신 파일 결과값).")
    G.header(["항목", "값", "설명"]); cell = {}
    def prow(key, val, desc, fmt=None):
        r = G.row([key, val, desc], [None, fmt, None]); G.ws.cell(r, 2).fill = INPUT; cell[key] = f"입력_파라미터!$B${r}"
    prow("부가세율(공급가 환산)", vat, "공급가 = 항목 금액 ÷ (1 + 부가세율). 닥터팔레트 공급가액과 1,928/1,950 건 일치", "0%")
    G.row(["분석 기간", f"{a.d0} ~ {a.d1}", "닥터팔레트 결제내역이 있는 기간"], [None, None, None])
    G.row(["출처", "닥터팔레트 통계 > 결제 > 결제내역(항목 행) · 티켓 판매(시술 그룹)", "2026-12-09 내려받음. 환자 식별 정보는 해시 키로만"], [None, None, None])
    G.row(["여신 수치 출처", "끗한의원_여신티켓_손익_2026-10~11.xlsx (A_월별손익 · D_추가결제)", "ROAS 220% = 실제값(사용자 확인 2026-12-09)"], [None, None, None])

    # 입력_여신
    Yi = Sheet(wb, "입력_여신", [10, 13, 13, 12, 11, 12, 13, 13, 13, 14], "입력 · 여신티켓 채널 결과값 (여신 파일 A·D 시트에서 옮긴 값, 원)", "여신 파일을 다시 만들면 이 칸을 갱신. 노란 칸 = 값 입력. 정산 = 그 달 사용된 티켓(정가 − PG), 광고비 = 그 달 판매분 × 단가(ROAS 220%).")
    ycols = ["월", "정산", "광고비", "본사", "팁", "부가세", "남은돈", "D공급가", "D남는돈", "D첫유입남는돈"]
    Yi.header(["월", "정산(사용 티켓)", "광고비", "본사 10%", "팁", "부가세", "여티 남은 돈(A)", "추가 결제 공급가(D)", "추가 결제 남는 돈(D)", "첫 유입만 남는 돈(D)"])
    y0 = Yi.r
    for m in months:
        r = Yi.row([m] + [int(ys[m][c]) for c in ycols[1:]], [None] + [WON] * 9)
        for c in range(2, 11): Yi.ws.cell(r, c).fill = INPUT
    y1 = Yi.r - 1
    Yi.row(["합계"] + [f"=SUM({L(c)}{y0}:{L(c)}{y1})" for c in range(2, 11)], [None] + [WON] * 9, bold=True, fill=KPI)
    Y_ = {c: L(i + 1) for i, c in enumerate(ycols)}
    def yref(col, k): return f"입력_여신!${Y_[col]}${y0 + k}"

    # 입력_차트
    Hc = Sheet(wb, "입력_차트", [9, 11, 9, 9, 6, 8, 44, 12, 7, 12, 12, 12, 7, 11, 6, 6, 9, 6],
               "입력 · 닥터팔레트 결제 항목 행 (통계 > 결제 > 결제내역, 항목마다 1행 · 개인정보 없음)",
               "고객키 = 이름 첫 글자 + 전화 뒤 4자리의 해시. 매칭·시점·구분 = 여신 첫 구매일(취소 제외) 대비. 시술그룹 = 티켓 판매 화면의 그룹. 여티추가 = 결제완료 · 여신 항목 아님 · 회원권 아님 · 매칭 · 첫 구매 이후.")
    dcols = ["결제ID", "결제일", "결제월", "상태", "대표행", "항목유형", "항목명", "시술그룹", "여신항목", "항목금액", "공급가", "고객키", "키중복", "여티첫구매일", "매칭", "시점", "구분", "여티추가"]
    Hc.header(dcols); h0 = Hc.r
    for r in chart:
        rr = Hc.r
        Hc.row([r["결제ID"], r["결제일"], r["결제월"], r["상태"], r["대표행"], r["항목유형"], r["항목명"], r["시술그룹"], r["여신항목"], int(r["항목금액"]),
                f'=J{rr}/(1+{cell["부가세율(공급가 환산)"]})', r["고객키"], r["키중복"], r["여티첫구매일"], r["매칭"], r["시점"], r["구분"],
                f'=IF(AND(D{rr}="결제완료",I{rr}="N",F{rr}<>"회원권",O{rr}="Y",P{rr}="이후"),"Y","N")'],
               [None] * 9 + [WON, WON] + [None] * 7)
    h1 = Hc.r - 1
    C_ = {c: L(i + 1) for i, c in enumerate(dcols)}
    def rng(col): return f"입력_차트!${C_[col]}${h0}:${C_[col]}${h1}"
    Hc.ws.freeze_panes = Hc.ws.cell(h0, 1); Hc.ws.auto_filter.ref = f"A{h0-1}:{L(len(dcols))}{h1}"
    OKC = f'{rng("상태")},"결제완료",{rng("항목유형")},"시술권"'   # 결제완료 시술권 조건

    # 고객 (재결제율용)
    custs = sorted({(r["고객키"], r["구분"]) for r in chart if r["고객키"]})
    Ku = Sheet(wb, "고객", [14, 10] + [12] * n + [10], "고객별 (고객키 해시 · 구분 · 월별 결제완료 시술 매출)", "G_고객구분의 고객 수·객단가·재결제율 계산용. 수식.")
    Ku.header(["고객키", "구분"] + [f"{m} 시술 매출" for m in months] + ["결제한 달 수"]); k0 = Ku.r
    for key, kind in custs:
        rr = Ku.r
        Ku.row([key, kind] + [f'=SUMIFS({rng("항목금액")},{rng("고객키")},$A{rr},{rng("결제월")},"{m}",{OKC})' for m in months] + [f'=COUNTIF(C{rr}:{L(2 + n)}{rr},">0")'], [None, None] + [WON] * n + [NUM])
    k1 = Ku.r - 1
    def krng(c): return f"고객!${L(c)}${k0}:${L(c)}${k1}"
    Ku.ws.freeze_panes = Ku.ws.cell(k0, 1)

    # E_전체매출
    E_ = Sheet(wb, "E_전체매출", [10, 14, 14, 10, 9, 12, 14, 14, 14, 14, 12], "E. 병원 전체 매출 — 결제한 달 기준 (결제완료 시술권 항목, VAT 포함)", "회원권 충전은 선수금이라 매출과 분리(충전금으로 낸 시술은 결제 시점에 매출). 환불은 상태=환불 행의 항목 금액. 단위 원.")
    E_.header(["월", "시술 매출(VAT 포함)", "공급가", "결제 건수", "고객 수", "객단가(고객당)", "여티 손님 매출", "그중 여티 첫 구매 이후", "그 외 손님 매출", "회원권 충전(선수금)", "환불"])
    e0 = E_.r
    for k, m in enumerate(months):
        rr = E_.r
        E_.row([m, f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{OKC})', f'=B{rr}/(1+{cell["부가세율(공급가 환산)"]})',
                f'=COUNTIFS({rng("결제월")},A{rr},{rng("상태")},"결제완료",{rng("대표행")},"1")',
                f'=COUNTIF({krng(3 + k)},">0")', f'=IFERROR(B{rr}/E{rr},0)',
                f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{OKC},{rng("매칭")},"Y")', f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{rng("여티추가")},"Y")',
                f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{OKC},{rng("매칭")},"N")',
                f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{rng("상태")},"결제완료",{rng("항목유형")},"회원권")', f'=SUMIFS({rng("항목금액")},{rng("결제월")},A{rr},{rng("상태")},"환불",{rng("항목유형")},"시술권")'],
               [None, WON, WON, NUM, NUM, WON, WON, WON, WON, WON, WON])
    e1 = E_.r - 1; es = E_.r
    E_.row(["합계", f"=SUM(B{e0}:B{e1})", f"=SUM(C{e0}:C{e1})", f"=SUM(D{e0}:D{e1})", f'=COUNTIF({krng(3 + n)},">0")', f"=IFERROR(B{es}/E{es},0)"] + [f"=SUM({L(c)}{e0}:{L(c)}{e1})" for c in range(7, 12)], [None, WON, WON, NUM, NUM, WON, WON, WON, WON, WON, WON], bold=True, fill=KPI)
    E_.text("※ 결제 건수 = 결제완료 결제 건(대표행). 환불 포함 결제ID 고유 수는 10월 1,471 · 11월 1,587(차트 검산요약). 고객 수 = 그 달 시술 매출이 0원보다 큰 고객, 합계는 기간 내 고유 고객.")

    # F_시술그룹
    groups = sorted({r["시술그룹"] for r in chart if ok(r)}, key=lambda g: -grp[g])
    F_ = Sheet(wb, "F_시술그룹", [16] + [14, 9] * n + [14, 9, 12, 12], "F. 시술 그룹별 매출 — 결제한 달 기준 (닥터팔레트 티켓 판매 화면의 그룹, VAT 포함)", "건수 = 결제완료 항목 행. 여티 손님 비중 = 그 그룹 매출 중 여신 매칭 손님분.")
    F_.header(["시술 그룹"] + sum([[f"{m} 매출", f"{m} 건수"] for m in months], []) + ["합계 매출", "합계 건수", "비중", "여티 손님 비중"])
    f0 = F_.r
    for g in groups:
        rr = F_.r
        vals = [g]
        for m in months:
            vals += [f'=SUMIFS({rng("항목금액")},{rng("시술그룹")},$A{rr},{rng("결제월")},"{m}",{OKC})', f'=COUNTIFS({rng("시술그룹")},$A{rr},{rng("결제월")},"{m}",{OKC})']
        tc = 2 + 2 * n
        vals += [f"=" + "+".join(f"{L(2 + 2 * i)}{rr}" for i in range(n)), f"=" + "+".join(f"{L(3 + 2 * i)}{rr}" for i in range(n)), f"=IFERROR({L(tc)}{rr}/{L(tc)}${f0 + len(groups)},0)",
                 f'=IFERROR(SUMIFS({rng("항목금액")},{rng("시술그룹")},$A{rr},{OKC},{rng("매칭")},"Y")/{L(tc)}{rr},0)']
        F_.row(vals, [None] + [WON, NUM] * n + [WON, NUM, PCT, PCT])
    f1 = F_.r - 1
    F_.row(["합계"] + [f"=SUM({L(c)}{f0}:{L(c)}{f1})" for c in range(2, 4 + 2 * n)] + [f"=IFERROR(SUM({L(2 + 2 * n)}{f0}:{L(2 + 2 * n)}{f1})/{L(2 + 2 * n)}{F_.r},0)", f'=IFERROR(SUMIFS({rng("항목금액")},{OKC},{rng("매칭")},"Y")/{L(2 + 2 * n)}{F_.r},0)'],
           [None] + [WON, NUM] * n + [WON, NUM, PCT, PCT], bold=True, fill=KPI)

    # G_고객구분
    G_ = Sheet(wb, "G_고객구분", [12] + [11, 14, 12] * n + [11, 14, 12, 12], "G. 고객 구분별 — 여티 손님(첫 유입 / 기존 환자) vs 그 외", "첫 유입 = 여신 첫 구매 전 닥터팔레트 결제가 없는 사람(차트가 10~11월만이라 그 안에서 판정). 재결제율 = 첫 달에 결제한 고객 중 다음 달에도 결제한 비율.")
    G_.header(["구분"] + sum([[f"{m} 고객", f"{m} 매출", f"{m} 객단가"] for m in months], []) + ["기간 고객", "기간 매출", "객단가", f"재결제율({months[0][-2:]}→{months[-1][-2:]}월)" if n >= 2 else "재결제율"])
    g0 = G_.r
    for kind in KINDS:
        rr = G_.r; vals = [kind]
        for i, m in enumerate(months):
            cc = 3 + i
            vals += [f'=COUNTIFS({krng(2)},$A{rr},{krng(cc)},">0")', f'=SUMIFS({krng(cc)},{krng(2)},$A{rr})', f"=IFERROR({L(3 + 3 * i)}{rr}/{L(2 + 3 * i)}{rr},0)"]
        tc = 2 + 3 * n
        vals += [f'=COUNTIFS({krng(2)},$A{rr},{krng(3 + n)},">0")', "=" + "+".join(f"{L(3 + 3 * i)}{rr}" for i in range(n)), f"=IFERROR({L(tc + 1)}{rr}/{L(tc)}{rr},0)",
                 f'=IFERROR(COUNTIFS({krng(2)},$A{rr},{krng(3)},">0",{krng(2 + n)},">0")/COUNTIFS({krng(2)},$A{rr},{krng(3)},">0"),0)' if n >= 2 else 0]
        G_.row(vals, [None] + [NUM, WON, WON] * n + [NUM, WON, WON, PCT])
    g1 = G_.r - 1; gs = G_.r
    vals = ["합계"]
    for i in range(n): vals += [f"=SUM({L(2 + 3 * i)}{g0}:{L(2 + 3 * i)}{g1})", f"=SUM({L(3 + 3 * i)}{g0}:{L(3 + 3 * i)}{g1})", f"=IFERROR({L(3 + 3 * i)}{gs}/{L(2 + 3 * i)}{gs},0)"]
    tc = 2 + 3 * n
    vals += [f"=SUM({L(tc)}{g0}:{L(tc)}{g1})", f"=SUM({L(tc + 1)}{g0}:{L(tc + 1)}{g1})", f"=IFERROR({L(tc + 1)}{gs}/{L(tc)}{gs},0)", f'=IFERROR(COUNTIFS({krng(3)},">0",{krng(2 + n)},">0")/COUNTIF({krng(3)},">0"),0)' if n >= 2 else 0]
    G_.row(vals, [None] + [NUM, WON, WON] * n + [NUM, WON, WON, PCT], bold=True, fill=KPI)

    # H_채널기여
    H_ = Sheet(wb, "H_채널기여", [10, 14, 14, 14, 14, 14, 10, 14, 14, 14, 14], "H. 채널 기여 — 전체 매출 = 닥터팔레트 시술 매출 + 여신 정산(사용 티켓)", "여신: 정산·광고비·남은 돈은 입력_여신(여신 파일 A), 추가 결제는 매칭 손님의 첫 구매 이후 병원 결제(D). 그 외 손님은 매출·공급가까지만(비용 자료 없음). 단위 원.")
    H_.header(["월", "전체 매출", "여신 정산(티켓 사용)", "여티 손님 추가 결제", "여티 관련 합", "그 외 손님 매출", "여티 비중", "그 외 손님 공급가", "여신 광고비", "여티 남은 돈(A)", "추가 결제 남는 돈(D)"])
    hh0 = H_.r
    for k, m in enumerate(months):
        rr = H_.r
        H_.row([m, f"=C{rr}+E_전체매출!B{e0 + k}", f"={yref('정산', k)}", f"=E_전체매출!H{e0 + k}", f"=C{rr}+D{rr}", f"=E_전체매출!I{e0 + k}", f"=IFERROR(E{rr}/B{rr},0)",
                f'=F{rr}/(1+{cell["부가세율(공급가 환산)"]})', f"={yref('광고비', k)}", f"={yref('남은돈', k)}", f"={yref('D남는돈', k)}"],
               [None, WON, WON, WON, WON, WON, PCT, WON, WON, WON, WON])
    hh1 = H_.r - 1; hs = H_.r
    H_.row(["합계"] + [f"=SUM({L(c)}{hh0}:{L(c)}{hh1})" for c in range(2, 7)] + [f"=IFERROR(E{hs}/B{hs},0)"] + [f"=SUM({L(c)}{hh0}:{L(c)}{hh1})" for c in range(8, 12)], [None, WON, WON, WON, WON, WON, PCT, WON, WON, WON, WON], bold=True, fill=KPI)
    H_.text("※ 여티 손님 중 여신 첫 구매 전에 결제한 분(기존 환자)의 그 이전 결제는 '그 외 손님 매출'이 아니라 여티 손님 매출(E 시트 G열)에 들어 있고, 여기서는 '여티 관련 합'에 넣지 않았다.")

    # 요약
    Y = Sheet(wb, "요약", [26, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12], f"끗한의원 전체 매출·채널 기여 — {a.d0} ~ {a.d1}", "값은 전부 E~H 시트와 입력 시트를 참조하는 수식. 금액은 만 원, 비율은 %. 비용 자료(임대·인건비·네이버 광고비)는 없어 매출·공급가까지만.")
    Y.ws.cell(Y.r, 1, "결론").font = f(12, True); Y.r += 1
    Y.row([f"{n}개월 전체 매출(시술 + 여신 정산)", f"=H_채널기여!B{hs}/10000", "만 원", None, "닥터팔레트 결제완료 시술권 + 여신 사용 티켓 정산. 회원권 충전 제외"], [None, MAN], bold=True, fill=KPI)
    Y.row(["그중 여티 관련(정산 + 추가 결제)", f"=H_채널기여!E{hs}/10000", "만 원", None, "비중은 아래"], [None, MAN], bold=True, fill=KPI)
    Y.row(["여티 비중", f"=H_채널기여!G{hs}", None, None, "여티 관련 합 ÷ 전체 매출"], [None, PCT], bold=True, fill=KPI)
    Y.row(["그 외 손님 매출", f"=H_채널기여!F{hs}/10000", "만 원", None, "여신과 안 맞는 손님. 공급가 = ÷1.1"], [None, MAN])
    Y.row(["여티 채널 남은 돈(A+D, 여신 파일)", f"=(H_채널기여!J{hs}+H_채널기여!K{hs})/10000", "만 원", None, "광고비(ROAS 220%)·본사·팁·부가세·원가 뺀 뒤"], [None, MAN])
    Y.title("1. 월별 전체 매출 (E, 만 원)")
    Y.header(["월", "시술 매출", "공급가", "결제 건수", "고객 수", "객단가", "여티 손님", "그중 첫 구매 이후", "그 외 손님", "회원권 충전", "환불"])
    for k in range(n + 1):
        src = e0 + k
        Y.row([f"=E_전체매출!A{src}", f"=E_전체매출!B{src}/10000", f"=E_전체매출!C{src}/10000", f"=E_전체매출!D{src}", f"=E_전체매출!E{src}", f"=E_전체매출!F{src}/10000"] + [f"=E_전체매출!{L(c)}{src}/10000" for c in range(7, 12)],
              [None, MAN, MAN, NUM, NUM, MAN, MAN, MAN, MAN, MAN, MAN], bold=(k == n), fill=KPI if k == n else None)
    Y.title("2. 채널 기여 (H, 만 원)")
    Y.header(["월", "전체 매출", "여신 정산", "여티 추가 결제", "여티 관련 합", "그 외 손님", "여티 비중", "그 외 공급가", "여신 광고비", "여티 남은 돈(A)", "추가 결제 남는 돈(D)"])
    for k in range(n + 1):
        src = hh0 + k
        Y.row([f"=H_채널기여!A{src}"] + [f"=H_채널기여!{L(c)}{src}/10000" for c in range(2, 7)] + [f"=H_채널기여!G{src}"] + [f"=H_채널기여!{L(c)}{src}/10000" for c in range(8, 12)],
              [None, MAN, MAN, MAN, MAN, MAN, PCT, MAN, MAN, MAN, MAN], bold=(k == n), fill=KPI if k == n else None)
    Y.title("3. 시술 그룹별 (F, 만 원)")
    Y.header(["시술 그룹"] + sum([[f"{m[-2:]}월 매출", f"{m[-2:]}월 건수"] for m in months], []) + ["합계", "건수", "비중", "여티 손님 비중"])
    for k in range(len(groups) + 1):
        src = f0 + k; tc = 2 + 2 * n
        vals = [f"=F_시술그룹!A{src}"]
        for i in range(n): vals += [f"=F_시술그룹!{L(2 + 2 * i)}{src}/10000", f"=F_시술그룹!{L(3 + 2 * i)}{src}"]
        vals += [f"=F_시술그룹!{L(tc)}{src}/10000", f"=F_시술그룹!{L(tc + 1)}{src}", f"=F_시술그룹!{L(tc + 2)}{src}", f"=F_시술그룹!{L(tc + 3)}{src}"]
        Y.row(vals, [None] + [MAN, NUM] * n + [MAN, NUM, PCT, PCT], bold=(k == len(groups)), fill=KPI if k == len(groups) else None)
    Y.title("4. 고객 구분 (G, 만 원)")
    Y.header(["구분"] + sum([[f"{m[-2:]}월 고객", f"{m[-2:]}월 매출", f"{m[-2:]}월 객단가"] for m in months], []) + ["기간 고객", "기간 매출", "객단가", "재결제율"])
    for k in range(len(KINDS) + 1):
        src = g0 + k; tc = 2 + 3 * n
        vals = [f"=G_고객구분!A{src}"]
        for i in range(n): vals += [f"=G_고객구분!{L(2 + 3 * i)}{src}", f"=G_고객구분!{L(3 + 3 * i)}{src}/10000", f"=G_고객구분!{L(4 + 3 * i)}{src}/10000"]
        vals += [f"=G_고객구분!{L(tc)}{src}", f"=G_고객구분!{L(tc + 1)}{src}/10000", f"=G_고객구분!{L(tc + 2)}{src}/10000", f"=G_고객구분!{L(tc + 3)}{src}"]
        Y.row(vals, [None] + [NUM, MAN, MAN] * n + [NUM, MAN, MAN, PCT], bold=(k == len(KINDS)), fill=KPI if k == len(KINDS) else None)
    Y.title("5. 기준·한계")
    for s in ("① 매출 = 닥터팔레트 결제완료 시술권 항목 금액(VAT 포함). 회원권 충전은 선수금이라 빼고, 충전금으로 낸 시술은 결제 시점에 넣음. 환불은 따로.",
              "② 여신 정산은 그 달에 '사용'된 티켓의 정가 − PG 2.409%(여신 파일 A). 닥터팔레트에는 여신 티켓이 0원으로 적혀 있어 겹치지 않음.",
              "③ 여티 손님 = 이름 첫 글자 + 전화 뒤 4자리가 여신 구매자와 같은 사람(884명, 동명·뒤 4자리 같은 키 36개는 표시만). 차트가 10~11월만이라 그 전 내원 여부는 모름.",
              "④ 여신 광고비 = 판매액 × (1.078 ÷ ROAS 2.2). ROAS 220% 는 실제값(사용자 확인). 네이버 광고비·임대료·인건비는 이 표에 없음 → '손익' 이 아니라 매출·공급가·채널 기여.",
              "⑤ 그 외 손님 매출의 남는 돈은 계산하지 않음(사용자 결정). 공급가 = 매출 ÷ 1.1."):
        Y.text(s)
    Y.ws.freeze_panes = "A4"
    Y.ws.page_setup.orientation = "landscape"; Y.ws.page_setup.fitToWidth = 1; Y.ws.page_setup.fitToHeight = 0; Y.ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.move_sheet("요약", offset=-(len(wb.sheetnames) - 1))
    wb.save(a.out)
    print("saved", a.out, "| 입력_차트", len(chart), "행 · 고객", len(custs))


if __name__ == "__main__":
    main()
