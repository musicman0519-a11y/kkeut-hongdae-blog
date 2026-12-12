"""data/faq/faq.json → kkeut_seo_site/faq.html (피부 진료 Q&A, FAQPage JSON-LD) + sitemap 항목.

- 페이지 뼈대(공통 head·헤더·푸터·플로팅)는 scripts/mainsite/build.py 의 skeleton()/head() 를 그대로 써서 jemo.html 과 같은 바이트로 유지한다.
  → 테마 블록을 바꾼 뒤에는 이 스크립트도 다시 돌린다(apply_theme → … → faq/build.py → check_theme baseline).
- publish=false 문항은 HTML·JSON-LD 모두에서 뺀다. 〔원내 입력〕(todo)은 본문에 넣지 않고, fill 문장이 있으면 그 자리에 넣는다.
- 원고 문장은 그대로 쓴다. 바꾸는 것은 디자인·링크뿐(docs/plans/skin-faq.md D4).
사용: python -X utf8 -I scripts/faq/build.py [--check]
"""
import datetime, json, pathlib, re, sys
from html import escape

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "mainsite"))
import build as MB  # noqa: E402

SITE = ROOT / "kkeut_seo_site"
DATA = ROOT / "data" / "faq" / "faq.json"
POSTS = ROOT / "data" / "magazine" / "posts.json"
OUT = SITE / "faq.html"
FILE = "faq.html"
PAGE_LABEL = {"scar-center.html": "흉터재생센터 시술 안내", "toning.html": "미백·토닝 시술 안내", "skinbooster.html": "스킨부스터 시술 안내",
              "lifting.html": "리프팅 시술 안내", "acne.html": "여드름 시술 안내", "treatments.html": "전체 시술 안내"}


def inline(t: str) -> str:
    t = escape(t, quote=False)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2" class="underline hover:text-rose">\1</a>', t)


def plain(t: str) -> str:
    return re.sub(r"\[(.+?)\]\((.+?)\)", r"\1", t)


def link_label(ref: str, titles: dict) -> tuple[str, str]:
    if ref.startswith("column-"):
        slug = ref[len("column-"):]
        assert slug in titles, f"칼럼 없음: {ref}"
        return f"{ref}.html", titles[slug]
    assert (SITE / ref).exists(), f"페이지 없음: {ref}"
    return ref, PAGE_LABEL.get(ref, ref)


def question_html(q: dict, qmap: dict, titles: dict) -> str:
    a = [f'<p class="font-bold text-ink">{escape(q["lead"])}</p>']
    a += [f"<p>{escape(p)}</p>" for p in q["body"]]
    if q.get("fill"):
        a.append(f'<p>{inline(q["fill"])}</p>')
    if q["care"]:
        a.append(f'<p class="faq-note border-l-2 border-rose/70"><strong class="text-ink">이럴 땐 먼저 진료를 받으세요</strong> {escape(q["care"])}</p>')
    if q["side"]:
        a.append(f'<p class="faq-note border-l-2 border-black/30"><strong class="text-ink">부작용 안내</strong> {escape(q["side"])}</p>')
    if q["refs"]:
        refs = ", ".join(f'<a href="{escape(r["url"], quote=True)}" target="_blank" rel="noopener" class="underline hover:text-rose">{escape(r["label"])}</a>' for r in q["refs"])
        a.append(f'<p class="text-[13px] text-black/50">참고: {refs}</p>')
    rel = [qmap[i] for i in q["related"] if i in qmap and qmap[i]["publish"]]
    if rel:
        a.append('<p class="text-[13.5px] text-black/60">함께 보면 좋은 질문: ' + " · ".join(f'<a href="#{r["id"]}" class="underline hover:text-rose">{escape(r["q"])}</a>' for r in rel) + "</p>")
    links = [link_label(r, titles) for r in q.get("links", [])]
    if links:
        a.append('<p class="text-[13.5px] text-black/60">함께 읽기: ' + " · ".join(f'<a href="{h}" class="underline hover:text-rose">{escape(l)}</a>' for h, l in links) + "</p>")
    body = "\n      ".join(a)
    return (f'  <details class="faq group border border-black/10 rounded-xl bg-white" id="{q["id"]}">\n'
            f'    <summary class="cursor-pointer px-5 py-4 flex items-start gap-3 text-[16px] font-bold leading-snug">'
            f'<span class="text-rose shrink-0">Q.</span><h3 class="kr font-bold">{escape(q["q"])}</h3></summary>\n'
            f'    <div class="faq-a px-5 pb-5 text-[15px] leading-[1.9] text-black/80 space-y-3">\n      {body}\n    </div>\n  </details>')


def ld_text(q: dict) -> str:
    parts = [q["lead"], *q["body"]]
    if q.get("fill"): parts.append(plain(q["fill"]))
    if q["care"]: parts.append("이럴 땐 먼저 진료를 받으세요: " + q["care"])
    if q["side"]: parts.append("부작용 안내: " + q["side"])
    return " ".join(parts)


def render(d: dict, titles: dict, today: str) -> str:
    qmap = {q["id"]: q for q in d["questions"]}
    cats = [{**c, "questions": [q for q in c["questions"] if q["publish"]]} for c in d["categories"]]
    cats = [c for c in cats if c["questions"]]
    pub = [q for c in cats for q in c["questions"]]
    n = len(pub)
    cat_names = ", ".join(c["name"] for c in cats)
    title = f"홍대 피부 진료 Q&A {n}문 — 여드름·기미·리프팅·토닝 | 끗 한의원"
    desc = f"{cat_names}까지 홍대 끗 한의원 피부 진료실에서 자주 받는 질문 {n}가지를 정리했습니다. 효과·주기·부작용과 먼저 진료가 필요한 경우를 함께 안내합니다."
    head_common, header, footer = MB.skeleton()
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": ld_text(q)}} for q in pub]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": f"{MB.BASE_URL}/index.html"},
        {"@type": "ListItem", "position": 2, "name": "피부 Q&A", "item": f"{MB.BASE_URL}/{FILE}"}]}
    chips = "\n".join(f'    <a href="#{c["id"]}" class="rounded-full border border-black/15 px-4 py-1.5 hover:border-black ease-rt">{escape(c["name"])} <span class="text-black/40">{len(c["questions"])}</span></a>' for c in cats)
    sections = []
    for c in cats:
        qs = "\n".join(question_html(q, qmap, titles) for q in c["questions"])
        sections.append(f'  <section id="{c["id"]}" class="mt-12 scroll-mt-24" aria-labelledby="{c["id"]}-h">\n'
                        f'    <h2 id="{c["id"]}-h" class="kr text-[21px] font-bold pb-2 border-b border-black/10">{escape(c["name"])}</h2>\n'
                        f'    <div class="mt-4 space-y-2.5">\n{qs}\n    </div>\n  </section>')
    reviewed = f' · 의학 검수: {escape(d["reviewed_by"])}' if d.get("reviewed_by") else ""
    body = f'''
<div class="max-w-[760px] mx-auto px-4 py-14 pb-28">
  <p class="text-[13px] font-semibold text-black/55"><a href="index.html" class="hover:underline">홈</a> · 피부 Q&amp;A</p>
  <p class="mt-6 text-[12px] tracking-[0.2em] text-black/45">KKEUT Q&amp;A</p>
  <h1 class="kr mt-1 text-[28px] md:text-[32px] font-bold leading-snug">홍대 피부 진료 Q&amp;A</h1>
  <p class="mt-4 text-[15px] leading-[1.9] text-black/70">{escape(d["intro"])}</p>
  <div class="w-12 h-[3px] bg-rose mt-5"></div>
  <nav aria-label="질문 분류" class="mt-8 flex flex-wrap gap-2 text-[13px] font-semibold">
{chips}
  </nav>
<!-- faq:body -->
{chr(10).join(sections)}
<!-- /faq:body -->
  <div class="mt-14 border-t border-black/10 pt-6 text-[13px] leading-relaxed text-black/50">
    <p>{escape(d["disclaimer"])}</p>
    <p class="mt-2">최종 검토일: {today}{reviewed} · 궁금한 점은 <a href="index.html#booking" class="underline hover:text-rose">온라인 예약</a>으로 상담을 신청해 주세요.</p>
  </div>
</div>

'''
    scripts = (f'<script type="application/ld+json">\n{json.dumps(ld, ensure_ascii=False, indent=1)}\n</script>\n'
               f'<script type="application/ld+json">\n{json.dumps(crumbs, ensure_ascii=False, indent=1)}\n</script>\n')
    return MB.head(title, desc, FILE, "assets/og-image.png", noindex=False) + scripts + head_common + "</head>\n" + header + body + footer


def ensure_sitemap() -> bool:
    p = SITE / "sitemap.xml"; t = p.read_bytes().decode("utf-8")
    line = f"  <url><loc>{MB.BASE_URL}/{FILE}</loc></url>\n"
    if line in t: return False
    anchor = f"  <url><loc>{MB.BASE_URL}/face-contour.html</loc></url>\n"
    assert anchor in t; p.write_bytes(t.replace(anchor, anchor + line).encode("utf-8")); return True


def main(argv: list[str]) -> int:
    check = "--check" in argv
    d = json.loads(DATA.read_text(encoding="utf-8"))
    titles = {p["slug"]: p["title"] for p in json.loads(POSTS.read_text(encoding="utf-8"))["posts"]}
    today = datetime.date.today().isoformat()
    old = OUT.read_bytes().decode("utf-8") if OUT.exists() else ""
    m = re.search(r"최종 검토일: (\d{4}-\d{2}-\d{2})", old)
    if m and re.sub(r"최종 검토일: \d{4}-\d{2}-\d{2}", "", render(d, titles, m.group(1))) == re.sub(r"최종 검토일: \d{4}-\d{2}-\d{2}", "", old):
        html = old  # 내용이 같으면 검토일을 올리지 않는다
    else:
        html = render(d, titles, today)
    n = sum(q["publish"] for q in d["questions"])
    if check:
        print(f"{FILE}: {'변경' if html != old else '변경 없음'} (게시 {n}문항)"); return 0
    OUT.write_bytes(html.encode("utf-8"))
    sm = ensure_sitemap()
    print(f"{FILE}: 게시 {n}문항 / 전체 {len(d['questions'])}, sitemap {'추가' if sm else '있음'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
