"""aeo/피부진료_FAQ_홈페이지용.html(외부 작성 원고) → data/faq/faq.json 1회 추출.

- 문항별 질문·핵심 답변·본문·진료 권유(care)·부작용 안내(side)·공개 출처(refs)·관련 질문(related)·〔원내 입력〕(todo) 을 그대로 옮긴다.
- 게시 여부(publish)·관련 칼럼(links)은 이 파일의 표에서 넣는다(docs/plans/skin-faq.md D2·D8).
- 이미 faq.json 이 있으면 publish·links·fill 값은 보존하고 원고 부분만 갱신한다.
사용: python -X utf8 -I scripts/faq/extract.py
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "aeo" / "피부진료_FAQ_홈페이지용.html"
OUT = ROOT / "data" / "faq" / "faq.json"
DOC = ROOT / "docs" / "marketing" / "faq-clinic-inputs.md"

# 홍대점 진료 범위 밖(원장 확인 전 보류): 아토피 4 + 지루성·두드러기·건선 6
HOLD = {"sk-031", "sk-032", "sk-033", "sk-038", "sk-039", "sk-042", "sk-046", "sk-050", "sk-051", "sk-053"}
# 함께 읽기(칼럼 slug 또는 시술 페이지 파일)
LINKS = {
    "sk-004": ["column-acne-care", "column-constitution-skin"], "sk-005": ["column-acne-care"], "sk-007": ["column-acne-care", "column-why-hanuiwon"],
    "sk-114": ["column-why-hanuiwon", "column-clinic-vs-esthetic"], "sk-010": ["scar-center.html", "column-how-cost-works"],
    "sk-012": ["scar-center.html"], "sk-014": ["scar-center.html", "column-pores"], "sk-104": ["scar-center.html"],
    "sk-022": ["column-pigment-types", "column-toning-pico"], "sk-024": ["toning.html", "column-barrier-signs"], "sk-025": ["toning.html", "column-why-hanuiwon"],
    "sk-031": ["column-constitution-skin"], "sk-032": ["column-constitution-skin"], "sk-033": ["column-first-consult"], "sk-038": ["column-how-cost-works"],
    "sk-039": ["column-barrier-signs"], "sk-042": ["column-constitution-skin"], "sk-046": ["column-constitution-skin"], "sk-050": ["column-constitution-skin"],
    "sk-051": ["column-constitution-skin"], "sk-053": ["column-constitution-skin"],
    "sk-059": ["column-lifting-devices"], "sk-063": ["column-lifting-jawline", "column-lifting-aftercare"], "sk-067": ["column-why-hanuiwon", "column-lifting-devices"],
    "sk-069": ["column-lifting-body", "column-lifting-aftercare"],
    "sk-085": ["skinbooster.html"], "sk-089": ["skinbooster.html", "column-why-hanuiwon"], "sk-091": ["column-toning-pico", "column-toning-aftercare"],
    "sk-099": ["column-toning-pico"], "sk-110": ["column-pores"],
}
# 〔원내 입력〕 중 지금 채울 수 있는 것(D3)
FILL = {"sk-010": "비급여 진료비용은 [시술 안내](treatments.html)에서 항목별로 확인하실 수 있습니다."}


def text(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(re.sub(r"\s+", " ", s)).strip()


def main() -> None:
    t = SRC.read_text(encoding="utf-8")
    prev = {q["id"]: q for q in json.loads(OUT.read_text(encoding="utf-8"))["questions"]} if OUT.exists() else {}
    cats = []
    body = t[t.find('<h3 class="kf-cat"'):t.find('<div class="kf-foot">')]
    for n, (title, chunk) in enumerate(re.findall(r'<h3 class="kf-cat"[^>]*>(.*?)</h3>(.*?)(?=<h3 class="kf-cat"|$)', body, re.S), 1):
        cat = {"id": f"cat-{n}", "name": text(title), "questions": []}
        for qid, blk in re.findall(r'<details id="(sk-\d+)">(.*?)</details>', chunk, re.S):
            q = {"id": qid, "q": text(re.search(r"<h4>(.*?)</h4>", blk, re.S).group(1).replace('<span class="kf-q">Q.</span>', "")),
                 "lead": "", "body": [], "care": "", "side": "", "refs": [], "related": [], "todo": []}
            for cls, inner in re.findall(r'<p(?: class="([^"]+)")?>(.*?)</p>', blk, re.S):
                if cls == "kf-lead": q["lead"] = text(inner)
                elif cls == "kf-care": q["care"] = text(re.sub(r"<strong>.*?</strong>", "", inner))
                elif cls == "kf-side": q["side"] = text(re.sub(r"<strong>.*?</strong>", "", inner))
                elif cls == "kf-ref": q["refs"] = [{"label": text(l), "url": html.unescape(u)} for u, l in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', inner)]
                elif cls == "kf-rel": q["related"] = re.findall(r'href="#(sk-\d+)"', inner)
                elif "kf-todo" in inner: q["todo"].append(text(inner))
                else: q["body"].append(text(inner))
            assert q["lead"] and q["body"], qid
            old = prev.get(qid, {})
            q["publish"] = old.get("publish", qid not in HOLD)
            q["links"] = old.get("links", LINKS.get(qid, []))
            if "fill" in old or qid in FILL: q["fill"] = old.get("fill", FILL.get(qid))
            cat["questions"].append(q)
        cats.append(cat)
    intro = text(re.search(r'<p class="kf-intro">(.*?)</p>', t, re.S).group(1))
    foot = text(re.search(r'<div class="kf-foot">\s*<p>(.*?)</p>', t, re.S).group(1))
    desc = re.search(r'<meta name="description" content="([^"]+)"', t).group(1)
    data = {"source": "aeo/피부진료_FAQ_홈페이지용.html (2026-12-12)", "intro": intro, "disclaimer": foot, "description": html.unescape(desc),
            "reviewed_by": prev.get("_meta", {}).get("reviewed_by", "") if isinstance(prev, dict) else "", "categories": cats,
            "questions": [q for c in cats for q in c["questions"]]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = len(data["questions"]); pub = sum(q["publish"] for q in data["questions"])
    print(f"faq.json: {n}문항, 게시 {pub}, 보류 {n - pub}, 원내 입력 {sum(len(q['todo']) for q in data['questions'])}곳")

    lines = ["# 피부 Q&A 원장 확인 목록", "", f"작성일 2026-12-12 · 원고 `aeo/피부진료_FAQ_원고_검수용.xlsx` 의 〔원내 입력〕 칸을 옮김. 답을 받으면 `data/faq/faq.json` 의 해당 문항 `fill` 에 문장으로 넣고 `python -X utf8 -I scripts/faq/build.py` 를 다시 돌린다.", "",
             "## 1. 진료 범위 확인(보류 10문항) — 홍대점에서 진료하는 질환이면 `publish: true` 로", "", "| ID | 질문 |", "|---|---|"]
    lines += [f"| {q['id'].upper()} | {q['q']} |" for q in data["questions"] if not q["publish"]]
    lines += ["", "## 2. 문항별 원내 입력(원고에서 지운 문장) — 원장 답", "", "| ID | 질문 | 원고가 요구한 입력 | 처리 |", "|---|---|---|---|"]
    for q in data["questions"]:
        for td in q["todo"]:
            lines.append(f"| {q['id'].upper()} | {q['q'][:40]} | {td} | {'채움: ' + q['fill'] if q.get('fill') else '삭제, 답 대기'} |")
    lines += ["", "## 3. 페이지 하단", "", "- 의학 검수 한의사 성명·면허 정보: 원장 검수(엑셀 '원장 검수' 칸) 완료 뒤 `faq.json` 의 `reviewed_by` 에 넣는다. 그 전에는 표기하지 않는다.", "- 최종 검토일: build.py 가 생성일을 넣는다."]
    DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{DOC.relative_to(ROOT)}: 원장 확인 항목 정리")


if __name__ == "__main__":
    main()
