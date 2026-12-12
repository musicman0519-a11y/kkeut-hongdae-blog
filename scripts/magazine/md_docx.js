// 마크다운(제목·문단·글머리·번호·표·**굵게**·[링크](url)) → .docx. 검수 워드와 같은 서체·표 스타일.
// 실행: node scripts/magazine/md_docx.js <out.docx> "<제목>" "<부제>" <a.md> [b.md ...]   (여러 md 는 이어 붙임)
//   그 뒤 review_docx.js 머리글의 zip 폴더 엔트리 제거 + Word COM PDF 변환으로 확인. docx 패키지는 scratchpad 에 npm install.
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell, WidthType, ShadingType, LevelFormat } = require("docx");

const [OUT, TITLE, SUBTITLE, ...FILES] = process.argv.slice(2);
if (!OUT || !FILES.length) { console.error("usage: md_docx.js <out.docx> <title> <subtitle> <md...>"); process.exit(2); }
const FONT = "Malgun Gothic";
const PAGE_W = 11906 - 1400 * 2; // A4 본문 폭(dxa)

function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*(.+?)\*\*)|(\[([^\]]+?)\]\(([^)]+?)\))|(`([^`]+)`)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font: FONT, size: 21, ...base }));
    if (m[2]) out.push(new TextRun({ text: m[2], font: FONT, size: 21, bold: true, ...base }));
    else if (m[4]) out.push(new TextRun({ text: m[4], font: FONT, size: 21, underline: {}, color: "7A3E55", ...base }));
    else if (m[7]) out.push(new TextRun({ text: m[7], font: "Consolas", size: 19, ...base }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), font: FONT, size: 21, ...base }));
  return out;
}
const cell = (text, w, head) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  shading: head ? { type: ShadingType.CLEAR, fill: "FDEEF3", color: "auto" } : undefined,
  margins: { top: 70, bottom: 70, left: 90, right: 90 },
  children: [new Paragraph({ children: runs(text, { size: 19, bold: !!head }) })],
});
function table(rows) {
  const n = Math.max(...rows.map((r) => r.length));
  // 열 폭: 각 열의 최대 글자 수에 비례(최소 1,100dxa)
  const lens = Array.from({ length: n }, (_, j) => Math.max(4, ...rows.map((r) => (r[j] || "").length)));
  const wl = lens.map((l) => Math.pow(l, 0.6)); // 긴 열이 전부 차지하지 않게 완만하게
  const sum = wl.reduce((a, b) => a + b, 0);
  const widths = wl.map((l) => Math.max(1100, Math.round((PAGE_W * l) / sum)));
  const scale = PAGE_W / widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round(x * scale));
  return new Table({
    width: { size: PAGE_W, type: WidthType.DXA }, columnWidths: w,
    rows: rows.map((r, i) => new TableRow({ children: Array.from({ length: n }, (_, j) => cell(r[j] || "", w[j], i === 0)) })),
  });
}
const H = (lvl, text) => new Paragraph({ heading: [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][lvl - 1], children: [new TextRun({ text, font: FONT, size: [30, 25, 22][lvl - 1], bold: true })] });

function convert(md) {
  const out = [];
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  while (i < lines.length) {
    const ln = lines[i];
    if (!ln.trim()) { i++; continue; }
    if (/^#{1,3} /.test(ln)) { const lvl = ln.match(/^#+/)[0].length; out.push(H(lvl, ln.replace(/^#+ /, "").trim())); i++; continue; }
    if (ln.startsWith("|")) {
      const rows = [];
      while (i < lines.length && lines[i].startsWith("|")) {
        const cells = lines[i].trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
        if (!cells.every((c) => /^-+$/.test(c))) rows.push(cells);
        i++;
      }
      out.push(table(rows), new Paragraph({ spacing: { after: 80 } }));
      continue;
    }
    if (/^- /.test(ln)) { out.push(new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 60 }, children: runs(ln.slice(2).trim()) })); i++; continue; }
    if (/^\d+\. /.test(ln)) { out.push(new Paragraph({ numbering: { reference: "nums", level: 0 }, spacing: { after: 60 }, children: runs(ln.replace(/^\d+\. /, "").trim()) })); i++; continue; }
    // 문단(연속 줄 합침)
    const buf = [];
    while (i < lines.length && lines[i].trim() && !/^(#{1,3} |\||- |\d+\. )/.test(lines[i])) buf.push(lines[i].trim()), i++;
    out.push(new Paragraph({ spacing: { after: 140, line: 330 }, children: runs(buf.join(" ")) }));
  }
  return out;
}

const children = [
  new Paragraph({ heading: HeadingLevel.TITLE, alignment: AlignmentType.CENTER, children: [new TextRun({ text: TITLE, font: FONT, size: 38, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text: SUBTITLE || "", font: FONT, size: 20, color: "555555" })] }),
];
for (const f of FILES) children.push(...convert(fs.readFileSync(f, "utf8")));

const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 38, bold: true }, paragraph: { spacing: { before: 0, after: 160 }, alignment: AlignmentType.CENTER } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 30, bold: true, color: "181818" }, paragraph: { spacing: { before: 340, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 25, bold: true, color: "181818" }, paragraph: { spacing: { before: 260, after: 110 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 22, bold: true, color: "7A3E55" }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
  ] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1300, left: 1400, right: 1400 } } }, children }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("written", OUT, buf.length, "bytes"); });
