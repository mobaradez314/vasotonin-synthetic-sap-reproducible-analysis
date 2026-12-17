#!/usr/bin/env python3
"""Render only corrected C31 report Figures 4 and 7 from preserved values.
No data fitting, imputation, simulation, or new scientific inference.
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
R=Path(__file__).resolve().parents[1]
F=R/'reports/figures'
M=json.loads((R/'reports/C31_scientific_source_manifest.json').read_text())
def save(stem):
    plt.savefig(F/(stem+'.png'),dpi=180,bbox_inches='tight',facecolor='white')
    plt.savefig(F/(stem+'.pdf'),bbox_inches='tight',facecolor='white')
    plt.close()
# Figure 4: published preserved estimates, no calculation beyond display.
rows=[('SBP (full-KR MMRM)',-3.388993,-5.347442,-1.430543),
      ('SBP (MAR MI; supporting)',-3.33,-5.32,-1.33),
      ('DBP (full-KR MMRM)',-2.512738,-3.714723,-1.310752)]
fig,ax=plt.subplots(figsize=(10,4.8))
colors=['#145a86','#767d87','#168175']
for i,(label,e,lo,hi) in enumerate(rows):
 y=3-i
 ax.plot([lo,hi],[y,y],lw=3,color=colors[i]);ax.plot(e,y,marker='s',ms=9,color=colors[i]);ax.text(0.15,y,f'{e:.2f} [{lo:.2f}, {hi:.2f}]',va='center',fontsize=10)
ax.axvline(0,color='black',ls=':',lw=1)
ax.set_xlim(-6.1,1.8);ax.set_ylim(0.35,3.65);ax.set_yticks([3,2,1],[r[0] for r in rows]);ax.set_xlabel('Difference, Vasotonin − placebo (mmHg)')
ax.set_title('Week 12 blood-pressure effects — preserved analyses')
ax.text(0.01,-.33,'Responder RD and OR have different units and are not plotted.\nMAR MI convergence is not established; this sensitivity estimate is qualified.',transform=ax.transAxes,fontsize=9,color='#8a3b11')
ax.grid(axis='x',alpha=.2);fig.tight_layout();save('fig04_forest_plot')
# Figure 7: numeric sequence and eligibility are different concepts.
gates=M['numeric_gate_sequence']
fig,ax=plt.subplots(figsize=(11,6.4));ax.set_xlim(0,10);ax.set_ylim(0,5);ax.axis('off')
labels=['1  Primary SBP — full KR','2  Secondary DBP — full KR','3  Dual-target responder — post hoc Firth/MI','4  Heart rate — full KR']
statuses=['CONFIRMATORY ELIGIBLE','CONFIRMATORY ELIGIBLE','SUPPORTIVE / ELIGIBILITY NOT ESTABLISHED','NOT SIGNIFICANT / NO CONFIRMATORY GATE']
for j,(g,lab,status) in enumerate(zip(gates,labels,statuses)):
 y=4.25-j*1.05;color='#167a5b' if j<2 else ('#ad6a10' if j==2 else '#6a737c')
 ax.add_patch(Rectangle((.4,y-.33),9.2,.78,fc='#f6f8fa',ec=color,lw=2,joinstyle='round'))
 ax.text(.65,y+.17,lab,fontsize=13,weight='bold',va='center');ax.text(.65,y-.17,f'p = {g["p"]:.6g}   |   {status}',fontsize=10.8,va='center',color=color)
 if j<3:ax.annotate('',xy=(5,y-.52),xytext=(5,y-.34),arrowprops=dict(arrowstyle='->',color='#5f6a72',lw=1.5))
ax.text(.5,.12,'Numeric p < 0.05 does not establish prespecified responder fit qualification.\nGate 3 is unresolved; HR p is descriptive and cannot be called a downstream confirmatory result.',fontsize=9.5,color='#8a3b11',va='bottom')
ax.set_title('Fixed-sequence numerical results vs scientific eligibility (SAP §8.1)',fontsize=15)
fig.tight_layout();save('fig07_multiplicity')
print('Rendered corrected Figure 4 and Figure 7 PNG/PDF from preserved values')
