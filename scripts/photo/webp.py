# 배정표(drafts/photos/assign-20.csv)대로 사진을 WebP 로 변환해 kkeut_seo_site/assets/magazine/<slug>/ 에 넣는다. 멱등.
# 실행: python -X utf8 -I scripts/photo/webp.py drafts/photos/assign-20.csv [slug ...]
#   source 는 drafts/photos/ 기준 상대 경로. <묶음>/<파일> 에 대해 <묶음>/processed/<파일>(블러본)이 있으면 그것을, 없으면 <묶음>/raw/<파일>을 쓴다.
#   hero  → <slug>-01.webp 16:9 1600×900 (focus "cx,cy" 비율로 크롭 중심) + <slug>-01-m.webp 800×450 + <slug>-01-og.jpg 1200×630
#   body  → 가로 원본 <slug>-NN.webp 4:3 1600×1200 + -m 800×600 / 세로 원본은 4:5 1200×1500 + -m 600×750(focus 기준 크롭)
#   band  → 4:3 800×600 + -m 480×360 (매거진 홈 띠, name 열이 있으면 <name>.webp 로 저장) · square → 1:1 320 (원장 프로필)
#   adjust: bright=1.2 / color=0.9 같은 가벼운 보정(블로그 폰 사진용). EXIF 는 저장 시 넘기지 않아 제거된다.
import csv, sys, pathlib
from PIL import Image, ImageOps, ImageEnhance

ROOT = pathlib.Path(__file__).resolve().parents[2]
PHOTOS = ROOT / "drafts" / "photos"
OUT = ROOT / "kkeut_seo_site" / "assets" / "magazine"
Q = 80

def source_path(rel):
    rel = pathlib.PurePosixPath(rel)
    bundle, rest = rel.parts[0], pathlib.PurePosixPath(*rel.parts[1:])
    p = PHOTOS / bundle / "processed" / rest.name          # 블러본은 파일명만으로 찾는다
    if p.exists():
        return p, True
    return PHOTOS / bundle / "raw" / rest, False

def load(p, adjust):
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    for kv in (adjust or "").split("/"):
        if "=" in kv:
            k, v = kv.split("="); v = float(v)
            im = {"bright": ImageEnhance.Brightness, "color": ImageEnhance.Color, "contrast": ImageEnhance.Contrast}[k](im).enhance(v)
    return im

def crop_ratio(im, rw, rh, focus):
    cx, cy = (float(x) for x in (focus or "0.5,0.5").split(","))
    W, H = im.size
    if W / H > rw / rh:
        h = H; w = int(H * rw / rh)
    else:
        w = W; h = int(W * rh / rw)
    x0 = min(max(int(cx * W - w / 2), 0), W - w); y0 = min(max(int(cy * H - h / 2), 0), H - h)
    return im.crop((x0, y0, x0 + w, y0 + h))

def fit(im, long_edge):
    im = im.copy(); im.thumbnail((long_edge, long_edge), Image.LANCZOS); return im

def save_webp(im, p):
    im.save(p, "WEBP", quality=Q, method=6)
    return p.stat().st_size // 1024

rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
only = set(sys.argv[2:])
done = []
for r in rows:
    slug = r["slug"]
    if only and slug not in only:
        continue
    src, blurred = source_path(r["source"])
    if not src.exists():
        print("MISSING", slug, r["source"]); continue
    d = OUT / slug; d.mkdir(parents=True, exist_ok=True)
    nn = f"{int(r['n']):02d}"; base = d / (r.get("name") or f"{slug}-{nn}")
    im = load(src, r.get("adjust"))
    if r["role"] == "band":
        b = crop_ratio(im, 4, 3, r.get("focus"))
        k1 = save_webp(b.resize((800, 600), Image.LANCZOS), base.with_suffix(".webp"))
        k2 = save_webp(b.resize((480, 360), Image.LANCZOS), pathlib.Path(str(base) + "-m.webp")); extra = ""
    elif r["role"] == "square":
        s = crop_ratio(im, 1, 1, r.get("focus")).resize((320, 320), Image.LANCZOS)
        k1 = save_webp(s, base.with_suffix(".webp")); k2 = 0; extra = ""
    elif r["role"] == "hero":
        hero = crop_ratio(im, 16, 9, r.get("focus"))
        k1 = save_webp(fit(hero, 1600), base.with_suffix(".webp"))
        k2 = save_webp(fit(hero, 800), pathlib.Path(str(base) + "-m.webp"))
        og = crop_ratio(im, 1200, 630, r.get("focus")).resize((1200, 630), Image.LANCZOS)
        og.save(str(base) + "-og.jpg", "JPEG", quality=85, optimize=True)
        k3 = pathlib.Path(str(base) + "-og.jpg").stat().st_size // 1024
        extra = f" og {k3}KB"
    else:  # body: 가로 원본은 4:3 로, 세로 원본은 4:5 로만 살짝 잘라(얼굴·장비가 잘리지 않게) 본문에서는 폭을 줄여 가운데 둔다(site.css .mg-fig--tall)
        W, H = im.size
        if H > W * 1.05:
            body = crop_ratio(im, 4, 5, r.get("focus"))
            k1 = save_webp(fit(body, 1500), base.with_suffix(".webp"))
            k2 = save_webp(fit(body, 750), pathlib.Path(str(base) + "-m.webp")); extra = " 세로 4:5"
        else:
            body = crop_ratio(im, 4, 3, r.get("focus"))
            k1 = save_webp(fit(body, 1600), base.with_suffix(".webp"))
            k2 = save_webp(fit(body, 800), pathlib.Path(str(base) + "-m.webp")); extra = ""
    flag = " (블러본)" if blurred else ""
    warn = "  ! 250KB 초과" if k1 > 250 else ""
    print(f"{slug}-{nn} {r['role']:4} {k1:4}KB m {k2:3}KB{extra}{flag}{warn}")
    done.append((slug, nn))
print("done", len(done), "->", OUT)
