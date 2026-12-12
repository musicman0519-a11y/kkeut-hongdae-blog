"""닥터팔레트 결제 내역(항목 행) → D 절용 CSV (개인정보 없음).

사용법: python -X utf8 -I scripts/kkeut/ys_chart_load.py data/kkeut/yeoshin/raw/차트_결제내역_2026-10~11.xlsx data/kkeut/yeoshin/tickets.csv data/kkeut/yeoshin/chart-2026-10~11.csv [--salt kkeut-2026]

 - 입력 xlsx 는 다른 AI 가 차트 프로그램 '통계 > 결제 > 결제내역' 에서 내려받아 항목마다 1행으로 펼친 것(결제ID 반복, 결제 대표행 열 있음).
 - 환자명·전화번호·환자번호·환자ID 는 버리고, 여신 티켓과 맞출 고객키(이름 첫 글자 + 전화 뒤 4자리, salt 붙여 SHA-256 앞 10자리)만 남긴다. ys_load.py 와 같은 규칙.
 - tickets.csv(여신)에서 고객키별 '여티 첫 구매일'(취소 제외)을 가져와 매칭 여부·시점(첫 구매 이후/이전)·구분(첫 유입/기존 환자/비여티)을 붙인다.
 - 키 중복 = 차트 안에서 같은 고객키에 환자번호가 2개 이상(동명이인 + 뒤 4자리 같음). 표에 표시만 하고 제외하지 않는다.
"""
import sys, csv, hashlib, argparse, warnings, collections, datetime
import openpyxl

warnings.filterwarnings("ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx"); ap.add_argument("tickets"); ap.add_argument("out"); ap.add_argument("--salt", default="kkeut-2026")
    ap.add_argument("--sales", default="", help="차트_티켓판매 xlsx — 시술권명 → 시술 그룹 매핑(F 시술그룹용)")
    a = ap.parse_args()
    grp = {}
    if a.sales:
        ws2 = openpyxl.load_workbook(a.sales, read_only=True, data_only=True)["티켓판매"]
        it2 = ws2.iter_rows(values_only=True); h2 = [str(c).strip() if c is not None else "" for c in next(it2)]
        for r2 in it2:
            d2 = dict(zip(h2, r2)); nm2 = str(d2.get("시술권명") or "").strip()
            if nm2: grp.setdefault(nm2, str(d2.get("시술 그룹") or "").strip())

    def key(nm, l4):
        nm = str(nm or "").strip(); l4 = str(l4 or "").strip()[-4:]
        if not nm or nm[0] == "*" or not l4.isdigit(): return ""
        return hashlib.sha256(f"{a.salt}:{nm[0]}{l4}".encode()).hexdigest()[:10]

    # 여신 첫 구매일(취소 제외)
    first = {}
    for r in csv.DictReader(open(a.tickets, encoding="utf-8-sig")):
        if r["고객키"] and r["행방"] != "취소":
            first[r["고객키"]] = min(first.get(r["고객키"], r["구매일"]), r["구매일"])

    ws = openpyxl.load_workbook(a.xlsx, read_only=True, data_only=True)["결제내역"]
    it = ws.iter_rows(values_only=True)
    hdr = [str(c).strip() if c is not None else "" for c in next(it)]
    rows = [dict(zip(hdr, r)) for r in it if any(c is not None for c in r)]

    def f(x):
        try: return float(x)
        except (TypeError, ValueError): return 0.0

    def day(x):
        s = str(x or "")[:10]
        try: return datetime.date.fromisoformat(s).isoformat()
        except ValueError: return ""

    keys = {}; kp = collections.defaultdict(set)
    for r in rows:
        k = key(r.get("환자명"), r.get("전화 뒤4자리")); keys[id(r)] = k
        if k: kp[k].add(str(r.get("환자번호")))
    dup = {k for k, v in kp.items() if len(v) > 1}
    earliest = collections.defaultdict(lambda: "9999-99-99")
    for r in rows:
        k = keys[id(r)]
        if k: earliest[k] = min(earliest[k], day(r.get("결제일시")))

    out = []
    for r in rows:
        k = keys[id(r)]; d = day(r.get("결제일시"))
        matched = k in first
        when = "" if not matched else ("이후" if d >= first[k] else "이전")
        kind = "비여티" if not matched else ("기존 환자" if earliest[k] < first[k] else "첫 유입")
        name = str(r.get("결제 항목명") or "")
        out.append({
            "결제ID": r.get("결제ID"), "결제일": d, "결제월": d[:7], "상태": r.get("상태"), "대표행": str(r.get("결제 대표행(합계용)") or "0"),
            "항목유형": r.get("항목 유형"), "항목명": name, "시술그룹": ("회원권" if r.get("항목 유형") == "회원권" else grp.get(name.strip(), "미분류")), "여신항목": "Y" if "여신" in name else "N", "항목취소사유": r.get("항목 취소사유") or "",
            "항목금액": int(f(r.get("항목 금액"))), "받은돈": int(f(r.get("받은 돈"))), "충전금사용": int(f(r.get("회원권 충전금 사용"))), "포인트사용": int(f(r.get("포인트 사용"))),
            "고객키": k, "키중복": "Y" if k in dup else "N", "여티첫구매일": first.get(k, ""), "매칭": "Y" if matched else "N", "시점": when, "구분": kind,
        })
    with open(a.out, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)

    pays = {r["결제ID"] for r in out}
    mk = {r["고객키"] for r in out if r["매칭"] == "Y"}
    allk = {r["고객키"] for r in out if r["고객키"]}
    print(f"항목 행 {len(out)} · 결제 {len(pays)} → {a.out}")
    print(f"차트 고유 고객키 {len(allk)} · 여신 고객키 {len(first)} · 일치 {len(mk)} ({len(mk)/len(first):.1%}) · 키 중복 {len(dup)} · 키 못 만든 행 {sum(1 for r in out if not r['고객키'])}")
    print("구분(고객 수):", {k: len({r['고객키'] for r in out if r['구분'] == k}) for k in ("첫 유입", "기존 환자", "비여티")})
    inc = [r for r in out if r["매칭"] == "Y" and r["시점"] == "이후" and r["상태"] == "결제완료" and r["여신항목"] == "N" and r["항목유형"] != "회원권"]
    by = collections.defaultdict(float)
    for r in inc: by[r["결제월"]] += r["항목금액"]
    print("매칭 손님의 첫 구매 이후 병원 결제(VAT 포함, 만):", {k: round(v / 1e4) for k, v in sorted(by.items())}, "행", len(inc))


if __name__ == "__main__":
    main()
