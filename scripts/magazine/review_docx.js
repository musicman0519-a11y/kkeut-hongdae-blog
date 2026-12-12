// 매거진 원고(md) → 원장 검수용 .docx. 어떤 글을 묶을지는 JSON 설정 파일로 준다(예: drafts/review/2026-11-23-3-10.json).
// 준비: 이 파일과 같은 폴더(또는 상위)에 `npm install docx@9.5.1` (저장소에는 안 올림; scratchpad 에서 node 로 실행해도 됨)
// 실행: node scripts/magazine/review_docx.js <설정.json> "<출력 .docx 경로>"
//   → 그 뒤 zip 의 폴더 엔트리 제거(아래 파이썬 한 줄)와 Word COM PDF 변환으로 확인
//   python -X utf8 -I -c "import zipfile,shutil,sys;p=sys.argv[1];z=zipfile.ZipFile(p);t=p+'.tmp';o=zipfile.ZipFile(t,'w',zipfile.ZIP_DEFLATED);[o.writestr(n,z.read(n)) for n in z.namelist() if not n.endswith('/')];o.close();z.close();shutil.move(t,p)" <docx>
//   PowerShell: $w=New-Object -ComObject Word.Application; $d=$w.Documents.Open(<docx>); $d.ExportAsFixedFormat(<pdf>,17); $d.Close(); $w.Quit()   (LibreOffice·pandoc 없음)
// 설정 JSON:
//   { "title", "subtitle", "intro": [문단...], "asks": [번호 항목...],
//     "review": { "header": [...], "widths": [dxa...], "rows": [[...], ...] },
//     "articles": [ { "slug", "label", "axis" }, ... ],      // drafts/magazine/src/<slug>.md + drafts/blog/<slug>.md
//     "photos": { "rows": [[번호, 장면, 자리], ...] }, "blog": true }
const fs = require("fs");
const path = require("path");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell, WidthType, ShadingType, PageBreak, LevelFormat } = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const [CFG, OUT] = process.argv.slice(2);
if (!CFG || !OUT) { console.error("usage: node review_docx.js <config.json> <out.docx>"); process.exit(2); }
const cfg = JSON.parse(fs.readFileSync(CFG, "utf8"));
const FONT = "Malgun Gothic";
const CAT = { concern: "피부 고민", guide: "시술 가이드", care: "관리 & 홈케어", "first-visit": "처음 방문 가이드", note: "원장 노트" };

function parseMd(file) {
  const md = fs.readFileSync(file, "utf8").replace(/\r\n/g, "\n");
  const m = md.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const meta = {};
  for (const line of m[1].split("\n")) { const i = line.indexOf(":"); if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).trim(); }
  return { meta, body: m[2].trim() };
}

// 인라인: **굵게**, [텍스트](링크) → 텍스트(밑줄), [검수: …] → 노란 배경
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*(.+?)\*\*)|(\[([^\]]+?)\]\(([^)]+?)\))|(\[검수[^\]]*\])/g;
  let last = 0, mm;
  while ((mm = re.exec(text))) {
    if (mm.index > last) out.push(new TextRun({ text: text.slice(last, mm.index), font: FONT, size: 22, ...base }));
    if (mm[2]) out.push(new TextRun({ text: mm[2], font: FONT, size: 22, bold: true, ...base }));
    else if (mm[4]) out.push(new TextRun({ text: mm[4], font: FONT, size: 22, underline: {}, color: "7A3E55", ...base }));
    else if (mm[6]) out.push(new TextRun({ text: mm[6], font: FONT, size: 22, bold: true, highlight: "yellow", ...base }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, size: 22, ...base }));
  return out;
}

function bodyParagraphs(body) {
  const ps = [];
  const blocks = body.split(/\n\s*\n/).map((b) => b.trim()).filter(Boolean);
  for (const b of blocks) {
    if (b.startsWith("## ")) ps.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(b.slice(3), { size: 26, bold: true }) }));
    else if (b.startsWith("### ")) ps.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs(b.slice(4), { size: 23, bold: true }) }));
    else if (/^\*\*Q\./.test(b)) ps.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs(b.replace(/^\*\*(.+?)\*\*$/, "$1"), { size: 23, bold: true }) }));
    else if (b.startsWith("- ")) {
      for (const ln of b.split("\n")) if (ln.startsWith("- ")) ps.push(new Paragraph({ numbering: { reference: "bullets", level: 0 }, children: runs(ln.slice(2).trim()) }));
    } else ps.push(new Paragraph({ spacing: { after: 160, line: 340 }, children: runs(b.replace(/\n/g, " ")) }));
  }
  return ps;
}

function blogParagraphs(md) {
  const ps = [];
  for (const b of md.split(/\n\s*\n/).map((x) => x.trim()).filter(Boolean)) {
    if (b.startsWith("# ")) ps.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(b.slice(2), { size: 26, bold: true }) }));
    else if (b.startsWith("## ")) ps.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs(b.slice(3), { size: 23, bold: true }) }));
    else ps.push(new Paragraph({ spacing: { after: 140, line: 330 }, children: runs(b.replace(/\n/g, " "), { size: 21 }) }));
  }
  return ps;
}

function cell(text, opts = {}) {
  return new TableCell({
    width: { size: opts.w, type: WidthType.DXA },
    shading: opts.head ? { type: ShadingType.CLEAR, fill: "FDEEF3", color: "auto" } : undefined,
    margins: { top: 80, bottom: 80, left: 100, right: 100 },
    children: [new Paragraph({ children: runs(text, { size: 20, bold: !!opts.head }) })],
  });
}
function table(rows, widths) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({ children: r.map((c, j) => cell(c, { w: widths[j], head: i === 0 })) })),
  });
}
const P = (text, o = {}) => new Paragraph({ spacing: { after: o.after ?? 120 }, alignment: o.center ? AlignmentType.CENTER : undefined, children: runs(text, o.run || {}) });
const H1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text, font: FONT, size: 32, bold: true })] });
const BREAK = () => new Paragraph({ children: [new PageBreak()] });

const articles = cfg.articles.map((a) => ({ ...a, ...parseMd(path.join(ROOT, "drafts/magazine/src", a.slug + ".md")) }));
const blogs = cfg.blog ? cfg.articles.map((a) => fs.readFileSync(path.join(ROOT, "drafts/blog", a.slug + ".md"), "utf8").replace(/\r\n/g, "\n")) : [];

const children = [
  new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, children: [new TextRun({ text: cfg.title, font: FONT, size: 40, bold: true })] }),
  P(cfg.subtitle, { center: true, run: { size: 20, color: "555555" } }),
  P(""),
  H1("검수 안내"),
  ...cfg.intro.map((t) => P(t)),
  ...cfg.asks.map((t) => new Paragraph({ numbering: { reference: "nums", level: 0 }, children: runs(t) })),
  P(""),
  H1("원고 목록"),
  table([["번호", "축", "제목", "카테고리", "[검수] 표시"], ...articles.map((a) => [a.label, a.axis, a.meta.title, CAT[a.meta.category] || a.meta.category, String((a.body.match(/\[검수/g) || []).length) + "곳"])], [800, 1200, 4800, 1500, 1300]),
  P(""),
  H1("원장 확인 항목"),
  table([cfg.review.header, ...cfg.review.rows], cfg.review.widths),
  P(""),
];
for (const a of articles) {
  children.push(BREAK(), H1("원고 " + a.label + " " + a.meta.title),
    P("축 " + a.axis + " · 카테고리 " + (CAT[a.meta.category] || a.meta.category) + " · 키워드 " + (a.meta.keywords || "") + " · 검색 제목: " + (a.meta.seotitle || ""), { run: { size: 19, color: "666666" } }),
    P("요약(목록용): " + a.meta.summary, { run: { size: 20, italics: true } }),
    ...bodyParagraphs(a.body));
}
if (cfg.photos) {
  children.push(BREAK(), H1("필요한 사진 (촬영 요청)"),
    P("글 발행에 사진이 꼭 필요하지는 않습니다. 찍어 주시면 글에 넣고, 없으면 글만 먼저 올립니다. 얼굴·전후·시술 부위 결과는 찍지 않습니다. 가로, 밝게, 긴 변 2,000px 이상."),
    table([["번호", "장면", "쓰이는 글·자리"], ...cfg.photos.rows], [2200, 4700, 2700]));
}
if (cfg.blog) {
  children.push(BREAK(), H1("부록 — 네이버 블로그 요약판 (참고용, 검수 대상 아님)"),
    P("홈페이지 원문을 발행한 뒤 1~2일 안에 공식 블로그에 올릴 요약판입니다. 원문과 문장이 다릅니다.", { run: { size: 20, color: "666666" } }));
  blogs.forEach((b, i) => { if (i) children.push(P("")); children.push(...blogParagraphs(b)); });
}

const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 40, bold: true }, paragraph: { spacing: { before: 0, after: 200 }, alignment: AlignmentType.CENTER } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true, color: "181818" }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 26, bold: true, color: "181818" }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 23, bold: true, color: "7A3E55" }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
      { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    ],
  },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1400, right: 1400 } } }, children }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("written", OUT, buf.length, "bytes"); });
