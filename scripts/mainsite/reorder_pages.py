"""시술 11쪽 구조 바꾸기(2026-12-12, 1회성·멱등).

전:  빵부스러기 → 2단 블록(사진 + 분홍 상자 h1·문장 + 시술 상품 상자) → <article> 소개 글 → ts:cards 격자 → mg:related
후:  빵부스러기 → h1 + 분홍 상자 문장 → ts:cards 격자 → <article> 소개 글 → mg:related

h1·문장 줄은 글자 그대로 옮기고, 마커 안은 손대지 않는다. 줄바꿈(LF/CRLF)은 파일별로 보존.
사용: python -X utf8 -I scripts/mainsite/reorder_pages.py [--check]
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "kkeut_seo_site"
HERO = '  <div class="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-10">'
PINK = '      <div class="rounded-lg bg-pinksoft p-7">'


def pages() -> list[str]:
    with (ROOT / "data/mainsite/page-map.csv").open(encoding="utf-8", newline="") as f:
        return list(dict.fromkeys(r["page"] for r in csv.DictReader(f)))


def reorder(lines: list[str]) -> list[str] | None:
    if HERO not in lines:
        return None  # 이미 바뀐 쪽
    hero = lines.index(HERO)
    pink = lines.index(PINK, hero)
    pink_end = lines.index("      </div>", pink)
    intro = [ln for ln in lines[pink + 1:pink_end] if ln.lstrip().startswith(("<h1", "<p"))]
    assert intro and intro[0].lstrip().startswith("<h1"), "분홍 상자에 h1 이 없음"
    art = next(i for i in range(hero, len(lines)) if lines[i].startswith("  <article "))
    art_end = lines.index("  </article>", art)
    assert lines[art_end + 1] == "</div>" and lines[art_end + 2] == "" and lines[art_end + 3] == "<!-- ts:cards -->", "article 뒤 구조가 다름"
    ts_end = lines.index("<!-- /ts:cards -->", art_end)
    assert lines[ts_end + 1] == "<!-- mg:related -->", "ts:cards 뒤에 mg:related 가 없음"
    intro = [ln.strip() for ln in intro]
    if "mt-" not in intro[1]:
        intro[1] = intro[1].replace('<p class="kr ', '<p class="kr mt-3 ', 1)
    top = ['  <div class="mt-6 pb-8 border-b border-black/10">'] + ["    " + ln for ln in intro] + ["  </div>", "</div>", ""]
    grid = lines[art_end + 3:ts_end + 1]
    article = ["", '<div class="max-w-[1240px] mx-auto px-4">'] + lines[art:art_end + 1] + ["</div>", ""]
    return lines[:hero] + top + grid + article + lines[ts_end + 1:]


def main(argv: list[str]) -> int:
    check = "--check" in argv
    for name in pages():
        path = SITE / name
        raw = path.read_bytes()
        nl = b"\r\n" if b"\r\n" in raw else b"\n"
        lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
        new = reorder(lines)
        if new is None:
            print("이미 바뀜:", name)
            continue
        print(("바뀜(저장 안 함): " if check else "저장: ") + name)
        if not check:
            path.write_bytes(nl.decode().join(new).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
