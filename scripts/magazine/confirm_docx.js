const fs=require("fs"),path=require("path");
const {Document,Packer,Paragraph,TextRun,ImageRun,Table,TableRow,TableCell,WidthType,ShadingType,AlignmentType,HeadingLevel}=require("docx");
const D=process.argv[2], OUT=process.argv[3]; const F="Malgun Gothic"; const W=9106;
const img=(n,w,h)=>new ImageRun({type:"jpg",data:fs.readFileSync(path.join(D,n)),transformation:{width:w,height:h}});
const sz=n=>{const b=fs.readFileSync(path.join(D,n));let i=2;while(i<b.length){if(b[i]!==0xFF)break;const m=b[i+1];if(m>=0xC0&&m<=0xC3){return [b.readUInt16BE(i+7),b.readUInt16BE(i+5)];}i+=2+b.readUInt16BE(i+2);}return [4,3];};
const fit=(n,maxW,maxH)=>{const [w,h]=sz(n);const r=Math.min(maxW/w,maxH/h);return img(n,Math.round(w*r),Math.round(h*r));};
const P=(t,o={})=>new Paragraph({spacing:{after:o.after??100,line:300},children:[new TextRun({text:t,font:F,size:o.size||21,bold:o.bold,color:o.color})]});
const H=t=>new Paragraph({spacing:{before:260,after:120},keepNext:true,children:[new TextRun({text:t,font:F,size:26,bold:true,color:"181818"})]});
const cell=(ch,w,fill)=>new TableCell({width:{size:w,type:WidthType.DXA},shading:fill?{type:ShadingType.CLEAR,fill,color:"auto"}:undefined,margins:{top:80,bottom:80,left:100,right:100},children:ch});
const picsRow=(names,hMax)=>new Table({width:{size:W,type:WidthType.DXA},columnWidths:names.map(()=>Math.floor(W/names.length)),rows:[new TableRow({children:names.map(n=>cell([new Paragraph({alignment:AlignmentType.CENTER,children:[fit(n[0],Math.floor(W/names.length)/20*0.95,hMax)]}),new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({text:n[1],font:F,size:17,color:"555555"})]})],Math.floor(W/names.length)))})]});
const ans=(opts)=>new Table({width:{size:W,type:WidthType.DXA},columnWidths:[W],rows:[new TableRow({children:[cell([new Paragraph({spacing:{after:60},children:[new TextRun({text:"답:  "+opts.map(o=>"☐ "+o).join("     "),font:F,size:21})]}),new Paragraph({children:[new TextRun({text:"메모: ",font:F,size:21})]})],W,"FDEEF3")]})]});
const Q=(num,title,why,pics,opts)=>[H(`${num}. ${title}`),P(why,{color:"444444",size:20}),picsRow(pics,190),new Paragraph({spacing:{after:80}}),ans(opts)];

const ch=[
 new Paragraph({alignment:AlignmentType.CENTER,spacing:{after:60},children:[new TextRun({text:"11/28 촬영 사진 — 장비 확인 요청",font:F,size:34,bold:true})]}),
 new Paragraph({alignment:AlignmentType.CENTER,spacing:{after:240},children:[new TextRun({text:"홍대 끗 한의원 · 매거진 사진 설명(alt)에 장비명을 정확히 넣기 위한 확인 · 2026-12-07 · 이경세",font:F,size:19,color:"555555"})]}),
 P("아래 사진 속 장비가 무엇인지 체크해 주시면 됩니다. 1~3번은 사진만으로 확정하기 어려워 여쭙는 것이고, 4번은 이미 확정된 것이라 참고용입니다.",{after:160}),
 ...Q(1,"원장님 레이저 시술 컷 13장 — 아포지 플러스가 맞나요?","남성 모델 턱수염 시술. 메시 케이블·거리 가이드 핀 달린 핸드피스·흰 쿨링 튜브가 보입니다. 본체 모델명은 안 찍혔습니다. (6W9A4178~4196)",[["q1a.jpg","6W9A4193 핸드피스·케이블"],["q1b.jpg","6W9A4184 핸드피스 클로즈업"],["q1c.jpg","6W9A4178 본체 윗부분(흐림)"]],["아포지 플러스","다른 장비: ________"]),
 ...Q(2,"흰 사각 핸드피스 시술 컷 7장 — 슈링크 유니버스인가요, 볼뉴머인가요?","윗면에 작은 화면, 아래 넓은 팁. 얼굴에 흰 마킹 선을 그린 뒤 시술. (6W9A4222~4232)",[["q2a.jpg","6W9A4225"],["q2b.jpg","6W9A4232"]],["슈링크 유니버스","볼뉴머","다른 장비: ________"]),
 ...Q(3,"둥근 흰 헤드에 빨간 링 핸드피스 — LDM 초음파인가요?","직원 시술 컷. 볼에 둥근 헤드를 대고 있습니다. (6W9A4219)",[["q3a.jpg","6W9A4219"]],["LDM","온다","다른 장비: ________"]),
 H("4. 참고 — 이미 확정된 장비(화면·로고로 확인)"),
 picsRow([["r1.jpg","피코플러스(루트로닉) 6W9A3947_1"],["r2.jpg","인모드 BodyFX/MiniFX 6W9A4235"],["r3.jpg","마크뷰 피부진단기 6W9A3968"]],150),
 new Paragraph({spacing:{after:80}}),
 P("사진이 없는 장비: 온다(브로슈어만) · 포텐자(인증 명판만) · 볼뉴머 · 아쿠아필 · 크라이오. 이건 나중에 병원 폰으로 본체만 찍어 주시면 됩니다.",{size:20,color:"444444"}),
 H("5. 같이 여쭙고 싶은 것"),
 P("☐ 사진에 나온 모델 환자(여성 2분, 남성 1분)와 직원분들 — 홈페이지·블로그 게재에 대한 초상권 동의가 있는지."),
 P("☐ 매거진 원고 검수 워드 2권(1~10편, 11~20편)의 노란 [검수] 표시 16곳 답변 — 답이 오면 바로 발행 준비에 들어갑니다."),
];
const doc=new Document({styles:{default:{document:{run:{font:F,size:21}}}},sections:[{properties:{page:{size:{width:11906,height:16838},margin:{top:1200,bottom:1100,left:1400,right:1400}}},children:ch}]});
Packer.toBuffer(doc).then(b=>{fs.writeFileSync(OUT,b);console.log("written",OUT,b.length);});
