#!/usr/bin/env python3
"""Reproducible synthetic VST-301 trial dataset. Entirely invented: not clinical data.
Usage: python generate_vasotonin_v2.py [output_csv]
Requires numpy only. Python standard library CSV for lossless categorical strings.
"""
from __future__ import annotations
import csv, math, sys, hashlib
from pathlib import Path
from datetime import date,timedelta
import numpy as np

SEED=20261123
N=272
rng=np.random.default_rng(SEED)
VISITS=(2,4,8,12)
START=date(2026,2,2)

def bern(p): return int(rng.random()<min(0.99,max(0.0,float(p))))
def norm(mu,sd): return float(rng.normal(mu,sd))
def trunc_normal(mu,sd,lo,hi):
    for _ in range(10000):
        z=norm(mu,sd)
        if lo<=z<=hi:return z
    raise RuntimeError('Truncated normal failed')
def egfr_2021(creatinine,age,sex):
    female=(sex=='Female'); k=.7 if female else .9; alpha=-.241 if female else -.302
    q=creatinine/k
    return 142*min(q,1)**alpha*max(q,1)**(-1.2)*(.9938**age)*(1.012 if female else 1)
def sigmoid(x):return 1/(1+math.exp(-max(-30,min(30,float(x)))))

# Baseline attributes GENERATED BEFORE stratification and treatment assignment.
baselines=[]
for i in range(N):
    site=int(rng.integers(1,13))
    age=int(round(trunc_normal(55,13,22,80)))
    sex=str(rng.choice(['Female','Male'],p=[.49,.51]))
    race=str(rng.choice(['White','Black','Asian','Other'],p=[.65,.18,.10,.07]))
    ethnicity=str(rng.choice(['Not Hispanic or Latino','Hispanic or Latino'],p=[.85,.15]))
    ht=trunc_normal(169 if sex=='Female' else 178,7,151,197)
    bmi=trunc_normal(27.2+0.035*(age-55),3.6,18.5,34.9)
    wt=bmi*(ht/100)**2
    sbp=trunc_normal(150+.11*(age-55)+.18*(bmi-27),5.2,140,159)
    dbp=trunc_normal(93.8+.22*(sbp-150)-.025*(age-55),2.4,90,99)
    hr=trunc_normal(72+.25*(bmi-27),8,50,100)
    smoker=str(rng.choice(['Never','Former','Current'],p=[.56,.29,.15]))
    alcohol=str(rng.choice(['None','Light','Moderate','Heavy'],p=[.23,.41,.31,.05]))
    diabetes=bern(sigmoid(-2.3+.045*(age-55)+.085*(bmi-27)))
    scr=None
    for _ in range(200):
        candidate=trunc_normal((.83 if sex=='Female' else 1.03)+.004*(age-55)+.006*(bmi-27),.15,.53,1.75)
        if egfr_2021(candidate,age,sex)>=45:
            scr=candidate;break
    if scr is None:raise RuntimeError('No eligible renal sample')
    egfr=egfr_2021(scr,age,sex)
    hba1c=trunc_normal(6.5 if diabetes else 5.35,.5 if diabetes else .35,4.4,8.4)
    k=trunc_normal(4.35+.11*(egfr<60),.30,3.4,5.5)
    alt=trunc_normal(25+.25*(bmi-27),9,8,72)
    ast=trunc_normal(22+.18*(bmi-27),7,8,65)
    chol=trunc_normal(193+.45*(age-55),29,115,305)
    ldl=trunc_normal(116+.32*(age-55),24,50,215)
    row=dict(subject_id=f'VST-{i+1:04d}',site_id=f'SITE-{site:02d}',age=age,sex=sex,race=race,ethnicity=ethnicity,
      height_cm=round(ht,1),weight_kg=round(wt,1),bmi=round(wt/(ht/100)**2,2),smoking_status=smoker,
      alcohol_use=alcohol,sbp_baseline=round(sbp,1),dbp_baseline=round(dbp,1),hr_baseline=int(round(hr)),
      egfr_ml_min_1_73m2=round(egfr,1),creatinine_baseline_mg_dl=round(scr,2),potassium_baseline_mmol_l=round(k,2),
      alt_baseline_u_l=round(alt,1),ast_baseline_u_l=round(ast,1),hba1c_pct=round(hba1c,1),
      total_cholesterol_mg_dl=round(chol,1),ldl_cholesterol_mg_dl=round(ldl,1),diabetes=diabetes,
      ckd= int(egfr<60),statin_use=bern(sigmoid(-1.5+.025*(age-55)+.65*diabetes)),
      aspirin_use=bern(.18),nsaid_use=bern(.13),
      randomization_stratum_sbp='high' if sbp>=150 else 'low',
      randomization_stratum_age='old' if age>=60 else 'young')
    baselines.append(row)

# Random arrival sequence; permuted blocks of size 4 within recorded strata. Constrained overall 136:136.
strata={(a,b):[] for a in ('low','high') for b in ('young','old')}
for i,row in enumerate(baselines):strata[(row['randomization_stratum_sbp'],row['randomization_stratum_age'])].append(i)
for _attempt in range(10000):
    assignments={}; order_by_stratum={}
    for key,idxs in strata.items():
        sequence=[]
        for start in range(0,len(idxs),4):
            chunk=[0,0,1,1];rng.shuffle(chunk);sequence.extend(chunk[:min(4,len(idxs)-start)])
        for j,(i,t) in enumerate(zip(idxs,sequence)):
            assignments[i]=t;order_by_stratum[i]=j+1
    if sum(assignments.values())==N//2:break
else:raise RuntimeError('No balanced randomization')
for i,row in enumerate(baselines):
    row['treatment_arm']=assignments[i];row['treatment_label']='Vasotonin 10 mg' if assignments[i] else 'Placebo'
    row['randomization_sequence_in_stratum']=order_by_stratum[i]

# Visit and AE generation. AE flags always derive from event list; discontinuation reasons reconcile with flags.
site_offsets={f'SITE-{s:02d}':norm(0,1.35) for s in range(1,13)}
rows=[]
for i,row in enumerate(baselines):
    t=row['treatment_arm'];age=row['age'];bmi=row['bmi'];sex=row['sex'];egfr=row['egfr_ml_min_1_73m2']
    subj_offset=norm(0,6.2); subject_resid=np.zeros(len(VISITS));e=norm(0,6.4)
    for j in range(len(VISITS)):
        e=(.56*e+norm(0,5.4));subject_resid[j]=e
    # AE event types each share the participant's AE burden, with no contradictory 'any' flag.
    events=[]
    for code,p in [('Dizziness',.045+.035*t),('Hypotension',.025+.035*t),('Hyperkalemia',.015+.025*t+.022*(egfr<60)),('Cough',.027+.012*t),('Headache',.070+.017*t),('Fatigue',.060+.015*t)]:
        if bern(p):events.append(code)
    if bern(.27+.028*t+.002*(age-55)) and not events:events.append('Other')
    serious=bern((.022+.011*t)+.007*(egfr<60))
    if serious and not events:events.append('Other')
    any_ae=int(len(events)>0);ae_count=len(events)+int(any_ae and bern(.14))
    serious=int(serious)
    # Early response is observed before discontinuation mechanism; no hidden latent BP used for selection.
    bsbp=row['sbp_baseline'];bdbp=row['dbp_baseline'];bhr=row['hr_baseline']
    def tr_effect(w):return -5.8*w/(2.5+w)
    placebo_effect=lambda w: -2.4*w/(2+w)
    first_sbp=round(np.clip(150+.52*(bsbp-150)+site_offsets[row['site_id']]+subj_offset*.68 +placebo_effect(2)+t*tr_effect(2)+subject_resid[0],94,184),1)
    # Week-2 attendance is decided before using early response for any later event.
    week2_observed=not bool(bern(sigmoid(-3.75+.24*t)))
    observed_early_sbp=first_sbp if week2_observed else bsbp
    inadequate=max(0,observed_early_sbp-145)
    pr_discontinue=sigmoid(-2.45+.29*t+.055*inadequate+.8*serious+.45*('Dizziness' in events)+.35*('Hypotension' in events))
    treatment_discontinued=bern(pr_discontinue)
    disc_day=int(rng.choice([22,35,49,63,76],p=[.18,.20,.20,.23,.19])) if treatment_discontinued else None
    if treatment_discontinued:
        disc_ae=bool(any_ae and (serious or bern(.23)))
        reason='Adverse event' if disc_ae else ('Lack of efficacy' if (inadequate>5 and bern(.63)) else str(rng.choice(['Participant decision','Other'],p=[.77,.23])))
    else:disc_ae=False;reason='Not discontinued'
    # Follow-up can continue after stopping randomized medication; potential study withdrawal is distinct.
    withdrawal=bern((.035+.12*treatment_discontinued)+.02*serious)
    withdrawal_day=int(rng.choice([40,55,70,79])) if withdrawal else None
    if withdrawal_day is not None and disc_day is not None and withdrawal_day<=disc_day:
        withdrawal_day=min(83,disc_day+4)
    rescue=bern(.07+.10*treatment_discontinued+.035*(first_sbp>154))
    rescue_day=int(rng.choice([39,53,67,78])) if rescue else None
    if rescue_day is not None and disc_day is not None:rescue_day=max(disc_day+2,rescue_day)
    if rescue_day is not None and rescue_day>84:rescue_day=None;rescue=0
    row.update(treatment_discontinued=treatment_discontinued,treatment_discontinuation_day=disc_day,
      treatment_discontinuation_reason=reason,ae_discontinuation=int(disc_ae),
      study_withdrawn=withdrawal,study_withdrawal_day=withdrawal_day,study_withdrawal_reason='Consent withdrawn' if withdrawal else 'Not withdrawn',
      rescue_antihypertensive=rescue,rescue_start_day=rescue_day,
      any_teae=any_ae,teae_count=ae_count,serious_ae=serious,
      dizziness_ae=int('Dizziness' in events),hypotension_ae=int('Hypotension' in events),
      hyperkalemia_ae=int('Hyperkalemia' in events),cough_ae=int('Cough' in events),headache_ae=int('Headache' in events),
      fatigue_ae=int('Fatigue' in events),other_ae=int('Other' in events))
    previous_observed_sbp=bsbp
    for j,w in enumerate(VISITS):
        nominal=w*7
        actual=int(np.clip(nominal+int(rng.integers(-5,6)),1,90))
        post_disc=bool(disc_day is not None and actual>disc_day)
        post_rescue=bool(rescue_day is not None and actual>rescue_day)
        prior_response=max(0,previous_observed_sbp-145)
        p_missing=sigmoid(-3.75+.24*t+.75*post_disc+.29*post_rescue+.045*prior_response+.025*(w-2))
        if withdrawal_day is not None and actual>withdrawal_day:p_missing=1.
        missed=(int(not week2_observed) if w==2 else bern(p_missing))
        # Complete exposure -> standard active drug effect. Discontinuation -> attenuated residual effect.
        efficacy=(tr_effect(w)*t*(.20 if post_disc else 1.0))
        rescue_effect=(-3.9 if post_rescue else 0)
        sbp=np.clip(150+.52*(bsbp-150)+site_offsets[row['site_id']]+.68*subj_offset+placebo_effect(w)+efficacy+rescue_effect+subject_resid[j],94,184)
        dbp=np.clip(93+.47*(bdbp-94)+.20*subj_offset +.35*subject_resid[j]-.95*w/(w+3)+.65*efficacy+.63*rescue_effect+norm(0,4.0),55,110)
        hr=np.clip(bhr+.1*(w-2)+1.2*t*(.2 if post_disc else 1)+norm(0,4.4),48,113)
        if w==2:sbp=first_sbp
        if not missed:previous_observed_sbp=sbp
        row[f'visit_target_day_wk{w}']=nominal
        row[f'visit_day_wk{w}']=None if missed else actual
        row[f'visit_date_wk{w}']=None if missed else (START+timedelta(days=actual)).isoformat()
        row[f'missed_wk{w}']=missed
        row[f'post_discontinuation_wk{w}']=int(post_disc)
        row[f'post_rescue_wk{w}']=int(post_rescue)
        row[f'sbp_wk{w}']=None if missed else round(sbp,1)
        row[f'dbp_wk{w}']=None if missed else round(dbp,1)
        row[f'hr_wk{w}']=None if missed else int(round(hr))
        if post_disc:adh=0.
        else:adh=float(np.clip(rng.beta(12 if t else 14,2.25),.45,1.0))
        row[f'adherence_wk{w}']=None if missed else round(adh,3)
    row['completed_study_followup']=int(not withdrawal)
    row['completed_randomized_treatment']=int(not treatment_discontinued)
    row['sbp_change_wk12']=None if row['sbp_wk12'] is None else round(row['sbp_wk12']-bsbp,1)
    row['dbp_change_wk12']=None if row['dbp_wk12'] is None else round(row['dbp_wk12']-bdbp,1)
    row['hr_change_wk12']=None if row['hr_wk12'] is None else int(row['hr_wk12']-bhr)
    # Crucial: no missing outcome can become a responder/non-responder automatically.
    if row['sbp_wk12'] is None or row['dbp_wk12'] is None:
        row['responder_wk12']=None
        row['sbp_controlled_wk12']=None
        row['dbp_controlled_wk12']=None
    else:
        row['responder_wk12']=int(row['sbp_wk12']<140 and row['dbp_wk12']<90)
        row['sbp_controlled_wk12']=int(row['sbp_wk12']<140)
        row['dbp_controlled_wk12']=int(row['dbp_wk12']<90)
    if row['sbp_wk12'] is None:
        row['creatinine_wk12_mg_dl']=None;row['potassium_wk12_mmol_l']=None;row['alt_wk12_u_l']=None
    else:
        row['creatinine_wk12_mg_dl']=round(float(np.clip(float(row['creatinine_baseline_mg_dl'])+norm(.025*t,.075),.48,2.1)),2)
        row['potassium_wk12_mmol_l']=round(float(np.clip(float(row['potassium_baseline_mmol_l'])+norm(.10*t,.20),3.3,5.8)),2)
        row['alt_wk12_u_l']=round(float(np.clip(float(row['alt_baseline_u_l'])+norm(1.1*t,6),7,100)),1)
    rows.append(row)

# Stable output column order, with explicit empty cells for missing data and safe literal 'None'.
fields=list(rows[0].keys())
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('vasotonin_synthetic_corrected.csv')
out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows([{k:'' if v is None else v for k,v in row.items()} for row in rows])
# Assertions are part of the generator and fail loudly.
assert len(rows)==272 and sum(r['treatment_arm'] for r in rows)==136
assert len({r['subject_id'] for r in rows})==272
assert len({r['creatinine_baseline_mg_dl'] for r in rows})>30
assert all(r['any_teae']>=max(r['serious_ae'],r['dizziness_ae'],r['hypotension_ae'],r['hyperkalemia_ae'],r['cough_ae'],r['headache_ae'],r['fatigue_ae'],r['other_ae']) for r in rows)
assert all((r['ae_discontinuation']==1)==(r['treatment_discontinuation_reason']=='Adverse event') for r in rows)
assert all((r['responder_wk12'] is None)==(r['sbp_wk12'] is None or r['dbp_wk12'] is None) for r in rows)
assert all(r['sbp_wk12'] is None or (r['responder_wk12']==int(r['sbp_wk12']<140 and r['dbp_wk12']<90)) for r in rows)
assert all(r['sbp_wk12'] is None or (r['visit_date_wk12'] is not None) for r in rows)
assert all(r['egfr_ml_min_1_73m2']>=44.95 for r in rows)
sha=hashlib.sha256(out.read_bytes()).hexdigest()
print(f'FILE={out}\nN={len(rows)} COLUMNS={len(fields)} SHA256={sha}')
for t in (0,1):
    a=[r for r in rows if r['treatment_arm']==t]
    print('ARM',t,'N',len(a),'W12 observed',sum(r['sbp_wk12'] is not None for r in a), 'Responder observed',sum(r['responder_wk12'] is not None for r in a),'Treatment discontinued',sum(r['treatment_discontinued'] for r in a),'AEs',sum(r['any_teae'] for r in a))
