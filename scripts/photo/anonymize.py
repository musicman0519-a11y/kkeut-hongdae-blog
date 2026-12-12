# 사진 비식별 처리: faces.csv 의 blur 영역(비율 좌표)에 타원 블러를 입히고 EXIF 를 제거한다. 멱등.
# 실행: python -X utf8 -I scripts/photo/anonymize.py <raw폴더> <faces.csv> <processed폴더>
#   - action=blur 행마다 x0 y0 x1 y1(0~1, 원본 비율) 영역을 타원 마스크(가장자리 페더)로 블러. 같은 파일에 여러 행 가능.
#   - shape=ellipse(얼굴)|rect(모니터·화면). action=keep 은 처리하지 않고 목록에만 둔다(하류 단계는 processed 에 없으면 raw 를 쓴다).
#   - processed/_check.jpg 에 원본·처리본 나란히 확인 시트를 만든다.
import csv, sys, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageOps

raw, csvp, out = (pathlib.Path(a) for a in sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader(open(csvp, encoding="utf-8")))
by_file = {}
for r in rows:
    by_file.setdefault(r["file"], []).append(r)

def blur_region(im, box, shape="ellipse"):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4:
        return im
    radius = max(12, int(w * 0.08))            # 얼굴 폭의 8%
    feather = max(10, int(min(w, h) * 0.12))
    pad = feather * 2
    bx = (max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))
    region = im.crop(bx).filter(ImageFilter.GaussianBlur(radius))
    mask = Image.new("L", region.size, 0)
    d = ImageDraw.Draw(mask)
    inner = (x0 - bx[0], y0 - bx[1], x1 - bx[0], y1 - bx[1])
    if shape == "rect":
        d.rounded_rectangle(inner, radius=max(8, int(min(w, h) * 0.08)), fill=255)
    else:
        d.ellipse(inner, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(feather))
    im.paste(region, bx, mask)
    return im

pairs = []
done = 0
for fname, rs in by_file.items():
    src = raw / fname
    if not src.exists():
        print("missing", fname); continue
    boxes = [r for r in rs if r["action"] == "blur"]
    if not boxes:
        continue
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    orig = im.copy()
    W, H = im.size
    for r in boxes:
        box = (int(float(r["x0"]) * W), int(float(r["y0"]) * H), int(float(r["x1"]) * W), int(float(r["y1"]) * H))
        im = blur_region(im, box, r.get("shape") or "ellipse")
    im.save(out / fname, "JPEG", quality=92, optimize=True)   # exif 를 넘기지 않으므로 제거됨
    pairs.append((fname, orig, im)); done += 1
    print("blur", fname, len(boxes))

# 확인 시트
if pairs:
    T = 520
    tiles = []
    for fname, a, b in pairs:
        a = a.copy(); b = b.copy(); a.thumbnail((T, T)); b.thumbnail((T, T))
        tile = Image.new("RGB", (a.width + b.width + 10, max(a.height, b.height) + 22), "white")
        tile.paste(a, (0, 22)); tile.paste(b, (a.width + 10, 22))
        ImageDraw.Draw(tile).text((4, 4), fname + "  원본 | 처리", fill="black")
        tiles.append(tile)
    cols = 2
    cw = max(t.width for t in tiles); ch = max(t.height for t in tiles)
    rows_n = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cw + 16), rows_n * (ch + 16)), (240, 240, 240))
    for k, t in enumerate(tiles):
        sheet.paste(t, ((k % cols) * (cw + 16) + 8, (k // cols) * (ch + 16) + 8))
    sheet.save(out / "_check.jpg", quality=80)
    print("check sheet", sheet.size)
print("processed", done, "files ->", out)
