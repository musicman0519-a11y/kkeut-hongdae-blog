"""매거진 초안 변환기: drafts/magazine/src/<slug>.md → drafts/magazine/column-<slug>.html + entries.json (+ 블로그판 뼈대)

  python -X utf8 -I scripts/magazine/new_column.py                 # src 전부 변환
  python -X utf8 -I scripts/magazine/new_column.py <slug>...       # 지정한 것만
  python -X utf8 -I scripts/magazine/new_column.py --blog <slug>   # drafts/blog/<slug>.md 뼈대도 출력(이미 있으면 안 덮음)

원고 형식(마크다운 일부만):
  ---
  title: 제목
  category: guide            (concern | guide | care | first-visit | note)
  concerns: pigment, dry     (고민 태그 slug, 0~2개)
  treatments: toning.html    (시술 파일명, 0~2개)
  related: toning.html|토닝·색소 시술 보기   (하단 버튼, 생략하면 index.html#menu|시술메뉴 보기)
  date: 2026. 11.
  summary: 목록에 보일 요약(60~110자)
  seotitle / seodesc: (선택)
  keywords: 홍대 레이저 제모, 제모 간격    (제목·본문에 1회 이상 있어야 함 — 없으면 경고)
  reviewed: 2026-11-22                       (검토일 → 본문 첫 줄 "검토 … 원장 · 최종 검토일", Article JSON-LD dateModified)
  photos: jemo-device-01, common-07          (필요한 사진 번호 — 검수 문서·블로그판에 전달, 페이지에는 안 들어감)
  ---
  image_alt: 대표 사진 alt                   (대표 사진 assets/magazine/<slug>/<slug>-01.webp 가 있으면 날짜 줄 아래 <figure class="mg-hero">, og:image 는 -01-og.jpg)
  ## 소제목(질문형)
  문단. 빈 줄로 구분. [글](링크) 와 **굵게** 만 지원.
  ![alt](assets/magazine/<slug>/<slug>-02.webp "캡션 한 줄")   ← 한 줄짜리 블록 → <figure class="mg-fig"> (파일 크기를 읽어 width/height, -m.webp 가 있으면 srcset)
  ## 자주 묻는 질문
  **Q. 질문?**
  답 문단.                     ← Q/A 쌍은 FAQPage JSON-LD 로도 들어간다(본문과 같은 문장)

템플릿은 사이트의 column-jemo-shaving.html(그때그때 읽음) → 공통 블록이 사이트와 같다.
"""
from __future__ import annotations

import json
import re
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402

ROOT = B.ROOT
SRC = ROOT / "drafts" / "magazine" / "src"
OUT = ROOT / "drafts" / "magazine"
BLOG = ROOT / "drafts" / "blog"
TEMPLATE = B.SITE / "column-jemo-shaving.html"
TAIL = " 홍대 끗 한의원 원장 칼럼. 홍대·합정·신촌 피부 시술, 끗 한의원."
CLINIC = "홍대 끗 한의원"
DOCTOR = "강민구"


def parse(md: str) -> tuple[dict, str]:
    m = re.match(r"---\n(.*?)\n---\n(.*)$", md, re.S)
    assert m, "머리말(---) 없음"
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    for k in ("title", "category", "date", "summary"):
        assert meta.get(k), f"머리말 {k} 없음"
    for k in ("concerns", "treatments", "keywords", "photos"):
        meta[k] = [x.strip() for x in meta.get(k, "").split(",") if x.strip()]
    for t in meta["treatments"]:
        assert t == "all" or t in {x["file"] for x in B.load()["treatments"]}, f"모르는 시술 {t}"
    return meta, m.group(2).strip()


def image_entry(slug: str, meta: dict) -> dict:
    """고정 썸네일: kkeut_seo_site/assets/magazine/<slug>/<slug>-01.webp 가 있으면 image·image_alt 를 돌려준다(없으면 빈 dict)."""
    rel = f"assets/magazine/{slug}/{slug}-01.webp"
    if not (B.SITE / rel).exists():
        return {}
    return {"image": rel, "image_alt": meta.get("image_alt") or meta["title"]}


IMG_LINE = re.compile(r'^!\[(?P<alt>[^\]]*)\]\((?P<src>\S+?)(?:\s+"(?P<cap>[^"]*)")?\)$')


def figure_html(src: str, alt: str, caption: str = "", hero: bool = False) -> str:
    """사진 한 장 → <figure>. 파일 크기를 읽어 width/height 를 넣고(CLS 0), <이름>-m.webp 가 있으면 srcset 으로 모바일 전환."""
    from PIL import Image
    path = B.SITE / src
    assert path.exists(), f"사진 없음: {src}"
    w, h = Image.open(path).size
    m = re.sub(r"\.webp$", "-m.webp", src)
    tall = (not hero) and h > w
    mw = 800 if not tall else 600
    srcset = f' srcset="{escape(m, quote=True)} {mw}w, {escape(src, quote=True)} {w}w" sizes="{"(min-width: 800px) 560px, 80vw" if tall else "(min-width: 800px) 760px, 100vw"}"' if (B.SITE / m).exists() and m != src else ""
    load = 'fetchpriority="high"' if hero else 'loading="lazy"'
    img = f'<img src="{escape(src, quote=True)}"{srcset} width="{w}" height="{h}" alt="{escape(alt, quote=True)}" {load} decoding="async">'
    cap = f"<figcaption>{inline(caption)}</figcaption>" if caption else ""
    cls = "mg-hero" if hero else ("mg-fig mg-fig--tall" if tall else "mg-fig")
    return f'<figure class="{cls}">{img}{cap}</figure>'


def inline(t: str) -> str:
    t = escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2" class="underline">\1</a>', t)
    return t


def body_and_faq(body: str) -> tuple[str, list[tuple[str, str]]]:
    """본문 HTML 과 FAQ(Q, A) 목록. '**Q. …**' 블록 다음 문단이 답."""
    out, faqs = [], []
    blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
    i = 0
    while i < len(blocks):
        block = blocks[i]
        if block.startswith("## "):
            out.append(f'<h2 class="kr text-[21px] font-bold !mt-10">{inline(block[3:])}</h2>')
        elif block.startswith("### "):
            out.append(f'<h3 class="kr text-[17px] font-bold !mt-7">{inline(block[4:])}</h3>')
        elif IMG_LINE.match(block):
            m = IMG_LINE.match(block)
            if not m.group("cap"):
                print(f"  경고: 캡션 없는 사진 {m.group('src')}")
            out.append(figure_html(m.group("src"), m.group("alt"), m.group("cap") or ""))
        elif block.startswith("- "):
            items = "".join(f"<li>{inline(ln[2:].strip())}</li>" for ln in block.splitlines() if ln.startswith("- "))
            out.append(f'<ul class="list-disc pl-5 space-y-1.5">{items}</ul>')
        elif re.match(r"\*\*Q\.", block):
            q = re.sub(r"^\*\*(.+?)\*\*$", r"\1", block).strip()
            a = blocks[i + 1] if i + 1 < len(blocks) and not blocks[i + 1].startswith(("## ", "### ", "**Q.")) else ""
            out.append(f'<h3 class="kr text-[17px] font-bold !mt-7">{inline(q)}</h3>')
            if a:
                out.append("<p>" + inline(a).replace("\n", "<br>") + "</p>")
                i += 1
            faqs.append((re.sub(r"^Q\.\s*", "", q), re.sub(r"\s+", " ", a)))
        else:
            out.append("<p>" + inline(block).replace("\n", "<br>") + "</p>")
        i += 1
    return "\n".join(out), faqs


def jsonld(meta: dict, url: str, faqs: list[tuple[str, str]], reviewed: str) -> str:
    art = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": meta["title"], "description": meta["summary"],
        "mainEntityOfPage": url, "inLanguage": "ko",
        "author": {"@type": "Person", "name": f"{DOCTOR} 원장", "jobTitle": "한의사", "worksFor": {"@type": "MedicalClinic", "name": CLINIC}},
        "reviewedBy": {"@type": "Person", "name": f"{DOCTOR} 원장"},
        "publisher": {"@type": "MedicalClinic", "name": CLINIC, "url": B.BASE_URL},
    }
    if reviewed:
        art["dateModified"] = reviewed
    blocks = [art]
    if faqs:
        blocks.append({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs],
        })
    return "\n".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>' for b in blocks)


def _sub1(text: str, pattern: str, repl, what: str) -> str:
    text, n = re.subn(pattern, repl if callable(repl) else (lambda m: repl), text, count=1, flags=re.S)
    assert n == 1, f"템플릿에서 {what} 을 못 찾음({n}개)"
    return text


def render(slug: str, meta: dict, body: str, d: dict, template: str) -> tuple[str, dict]:
    assert meta["category"] in d["_cats"], f"{slug}: 모르는 카테고리"
    for c in meta["concerns"]:
        assert c in d["_cons"], f"{slug}: 모르는 고민 태그 {c}"
    for t in meta["treatments"]:
        assert t == "all" or t in d["_trts"], f"{slug}: 모르는 시술 {t}"
    file = f"column-{slug}.html"
    url = f"{B.BASE_URL}/{file}"
    seotitle = meta.get("seotitle") or f'{meta["title"]} | 홍대 끗 한의원 원장 칼럼'
    seodesc = meta.get("seodesc") or (meta["summary"] + TAIL)
    rel_href, _, rel_name = (meta.get("related") or "index.html#menu|시술메뉴 보기").partition("|")
    post = {"slug": slug, **{k: meta[k] for k in ("title", "category", "concerns", "treatments", "date", "summary")}}
    html_body, faqs = body_and_faq(body)
    reviewed = meta.get("reviewed", "")
    if reviewed:
        html_body = (f'<p class="text-[12.5px] text-black/45 !mt-0">검토 {CLINIC} 원장 {DOCTOR} · 최종 검토일 {escape(reviewed)}</p>\n' + html_body)

    t = template
    t = _sub1(t, r"<title>.*?</title>", f"<title>{escape(seotitle)}</title>", "title")
    t = _sub1(t, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{escape(seodesc, quote=True)}">', "description")
    t = _sub1(t, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', "canonical")
    t = _sub1(t, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{escape(seotitle, quote=True)}">', "og:title")
    t = _sub1(t, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{escape(seodesc, quote=True)}">', "og:description")
    t = _sub1(t, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', "og:url")
    # 템플릿에 남아 있을 수 있는 옛 Article/FAQ JSON-LD 제거 후 새로 삽입(og:image 줄 뒤)
    t = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "(?:Article|FAQPage)".*?</script>\n', "", t, flags=re.S)
    t = _sub1(t, r'(<meta name="twitter:card" content="[^"]*">\n)', lambda m: m.group(1) + jsonld(meta, url, faqs, reviewed) + "\n", "twitter:card(JSON-LD 삽입점)")
    t = _sub1(t, r"<!-- mg:cat -->\n.*?<!-- /mg:cat -->", f"<!-- mg:cat -->\n{B.frag_cat(d, post)}\n<!-- /mg:cat -->", "mg:cat")
    t = _sub1(t, r"<h1([^>]*)>.*?</h1>", lambda m: f'<h1{m.group(1)}>{escape(meta["title"])}</h1>', "h1")
    t = _sub1(t, r"<!-- mg:byline -->\n.*?<!-- /mg:byline -->", f"<!-- mg:byline -->\n{B.frag_byline(d, post)}\n<!-- /mg:byline -->", "mg:byline")
    # 대표 사진: 구분선 아래 <!-- mg:hero --> 영역(없으면 만든다). 파일이 없으면 빈 영역.
    img = image_entry(slug, meta)
    hero = figure_html(img["image"], img["image_alt"], hero=True) if img else ""
    if "<!-- mg:hero -->" not in t:
        t = _sub1(t, r'(<div class="w-12 h-\[3px\] bg-rose mt-5"></div>\n)', lambda m: m.group(1) + "<!-- mg:hero -->\n<!-- /mg:hero -->\n", "구분선(mg:hero 삽입점)")
    t = _sub1(t, r"<!-- mg:hero -->\n.*?<!-- /mg:hero -->", f"<!-- mg:hero -->\n{hero}\n<!-- /mg:hero -->" if hero else "<!-- mg:hero -->\n<!-- /mg:hero -->", "mg:hero")
    og = f"assets/magazine/{slug}/{slug}-01-og.jpg"
    if (B.SITE / og).exists():
        t = _sub1(t, r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{B.BASE_URL}/{og}">', "og:image")
    if "<!-- mg:facility -->" not in t:
        t = _sub1(t, r"(<!-- mg:author -->)", lambda m: "<!-- mg:facility -->\n<!-- /mg:facility -->\n" + m.group(1), "mg:author(mg:facility 삽입점)")
    t = _sub1(t, r"<!-- mg:facility -->\n.*?<!-- /mg:facility -->", f"<!-- mg:facility -->\n{B.frag_facility(d)}\n<!-- /mg:facility -->", "mg:facility")
    t = _sub1(t, r'(<div class="kr mt-9 space-y-5 text-\[15\.5px\] leading-\[1\.95\] text-black/80">).*?(</div>\n  <div class="mt-12 flex flex-wrap gap-3">)',
              lambda m: m.group(1) + "\n" + html_body + "\n  " + m.group(2), "본문")
    t = _sub1(t, r'<a href="[^"]*" class="rounded-xl bg-(?:ink|\[#1a1a1a\])[^>]*>[^<]*</a>',
              lambda m: re.sub(r'href="[^"]*"', f'href="{rel_href}"', re.sub(r">[^<]*</a>$", f">{escape(rel_name)}</a>", m.group(0))), "관련 시술 버튼")
    t = _sub1(t, r"<!-- mg:author -->\n.*?<!-- /mg:author -->", f"<!-- mg:author -->\n{B.frag_author(d)}\n<!-- /mg:author -->", "mg:author")
    t = _sub1(t, r"<!-- mg:next -->\n.*?<!-- /mg:next -->", "<!-- mg:next -->\n<!-- /mg:next -->", "mg:next")

    text = re.sub(r"<[^>]+>", "", html_body)
    info = {
        "chars": len(re.sub(r"\s", "", text)),
        "h2": len(re.findall(r"^## ", body, re.M)),
        "faq": len(faqs),
        "booking": "index.html#booking" in body,
        "treatment_link": (any(x in body for x in meta["treatments"]) if meta["treatments"] else None),
        "individual": "개인차" in body,
        "kw_missing": [k for k in meta["keywords"] if k not in meta["title"] and k not in body],
        "kw_title": [k for k in meta["keywords"] if k in meta["title"]],
    }
    return t, info


def blog_skeleton(slug: str, meta: dict, body: str) -> str:
    h2s = [ln[3:].strip() for ln in body.splitlines() if ln.startswith("## ") and "자주 묻는" not in ln][:3]
    lead = next((b.strip() for b in re.split(r"\n\s*\n", body) if b.strip() and not b.startswith(("#", "**Q.", "- "))), "")
    tags = " ".join("#" + k.replace(" ", "") for k in meta["keywords"][:4]) + " #끗한의원"
    sec = "\n\n".join(f"## {h}\n\n(원문과 다른 문장으로 3~5문장) [사진: ]" for h in h2s)
    return (f"# {meta['title']} — 끗한의원 홍대점\n\n"
            f"(환자 말로 시작하는 3줄: 질문 → 결론 → 이 글이 다루는 것. 원문 리드 참고: {lead[:80]}…)\n\n"
            f"{sec}\n\n"
            f"자세한 기준은 홈페이지 글에서 → {B.BASE_URL}/column-{slug}.html\n"
            f"예약: https://m.booking.naver.com/booking/16/bizes/1709231 · [지도: 끗한의원]\n\n"
            f"{tags}\n\n"
            f"사진 번호: {', '.join(meta['photos']) or '(없음)'}\n")


def main(argv: list[str]) -> int:
    blog = "--blog" in argv
    argv = [a for a in argv if a != "--blog"]
    d = B.load()
    template = TEMPLATE.read_bytes().decode("utf-8").replace("\r\n", "\n")
    assert "\r\n" not in template
    files = sorted(SRC.glob("*.md"))
    if argv:
        files = [SRC / f"{s}.md" for s in argv]
    entries = []
    for f in files:
        slug = f.stem
        meta, body = parse(f.read_text(encoding="utf-8"))
        html, info = render(slug, meta, body, d, template)
        (OUT / f"column-{slug}.html").write_bytes(html.encode("utf-8"))
        entries.append({"slug": slug, **{k: meta[k] for k in ("title", "category", "concerns", "treatments", "date", "summary")}, **image_entry(slug, meta)})
        warn = []
        if info["kw_missing"]:
            warn.append(f"키워드 없음 {info['kw_missing']}")
        if meta["keywords"] and not info["kw_title"]:
            warn.append("제목에 키워드 없음")
        if not 1200 <= info["chars"] <= 1800 and meta.get("reviewed"):
            warn.append(f"글자 수 {info['chars']} (1,200~1,800 권장)")
        print(f"{slug}: 본문 {info['chars']}자, h2 {info['h2']}, FAQ {info['faq']}, 예약 링크 {info['booking']}, 시술 링크 {info['treatment_link']}, 개인차 {info['individual']}"
              + (" | 경고: " + "; ".join(warn) if warn else ""))
        if blog:
            BLOG.mkdir(parents=True, exist_ok=True)
            bp = BLOG / f"{slug}.md"
            if bp.exists():
                print(f"  blog: {bp.name} 이미 있음(안 덮음)")
            else:
                bp.write_text(blog_skeleton(slug, meta, body), encoding="utf-8")
                print(f"  blog: {bp.name} 뼈대 생성")
    if not argv:
        (OUT / "entries.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"entries.json: {len(entries)}편")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
