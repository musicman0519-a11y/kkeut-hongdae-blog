"""끗한의원 간단 손익표 (10~11월) — 한 장. 아는 숫자는 채우고, 모르는 비용은 노란 칸.

사용법: python -X utf8 -I scripts/kkeut/pnl_simple.py data/kkeut/yeoshin/expected-clinic-2026-10~11.csv data/kkeut/yeoshin/expected-2026-10~11.csv data/kkeut/yeoshin/params.csv data/kkeut/2026-10/channel-2026-10.csv --out 끗한의원_손익_간단_2026-10~11.xlsx
 - expected-clinic: clinic_profit.py 검산값(시술매출·여신정산…)   - expected(여신): ys_profit.py 검산값(광고비·본사·팁)
 - 네이버 광고비: channel csv 의 파워링크_총비용 + 플레이스광고_총비용(있는 달만, 없는 달은 노란 칸 비움)
시트: 손익(한 장) · 입력(노란 칸: 고정비·원가율·네이버 광고비) · 계획(필요 자료 목록)
"""
import csv, argparse, collections
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as L

FONT = "맑은 고딕"
HEAD = PatternFill("solid", fgColor="1F4E78"); INPUT = PatternFill("solid", fgColor="FFFF00"); KPI = PatternFill("solid", fgColor="E2EFDA"); SUB = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="BFBFBF"); BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
MAN = '#,##0"만";[Red]-#,##0"만"'; PCT = "0.0%"


def f(size=10, bold=False, color="000000"): return Font(name=FONT, size=size, bold=bold, color=color)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clinic"); ap.add_argument("yeoshin"); ap.add_argument("params"); ap.add_argument("channels", nargs="*"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    C = {r["월"]: r for r in csv.DictReader(open(a.clinic, encoding="utf-8-sig"))}
    Y = {r["월"]: r for r in csv.DictReader(open(a.yeoshin, encoding="utf-8-sig"))}
    P = {r["키"]: r["값"] for r in csv.DictReader(open(a.params, encoding="utf-8-sig"))}
    months = sorted(C); n = len(months)
    naver = collections.defaultdict(float); have = set()
    for ch in a.channels:
        for r in csv.DictReader(open(ch, encoding="utf-8-sig")):
            if r["채널"] == "네이버 검색광고" and r["지표"] in ("파워링크_총비용", "플레이스광고_총비용"):
                naver[r["월"]] += float(r["값"] or 0); have.add(r["월"])
    man = lambda v: round(float(v) / 1e4)

    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "손익"
    inp = wb.create_sheet("입력"); plan = wb.create_sheet("계획")

    # ── 입력 시트 (노란 칸)
    for i, w in enumerate([34] + [14] * n + [60], 1): inp.column_dimensions[L(i)].width = w
    inp.cell(1, 1, "입력 (노란 칸을 채우면 손익 시트가 따라 바뀜) · 단위 만 원").font = f(13, True)
    inp.cell(2, 1, "회색 글씨 값은 자료에서 가져온 것. 비어 있는 노란 칸은 아직 자료가 없는 비용 — 0 으로 계산됨.").font = f(9, color="595959")
    r = 4
    for i, h in enumerate(["항목"] + months + ["출처·설명"], 1):
        c = inp.cell(r, i, h); c.font = f(10, True, "FFFFFF"); c.fill = HEAD; c.border = BORDER
    ref = {}
    def irow(label, vals, desc, yellow=True, fmt=MAN):
        nonlocal r; r += 1
        inp.cell(r, 1, label).font = f(10); inp.cell(r, 1).border = BORDER
        for k, v in enumerate(vals):
            c = inp.cell(r, 2 + k, v); c.number_format = fmt; c.border = BORDER; c.font = f(10)
            if yellow: c.fill = INPUT
        inp.cell(r, 2 + n, desc).font = f(9, color="595959")
        ref[label] = r
    inp.cell(r := r + 1, 1, "매출 (자료 있음)").font = f(11, True)
    irow("시술 매출(닥터팔레트, 결제완료, VAT 포함)", [man(C[m]["시술매출"]) for m in months], "닥터팔레트 결제내역 항목 금액. 회원권 충전(선수금) 제외, 환불 제외", yellow=False)
    irow("여신 정산(사용 티켓, VAT 포함)", [man(Y[m]["정산"]) for m in months], "여신 티켓내역: 그 달 사용된 티켓 정가 − PG 2.409%", yellow=False)
    inp.cell(r := r + 1, 1, "변동 비용 (자료 있음)").font = f(11, True)
    irow("여신 광고비", [man(Y[m]["광고비"]) for m in months], "그 달 판매분 × (1.078 ÷ ROAS 2.2). ROAS 220% 는 실제값(사용자 확인)", yellow=False)
    irow("여신 본사 수수료(정산의 10%)", [man(Y[m]["본사"]) for m in months], "여신 파일 A", yellow=False)
    irow("여신 팁(슈링크 샷)", [man(Y[m]["팁"]) for m in months], "여신 파일 A", yellow=False)
    irow("네이버 광고비(파워링크 + 플레이스광고)", [man(naver[m]) if m in have else None for m in months], "channel-<월>.csv 총비용. 비어 있는 달은 네이버 검색광고 화면에서 적어 넣기")
    inp.cell(r := r + 1, 1, "비율 (가정)").font = f(11, True)
    irow("시술 원가율(재료·소모품)", [float(P.get("원가율", 0.09))] * n, "프롬프트 기본값 9%. 실제 재료비 자료가 오면 교체 또는 아래 고정비에 실비로", fmt=PCT)
    inp.cell(r := r + 1, 1, "고정 비용 (자료 없음 — 채워 주세요, 월 단위 만 원)").font = f(11, True)
    for lab, desc in (("임대료·관리비", "홍대 4층 임대료 + 건물 관리비"), ("인건비(직원)", "급여 + 4대보험 회사 부담분. 원장 급여는 아래 따로"), ("원장 급여(또는 0)", "원장 인출을 비용으로 볼지 결정"),
                      ("장비 리스·유지보수", "레이저·고주파 장비 리스료, A/S"), ("공과금·통신·소프트웨어", "전기·수도·닥터팔레트·여신 외 플랫폼 이용료"), ("세무·보험·기타 운영비", "세무사, 배상책임보험, 청소, 소모품 외"),
                      ("마케팅 용역비·기타 광고", "이경세 마케팅 연구소 용역비, 인스타·블로그 체험단 등"), ("카드 수수료(매출의 약 1~2%)", "카드사 명세서 또는 매출 × 비율로")):
        irow(lab, [None] * n, desc)
    inp.freeze_panes = "B5"

    # ── 손익 시트
    for i, w in enumerate([36] + [14] * (n + 1) + [44], 1): ws.column_dimensions[L(i)].width = w
    ws.cell(1, 1, f"끗한의원(홍대) 손익 — {months[0]} ~ {months[-1]} · 단위 만 원").font = f(14, True)
    ws.cell(2, 1, "위에서 아래로 빼 내려가는 한 장. 숫자는 전부 '입력' 시트 참조 수식. 노란 칸(고정비)이 비어 있으면 그 줄은 0 → 아래 '영업이익'은 아직 '광고·수수료·원가 뺀 이익'과 같음.").font = f(9, color="595959")
    r = 4
    for i, h in enumerate(["항목"] + months + ["합계", "설명"], 1):
        c = ws.cell(r, i, h); c.font = f(10, True, "FFFFFF"); c.fill = HEAD; c.border = BORDER
    cols = [L(2 + k) for k in range(n)]; tot = L(2 + n)
    rows = {}
    def line(label, per_month, desc="", bold=False, fill=None, fmt=MAN, total=True):
        nonlocal r; r += 1; rows[label] = r
        c = ws.cell(r, 1, label); c.font = f(10, bold); c.border = BORDER
        for k in range(n):
            c = ws.cell(r, 2 + k, per_month(k)); c.number_format = fmt; c.border = BORDER; c.font = f(10, bold)
            if fill: c.fill = fill
        if total:
            c = ws.cell(r, 2 + n, f"=SUM(B{r}:{cols[-1]}{r})" if fmt == MAN else f"=IFERROR({desc_total(r)},0)"); c.number_format = fmt; c.border = BORDER; c.font = f(10, True)
            if fill: c.fill = fill
        ws.cell(r, 3 + n, desc).font = f(9, color="595959")
        if fill:
            ws.cell(r, 1).fill = fill
    def desc_total(rr): return "0"
    def I(label, k): return f"입력!{L(2 + k)}{ref[label]}"
    def sub(label):
        nonlocal r; r += 1; c = ws.cell(r, 1, label); c.font = f(11, True); c.fill = SUB
        for k in range(n + 2): ws.cell(r, 2 + k).fill = SUB

    sub("매출")
    line("시술 매출(닥터팔레트)", lambda k: f"={I('시술 매출(닥터팔레트, 결제완료, VAT 포함)', k)}", "결제완료 시술권, VAT 포함. 회원권 충전은 선수금이라 제외")
    line("여신 정산(사용 티켓)", lambda k: f"={I('여신 정산(사용 티켓, VAT 포함)', k)}", "여신에서 들어오는 돈(정가 − PG). 닥터팔레트엔 0원으로 적혀 겹치지 않음")
    line("매출 합계", lambda k: f"={cols[k]}{rows['시술 매출(닥터팔레트)']}+{cols[k]}{rows['여신 정산(사용 티켓)']}", bold=True, fill=KPI)
    sub("변동 비용 (매출에 따라 움직이는 돈)")
    line("여신 광고비", lambda k: f"=-{I('여신 광고비', k)}", "ROAS 220% 실제값 기준")
    line("여신 본사 수수료", lambda k: f"=-{I('여신 본사 수수료(정산의 10%)', k)}")
    line("여신 팁", lambda k: f"=-{I('여신 팁(슈링크 샷)', k)}")
    line("네이버 광고비", lambda k: f"=-N({I('네이버 광고비(파워링크 + 플레이스광고)', k)})", "비어 있는 달은 0")
    line("시술 원가(재료·소모품)", lambda k: f"=-{cols[k]}{rows['매출 합계']}/1.1*{I('시술 원가율(재료·소모품)', k)}", "매출 공급가 × 원가율(가정 9%)")
    line("부가세(내야 할 세금 추정)", lambda k: f"=-({cols[k]}{rows['매출 합계']}+{cols[k]}{rows['여신 광고비']}+{cols[k]}{rows['여신 본사 수수료']}+{cols[k]}{rows['여신 팁']}+{cols[k]}{rows['네이버 광고비']}+{cols[k]}{rows['시술 원가(재료·소모품)']})/11", "(매출 − 과세 비용) ÷ 11. 고정비의 매입세액은 아직 반영 안 함")
    line("광고·수수료·원가·부가세 뺀 이익", lambda k: f"=SUM({cols[k]}{rows['매출 합계']}:{cols[k]}{rows['부가세(내야 할 세금 추정)']})", "= 매출 합계 − 위 변동 비용", bold=True, fill=KPI)
    line("  매출 대비", lambda k: f"=IFERROR({cols[k]}{rows['광고·수수료·원가·부가세 뺀 이익']}/{cols[k]}{rows['매출 합계']},0)", fmt=PCT, total=False)
    ws.cell(r, 2 + n, f"=IFERROR({tot}{rows['광고·수수료·원가·부가세 뺀 이익']}/{tot}{rows['매출 합계']},0)").number_format = PCT
    sub("고정 비용 (입력 시트 노란 칸 — 아직 자료 없음)")
    fixed = ["임대료·관리비", "인건비(직원)", "원장 급여(또는 0)", "장비 리스·유지보수", "공과금·통신·소프트웨어", "세무·보험·기타 운영비", "마케팅 용역비·기타 광고", "카드 수수료(매출의 약 1~2%)"]
    for lab in fixed: line(lab, lambda k, lab=lab: f"=-N({I(lab, k)})")
    line("고정 비용 합계", lambda k: f"=SUM({cols[k]}{rows[fixed[0]]}:{cols[k]}{rows[fixed[-1]]})", bold=True)
    sub("결론")
    line("영업이익(손익)", lambda k: f"={cols[k]}{rows['광고·수수료·원가·부가세 뺀 이익']}+{cols[k]}{rows['고정 비용 합계']}", "고정비를 채우기 전까지는 '광고·수수료·원가·부가세 뺀 이익'과 같음", bold=True, fill=KPI)
    line("  매출 대비", lambda k: f"=IFERROR({cols[k]}{rows['영업이익(손익)']}/{cols[k]}{rows['매출 합계']},0)", fmt=PCT, total=False)
    ws.cell(r, 2 + n, f"=IFERROR({tot}{rows['영업이익(손익)']}/{tot}{rows['매출 합계']},0)").number_format = PCT
    r += 2
    for s in ("읽는 법: 매출 합계에서 변동 비용을 빼면 '광고·수수료·원가·부가세 뺀 이익'. 여기서 고정비를 빼면 영업이익(손익). 고정비 칸이 비어 있어 지금 값은 고정비를 빼기 전 금액.",
              "주의: 회원권 충전(10월 6,400만 · 11월 7,300만)은 미리 받은 돈이라 매출에서 뺐고, 충전금으로 결제한 시술은 결제한 달 매출에 들어 있음. 여신 광고비 단가(1.078)·원가율 9%는 가정.",
              "자료 출처: 닥터팔레트 결제내역(10~11월) · 여신티켓 티켓내역(12/1) · 네이버 검색광고 10월 화면. 자세한 계산은 끗한의원_전체매출_2026-10~11.xlsx, 끗한의원_여신티켓_손익_2026-10~11.xlsx."):
        ws.cell(r, 1, s).font = f(9, color="595959"); r += 1
    ws.freeze_panes = "B5"
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ── 계획 시트
    plan.column_dimensions["A"].width = 6; plan.column_dimensions["B"].width = 40; plan.column_dimensions["C"].width = 34; plan.column_dimensions["D"].width = 50
    plan.cell(1, 1, "손익을 끝까지 내기 위한 계획 (자료 모으기 → 노란 칸 채우기)").font = f(13, True)
    rr = 3
    for i, h in enumerate(["순서", "할 일", "누가·어디서", "채워질 칸 / 비고"], 1):
        c = plan.cell(rr, i, h); c.font = f(10, True, "FFFFFF"); c.fill = HEAD; c.border = BORDER
    steps = [
        ("1", "11월 네이버 검색광고 비용 적기(파워링크·플레이스광고 총비용)", "네이버 검색광고 관리자 화면 (또는 11월 대시보드 CSV)", "입력 > 네이버 광고비 11월 칸. 10월은 323만 채움"),
        ("2", "임대료·관리비 월액", "임대차 계약서, 관리비 고지서 (원장·실장)", "입력 > 임대료·관리비"),
        ("3", "직원 인건비 월액(급여 + 4대보험 회사분)", "급여 대장 또는 세무사 (원장)", "입력 > 인건비. 원장 급여는 따로 적고 비용으로 볼지 결정"),
        ("4", "장비 리스료·유지보수, 공과금·소프트웨어, 세무·보험·기타", "통장·카드 명세서 한 달분 (실장)", "입력 > 해당 칸. 항목이 더 있으면 줄 추가"),
        ("5", "마케팅 용역비·체험단 등 광고비(여신·네이버 외)", "이경세 마케팅 연구소 청구서, 체험단 결제", "입력 > 마케팅 용역비·기타 광고"),
        ("6", "카드 수수료", "카드사 정산 명세 또는 매출 × 1.5% 가정", "입력 > 카드 수수료"),
        ("7", "시술 재료비 실비(레이저 팁·앰플·소모품 매입)", "매입 세금계산서 (세무사)", "있으면 원가율 9% 가정을 실비로 교체"),
        ("8", "채운 뒤: 손익 시트 '영업이익' 확인 → 여신 채널만의 손익(여신 파일)과 비교", "이 파일", "고정비는 채널에 안 나누고 병원 전체로만 봄"),
        ("9", "매달 반복: 닥터팔레트 결제내역·여신 티켓내역 내려받기 → 스크립트 실행 → 고정비만 갱신", "scripts/kkeut/README.md 절차", "12월분부터 월 1회"),
    ]
    for s in steps:
        rr += 1
        for i, v in enumerate(s, 1):
            c = plan.cell(rr, i, v); c.font = f(10); c.border = BORDER; c.alignment = Alignment(wrap_text=True, vertical="top")
    rr += 2
    plan.cell(rr, 1, "지금 알 수 있는 것: 매출과 광고·수수료·원가·부가세까지. 모르는 것: 고정비(임대·인건비 등). 고정비가 들어와야 '진짜 손익'이 된다.").font = f(10, True)

    wb.save(a.out)
    # 콘솔
    print(f"== 간단 손익 {months[0]}~{months[-1]} (만 원, 고정비 미입력)")
    for m in months:
        rev = float(C[m]["시술매출"]) + float(Y[m]["정산"]); ad = float(Y[m]["광고비"]); hq = float(Y[m]["본사"]); tip = float(Y[m]["팁"]); nv = naver.get(m, 0.0)
        cost = rev / 1.1 * float(P.get("원가율", 0.09)); vat = (rev - ad - hq - tip - nv - cost) / 11; net = rev - ad - hq - tip - nv - cost - vat
        print(f"{m}: 매출 {rev/1e4:,.0f} − 여신 광고 {ad/1e4:,.0f} − 본사 {hq/1e4:,.0f} − 팁 {tip/1e4:,.0f} − 네이버 {nv/1e4:,.0f} − 원가 {cost/1e4:,.0f} − 부가세 {vat/1e4:,.0f} = {net/1e4:,.0f} ({net/rev:.1%})")
    print("saved", a.out)


if __name__ == "__main__":
    main()
