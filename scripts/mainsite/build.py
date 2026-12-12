"""본사이트 시술 메뉴 데이터(data/mainsite/products.json) → 우리 사이트 페이지 생성.

  python -X utf8 -I scripts/mainsite/build.py          # 생성·저장
  python -X utf8 -I scripts/mainsite/build.py --check  # 바뀔 파일만 보고(저장 안 함), 바뀌면 종료 코드 1

만드는 것
  kkeut_seo_site/treatments.html        시술 메뉴(본사이트 /clinicPrice 와 같은 카테고리 탭 + 썸네일 격자)
  kkeut_seo_site/t-<slug>.html          시술 상세 99쪽(본사이트 /clinicPrice/<id> 와 같은 내용: 설명·가격표·상세 이미지·대상·단계·정보·주의·QnA·유튜브) — noindex
  시술 11쪽의 <!-- ts:cards --> … <!-- /ts:cards -->   그 쪽에 매핑된 카테고리의 상품 카드 격자(data/mainsite/page-map.csv)
  (헤더 "시술 안내" 는 treatments.html 로 가는 링크 하나. 드롭다운은 2026-12-12 2차에서 없앰)

페이지 뼈대(공통 head·헤더·푸터·플로팅)는 jemo.html 에서 그대로 떼어 써서 check_theme 의 공통 블록 md5 와 같게 유지한다.
생성 마크업은 브랜드 색 클래스를 쓰지 않는다(mg 와 같은 규칙). 가격은 본사이트 기준이며 페이지 하단에 동기화 날짜를 적는다.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "kkeut_seo_site"
DATA = ROOT / "data" / "mainsite"
THEME = ROOT / "scripts" / "theme"
sys.path.insert(0, str(ROOT / "scripts" / "magazine"))
import build as MG  # noqa: E402  (매거진 칸 재사용)

BASE_URL = "https://hongdaekkeutclinic.com"
MAIN = "https://www.kkeutclinic-hongdae.co.kr"
TEMPLATE = SITE / "jemo.html"
NAVER = "https://map.naver.com/p/entry/place/2063988521?placePath=%252Fhome%253Fentry%253Dplt&searchType=place&lng=126.9238845&lat=37.5564310&c=15.00,0,0,0,dh"
INFO_LABEL = {"time": "소요 시간", "anesthesia": "마취", "recovery": "회복", "pain": "통증", "interval": "시술 주기", "sessions": "권장 횟수",
              "duration": "지속 기간", "downtime": "다운타임", "target": "대상", "effect": "효과"}
PRICE_NOTE = "가격은 본사이트(시술메뉴/이벤트) 기준이며 이벤트에 따라 바뀔 수 있습니다. 결제·담기는 본사이트와 네이버 예약에서 진행됩니다."


# ---------- 데이터 ----------
def load() -> dict:
    d = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
    cats = [c["name"] for c in d["categories"]]
    d["_by_cat"] = {c: sorted([p for p in d["products"] if p["category"] == c], key=lambda p: (p["order"], p["name"])) for c in cats}
    d["_cat_id"] = {c: f"c-{i + 1}" for i, c in enumerate(cats)}
    d["_pages"] = {}      # 시술 페이지 파일 → 카테고리 목록
    d["_label"] = {}      # 시술 페이지 파일 → 우리 이름(빵부스러기·메뉴 링크)
    with (DATA / "page-map.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            d["_label"][r["page"]] = r["label"]
            if r["category"] in d["_by_cat"]:
                d["_pages"].setdefault(r["page"], []).append(r["category"])
    d["_cat_page"] = {}   # 카테고리 → 첫 시술 페이지(매거진 칸용)
    for page, cs in d["_pages"].items():
        for c in cs:
            d["_cat_page"].setdefault(c, page)
    return d


def won(n) -> str:
    return f"{int(n):,}"


def price_html(x: dict) -> str:
    p, dp = x.get("price") or 0, x.get("discountPrice")
    if dp and p and dp < p:
        pct = round((p - dp) / p * 100)
        return (f'<p class="mt-2 font-extrabold text-[18px]">{won(dp)}<span class="text-[13px] font-bold">원</span> '
                f'<span class="text-[13px] text-black/40 line-through font-normal">{won(p)}원</span> '
                f'<span class="text-[12px] border border-black/15 rounded px-1.5 py-0.5">{pct}%</span></p>')
    if p:
        return f'<p class="mt-2 font-extrabold text-[18px]">{won(p)}<span class="text-[13px] font-bold">원</span></p>'
    return '<p class="mt-2 text-[14px] text-black/55">상담 후 안내</p>'


def youtube_id(url: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{6,})", url or "")
    return m.group(1) if m else ""


# ---------- 조각 ----------
def card(p: dict) -> str:
    t = p.get("thumb") or {}
    img = (f'<img src="{escape(t["file"])}" alt="{escape(p["name"])}" width="{t["w"]}" height="{t["h"]}" loading="lazy" decoding="async" '
           f'class="w-full h-full object-cover group-hover:scale-105 ease-rt">') if t else ""
    return (f'      <a href="t-{p["slug"]}.html" class="group block">'
            f'<div class="aspect-square rounded-md overflow-hidden bg-black/5">{img}</div>'
            f'<p class="kr mt-2.5 text-[14px] font-semibold leading-snug group-hover:underline">{escape(p["name"])}</p></a>')


def cards_grid(ps: list[dict]) -> str:
    return ('    <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-x-5 gap-y-8">\n' + "\n".join(card(p) for p in ps) + "\n    </div>")


def cat_link(d: dict, c: str) -> str:
    """카테고리 → 우리 시술 페이지의 격자(#menu). 매핑 없으면 전체 메뉴의 그 칸."""
    page = d["_cat_page"].get(c)
    return f"{page}#menu" if page else f"treatments.html#{d['_cat_id'][c]}"


def frag_cards(d: dict, page: str) -> str:
    """시술 11쪽 안의 상품 격자. 매핑된 카테고리가 없거나 상품 0이면 빈 칸."""
    cats = [c for c in d["_pages"].get(page, []) if d["_by_cat"].get(c)]
    if not cats:
        return ""
    blocks = []
    for i, c in enumerate(cats):
        blocks.append(('<section id="menu" class="max-w-[1400px] mx-auto px-4 pb-16 scroll-mt-28">' if i == 0 else '<section class="max-w-[1400px] mx-auto px-4 pb-16">') + '\n  <div class="max-w-[1240px] mx-auto">\n'
                      '    <div class="flex items-end justify-between border-b-2 border-black pb-3 mb-8">\n'
                      f'      <h2 class="text-[22px] font-bold tracking-tight">{escape(c)} 시술 메뉴</h2>\n'
                      f'      <a href="treatments.html#{d["_cat_id"][c]}" class="text-[13px] font-semibold hover:underline pb-1">전체 시술 메뉴</a>\n'
                      '    </div>\n' + cards_grid(d["_by_cat"][c]) + "\n  </div>\n</section>")
    return "\n".join(blocks)


# ---------- 페이지 뼈대 ----------
def skeleton() -> tuple[str, str, str]:
    """jemo.html 에서 (head 머리 ~ 공통 head 직전, 헤더 블록, 푸터+플로팅 블록) 을 떼어 온다."""
    t = TEMPLATE.read_bytes().decode("utf-8").replace("\r\n", "\n")
    head_common = (THEME / "head.html").read_text(encoding="utf-8")
    assert head_common in t, "jemo.html 에 공통 head 블록이 없음"
    body_start = t.index('<body class="antialiased">')
    main_start = t.index('<div class="max-w-[1240px] mx-auto px-4 py-10">')
    header = t[body_start:main_start]
    footer = t[t.index("<footer"):]
    return head_common, header, footer


def head(title: str, desc: str, file: str, og_image: str, noindex: bool) -> str:
    u = f"{BASE_URL}/{file}"
    lines = ['<!DOCTYPE html>', '<html lang="ko">', '<head>', '<meta charset="UTF-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
             f'<title>{escape(title)}</title>', f'<meta name="description" content="{escape(desc, quote=True)}">']
    if noindex:
        lines.append('<meta name="robots" content="noindex, follow">')
    lines += [f'<link rel="canonical" href="{u}">', f'<meta property="og:title" content="{escape(title, quote=True)}">',
              f'<meta property="og:description" content="{escape(desc, quote=True)}">', '<meta property="og:type" content="website">',
              f'<meta property="og:url" content="{u}">', f'<meta property="og:image" content="{BASE_URL}/{og_image}">',
              '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
              '<meta name="twitter:card" content="summary_large_image">']
    return "\n".join(lines) + "\n"


def page_bar(name: str, detail_url: str) -> str:
    return ('<div class="fixed bottom-4 inset-x-0 z-40 px-4 hidden md:block">\n'
            '  <div class="max-w-[1100px] mx-auto rounded-2xl bg-white shadow-[0_10px_50px_-10px_rgba(0,0,0,0.25)] border border-black/5 px-5 py-3 flex items-center gap-3">\n'
            f'    <p class="kr text-[14.5px] font-medium truncate">{escape(name)}</p>\n'
            '    <div class="ml-auto flex items-center gap-2.5 shrink-0">\n'
            f'      <a href="{NAVER}" target="_blank" rel="noopener" class="rounded-xl bg-white border border-black/15 font-semibold text-[14px] px-5 py-3 hover:border-black ease-rt">네이버 예약</a>\n'
            f'      <a href="{detail_url}" target="_blank" rel="noopener" class="rounded-xl bg-white border border-black/15 font-semibold text-[14px] px-5 py-3 hover:border-black ease-rt">본사이트에서 담기</a>\n'
            '    </div>\n  </div>\n</div>\n')


# ---------- 시술 메뉴 쪽 ----------
def menu_page(d: dict, sk) -> str:
    head_common, header, footer = sk
    tabs = "\n".join(f'      <a href="#{d["_cat_id"][c]}" class="shrink-0 rounded-full border border-black/15 px-4 py-1.5 hover:border-black ease-rt">{escape(c)}</a>'
                     for c in d["_by_cat"] if d["_by_cat"][c])
    secs = []
    for c, ps in d["_by_cat"].items():
        if not ps:
            continue
        page = d["_cat_page"].get(c)
        link = f'<a href="{page}#menu" class="text-[13px] font-semibold hover:underline pb-1">{escape(d["_label"][page])} 페이지</a>' if page else ""
        secs.append(f'  <section id="{d["_cat_id"][c]}" class="pt-14 scroll-mt-28">\n'
                    '    <div class="flex items-end justify-between border-b-2 border-black pb-3 mb-8">\n'
                    f'      <h2 class="text-[22px] font-bold tracking-tight">{escape(c)} <span class="text-[14px] font-medium text-black/45 ml-2">{len(ps)}</span></h2>\n'
                    f'      {link}\n    </div>\n'
                    + cards_grid(ps) + "\n  </section>")
    n = sum(len(v) for v in d["_by_cat"].values())
    body = ('<div class="max-w-[1240px] mx-auto px-4 py-10">\n'
            '  <p class="text-[15px]"><a href="index.html" class="font-bold hover:underline ease-rt">홈</a> <span class="mx-2 text-black/30">→</span> <span class="text-black/70">시술메뉴/이벤트</span></p>\n'
            '  <h1 class="kr mt-6 text-[28px] font-bold">시술메뉴/이벤트</h1>\n'
            f'  <p class="kr mt-2 text-[14.5px] text-black/60">홍대 끗 한의원의 시술 {n}개를 카테고리별로 모았습니다. 시술을 누르면 설명·가격·진행 순서를 볼 수 있습니다.</p>\n'
            '  <nav aria-label="시술 카테고리" class="sticky top-[60px] md:top-[76px] z-30 -mx-4 px-4 py-3 bg-white/95 backdrop-blur border-b border-black/10 mt-6">\n'
            '    <div class="flex gap-2 overflow-x-auto text-[13px] font-semibold whitespace-nowrap">\n' + tabs + '\n    </div>\n  </nav>\n'
            + "\n".join(secs) + "\n"
            f'  <p class="kr mt-16 text-[12.5px] text-black/45">{escape(PRICE_NOTE)} 동기화 {escape(d["fetched_at"][:10])}.</p>\n'
            '</div>\n')
    return (head("시술메뉴/이벤트 | 홍대 끗 한의원", f"홍대 끗 한의원 시술 메뉴 {n}개. 레이저 제모, 토닝·색소, 리프팅, 여드름·모공·흉터, 스킨부스터, 스킨케어, 윤곽, 다이어트까지 카테고리별 시술과 가격 안내.",
                 "treatments.html", "assets/og-image.png", noindex=False)
            + head_common + "</head>\n" + header + body + footer)


# ---------- 시술 상세 쪽 ----------
def ul(items: list[str], cls: str = "") -> str:
    return (f'<ul class="space-y-2 {cls}">' + "".join(f'<li class="kr text-[14.5px] leading-relaxed flex gap-2"><span class="text-black/30 shrink-0">•</span><span>{escape(x)}</span></li>' for x in items) + "</ul>")


def section(title: str, inner: str) -> str:
    return f'    <section class="mt-14">\n      <h2 class="text-[20px] font-bold tracking-tight border-b border-black/15 pb-3 mb-6">{escape(title)}</h2>\n      {inner}\n    </section>\n'


def detail_page(d: dict, p: dict, sk, mg: dict) -> str:
    head_common, header, footer = sk
    file = f"t-{p['slug']}.html"
    detail_url = f"{MAIN}/clinicPrice/{p['id']}"
    cat = p["category"]
    paras = [s.strip() for s in re.split(r"\n\s*\n", p["description"]) if s.strip()]
    desc_html = "".join(f'<p class="kr text-[14.5px] leading-relaxed{" mt-3" if i else ""}">{escape(s).replace(chr(10), "<br>")}</p>' for i, s in enumerate(paras))
    t = p.get("thumb") or {}
    thumb = (f'<img src="{escape(t["file"])}" alt="{escape(p["name"])} - 홍대 끗 한의원" width="{t["w"]}" height="{t["h"]}" fetchpriority="high" class="w-full h-full object-cover">') if t else ""
    yt = youtube_id(p.get("youtube", ""))
    yt_link = (f'      <a href="https://www.youtube.com/watch?v={yt}" target="_blank" rel="noopener" class="mt-4 flex items-center justify-center gap-2 border border-black/10 rounded-md py-4 text-[14px] font-semibold hover:border-black ease-rt">'
               f'<iconify-icon icon="solar:play-circle-linear" width="20"></iconify-icon> 시술 영상 보러가기 (YouTube)</a>\n') if yt else ""
    rows = []
    for x in p["prices"]:
        sub = f'<p class="kr mt-1 text-[13px] text-black/55">{escape(x["description"])}</p>' if x.get("description") else ""
        rows.append(f'        <div class="border border-black/10 rounded-lg p-5 flex justify-between gap-4"><div><p class="kr font-bold text-[15px]">{escape(x["name"])}</p>{sub}{price_html(x)}</div>'
                    f'<a href="{detail_url}" target="_blank" rel="noopener" class="self-start shrink-0 border border-black/20 px-4 py-2 text-[13px] font-semibold hover:bg-black hover:text-white ease-rt">담기</a></div>')
    prices = ("\n".join(rows) if rows else '        <p class="kr text-[14px] text-black/55">시술 상품은 상담 후 안내드립니다.</p>')
    # 본문
    art = ""
    if p.get("content_html"):
        art += f'    <div class="post-body mt-16">\n{p["content_html"]}\n    </div>\n'
    if p.get("recommended"):
        art += section("이런 분께 권해드립니다", ul(p["recommended"]))
    if p.get("steps"):
        steps = "".join(f'<li class="kr text-[14.5px] leading-relaxed flex gap-3"><span class="shrink-0 w-7 h-7 rounded-full bg-black text-white text-[12px] font-bold flex items-center justify-center">{i + 1}</span><span class="pt-0.5">{escape(s)}</span></li>' for i, s in enumerate(p["steps"]))
        art += section(p.get("steps_title") or "시술 진행 단계", f'<ol class="space-y-3">{steps}</ol>')
    if p.get("infos"):
        cells = "".join(f'<div class="rounded-lg bg-black/[0.03] p-4"><p class="text-[12px] text-black/45">{escape(INFO_LABEL.get(k, k))}</p><p class="kr mt-1 text-[14.5px] font-semibold">{escape(v)}</p></div>' for k, v in p["infos"].items())
        art += section("시술 정보", f'<div class="grid grid-cols-2 md:grid-cols-3 gap-3">{cells}</div>')
    if p.get("cautions"):
        art += section("시술 후 주의사항", ul(p["cautions"]))
    if p.get("qna"):
        qa = "".join(f'<div class="py-4"><p class="kr font-bold text-[15px]">Q. {escape(x["q"])}</p><p class="kr mt-2 text-[14.5px] leading-relaxed text-black/75">{escape(x["a"])}</p></div>' for x in p["qna"])
        art += section("자주 묻는 질문", f'<div class="divide-y divide-black/10">{qa}</div>')
    if yt:
        art += section("시술 영상", f'<div class="aspect-video rounded-lg overflow-hidden bg-black"><iframe src="https://www.youtube-nocookie.com/embed/{yt}" title="{escape(p["name"], quote=True)} 영상" loading="lazy" allow="accelerometer; encrypted-media; picture-in-picture" allowfullscreen class="w-full h-full"></iframe></div>')
    art += f'    <p class="kr mt-14 text-[12.5px] text-black/45">{escape(PRICE_NOTE)} 동기화 {escape(d["fetched_at"][:10])}. <a href="{detail_url}" target="_blank" rel="noopener" class="underline">본사이트에서 보기</a></p>\n'
    related = MG.frag_related(mg, d["_cat_page"][cat]) if cat in d["_cat_page"] else ""
    body = ('<div class="max-w-[1240px] mx-auto px-4 py-10">\n'
            f'  <p class="text-[15px]"><a href="{cat_link(d, cat)}" class="font-bold hover:underline ease-rt">{escape(cat)}</a> <span class="mx-2 text-black/30">→</span> <span class="text-black/70">{escape(p["name"])}</span></p>\n'
            '  <div class="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-10">\n    <div>\n'
            f'      <div class="aspect-square rounded-md overflow-hidden bg-black/5">{thumb}</div>\n' + yt_link +
            '    </div>\n    <div>\n'
            '      <div class="rounded-lg bg-black/[0.03] p-7">\n'
            f'        <h1 class="kr text-[20px] font-bold">{escape(p["name"])}</h1>\n'
            '        <div class="w-12 h-[2px] bg-black mt-3 mb-4"></div>\n'
            f'        {desc_html}\n      </div>\n'
            '      <h2 class="mt-8 font-bold text-[17px]">시술 상품</h2>\n'
            '      <div class="mt-4 max-h-[540px] overflow-y-auto pr-1 space-y-3">\n' + prices + '\n      </div>\n'
            '    </div>\n  </div>\n'
            '  <article class="max-w-[900px] mx-auto pb-16">\n' + art + '  </article>\n</div>\n'
            + (related + "\n" if related else "")
            + page_bar(p["name"], detail_url))
    desc = re.sub(r"\s+", " ", p["description"]).strip()[:150] or f"홍대 끗 한의원 {p['name']} 시술 안내와 가격."
    og = t["file"] if t else "assets/og-image.png"
    return head(f"{p['name']} | 홍대 끗 한의원", desc, file, og, noindex=True) + head_common + "</head>\n" + header + body + footer


# ---------- 적용 ----------
def main(argv: list[str]) -> int:
    check = "--check" in argv
    d = load()
    mg = MG.load()
    sk = skeleton()
    files: dict[Path, str] = {SITE / "treatments.html": menu_page(d, sk)}
    for p in d["products"]:
        files[SITE / f"t-{p['slug']}.html"] = detail_page(d, p, sk, mg)
    changed, errors = [], []
    for path, html in files.items():
        new = html.encode("utf-8")
        if not path.exists() or path.read_bytes() != new:
            changed.append(path.name)
            if not check:
                path.write_bytes(new)
    # 마커 영역: 시술 11쪽 카드
    marks = {SITE / page: {"cards": frag_cards(d, page)} for page in d["_pages"]}
    for path, frags in marks.items():
        if not path.exists():
            continue
        ch, errs = apply_ts(path, frags, write=not check)
        if ch:
            changed.append(path.name)
        errors += errs
    # 없어진 상품의 옛 페이지
    keep = {f"t-{p['slug']}.html" for p in d["products"]}
    stale = [p.name for p in SITE.glob("t-*.html") if p.name not in keep]
    for name in stale:
        changed.append(f"{name} (삭제)")
        if not check:
            (SITE / name).unlink()
    for e in errors:
        print("오류:", e)
    for n in changed:
        print(("바뀜(저장 안 함): " if check else "저장: ") + n)
    print(f"상품 {len(d['products'])}개, 카테고리 {len(d['_by_cat'])}개, 시술 페이지 매핑 {len(d['_pages'])}쪽")
    return 1 if errors or (check and changed) else 0


def apply_ts(path: Path, frags: dict[str, str], write: bool) -> tuple[bool, list[str]]:
    """<!-- ts:이름 --> … <!-- /ts:이름 --> 영역만 다시 쓴다(줄바꿈 보존, 멱등). 마커가 없으면 오류."""
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    errors = []
    for name, frag in frags.items():
        a, b = f"<!-- ts:{name} -->", f"<!-- /ts:{name} -->"
        pat = re.compile(re.escape(a) + r"\n(?:.*?\n)?[ \t]*" + re.escape(b), re.S)
        n = len(pat.findall(text))
        if n != 1:
            errors.append(f"{path.name}: ts:{name} 마커 {n}개(1개여야 함)")
            continue
        text = pat.sub(lambda m: a + "\n" + (frag + "\n" if frag else "") + b, text)
    new = text.replace("\n", "\r\n").encode("utf-8") if crlf else text.encode("utf-8")
    changed = new != raw
    if changed and write and not errors:
        path.write_bytes(new)
    return changed, errors


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
