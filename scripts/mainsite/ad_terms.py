"""본사이트에서 가져온 시술 문구에서 의료광고 금지 표현 후보를 찾아 보고서로 만든다(판단은 원장·사용자).

  python -X utf8 -I scripts/mainsite/ad_terms.py   → docs/marketing/mainsite-ad-terms.md
규칙은 scripts/magazine/lint.py 의 RULES 와 같고, 본사이트 특유의 강조 표현 몇 가지를 더 본다.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "magazine"))
from lint import RULES  # noqa: E402

EXTRA = [
    ("단정·과장 표현(본사이트 특유)", r"OK할 때까지|정복|끝장|확실한|완전히|영구|무통|통증\s*없|NO\s*[가-힣]*필러|필러no|no!|최저|파격"),
    ("할인율·가격 강조", r"\d{2}\s*%\s*할인|반값|1\s*\+\s*1|100\s*원"),
]


def main() -> int:
    d = json.loads((ROOT / "data" / "mainsite" / "products.json").read_text(encoding="utf-8"))
    rows = []
    for p in d["products"]:
        fields = {"이름": p["name"], "설명": p["description"], "대상": " ".join(p["recommended"]), "주의": " ".join(p["cautions"]),
                  "QnA": " ".join(x["q"] + " " + x["a"] for x in p["qna"]), "가격표": " ".join(x["name"] + " " + x["description"] for x in p["prices"]),
                  "상세글": re.sub(r"<[^>]+>", " ", p.get("content_html") or "")}
        for label, pat in RULES + EXTRA:
            for f, text in fields.items():
                for m in re.finditer(pat, text, re.I):
                    s = max(0, m.start() - 20); e = min(len(text), m.end() + 20)
                    rows.append((label, p["name"], f"t-{p['slug']}.html", f, m.group(0), re.sub(r"\s+", " ", text[s:e])))
    out = ["# 본사이트 시술 문구의 의료광고 표현 점검 [초안]", "",
           f"작성: {d['fetched_at'][:10]} 수집분 기준 · 상품 {len(d['products'])}개 · 걸린 곳 {len(rows)}곳. 단어 검사일 뿐이며 **일괄 수정용이 아니다** — 본사이트(본부)와 같은 문구이므로 어디를 우리 쪽에서 바꿀지는 원장·사용자가 정한다.", "",
           "| 분류 | 시술 | 우리 쪽 파일 | 위치 | 표현 | 앞뒤 |", "|---|---|---|---|---|---|"]
    for r in sorted(rows):
        out.append("| " + " | ".join(x.replace("|", "ǀ") for x in r) + " |")
    by = {}
    for r in rows:
        by[r[0]] = by.get(r[0], 0) + 1
    out += ["", "## 분류별 수", "| 분류 | 수 |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(by.items(), key=lambda x: -x[1])]
    path = ROOT / "docs" / "marketing" / "mainsite-ad-terms.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(rows)}곳")
    return 0


if __name__ == "__main__":
    sys.exit(main())
