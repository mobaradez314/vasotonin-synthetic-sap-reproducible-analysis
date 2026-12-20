import fitz, pathlib, shutil, json, hashlib, csv, sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data/c41work'); out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/mnt/data/c41_final'); out.mkdir(exist_ok=True)
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; font=fitz.Font(fontfile=fontpath)
def spans(p): return [s for b in p.get_text('dict')['blocks'] for l in b.get('lines',[]) for s in l['spans']]
def replace(p, pairs):
 jobs=[]
 for s,t,center in pairs:
  r=fitz.Rect(s['bbox']); p.add_redact_annot(r,fill=False); x,y=s['origin']; size=s['size']; w=font.text_length(t,fontsize=size)
  if center: x=(r.x0+r.x1-w)/2
  assert x>=0 and x+w<=p.rect.width
  jobs.append((x,y,t,size,s['color']))
 p.apply_redactions(images=0,graphics=0,text=0)
 p.insert_font(fontname='DV',fontfile=fontpath)
 for x,y,t,size,c in jobs: p.insert_text((x,y),t,fontsize=size,fontname='DV',color=((c>>16&255)/255,(c>>8&255)/255,(c&255)/255))
def foot(p, old, lines):
 for s in old: p.add_redact_annot(fitz.Rect(s['bbox']),fill=False)
 p.apply_redactions(images=0,graphics=0,text=0);p.insert_font(fontname='DV',fontfile=fontpath)
 x,y=old[0]['origin']; size=16
 for i,t in enumerate(lines):
  assert x+font.text_length(t,fontsize=size)<p.rect.width-20
  p.insert_text((x,y+i*20),t,fontsize=size,fontname='DV')
for f in sorted((root/'final_c40/figures').glob('*')):
 if int(f.name[3:5]) not in [1,2,4,7]: shutil.copyfile(f,out/f.name.replace('_c40',''))
for n in [1,2,4,7]:
 f=next((root/'original_c27/figures').glob(f'fig{n:02}*.pdf')); d=fitz.open(f);p=d[0]; ss=spans(p); pairs=[]
 if n==1:
  pairs=[(s,'Week 12 SBP available:',True) for s in ss if s['text']=='Week-12 SBP observed:']; replace(p,pairs)
  foot(p,[s for s in spans(p) if s['origin'][1]>600],['Week 12 SBP available denotes an observed Week 12 SBP value.','Disposition events are not mutually exclusive. Discontinuation and','rescue overlapped in 4 placebo and 3 Vasotonin participants.','Arrows organise arm summaries, not mutually exclusive attrition','steps. All counts derive from the frozen CSV.'])
 if n==2: replace(p,[(s,s['text'].replace('-5.4','-5.3'),False) for s in ss if '-5.4' in s['text']])
 if n==4:
  replace(p,[(s,{'[-5.36, -1.42]':'[-5.35, -1.43]','[-3.72, -1.30]':'[-3.71, -1.31]'}[s['text']],False) for s in ss if s['text'] in ['[-5.36, -1.42]','[-3.72, -1.30]']])
  # retain original geometry, quantify displacement using exact historical interval and measured vector coordinates
  old=json.loads(next((root/'original_c27/provenance').glob('fig04*plot_values*')).read_text()); new=[[-5.3474423716,-1.430543581],[-5.322794169340347,-1.3329804723700278],[-3.7147231674,-1.3107525]]; records=[]
  for row,ci in zip(old,new):
   a=row['data_args']['ci']; records.append({'historical_ci':a,'authoritative_ci':ci,'endpoint_displacement_pt':[abs(x-y)*20.17 for x,y in zip(a,ci)],'status':'historical vector geometry retained; not exact'})
  (out/'forest_geometry.json').write_text(json.dumps(records,indent=2))
 if n==7:
  mapping={'p=0.00006; gate passed':'p=0.00005; gate passed','Legacy p=0.058; V2 MI-aware p=0.037':'Nominal p=0.0246','p=0.095; no confirmatory progression established':'Nominal p=0.0922; descriptive only'}
  replace(p,[(s,mapping[s['text']],True) for s in ss if s['text'] in mapping]);foot(p,[s for s in spans(p) if s['origin'][1]>590],['The dashed connector denotes planned order, not a passed gate.','Responder confirmatory eligibility is not established; HR remains','descriptive. MAR MI (p=0.0012) is supporting sensitivity analysis,','not a separate confirmatory gate.','Scientific qualification: PARTIALLY_QUALIFIED.'])
 dest=out/f.name.replace('_c27','');d.save(dest,garbage=4,deflate=True);d.close();d=fitz.open(dest);d[0].get_pixmap(dpi=300).save(dest.with_suffix('.png'));d[0].get_pixmap(dpi=100).save('/mnt/data/review'+str(n)+'.png')
