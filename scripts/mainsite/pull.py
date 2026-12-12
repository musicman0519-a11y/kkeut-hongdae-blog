"""본사이트(www.kkeutclinic-hongdae.co.kr)의 시술 메뉴·상세를 받아 data/mainsite/products.json 으로 저장한다.

  python -X utf8 -I scripts/mainsite/pull.py            # 수집 + 이미지 WebP + products.json 저장
  python -X utf8 -I scripts/mainsite/pull.py --check    # 받아서 지금 products.json 과 비교만(저장 안 함). 바뀌면 종료 코드 1
  python -X utf8 -I scripts/mainsite/pull.py --limit 3  # 상품 3개만(시험용)

본사이트는 Next.js 서버 렌더링이라 목록(/clinicPrice)과 상세(/clinicPrice/<id>) HTML 안의 RSC 페이로드에 모든 데이터가 JSON 으로 들어 있다.
공개 페이지만 1초 간격으로 읽고, /api 는 건드리지 않는다(robots.txt).

산출물
  data/mainsite/products.json           카테고리(탭 순서)·상품 99개(이름·설명·주의·대상·단계·정보·QnA·유튜브·가격표·상세 HTML)
  data/mainsite/slugs.csv               id → URL slug 고정표(처음 만들 때 사전으로 생성, 이후 유지. 손으로 고쳐도 됨)
  data/mainsite/cache/                  원본 HTML·이미지(git 제외)
  kkeut_seo_site/assets/treatments/<slug>/thumb.webp, detail-N.webp
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "mainsite"
CACHE = DATA / "cache"
ASSETS = ROOT / "kkeut_seo_site" / "assets" / "treatments"
BASE = "https://www.kkeutclinic-hongdae.co.kr"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
PAUSE = 1.0
THUMB_MAX = 800      # 썸네일 긴 변
DETAIL_W = 900       # 상세 이미지 폭
DETAIL_H = 8000      # 이 높이를 넘는 세로 이미지는 잘라서 여러 장으로
Q = 80

_last = 0.0


def fetch(url: str, binary: bool = False, tries: int = 3):
    """1초 간격 GET. 실패하면 3번까지."""
    global _last
    for i in range(tries):
        wait = PAUSE - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                data = r.read()
            return data if binary else data.decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tries - 1:
                raise
            print(f"  재시도 {i + 1}: {url[:80]} ({e})")
            time.sleep(3)


# ---------- RSC 페이로드 ----------
def rsc_text(html: str) -> str:
    """self.__next_f.push([1,"..."]) 조각을 전부 이어 붙인 글."""
    out = []
    for c in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html, re.S):
        try:
            out.append(json.loads('"' + c + '"'))
        except json.JSONDecodeError:
            pass
    return "".join(out)


def rsc_chunk(text: str, ref: str) -> str:
    """'$25' 같은 참조 → 'NN:T<hex길이>,<본문>' 조각의 본문."""
    m = re.search(r"(?m)^%s:T([0-9a-f]+)," % re.escape(ref.lstrip("$")), text)
    if not m:
        return ""
    n = int(m.group(1), 16)
    return text[m.end(): m.end() + n]


DEC = json.JSONDecoder()


def ko(v) -> str:
    """{'ko': …} 다국어 값에서 한국어만."""
    if isinstance(v, dict):
        return (v.get("ko") or "").strip()
    return (v or "").strip() if isinstance(v, str) else ""


def parse_list(html: str) -> tuple[list[dict], list[dict]]:
    text = rsc_text(html)
    i = text.find('[{"id":"')
    cats, _ = DEC.raw_decode(text, i)
    j = text.find('[{"id":"', i + 1)
    prods, _ = DEC.raw_decode(text, j)
    cats = [{"id": c["id"], "name": ko(c["name"]), "short": ko(c.get("shortName")), "order": c["order"]}
            for c in sorted(cats, key=lambda c: c["order"]) if c["id"] != "ALL"]
    return cats, prods


def parse_detail(html: str, pid: str) -> dict:
    text = rsc_text(html)
    k = text.find('"detailProducts"')
    starts = [m.start() for m in re.finditer(r'\{"id":"', text[:k])]
    obj = None
    for s in reversed(starts[-6:]):
        try:
            o, e = DEC.raw_decode(text, s)
        except json.JSONDecodeError:
            continue
        if e > k and o.get("id") == pid:
            obj = o
            break
    assert obj, f"{pid}: 상세 객체를 못 찾음"
    content = ko(obj.get("content"))
    if content.startswith("$"):
        content = rsc_chunk(text, content)
    return {"obj": obj, "content_html": content}


# ---------- 상세 HTML 정리 ----------
ALLOWED = {"p", "br", "strong", "b", "em", "u", "h3", "ul", "ol", "li", "img", "blockquote", "table", "tr", "td", "th"}
RENAME = {"h1": "h3", "h2": "h3", "h4": "h3", "div": "p", "section": "p", "figure": "p", "tbody": None, "thead": None}


class Clean(HTMLParser):
    """허용 태그만 남기고 속성은 img src/alt 만. 그 밖의 태그는 글자만 남긴다."""

    def __init__(self, img_map: dict[str, str]):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.img_map = img_map
        self.images: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        tag = RENAME.get(tag, tag)
        if tag is None:
            return
        if tag == "img":
            src = unescape(a.get("src", ""))
            if not src:
                return
            local = self.img_map.get(src)
            if not local:
                return
            self.images.append(local)
            self.out.append(f'<img src="{escape(local)}" alt="{escape(a.get("alt") or "")}" loading="lazy" decoding="async">')
        elif tag in ALLOWED:
            self.out.append(f"<{tag}>")

    def handle_endtag(self, tag):
        tag = RENAME.get(tag, tag)
        if tag in ALLOWED and tag not in ("br", "img"):
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        self.out.append(escape(data))


def clean_html(raw: str, img_map: dict[str, str]) -> tuple[str, list[str]]:
    c = Clean(img_map)
    c.feed(raw)
    h = "".join(c.out).replace("​", "").replace("\xa0", " ")
    h = re.sub(r"<p>\s*</p>", "", h)
    h = re.sub(r"\s*\n\s*", "\n", h).strip()
    return h, c.images


# ---------- 이미지 ----------
def cached_bytes(url: str) -> bytes:
    key = hashlib.sha1(url.encode()).hexdigest()[:16]
    ext = re.sub(r"\?.*", "", url).rsplit(".", 1)[-1].lower()
    ext = ext if len(ext) <= 4 else "bin"
    p = CACHE / "img" / f"{key}.{ext}"
    if p.exists():
        return p.read_bytes()
    data = fetch(url, binary=True)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return data


def to_webp(im: Image.Image, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=Q, method=6)
    b = buf.getvalue()
    if not path.exists() or path.read_bytes() != b:
        path.write_bytes(b)
    return len(b) // 1024


def save_thumb(url: str, slug: str) -> dict:
    im = Image.open(io.BytesIO(cached_bytes(url)))
    im.load()
    if getattr(im, "n_frames", 1) > 1:
        im.seek(0)
        im = im.convert("RGBA")
    w, h = im.size
    s = min(1.0, THUMB_MAX / max(w, h))
    if s < 1:
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    kb = to_webp(im, ASSETS / slug / "thumb.webp")
    return {"file": f"assets/treatments/{slug}/thumb.webp", "w": im.width, "h": im.height, "kb": kb}


def save_detail_images(urls: list[str], slug: str) -> tuple[dict[str, str], list[dict]]:
    """상세 HTML 의 이미지 → detail-N.webp (폭 900, 8000px 넘는 세로 이미지는 조각으로). 돌려줌: (원본 URL→첫 조각 경로, 파일 목록)."""
    img_map, files = {}, []
    n = 0
    for url in urls:
        try:
            im = Image.open(io.BytesIO(cached_bytes(url)))
            im.load()
        except Exception as e:  # 깨진 이미지는 건너뛰고 기록
            print(f"  이미지 실패 {url[:70]}: {e}")
            continue
        if getattr(im, "n_frames", 1) > 1:
            im.seek(0)
            im = im.convert("RGBA")
        if im.width > DETAIL_W:
            im = im.resize((DETAIL_W, round(im.height * DETAIL_W / im.width)), Image.LANCZOS)
        pieces = [im] if im.height <= DETAIL_H else [im.crop((0, y, im.width, min(y + DETAIL_H, im.height))) for y in range(0, im.height, DETAIL_H)]
        first = None
        for piece in pieces:
            n += 1
            rel = f"assets/treatments/{slug}/detail-{n}.webp"
            kb = to_webp(piece, ROOT / "kkeut_seo_site" / rel)
            files.append({"file": rel, "w": piece.width, "h": piece.height, "kb": kb, "src": url})
            first = first or rel
        img_map[url] = first
    return img_map, files


# ---------- slug ----------
TERMS = [
    ("콜라겐볼륨침", "cova"), ("피코프락셀", "picofraxel"), ("피지선증식증", "sebaceous"), ("편평사마귀", "flat-wart"), ("인디언밴드", "indian-band"),
    ("마리오네트", "marionette"), ("엔드란힐러", "endranheal"), ("뉴알라딘필", "aladdin-peel"), ("스킨디톡스", "detox"), ("글루타치온", "glutathione"),
    ("제스너필", "jessner-peel"), ("스킨부스터", "skinbooster"), ("실리프팅", "thread-lifting"), ("클리어코코", "clearcoco"), ("새살레이저", "saesal-laser"),
    ("다크서클", "darkcircle"), ("헤어라인", "hairline"), ("구레나룻", "sideburn"), ("피하수액", "hydration"), ("제네시스", "genesis"),
    ("문신제거", "tattoo-removal"), ("반영구", "semi-permanent"), ("고객 감사제", "thanks"), ("여름이벤트", "summer-event"), ("연말", "yearend"),
    ("일요일", "sunday"), ("피부탄탄", "firm"), ("웨딩", "wedding"), ("v라인", "vline"), ("패키지", "package"), ("등드름", "back-acne"),
    ("아그네스", "agnes"), ("골드 PTT", "gold-ptt"), ("골드PTT", "gold-ptt"), ("블랙헤드", "blackhead"), ("새살침", "saesal"), ("흉터", "scar"),
    ("여드름", "acne"), ("모공", "pore"), ("피지", "sebum"), ("염증", "inflam"), ("재생", "regen"), ("피코", "pico"), ("듀얼", "dual"),
    ("알렉스", "alex"), ("토닝", "toning"), ("레이저", "laser"), ("홍조", "redness"), ("흑자", "lentigo"), ("주근깨", "freckle"), ("잡티", "spots"),
    ("착색", "pigment"), ("색소", "pigment"), ("미백", "whitening"), ("기미", "melasma"), ("입술", "lip"), ("눈밑", "under-eye"), ("눈썹", "brow"),
    ("솜털", "fine-hair"), ("남성", "men"), ("제모", "hair-removal"), ("바디", "body"), ("인모드", "inmode"), ("온다", "onda"), ("끗다", "kkeutda"),
    ("슈링크", "shrink"), ("볼뉴머", "volnewmer"), ("리프팅", "lifting"), ("체형", "shape"), ("비만", "obesity"), ("다이어트", "diet"), ("한약", "herbal"),
    ("환", "pill"), ("비대면", "remote"), ("쥬베룩", "juvelook"), ("엑소좀", "exosome"), ("PDRN", "pdrn"), ("연어", "salmon"), ("약침", "yakchim"),
    ("EYE", "eye"), ("라라필", "lala-peel"), ("스케일링", "scaling"), ("백옥", "white"), ("비타민", "vitamin"), ("크라이오", "cryo"), ("SONO", "sono"),
    ("블랙필", "black-peel"), ("오투덤", "o2derm"), ("산소", "oxygen"), ("윤곽", "contour"), ("이펙터", "effector"), ("정안침", "jeongan"),
    ("모노", "mono"), ("옆볼", "side-cheek"), ("팔자", "nasolabial"), ("이마", "forehead"), ("미간", "glabella"), ("입가", "mouth"),
    ("돌출점", "raised-mole"), ("점", "mole"), ("쥐젖", "skin-tag"), ("비립종", "milia"), ("검버섯", "age-spot"), ("한관종", "syringoma"),
    ("두피", "scalp"), ("문신", "tattoo"), ("타투", "tattoo"), ("상담", "consult"), ("고민", "concern"), ("스킨케어", "skincare"), ("자운고", "jaungo"),
    ("포텐자", "potenza"), ("필러", "filler"), ("흔적", "marks"), ("관리", "care"), ("고농도", "high-dose"), ("맞춤", "custom"),
]


def make_slug(name: str, used: set[str], pid: str) -> str:
    found = []
    for k, v in TERMS:
        i = name.find(k)
        if i >= 0 and v not in [f[1] for f in found]:
            found.append((i, v))
    toks = [v for _, v in sorted(found)][:4]
    base = "-".join(toks) if toks else f"p-{pid[:6].lower()}"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def load_slugs() -> dict[str, dict]:
    p = DATA / "slugs.csv"
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def save_slugs(rows: dict[str, dict]) -> None:
    p = DATA / "slugs.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "slug", "name"])
        w.writeheader()
        for r in rows.values():
            w.writerow({"id": r["id"], "slug": r["slug"], "name": r["name"]})


# ---------- 본체 ----------
def texts(lst, key="text") -> list[str]:
    out = []
    for x in lst or []:
        v = ko(x.get(key)) if isinstance(x, dict) else ""
        if v:
            out.append(v)
    return out


def product_record(p: dict, d: dict, slug: str, write_images: bool) -> dict:
    o = d["obj"]
    raw_html = d["content_html"]
    urls = []
    for m in re.finditer(r'<img[^>]*src="([^"]*)"', raw_html):
        u = unescape(m.group(1))
        if u not in urls:
            urls.append(u)
    thumb, files, img_map = None, [], {}
    if write_images:
        thumb = save_thumb(p["image"], slug) if p.get("image") else None
        img_map, files = save_detail_images(urls, slug)
    content, used = clean_html(raw_html, img_map) if write_images else (None, [])
    infos = o.get("procedureInfos") or {}
    prices = []
    for x in sorted(o.get("detailProducts") or [], key=lambda x: x.get("order", 0)):
        if x.get("isVisible") is False:
            continue
        prices.append({"name": ko(x.get("name")), "price": x.get("price"), "discountPrice": x.get("discountPrice"),
                       "description": ko(x.get("description")), "isEvent": bool(x.get("isEvent")), "eventNotice": ko(x.get("eventNotice"))})
    return {
        "id": p["id"], "slug": slug, "name": ko(p["name"]), "category": p["category"], "order": p.get("order", 0),
        "thumb_src": p.get("image", ""), "thumb": thumb,
        "description": ko(o.get("description")),
        "recommended": texts(o.get("recommendedTargetList")) or [s for s in ko(o.get("recommendedTargets")).split("\n") if s.strip()],
        "steps_title": ko(o.get("procedureProcessTitle")) or "시술 진행 단계",
        "steps": texts(o.get("procedureSteps")),
        "infos": {k: ko(v) for k, v in infos.items() if ko(v)},
        "cautions": texts(o.get("cautionList")) or [s for s in ko(o.get("cautions")).split("\n") if s.strip()],
        "qna": [{"q": ko(x.get("question")), "a": ko(x.get("answer"))} for x in (o.get("qnaList") or []) if ko(x.get("question"))],
        "youtube": ko(o.get("youtubeUrlByLang")) or (o.get("youtubeUrl") or ""),
        "prices": prices,
        "content_html": content, "detail_images": files, "detail_image_srcs": urls,
        "created_at": o.get("createdAt", "") if isinstance(o.get("createdAt"), str) else "",
    }


def strip_volatile(rec: dict) -> dict:
    """--check 비교용: 이미지 파일 크기 같은 것 빼고."""
    r = dict(rec)
    r.pop("thumb", None); r.pop("detail_images", None); r.pop("content_html", None)
    return r


def main(argv: list[str]) -> int:
    check = "--check" in argv
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
    DATA.mkdir(parents=True, exist_ok=True)
    (CACHE / "html").mkdir(parents=True, exist_ok=True)

    print("목록 받는 중…")
    list_html = fetch(f"{BASE}/clinicPrice")
    (CACHE / "html" / "clinicPrice.html").write_text(list_html, encoding="utf-8")
    cats, prods = parse_list(list_html)
    catnames = {c["name"] for c in cats}
    visible = [p for p in prods if p["category"] in catnames]
    hidden = [p for p in prods if p["category"] not in catnames]
    print(f"카테고리 {len(cats)}개, 상품 {len(prods)}개(탭에 보이는 것 {len(visible)}, 탭 밖 {len(hidden)})")
    if limit:
        visible = visible[:limit]

    slugs = load_slugs()
    used = {r["slug"] for r in slugs.values()}
    for p in visible:
        if p["id"] not in slugs:
            slugs[p["id"]] = {"id": p["id"], "slug": make_slug(ko(p["name"]), used, p["id"]), "name": ko(p["name"])}

    records = []
    for n, p in enumerate(visible, 1):
        pid = p["id"]
        print(f"[{n}/{len(visible)}] {ko(p['name'])[:40]}")
        html = fetch(f"{BASE}/clinicPrice/{pid}")
        (CACHE / "html" / f"{pid}.html").write_text(html, encoding="utf-8")
        d = parse_detail(html, pid)
        records.append(product_record(p, d, slugs[pid]["slug"], write_images=not check))

    out = {
        "source": BASE, "fetched_at": time.strftime("%Y-%m-%d %H:%M"),
        "categories": cats,
        "hidden_categories": sorted({p["category"] for p in hidden}),
        "products": records,
    }
    target = DATA / "products.json"
    if check:
        if not target.exists():
            print("products.json 없음 → 먼저 저장 모드로 실행"); return 1
        old = json.loads(target.read_text(encoding="utf-8"))
        om = {r["id"]: strip_volatile(r) for r in old["products"]}
        changed, new = [], []
        for r in records:
            s = strip_volatile(r)
            if r["id"] not in om:
                new.append(r["name"])
            elif om[r["id"]] != s:
                diff = [k for k in s if s.get(k) != om[r["id"]].get(k)]
                changed.append(f"{r['name']} ({', '.join(diff)})")
        gone = [v["name"] for k, v in om.items() if k not in {r["id"] for r in records}]
        catchg = [c["name"] for c in cats] != [c["name"] for c in old["categories"]]
        for lbl, lst in (("새 상품", new), ("바뀐 상품", changed), ("사라진 상품", gone)):
            if lst:
                print(f"{lbl} {len(lst)}: " + " | ".join(lst[:20]))
        if catchg:
            print("카테고리 순서·이름 바뀜")
        ok = not (new or changed or gone or catchg)
        print("변화 없음" if ok else "바뀜 → 저장 모드로 다시 실행")
        return 0 if ok else 1

    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    save_slugs(slugs)
    kb = sum(f["kb"] for r in records for f in r["detail_images"]) + sum((r["thumb"] or {}).get("kb", 0) for r in records)
    imgs = sum(len(r["detail_images"]) for r in records)
    print(f"저장: {target.relative_to(ROOT)} 상품 {len(records)}개, 상세 이미지 {imgs}장, 이미지 합계 {kb / 1024:.1f}MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
