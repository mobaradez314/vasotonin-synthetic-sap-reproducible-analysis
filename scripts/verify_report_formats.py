#!/usr/bin/env python3
"""Verify actual report exports and archival scientific-source identities.
No model fitting, imputation, pooling or simulation. Nonzero exit = rejection.
Usage: python scripts/verify_report_formats.py [--archive path.zip] [--receipt path.json]
"""
import argparse
import hashlib
import html
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import sys
import zipfile

REPORT='VASOTONIN_Clinical_Study_Report'
FIGS=[f'fig{i:02d}_{name}' for i,name in enumerate([
    'disposition','sbp_profiles','dbp_profiles','forest_plot','missingness',
    'mnar_delta','multiplicity','sim_bias','sim_coverage','sim_rejection','ai_workflow'],1)]
NEEDED=['PARTIALLY_QUALIFIED','0.024602','2.030','Firth','HISTORICAL_ONLY',
        'NOT ESTABLISHED','No C31 public release','post hoc','References','Appendices',
        'the sequence cannot be claimed to progress through Gate 3',
        'the result remains supportive because Firth was introduced after SAP freezing',
        'historical simulations do not validate the current pipeline',
        'underlying fit convergence and SAP eligibility are not independently established',
        'does not independently validate Firth convergence',
        'source was modified post-execution','no new fitting was performed for C31',
        'responder is supportive','Gate 4 confirmatory eligibility is not established',
        'the duplicated Markdown','C31 document was assembled','0.0761','231.9',
        'Table 3','Historical register','−10 (improvement)','+10 (worsening)',
        'model-based completed-data variance']
BAD=[r'Three endpoints met multiplicity-[\s→]*controlled confirmatory criteria',
     r'Two endpoints met multiplicity-[\s→]*controlled confirmatory criteria',
     r'bias-reduced,\s*bias-reduced',r'samples\)\)\.ory',
     r'all SAP requirements qualified',r'\bNO Kenward-Roger DF\b',
     r'\bHR not tested\b',r'\b182\.4\b',r'\b0\.0068\b',
     r'−10\s*\(worsening\)',r'\+10\s*\(improvement\)']
HEADINGS=['Introduction and Scientific Rationale','Study Design and Synthetic Dataset',
          'Scientific Knowledge and AI Methodology','Statistical Methods',
          'Data Quality and Descriptive Results','Primary Efficacy Results',
          'Secondary Efficacy and Multiplicity','Missing-Data Sensitivity Analyses',
          'Simulation Study','Safety and Tolerability','Scientific Discussion',
          'Performance and Limitations of the AI-Assisted Scientific Workflow',
          'SAP Deviations and Unresolved Limitations','Conclusions',
          'Reproducibility and Data Availability','References','Appendices']
class Text(HTMLParser):
    def __init__(self): super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)
    def value(self):return html.unescape(' '.join(self.parts))
def sha(b):return hashlib.sha256(b).hexdigest()
def normalize(text):return re.sub(r'\s+',' ',text).casefold()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--archive',type=Path);ap.add_argument('--receipt',type=Path);ap.add_argument('--reports-dir',type=Path)
    args=ap.parse_args();errors=[];evidence={};files={}
    if args.archive:
        with zipfile.ZipFile(args.archive) as z:
            corrupt=z.testzip()
            if corrupt:errors.append('ZIP CRC failure '+corrupt)
            if len(z.namelist())!=len(set(z.namelist())):errors.append('Duplicate ZIP path')
            files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
        evidence['archive_sha256']=sha(args.archive.read_bytes())
        evidence['archive_entries']=len(files)
    else:
        root=args.reports_dir or (Path(__file__).resolve().parents[1]/'reports')
        for n in [f'{REPORT}.{e}' for e in ('md','html','docx','pdf')]+[f'figures/{f}.{e}' for f in FIGS for e in ('pdf','png')]+['C31_scientific_source_manifest.json']:
            p=root/n
            if p.is_file():files['reports/'+n]=p.read_bytes()
    for n in [f'reports/{REPORT}.{e}' for e in ('md','html','docx','pdf')]+[f'reports/figures/{f}.{e}' for f in FIGS for e in ('pdf','png')]:
        if not files.get(n):errors.append('Missing/empty '+n)
    texts={}
    for ext in ('md','html','docx','pdf'):
        n=f'reports/{REPORT}.{ext}'
        if n not in files:continue
        try:
            b=files[n]
            if ext=='md':t=b.decode('utf-8')
            elif ext=='html': parser=Text();parser.feed(b.decode('utf-8'));t=parser.value()
            elif ext=='docx':
                from docx import Document
                import xml.etree.ElementTree as ET
                d=Document(io.BytesIO(b));t=' '.join([p.text for p in d.paragraphs]+[c.text for table in d.tables for row in table.rows for c in row.cells])
                with zipfile.ZipFile(io.BytesIO(b)) as dz:
                    media={x for x in dz.namelist() if x.startswith('word/media/')}
                    docroot=ET.fromstring(dz.read('word/document.xml'))
                    relroot=ET.fromstring(dz.read('word/_rels/document.xml.rels'))
                    ids={x.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed') for x in docroot.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}blip')}
                    rels={x.get('Id'):x.get('Target') for x in relroot}
                    evidence['docx_embedded_figures']=len(media)
                    evidence['docx_figure_references']=len(ids)
                    if len(media)!=11 or len(ids)!=11 or any(i not in rels or 'word/'+(rels[i] or '') not in media for i in ids):errors.append('DOCX figure relationships/media invalid')
            else:
                import pymupdf
                d=pymupdf.open(stream=b,filetype='pdf');t=' '.join(page.get_text() for page in d)
                evidence['pdf_pages']=len(d);evidence['pdf_pages_with_images']=sum(bool(p.get_image_info()) for p in d)  # type: ignore[attr-defined]
                evidence['pdf_embedded_figure_usages']=sum(len(p.get_image_info()) for p in d)  # type: ignore[attr-defined]
                overflow=[(i+1,w[4]) for i,p in enumerate(d)  # type: ignore[arg-type]
                          for w in p.get_text('words') if w[0]<-1 or w[1]<-1 or w[2]>p.rect.width+1 or w[3]>p.rect.height+1]
                evidence['pdf_overflow_words']=overflow[:15]
                if overflow:errors.append('PDF text outside page geometry: '+str(overflow[:5]))
                if evidence['pdf_pages']<20 or evidence['pdf_embedded_figure_usages']<11:errors.append('PDF pages/figure embedding too low')
                evidence['pdf_page_defect_search']={str(i+1):[phrase for phrase in BAD if re.search(phrase,page.get_text(),re.I)] for i,page in enumerate(d) if any(re.search(phrase,page.get_text(),re.I) for phrase in BAD)}
            texts[ext]=t;evidence[ext+'_sha256']=sha(b)
            norm=normalize(t)
            for phrase in NEEDED:
                if normalize(phrase) not in norm:errors.append(f'{ext}: missing {phrase}')
            for pat in BAD:
                if re.search(pat,t,re.I):errors.append(f'{ext}: forbidden {pat}')
            for hd in HEADINGS:
                if normalize(hd) not in norm:errors.append(f'{ext}: missing section {hd}')
        except Exception as ex:errors.append(f'{ext}: extraction failed {type(ex).__name__}: {ex}')
    if 'md' in texts:
        md=texts['md'];evidence['source_md_lines']=len(md.splitlines());evidence['markdown_images']=len(re.findall(r'!\[Figure\s+\d+',md))
        if evidence['source_md_lines']<900 or evidence['markdown_images']<11:errors.append('Markdown incomplete: lines/figures')
        embeds=re.findall(r'!\[Figure\s+(\d+):[^\]]+\]\((figures/[^)]+\.png)\)',md)
        evidence['markdown_figure_numbers']=[int(n) for n,_ in embeds]
        if sorted(evidence['markdown_figure_numbers'])!=list(range(1,12)):
            errors.append('Markdown figure numbering/count mismatch')
        for _,path in embeds:
            if 'reports/'+path not in files:errors.append('Markdown broken figure path: '+path)
        for key in ('0.024602','PARTIALLY_QUALIFIED','responder is supportive'):
            if key.casefold() not in md.casefold():errors.append('Markdown authority missing '+key)
    if 'html' in texts:
        hbytes=files[f'reports/{REPORT}.html'].decode('utf-8')
        srcs=re.findall(r'<img\b[^>]*\bsrc="([^"]+)"',hbytes,re.I)
        evidence['html_image_references']=len(srcs)
        if len(srcs)!=11 or any('reports/'+src not in files for src in srcs):
            errors.append('HTML image count/path resolution failure')
    man='reports/C31_scientific_source_manifest.json'
    if man not in files:errors.append('C31 source manifest absent')
    else:
        try:
            m=json.loads(files[man]);evidence['manifest_sha256']=sha(files[man])
            if m['overall_scientific_qualification']!='PARTIALLY_QUALIFIED':errors.append('Scientific qualification not partial')
            if 'NOT_ESTABLISHED' not in m['responder']['status']:errors.append('Unqualified responder gate asserted')
            for k,s in m['source_identity'].items():
                name=s.get('archive_path',s['path']);b=files.get(name)
                if b is None and not args.archive:
                    # C32 portability: resolve only the manifest's archive-relative
                    # identity within this checkout. Never require a private absolute
                    # historical path. The original SHA256 check below is unchanged.
                    relative=Path(s['archive_path'])
                    if relative.is_absolute():
                        errors.append(f'nonportable archive source {k}: {relative}')
                    else:
                        local=Path(__file__).resolve().parents[1]/relative
                        if local.is_file():b=local.read_bytes()
                if not b:errors.append(f'source absent {k}: {name}')
                elif sha(b)!=s['sha256']:errors.append(f'source hash mismatch {k}: {name}')
            if 'md' in texts and sha(files[f'reports/{REPORT}.md'])!=m['source_identity']['report_markdown']['sha256']:
                errors.append('Authoritative report Markdown hash mismatch')
        except Exception as ex:errors.append(f'C31 manifest parse/verification: {ex}')
    for name in ('fig04_forest_plot','fig07_multiplicity'):
        n=f'reports/figures/{name}.pdf'
        if n in files:
            try:
                import pymupdf
                t=' '.join(p.get_text() for p in pymupdf.open(stream=files[n],filetype='pdf'))
                evidence[name+'_text']=t[:2500]
                if name=='fig07_multiplicity':
                    if 'NOT ESTABLISHED' not in t or '0.024602' not in t:errors.append('Figure 7 gate/number incorrect')
                    if 'p=0.058' in t or 'p=0.037' in t:errors.append('Figure 7 stale numeric hierarchy')
                elif '−3.39' not in t and '-3.39' not in t:errors.append('Figure 4 full-KR estimate missing')
            except Exception as ex:errors.append(f'{name} text extraction failed: {ex}')
    if args.archive:
        inventory_path='acceptance/package_inventory.json'
        if inventory_path not in files:errors.append('Package inventory absent')
        else:
            try:
                inv=json.loads(files[inventory_path])
                expected=set(files)-{inventory_path};declared=set(inv['sha256'])
                if expected!=declared:errors.append('Package inventory set mismatch: missing '+str(sorted(expected-declared))+' extra '+str(sorted(declared-expected)))
                for name,digest in inv['sha256'].items():
                    if name in files and sha(files[name])!=digest:errors.append('Package inventory SHA mismatch '+name)
                evidence['inventory_entries']=len(declared)
            except Exception as ex:errors.append('Package inventory invalid: '+str(ex))
        neg=files.get('acceptance/c30_actual_archive_rejection.json')
        if neg:
            try:
                negative=json.loads(neg)
                if negative['result']!='REJECT' or not {'5','16','26'}.issubset(negative['pdf_page_defect_search']):errors.append('C30 PDF negative control insufficient')
                prior=files.get('historical/C30_immutable_review.zip')
                if not prior or sha(prior)!='e613f6ce6404ec7751a4cf463c481db59088ec25ba7fa92152b6cd31c95338a3':errors.append('Immutable C30 negative control identity mismatch')
            except Exception as ex:errors.append('C30 rejection receipt malformed: '+str(ex))
        else:errors.append('C30 rejection receipt absent')
        duplicate=files.get('reproducibility/VASOTONIN_Clinical_Study_Report_corrected.md')
        if duplicate!=files.get(f'reports/{REPORT}.md'):errors.append('Duplicate Markdown differs from report authority')
        try:
            checkpoint=json.loads(files['acceptance/git_checkpoint.json'])
            if not checkpoint['worktree_clean'] or checkpoint['public_release'] or not re.fullmatch(r'[a-f0-9]{40}',checkpoint['commit']):errors.append('Git checkpoint invalid')
            evidence['git_checkpoint_commit']=checkpoint['commit']
        except Exception as ex:errors.append('Git checkpoint missing/invalid: '+str(ex))
    evidence['errors']=errors;evidence['result']='REJECT' if errors else 'ACCEPT'
    if args.receipt:
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(evidence,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in evidence.items() if k not in ('fig04_forest_plot_text','fig07_multiplicity_text')},indent=2,ensure_ascii=False))
    return bool(errors)
if __name__=='__main__':sys.exit(main())
