from pathlib import Path
import re, subprocess, copy
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
from bs4 import BeautifulSoup
from weasyprint import HTML
p=Path(__file__).resolve().parent
src=(p/'report.md').read_text(); src=re.sub(r'(?m)^(!\[.*?\]\(figures/[^)]+\)) *\n(?=!\[)',r'\1\n\n',src); (p/'layout.md').write_text(src)
def pandoc(*args): subprocess.run(['pandoc','layout.md',*args],cwd=p,check=True)
pandoc('-o','report.docx','--resource-path=.')
d=Document(p/'report.docx'); b=d.element.body
for s in d.sections:
 s.page_width=Inches(8.27); s.page_height=Inches(11.69); s.left_margin=s.right_margin=Inches(.75); s.top_margin=s.bottom_margin=Inches(.75)
for e in list(b):
 if e.tag==qn('w:p'):
  a=Paragraph(e,d); t=a.text
  if re.match(r'^Table \d+:',t) and e.getprevious() is not None and e.getprevious().tag==qn('w:tbl'):
   e.getprevious().addprevious(e); a.paragraph_format.keep_with_next=True
   if t.startswith('Table 16:'):
    tab=e.getnext(); base=copy.deepcopy(b.sectPr); land=copy.deepcopy(base); sz=land.find(qn('w:pgSz')); sz.set(qn('w:w'),'16838'); sz.set(qn('w:h'),'11906'); sz.set(qn('w:orient'),'landscape')
    def boundary(sec):
     x=OxmlElement('w:p'); pp=OxmlElement('w:pPr'); pp.append(sec); x.append(pp); return x
    e.addprevious(boundary(base)); tab.addnext(boundary(land))
  if e.xpath('.//w:drawing'):
   a.paragraph_format.keep_with_next=True; a.paragraph_format.page_break_before=True
   for ext in e.xpath('.//wp:extent'):
    w,h=int(ext.get('cx')),int(ext.get('cy')); f=min(1,6.7*914400/w,8.3*914400/h); ext.set('cx',str(int(w*f))); ext.set('cy',str(int(h*f)))
    for x in e.xpath('.//a:xfrm/a:ext'): x.set('cx',str(int(w*f))); x.set('cy',str(int(h*f)))
  if re.match(r'^Figure \d+:',t): a.paragraph_format.keep_together=True
for t in d.tables:
 for r in t.rows:
  pr=r._tr.get_or_add_trPr(); pr.append(OxmlElement('w:cantSplit'))
  for c in r.cells:
   for a in c.paragraphs: a.paragraph_format.space_after=Pt(3)
 if t.rows: t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
d.save(p/'report.docx')
pandoc('-s','--embed-resources','-o','raw.html','--resource-path=.','--metadata','title=Vasotonin clinical study report')
s=BeautifulSoup((p/'raw.html').read_text(),'html.parser')
for a in list(s.find_all('p')):
 t=a.get_text().strip(); prev=a.find_previous_sibling()
 if re.match(r'^Table \d+:',t) and prev and prev.name=='table':
  a.extract(); prev.insert_before(a); a['class']=['table-title']
  if t.startswith('Table 16:'):
   wrap=s.new_tag('div',attrs={'class':'landscape'}); a.insert_before(wrap); wrap.append(a.extract()); wrap.append(prev.extract())
css='''@page {size:A4; margin:18mm 19mm; @bottom-center {content:counter(page);font-size:9pt}} @page wide {size:A4 landscape;margin:18mm} body{font-family:DejaVu Sans,sans-serif;font-size:10pt;line-height:1.35;max-width:none;margin:0;padding:0;color:#202830} h1,h2,h3{color:#18344a;break-after:avoid} h1{font-size:21pt} h2{font-size:15pt} h3{font-size:12pt} table{width:100%;border-collapse:collapse;font-size:8pt;margin:0 0 10pt;table-layout:auto} th,td{padding:4pt;border-bottom:0.5pt solid #b9c5ce;overflow-wrap:anywhere} th{background:#e7edf2} tr{break-inside:avoid} thead{display:table-header-group} .table-title{break-after:avoid;font-weight:bold;margin-bottom:5pt} figure{break-before:page;break-inside:avoid;margin:0;text-align:center} figure img{max-width:100%;max-height:205mm;object-fit:contain} figcaption{font-size:9pt;margin-top:6pt} .landscape{page:wide;break-before:page;break-after:page} pre,code{overflow-wrap:anywhere;white-space:pre-wrap} a{color:#18344a}'''
style=s.new_tag('style'); style.string=css;s.head.append(style); (p/'report.html').write_text(str(s),encoding='utf-8'); HTML(filename=str(p/'report.html'),encoding='utf-8').write_pdf(p/'report.pdf')
