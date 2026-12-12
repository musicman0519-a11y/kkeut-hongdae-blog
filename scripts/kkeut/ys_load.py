"""여신티켓 '티켓내역' 엑셀 → 정규화 CSV (개인정보 제거).

사용법: python -X utf8 -I scripts/kkeut/ys_load.py <티켓내역.xlsx> <out.csv> [--salt 문자열] [--asof YYYY-MM-DD]
 - 구매자 이름·휴대전화는 버리고, D 절 매칭용 키(이름 첫 글자 + 전화 뒤 4자리)를 salt 붙여 SHA-256 앞 10자리로만 남긴다.
 - 티켓 금액은 원본 부호 그대로(취소 행은 음수) 두고, 판매액 = |티켓 금액|, 실결제 = |결제 금액| 을 따로 둔다.
 - 품목은 티켓명·이벤트명 키워드 규칙(아래 RULES), 샷 수는 올타이트·슈링크·볼뉴머 티켓명의 'N샷'만.
 - 행방(사용/예약중/미사용 3주 안/미사용 3주 넘음/취소)은 --asof 기준일(기본: 파일명의 날짜)로 판정.
"""
import sys, csv, hashlib, re, datetime, argparse, warnings, collections
import openpyxl

warnings.filterwarnings("ignore")
RULES = [  # (품목, 키워드들) 앞에서부터 처음 맞는 것
    ("올타이트", ["올타이트"]), ("온다", ["온다"]), ("인모드", ["인모드"]), ("슈링크", ["슈링크"]), ("볼뉴머", ["볼뉴머"]),
    ("포텐자", ["포텐자"]), ("제모", ["제모"]), ("토닝", ["토닝", "제네시스", "피코"]), ("쥬베룩·부스터", ["쥬베룩", "부스터", "리쥬란", "엑소"]),
    ("관리·필", ["LDM", "관리", "필", "모델링", "PTT", "스케일링"]), ("병변 제거", ["사마귀", "쥐젖", "점 빼기", "병변"]),
]
SHOT_ITEMS = ("올타이트", "슈링크", "볼뉴머")


def item_of(name: str, event: str) -> str:
    s = f"{name} {event}"
    for item, kws in RULES:
        if any(k in s for k in kws):
            return item
    return "기타"


def shots_of(item: str, name: str) -> int:
    if item not in SHOT_ITEMS:
        return 0
    m = re.search(r"(\d[\d,]*)\s*샷", name)
    return int(m.group(1).replace(",", "")) if m else 0


def dt(v):
    if v in (None, "-", ""):
        return None
    if isinstance(v, datetime.datetime):
        return v.date()
    m = re.match(r"(\d{4})[.-](\d{2})[.-](\d{2})", str(v))
    return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def num(v):
    if v in (None, "-", ""):
        return 0.0
    return float(str(v).replace(",", ""))


def cancel_group(reason: str) -> str:
    if not reason:
        return ""
    if reason in ("재구매", "결제수단 변경", "결제수단 환불"):
        return "재구매·결제수단 변경"
    if reason == "현장 결제 예정":
        return "현장 결제 예정"
    return "그 외(진짜 취소)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx"); ap.add_argument("out"); ap.add_argument("--salt", default="kkeut-2026"); ap.add_argument("--asof", default="")
    a = ap.parse_args()
    asof = dt(a.asof) if a.asof else None
    if asof is None:
        m = re.search(r"(\d{8})", a.xlsx)
        asof = datetime.datetime.strptime(m.group(1), "%Y%m%d").date() if m else datetime.date.today()
    wb = openpyxl.load_workbook(a.xlsx, read_only=True)
    ws = wb.worksheets[0]
    it = ws.iter_rows(values_only=True)
    h = [str(c) if c is not None else "" for c in next(it)]
    ix = {k: h.index(k) for k in h if k}
    g = lambda r, k: r[ix[k]] if k in ix else None
    out_rows = []
    cnt = collections.Counter()
    for r in it:
        if not r or g(r, "구매 ID") in (None, ""):
            continue
        buy = dt(g(r, "구매 일시")); use = dt(g(r, "티켓 사용 일시")); cancel = dt(g(r, "취소 일시"))
        status = str(g(r, "티켓 사용 현황") or "")
        name = str(g(r, "티켓명") or ""); event = str(g(r, "시술이벤트명") or "")
        item = item_of(name, event)
        amt = num(g(r, "티켓 금액")); pay = num(g(r, "결제 금액")); disc = num(g(r, "할인 금액"))
        reason = str(g(r, "취소 사유") or "").strip(); reason = "" if reason == "-" else reason
        # 행방
        if status == "사용":
            fate = "사용"
        elif status == "예약중":
            fate = "예약중"
        elif status == "미사용":
            fate = "미사용 3주 안" if buy and (asof - buy).days <= 21 else "미사용 3주 넘음"
        elif status == "기간만료":
            fate = "미사용 3주 넘음"
        else:
            fate = "취소"
        # 고객키: 이름 첫 글자 + 전화 뒤 4자리 (전화가 가려진 행은 빈 키)
        # 여신 파일 전화는 'ddd****dddd' 꼴(뒤 4자리만 보임). 뒤 4자리가 숫자가 아니면(전부 가려짐) 키 없음.
        nm = str(g(r, "구매자 이름") or "").strip(); ph = str(g(r, "구매자 휴대전화 번호") or "").strip()
        last4 = ph[-4:]
        masked = (not last4.isdigit()) or (not nm) or nm[0] == "*"
        key = "" if masked else hashlib.sha256(f"{a.salt}:{nm[0]}{last4}".encode()).hexdigest()[:10]
        out_rows.append({
            "구매ID": g(r, "구매 ID"), "티켓ID": g(r, "티켓 ID"), "구매일": buy.isoformat() if buy else "", "구매월": buy.strftime("%Y-%m") if buy else "",
            "구매상태": g(r, "구매 상태"), "사용현황": status, "사용일": use.isoformat() if use else "", "사용월": use.strftime("%Y-%m") if use else "",
            "행방": fate, "취소일": cancel.isoformat() if cancel else "", "취소사유": reason, "취소구분": cancel_group(reason),
            "이벤트명": event, "티켓명": name, "품목": item, "샷수": shots_of(item, name),
            "티켓금액": int(amt), "판매액": int(abs(amt)), "결제금액": int(abs(pay)), "할인금액": int(abs(disc)),
            "언어": g(r, "언어"), "국가번호": g(r, "구매자 국가번호"), "고객키": key, "전화가려짐": "Y" if masked else "N",
        })
        cnt[status] += 1
    with open(a.out, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
    print(f"행 {len(out_rows)} → {a.out} (기준일 {asof})")
    print("사용현황:", dict(cnt))
    print("품목:", dict(collections.Counter(r['품목'] for r in out_rows).most_common()))
    print("샷 티켓:", dict(collections.Counter(r['품목'] for r in out_rows if r['샷수'])))
    print("고객키 없음(전화 가려짐):", sum(1 for r in out_rows if not r['고객키']))


if __name__ == "__main__":
    main()
