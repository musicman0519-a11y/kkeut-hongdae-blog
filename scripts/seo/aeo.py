"""AI 검색(AEO)용 기본 장치: robots.txt(AI 크롤러 명시 허용) · llms.txt(사이트 요약) · 첫 화면·소개·시술 11쪽 JSON-LD.

- JSON-LD 는 각 쪽 <head> 의 공통 블록 바로 앞 `<!-- aeo:ld --> … <!-- /aeo:ld -->` 안에만 쓴다(멱등, 마커 안은 손대지 않음).
- 넣는 사실은 사이트 화면에 이미 적힌 것뿐(상호·주소·전화·진료시간·대표·공식 채널). 가격·학력·전문의 표기·진료과목(피부과 등)은 넣지 않는다.
- llms.txt 는 posts.json·faq.json·각 쪽 title/description 에서 만든다. 글·문항을 발행한 뒤 다시 돌린다.
사용: python -X utf8 -I scripts/seo/aeo.py [--check]
"""
import html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = ROOT / "kkeut_seo_site"
BASE = "https://hongdaekkeutclinic.com"
HEAD_START = '<link rel="stylesheet" href="assets/tailwind.css">'
NAME, DOCTOR, TEL = "홍대 끗 한의원", "강민구", "02-324-8880"
ADDR = "서울특별시 마포구 양화로 162, 4층 401호 (동교동, 좋은사람들빌딩)"
NAVER = "https://map.naver.com/p/entry/place/2063988521"
SAME_AS = ["https://www.kkeutclinic-hongdae.co.kr", "https://www.instagram.com/kkeut_clinic_hongdae",
           "https://www.youtube.com/@kkeutclinic-hongdae", "https://pf.kakao.com/_xgTJnX", NAVER]
HOURS = [(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "10:30", "20:30"), (["Saturday"], "10:00", "20:30"), (["Sunday"], "10:00", "18:00")]
TREATMENTS = [("jemo.html", "레이저 제모"), ("lifting.html", "리프팅"), ("toning.html", "미백·기미·색소 토닝"), ("acne.html", "여드름·모공·흉터"),
              ("skinbooster.html", "스킨부스터"), ("skincare.html", "스킨케어"), ("face-contour.html", "윤곽·쁘띠"), ("antiaging.html", "안티에이징·면역관리"),
              ("antiaging-center.html", "안티에이징센터"), ("scar-center.html", "흉터재생센터"), ("diet.html", "다이어트")]
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai", "PerplexityBot",
           "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "Amazonbot", "meta-externalagent"]
CLINIC_ID, SITE_ID, DOC_ID = f"{BASE}/#clinic", f"{BASE}/#website", f"{BASE}/#doctor"


def meta(file: str) -> tuple[str, str]:
    t = (SITE / file).read_bytes().decode("utf-8")
    title = html.unescape(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', t).group(1))
    return title, desc


def clinic_full() -> dict:
    return {"@type": "MedicalClinic", "@id": CLINIC_ID, "name": NAME, "alternateName": ["끗한의원 홍대점", "KKEUT Clinic Hongdae"], "url": BASE,
            "telephone": TEL, "image": f"{BASE}/assets/og-image.png", "logo": f"{BASE}/assets/logo-mark.svg",
            "address": {"@type": "PostalAddress", "streetAddress": "양화로 162, 4층 401호", "addressLocality": "마포구", "addressRegion": "서울특별시", "addressCountry": "KR"},
            "geo": {"@type": "GeoCoordinates", "latitude": 37.556431, "longitude": 126.9238845}, "hasMap": NAVER,
            "areaServed": ["홍대", "합정", "신촌", "연남", "망원"],
            "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": d, "opens": o, "closes": c} for d, o, c in HOURS],
            "founder": {"@type": "Person", "@id": DOC_ID, "name": DOCTOR, "jobTitle": "한의사 · 대표원장", "worksFor": {"@id": CLINIC_ID}},
            "availableService": [{"@type": "MedicalTherapy", "name": n, "url": f"{BASE}/{f}"} for f, n in TREATMENTS],
            "potentialAction": {"@type": "ReserveAction", "target": f"{BASE}/index.html#booking"}, "sameAs": SAME_AS}


def crumbs(file: str, label: str) -> dict:
    items = [("홈", f"{BASE}/index.html")] + ([("시술 안내", f"{BASE}/treatments.html")] if file not in ("about.html",) else []) + [(label, f"{BASE}/{file}")]
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(items, 1)]}


def graph(file: str) -> dict:
    title, desc = meta(file)
    url = f"{BASE}/{file}"
    ref = {"@type": "MedicalClinic", "@id": CLINIC_ID, "name": NAME, "url": BASE, "telephone": TEL}
    page = {"@type": "MedicalWebPage", "@id": f"{url}#webpage", "url": url, "name": title, "description": desc, "inLanguage": "ko",
            "isPartOf": {"@id": SITE_ID}, "publisher": {"@id": CLINIC_ID}, "audience": {"@type": "MedicalAudience", "audienceType": "Patient"}}
    if file == "index.html":
        g = [clinic_full(), {"@type": "WebSite", "@id": SITE_ID, "name": NAME, "url": BASE, "inLanguage": "ko", "publisher": {"@id": CLINIC_ID}}, page]
    elif file == "about.html":
        g = [clinic_full(), {**page, "@type": "AboutPage"}, crumbs(file, "끗 한의원 소개")]
    else:
        label = dict(TREATMENTS)[file]
        page["about"] = {"@type": "MedicalTherapy", "name": label}
        g = [ref, page, crumbs(file, label)]
    return {"@context": "https://schema.org", "@graph": g}


def apply_ld(file: str, write: bool) -> bool:
    p = SITE / file; raw = p.read_bytes(); nl = "\r\n" if b"\r\n" in raw else "\n"
    t = raw.decode("utf-8").replace("\r\n", "\n")
    block = f'<!-- aeo:ld -->\n<script type="application/ld+json">{json.dumps(graph(file), ensure_ascii=False)}</script>\n<!-- /aeo:ld -->\n'
    if "<!-- aeo:ld -->" in t:
        new = re.sub(r"<!-- aeo:ld -->\n.*?<!-- /aeo:ld -->\n", lambda m: block, t, count=1, flags=re.S)
    else:
        assert t.count(HEAD_START) == 1, file
        new = t.replace(HEAD_START, block + HEAD_START)
    if new == t: return False
    if write: p.write_bytes(new.replace("\n", nl).encode("utf-8"))
    return True


def robots() -> str:
    return ("# 홍대 끗 한의원 — 검색엔진·AI 크롤러 모두 허용. 사이트 요약은 /llms.txt\nUser-agent: *\nAllow: /\n\n# AI 검색·답변 엔진 (명시 허용)\n"
            + "".join(f"User-agent: {b}\n" for b in AI_BOTS) + "Allow: /\n\n# 검색엔진\nUser-agent: Googlebot\nUser-agent: Bingbot\nUser-agent: Yeti\nUser-agent: Daum\nAllow: /\n\n"
            + f"Sitemap: {BASE}/sitemap.xml\n")


def llms() -> str:
    posts = json.loads((ROOT / "data/magazine/posts.json").read_text(encoding="utf-8"))
    faq = json.loads((ROOT / "data/faq/faq.json").read_text(encoding="utf-8"))
    cat = {c["slug"]: c["name"] for c in posts["categories"]}
    L = [f"# {NAME} (KKEUT Korean Medicine Clinic, Hongdae)", "",
         f"> 서울 마포구 홍대입구역 도보 3분의 한의원. 원장이 직접 상담하고 레이저 제모·리프팅·토닝·여드름·스킨부스터 등 피부 시술과 한방 관리를 한자리에서 진행합니다. 평일 20:30까지, 토·일요일 진료.", "",
         "## 기본 정보", f"- 공식 사이트: {BASE}", f"- 주소: {ADDR}", "- 교통: 홍대입구역 도보 3분, 합정역 도보권", f"- 전화: {TEL}",
         f"- 대표원장: {DOCTOR} (한의사)", f"- 온라인 예약: {BASE}/index.html#booking", f"- 네이버 지도·예약: {NAVER}",
         "- 진료권역: 홍대 · 합정 · 신촌 · 연남 · 망원", *[f"- 공식 채널: {u}" for u in SAME_AS[:4]], "",
         "## 진료시간", "- 평일: 10:30 – 20:30", "- 토요일: 10:00 – 20:30", "- 일요일: 10:00 – 18:00", "",
         "## 안내", "- 의료기관 종별은 한의원입니다. 시술 가격은 본사이트 가격표 기준이며 상담 후 안내합니다.", "- 이 사이트의 글은 일반적인 건강 정보이며 진료를 대신하지 않습니다. 결과에는 개인차가 있습니다.", "",
         "## 시술 안내"]
    for f in ["index.html", "about.html", "treatments.html"] + [f for f, _ in TREATMENTS]:
        t, d = meta(f); L.append(f"- [{t}]({BASE}/{f}): {d}")
    n = sum(q["publish"] for q in faq["questions"])
    L += ["", f"## 피부 진료 Q&A ({n}문항)", f"- [피부 Q&A 전체]({BASE}/faq.html): {meta('faq.html')[1]}"]
    L += [f"- [{q['q']}]({BASE}/faq.html#{q['id']}): {q['lead']}" for q in faq["questions"] if q["publish"]]
    L += ["", f"## 끗 매거진 (원장 칼럼 {len(posts['posts'])}편)", f"- [끗 매거진]({BASE}/columns.html): {meta('columns.html')[1]}"]
    L += [f"- [{e['title']}]({BASE}/column-{e['slug']}.html): [{cat.get(e['category'], e['category'])}] {e['summary']}" for e in posts["posts"]]
    return "\n".join(L) + "\n"


def main(argv: list[str]) -> int:
    write = "--check" not in argv; changed = []
    for f in ["index.html", "about.html"] + [f for f, _ in TREATMENTS]:
        if apply_ld(f, write): changed.append(f)
    for name, body in (("robots.txt", robots()), ("llms.txt", llms())):
        p = SITE / name
        if not p.exists() or p.read_bytes() != body.encode("utf-8"):
            changed.append(name)
            if write: p.write_bytes(body.encode("utf-8"))
    print(("바뀜: " if write else "바뀔 파일: ") + (", ".join(changed) or "없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
