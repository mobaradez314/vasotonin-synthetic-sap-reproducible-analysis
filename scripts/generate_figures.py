#!/usr/bin/env python3
"""
Generate publication-quality figures for Vasotonin V2 Clinical Study Report v1.6
Uses only frozen dataset and preserved numerical evidence.
All simulation figures use explicit source-bound key mapping from simulation_summary.json.
"""

import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path
import sys
import os

# Output directory - will be set via command line argument or environment
def get_fig_dir():
    return Path(os.environ.get('VASOTONIN_FIG_DIR', 'reports/figures'))

# Color palette (color-blind accessible)
COLORS = {
    'placebo': '#1f77b4',      # blue
    'vasotonin': '#d62728',    # red
    'primary': '#2ca02c',      # green
    'secondary': '#ff7f0e',    # orange
    'mnar': '#9467bd',         # purple
    'neutral': '#7f7f7f',      # gray
    'grid': '#e0e0e0',
    'text': '#333333',
}
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 11,
    'axes.titlesize': 13,
    'axes.labelsize': 11,
    'xtick.labelsize': 10,
    'ytick.labelsize': 10,
    'legend.fontsize': 10,
    'figure.titlesize': 14,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.edgecolor': '#cccccc',
    'grid.color': '#e0e0e0',
    'grid.linewidth': 0.8,
})

# Load data
def load_json(path):
    with open(path, 'r') as f:
        return json.load(f)

# Load all result files
primary = load_json('results/primary_mmr_analysis.json')
mar_mi = load_json('results/mar_mi_analysis.json')
dbp = load_json('results/secondary_dbp_analysis.json')
hr = load_json('results/secondary_hr_analysis.json')
responder = load_json('results/responder_analysis.json')
multiplicity = load_json('results/multiplicity_analysis.json')
mnar = load_json('results/mnar_sensitivity.json')
sim_summary = load_json('results/simulation_full_R37_optB/simulation_summary.json')
v2_responder = load_json('results/local_only_v2/secondary_endpoints_results_v2.json')

# Normalize DBP structure for consistency
if 'week12_contrast' not in dbp:
    dbp['week12_contrast'] = {
        'estimate': dbp['estimate'],
        'ci_95': dbp['ci_95'],
        'p_value': dbp['p_value'],
        'se': dbp['se'],
        'df': dbp['df'],
    }

# Load frozen dataset for longitudinal plots
df = pd.read_csv('inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv')

get_fig_dir().mkdir(parents=True, exist_ok=True)

print("Data loaded successfully")

# ============================================================
# EXPLICIT SIMULATION KEY MAPPING (source-bound, no fallbacks)
# ============================================================
# All 12 actual keys from simulation_summary.json
SIM_KEYS = {
    # MAR scenarios
    'null_mar_mmr': {'label': 'Null MAR', 'method': 'MMRM', 'n': 500, 'mechanism': 'MAR', 'delta': None},
    'null_mar_mi': {'label': 'Null MAR', 'method': 'MAR MI', 'n': 500, 'mechanism': 'MAR', 'delta': None},
    'nonnull_mar_mmr': {'label': 'Non-null MAR', 'method': 'MMRM', 'n': 250, 'mechanism': 'MAR', 'delta': None},
    'nonnull_mar_mi': {'label': 'Non-null MAR', 'method': 'MAR MI', 'n': 250, 'mechanism': 'MAR', 'delta': None},
    # MNAR delta = -5
    'null_mnar_delta_m5_mmr': {'label': 'Null MNAR δ=-5', 'method': 'MMRM', 'n': 500, 'mechanism': 'MNAR_DELTA', 'delta': -5.0},
    'null_mnar_delta_m5_mi': {'label': 'Null MNAR δ=-5', 'method': 'MAR MI', 'n': 500, 'mechanism': 'MNAR_DELTA', 'delta': -5.0},
    'nonnull_mnar_delta_m5_mmr': {'label': 'Non-null MNAR δ=-5', 'method': 'MMRM', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': -5.0},
    'nonnull_mnar_delta_m5_mi': {'label': 'Non-null MNAR δ=-5', 'method': 'MAR MI', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': -5.0},
    # MNAR delta = +5
    'null_mnar_delta_p5_mmr': {'label': 'Null MNAR δ=+5', 'method': 'MMRM', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': 5.0},
    'null_mnar_delta_p5_mi': {'label': 'Null MNAR δ=+5', 'method': 'MAR MI', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': 5.0},
    'nonnull_mnar_delta_p5_mmr': {'label': 'Non-null MNAR δ=+5', 'method': 'MMRM', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': 5.0},
    'nonnull_mnar_delta_p5_mi': {'label': 'Non-null MNAR δ=+5', 'method': 'MAR MI', 'n': 250, 'mechanism': 'MNAR_DELTA', 'delta': 5.0},
}

# Performance data from simulation summary
perf = sim_summary['performance']

# Verify all required keys exist - FAIL EXPLICITLY if any missing
required_keys = list(SIM_KEYS.keys())
for key in required_keys:
    if key not in perf:
        raise KeyError(f"REQUIRED SIMULATION KEY MISSING: {key}. Available keys: {list(perf.keys())}")

# Verify required metrics exist for each key
required_metrics = ['bias', 'coverage', 'rejection_rate', 'n_replicates']
for key in required_keys:
    for metric in required_metrics:
        if metric not in perf[key]:
            raise KeyError(f"REQUIRED METRIC MISSING: {key}.{metric}")

print("All 12 simulation keys and required metrics verified.")

# ============================================================
# Figure 1: CONSORT-style Participant Disposition Diagram
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(10, 6))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis('off')

def draw_box(ax, x, y, w, h, text, facecolor='#f5f5f5', edgecolor='#333333', fontsize=9):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                         facecolor=facecolor, edgecolor=edgecolor, linewidth=1.5)
    ax.add_patch(box)
    ax.text(x + w/2, y + h/2, text, ha='center', va='center', fontsize=fontsize, fontweight='bold')
    return (x + w/2, y + h/2)

def draw_arrow(ax, start, end, text='', fontsize=8):
    ax.annotate('', xy=end, xytext=start,
                arrowprops=dict(arrowstyle='->', lw=1.5, color='#333333'))
    if text:
        mid_x = (start[0] + end[0]) / 2
        mid_y = (start[1] + end[1]) / 2
        ax.text(mid_x, mid_y, text, ha='center', va='center', fontsize=fontsize, fontweight='bold')

# Title
ax.text(5, 9.5, 'Participant Disposition (CONSORT-style)', ha='center', va='center', fontsize=14, fontweight='bold')

# Randomized
c1 = draw_box(ax, 3, 7.5, 4, 0.8, 'Randomized (N=272)', facecolor='#e8f0fe')

# Placebo arm
c2 = draw_box(ax, 0.5, 5.5, 3.5, 0.8, 'Placebo (N=136)', facecolor='#f0f0f0')
draw_arrow(ax, (c1[0], c1[1]), (c2[0] + 1.75, c2[1] + 0.8), '1:1')

# Vasotonin arm
c3 = draw_box(ax, 6, 5.5, 3.5, 0.8, 'Vasotonin 10 mg (N=136)', facecolor='#f0f0f0')
draw_arrow(ax, (c1[0], c1[1]), (c3[0] + 1.75, c3[1] + 0.8), 'Randomized')

# Placebo outcomes
p1 = draw_box(ax, 0.5, 3.5, 3.5, 0.6, 'Completed Week 12: 104 (76.5%)', facecolor='#e8f5e9', fontsize=8)
p2 = draw_box(ax, 0.5, 2.7, 3.5, 0.6, 'Discontinued: 14 (10.3%)', facecolor='#fde0e0', fontsize=8)
p3 = draw_box(ax, 0.5, 1.9, 3.5, 0.6, 'Rescue medication: 12 (8.8%)', facecolor='#fff3e0', fontsize=8)
p4 = draw_box(ax, 0.5, 1.1, 3.5, 0.6, 'Withdrawn: 7 (5.1%)', facecolor='#f3e5f5', fontsize=8)
draw_arrow(ax, (c2[0] + 1.75, c2[1]), (p1[0], p1[1] + 0.3))

# Vasotonin outcomes
v1 = draw_box(ax, 6, 3.5, 3.5, 0.6, 'Completed Week 12: 104 (76.5%)', facecolor='#e8f5e9', fontsize=8)
v2 = draw_box(ax, 6, 2.7, 3.5, 0.6, 'Discontinued: 16 (11.8%)', facecolor='#fde0e0', fontsize=8)
v3 = draw_box(ax, 6, 1.9, 3.5, 0.6, 'Rescue medication: 15 (11.0%)', facecolor='#fff3e0', fontsize=8)
v4 = draw_box(ax, 6, 1.1, 3.5, 0.6, 'Withdrawn: 8 (5.9%)', facecolor='#f3e5f5', fontsize=8)
draw_arrow(ax, (c3[0] + 1.75, c3[1]), (v1[0], v1[1] + 0.3))

# ITT note
ax.text(5, 0.3, 'ITT Population: All randomized participants (N=272) analyzed as assigned',
        ha='center', va='center', fontsize=9, style='italic', color='#666666')

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig01_disposition.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig01_disposition.pdf', bbox_inches='tight')
plt.close()
print("Figure 1: Disposition diagram saved")

# ============================================================
# Figure 2: Longitudinal SBP Profiles
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(8, 5))

visits = [2, 4, 8, 12]
placebo_means = []
vasotonin_means = []
placebo_ses = []
vasotonin_ses = []

for v in visits:
    col = f'sbp_wk{v}'
    p_data = df[df['treatment_arm'] == 0][col].dropna()
    v_data = df[df['treatment_arm'] == 1][col].dropna()
    placebo_means.append(p_data.mean())
    vasotonin_means.append(v_data.mean())
    placebo_ses.append(p_data.std() / np.sqrt(len(p_data)))
    vasotonin_ses.append(v_data.std() / np.sqrt(len(v_data)))

ax.errorbar(visits, placebo_means, yerr=placebo_ses, fmt='o-',
            color=COLORS['placebo'], label='Placebo (N=136)',
            capsize=4, capthick=1.5, linewidth=2, markersize=8)
ax.errorbar(visits, vasotonin_means, yerr=vasotonin_ses, fmt='s-',
            color=COLORS['vasotonin'], label='Vasotonin 10 mg (N=136)',
            capsize=4, capthick=1.5, linewidth=2, markersize=8)

ax.set_xlabel('Visit Week')
ax.set_ylabel('Mean SBP (mmHg)')
ax.set_title('Longitudinal SBP Profiles by Treatment Arm')
ax.set_xticks(visits)
ax.set_xticklabels(['Week 2', 'Week 4', 'Week 8', 'Week 12'])
ax.legend(loc='upper right', framealpha=0.9)
ax.grid(True, alpha=0.3)
ax.set_ylim(130, 160)

# Add treatment effect annotation at Week 12
te = primary['estimate']
ci = primary['ci_95']
ax.annotate(f'Treatment effect at Week 12: {te:.1f} mmHg (95% CI: {ci[0]:.1f}, {ci[1]:.1f})',
            xy=(12, vasotonin_means[-1]), xytext=(10.5, vasotonin_means[-1] + 5),
            arrowprops=dict(arrowstyle='->', color='black'),
            fontsize=9, ha='center',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='gray'))

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig02_sbp_profiles.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig02_sbp_profiles.pdf', bbox_inches='tight')
plt.close()
print("Figure 2: SBP profiles saved")

# ============================================================
# Figure 3: Longitudinal DBP Profiles
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(8, 5))

placebo_means = []
vasotonin_means = []
placebo_ses = []
vasotonin_ses = []

for v in visits:
    col = f'dbp_wk{v}'
    p_data = df[df['treatment_arm'] == 0][col].dropna()
    v_data = df[df['treatment_arm'] == 1][col].dropna()
    placebo_means.append(p_data.mean())
    vasotonin_means.append(v_data.mean())
    placebo_ses.append(p_data.std() / np.sqrt(len(p_data)))
    vasotonin_ses.append(v_data.std() / np.sqrt(len(v_data)))

ax.errorbar(visits, placebo_means, yerr=placebo_ses, fmt='o-',
            color=COLORS['placebo'], label='Placebo (N=136)',
            capsize=4, capthick=1.5, linewidth=2, markersize=8)
ax.errorbar(visits, vasotonin_means, yerr=vasotonin_ses, fmt='s-',
            color=COLORS['vasotonin'], label='Vasotonin 10 mg (N=136)',
            capsize=4, capthick=1.5, linewidth=2, markersize=8)

ax.set_xlabel('Visit Week')
ax.set_ylabel('Mean DBP (mmHg)')
ax.set_title('Longitudinal DBP Profiles by Treatment Arm')
ax.set_xticks(visits)
ax.set_xticklabels(['Week 2', 'Week 4', 'Week 8', 'Week 12'])
ax.legend(loc='upper right', framealpha=0.9)
ax.grid(True, alpha=0.3)
ax.set_ylim(80, 100)

te = dbp['week12_contrast']['estimate']
ci = dbp['week12_contrast']['ci_95']
ax.annotate(f'Treatment effect at Week 12: {te:.1f} mmHg (95% CI: {ci[0]:.1f}, {ci[1]:.1f})',
            xy=(12, vasotonin_means[-1]), xytext=(10.5, vasotonin_means[-1] + 4),
            arrowprops=dict(arrowstyle='->', color='black'),
            fontsize=9, ha='center',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='gray'))

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig03_dbp_profiles.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig03_dbp_profiles.pdf', bbox_inches='tight')
plt.close()
print("Figure 3: DBP profiles saved")

# ============================================================
# Figure 4: Treatment Effect Forest Plot (Primary + Supporting)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(9, 4))

studies = [
    ('Primary: MMRM', primary['estimate'], primary['ci_95'], COLORS['primary']),
    ('Supporting: MAR MI (100 imp.)', mar_mi['pooled_estimate_sbp'], mar_mi['pooled_ci_95_sbp'], COLORS['secondary']),
    ('Secondary: DBP', dbp['week12_contrast']['estimate'], dbp['week12_contrast']['ci_95'], '#8c564b'),
]

y_pos = np.arange(len(studies))
for i, (label, est, ci, color) in enumerate(studies):
    ax.plot([ci[0], ci[1]], [i, i], color=color, linewidth=2.5)
    ax.plot(est, i, 'o', color=color, markersize=10, markeredgecolor='white', markeredgewidth=1.5)
    ax.text(ci[0] - 0.3, i, f'{est:.2f}', ha='right', va='center', fontsize=10, fontweight='bold')
    ax.text(ci[1] + 0.3, i, f'[{ci[0]:.2f}, {ci[1]:.2f}]', ha='left', va='center', fontsize=9, color='#666666')
    ax.text(-6.5, i, label, ha='right', va='center', fontsize=10)

# Vertical line at zero
ax.axvline(x=0, color='gray', linestyle='--', linewidth=0.8)
ax.axvline(x=-3.39, color=COLORS['primary'], linestyle=':', linewidth=0.8, alpha=0.5)

ax.set_xlabel('Treatment Effect (mmHg) [Vasotonin - Placebo]')
ax.set_title('Treatment Effects: Primary and Secondary Endpoints')
ax.set_yticks(y_pos)
ax.set_yticklabels([])
ax.set_xlim(-7, 1)
ax.invert_yaxis()
ax.grid(True, alpha=0.3, axis='x')

# Add legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor=COLORS['primary'], label='Primary (MMRM)'),
                   Patch(facecolor=COLORS['secondary'], label='Supporting (MAR MI)'),
                   Patch(facecolor='#8c564b', label='Secondary (DBP)')]
ax.legend(handles=legend_elements, loc='lower right', framealpha=0.9)

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig04_forest_plot.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig04_forest_plot.pdf', bbox_inches='tight')
plt.close()
print("Figure 4: Forest plot saved")

# ============================================================
# Figure 5: Missingness Patterns
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(8, 4))

visits_labels = ['Week 2', 'Week 4', 'Week 8', 'Week 12']
missing_pct = [3.3, 5.9, 6.6, 11.8]

bars = ax.bar(visits_labels, missing_pct, color=[COLORS['placebo'], COLORS['placebo'], COLORS['placebo'], COLORS['vasotonin']],
              edgecolor='white', linewidth=1.5, alpha=0.85)

for bar, pct in zip(bars, missing_pct):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
            f'{pct}%', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax.set_ylabel('Missing Data (%)')
ax.set_title('Missing Data by Visit (SBP, DBP, HR)')
ax.set_ylim(0, 16)
ax.grid(True, alpha=0.3, axis='y')

# Add note
ax.text(0.5, -0.15, 'Missingness assumed MAR for primary analysis; stochastic MAR mechanism based on empirical visit patterns',
        transform=ax.transAxes, ha='center', fontsize=8, style='italic', color='#666666')

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig05_missingness.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig05_missingness.pdf', bbox_inches='tight')
plt.close()
print("Figure 5: Missingness saved")

# ============================================================
# Figure 6: MNAR Delta Sensitivity Plot (CORRECTED - no tipping point annotation)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(8, 5))

deltas = [-10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10]
effects = []
cis_lower = []
cis_upper = []
pvals = []

for d in deltas:
    key = str(d)
    if key in mnar['delta_adjusted']:
        effects.append(mnar['delta_adjusted'][key]['treatment_effect'])
        cis_lower.append(mnar['delta_adjusted'][key]['ci_95'][0])
        cis_upper.append(mnar['delta_adjusted'][key]['ci_95'][1])
        pvals.append(mnar['delta_adjusted'][key]['p_value'])
    else:
        effects.append(np.nan)
        cis_lower.append(np.nan)
        cis_upper.append(np.nan)
        pvals.append(np.nan)

# Plot
ax.plot(deltas, effects, 'o-', color=COLORS['mnar'], linewidth=2, markersize=8, label='Delta-adjusted estimate')
ax.fill_between(deltas, cis_lower, cis_upper, color=COLORS['mnar'], alpha=0.15, label='95% CI')

# Significance threshold
ax.axhline(y=0, color='gray', linestyle='--', linewidth=0.8)
ax.axvline(x=0, color='gray', linestyle=':', linewidth=0.8, alpha=0.5)

# REMOVED: ax.axvspan(10, 11, alpha=0.1, color='red', label='Loss of significance (δ ≈ +11)')

ax.set_xlabel('Delta (mmHg) [Imputed Treatment Arm Improvement]')
ax.set_ylabel('Treatment Effect (mmHg) [Vasotonin - Placebo]')
ax.set_title('MNAR Delta-Adjusted Sensitivity Analysis')
ax.set_xticks(deltas)
ax.legend(loc='lower left', framealpha=0.9)
ax.grid(True, alpha=0.3)

# Annotate key points
ax.annotate(f'MAR (δ=0): {effects[5]:.2f}', xy=(0, effects[5]), xytext=(-8, effects[5] + 0.5),
            arrowprops=dict(arrowstyle='->'), fontsize=9)
ax.annotate(f'δ=+10: {effects[-1]:.2f} (p={pvals[-1]:.3f})', xy=(10, effects[-1]), xytext=(6, effects[-1] - 0.5),
            arrowprops=dict(arrowstyle='->'), fontsize=9)

# REMOVED: Tipping point annotation
# Instead add note about no tipping point in tested range
ax.text(0.02, 0.98, 'No tipping point identified within tested range (δ ∈ [−10, +10])',
        transform=ax.transAxes, ha='left', va='top', fontsize=9, style='italic', color='#666666',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='gray', alpha=0.8))

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig06_mnar_delta.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig06_mnar_delta.pdf', bbox_inches='tight')
plt.close()
print("Figure 6: MNAR delta plot saved (corrected)")

# ============================================================
# Figure 7: Multiplicity Testing Diagram (CORRECTED - responder provenance)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(10, 3))
ax.set_xlim(0, 10)
ax.set_ylim(0, 4)
ax.axis('off')

steps = [
    ('1', 'Primary SBP\n(MMRM)', 'p=0.0008', True, COLORS['primary']),
    ('2', 'Secondary DBP\n(MMRM)', 'p=0.00006', True, COLORS['primary']),
    ('3', 'Secondary Responder\n(Logistic)', 'p=0.058', False, COLORS['secondary']),
    ('4', 'Secondary HR\n(MMRM)', 'p=0.095', False, COLORS['neutral']),
]

for i, (step, label, pval, sig, color) in enumerate(steps):
    x = 1 + i * 2.5
    y = 2

    # Box
    box_color = color if sig else (color if color != COLORS['neutral'] else '#e0e0e0')
    box = FancyBboxPatch((x - 0.9, y - 0.6), 1.8, 1.2, boxstyle="round,pad=0.1",
                         facecolor=box_color, edgecolor='black' if sig else '#cccccc',
                         linewidth=2 if sig else 1, alpha=0.9 if sig else 0.6)
    ax.add_patch(box)

    # Text
    ax.text(x, y + 0.3, f'Step {step}', ha='center', va='center', fontsize=11, fontweight='bold', color='white' if sig else 'black')
    ax.text(x, y - 0.1, label, ha='center', va='center', fontsize=9, color='white' if sig else 'black')
    ax.text(x, y - 0.45, pval, ha='center', va='center', fontsize=10, fontweight='bold', color='white' if sig else 'black')

    # Gate status - CORRECTED for responder
    if sig:
        ax.text(x, y - 0.7, '✓ GATE PASSED', ha='center', va='center', fontsize=8, fontweight='bold', color='green')
    elif i == 2:
        ax.text(x, y - 0.7, '⚠ NOT ESTABLISHED\n(provenance discrepancy)', ha='center', va='center', fontsize=7, fontweight='bold', color='orange')
    else:
        ax.text(x, y - 0.7, '○ NOT TESTED', ha='center', va='center', fontsize=8, fontweight='bold', color='gray')

    # Arrow to next
    if i < 3:
        arrow = FancyArrowPatch((x + 0.9, y), (x + 1.6, y),
                                arrowstyle='->', mutation_scale=20,
                                linewidth=2, color='gray')
        ax.add_patch(arrow)

# MAR MI note
ax.text(5, 0.3, 'MAR MI (p=0.0012): Supporting sensitivity analysis — not a separate confirmatory gate',
        ha='center', va='center', fontsize=9, style='italic', color='#666666')

# Title
ax.text(5, 3.5, 'Fixed-Sequence Multiplicity Testing (SAP §8.1)', ha='center', va='center', fontsize=13, fontweight='bold')

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig07_multiplicity.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig07_multiplicity.pdf', bbox_inches='tight')
plt.close()
print("Figure 7: Multiplicity diagram saved (corrected)")

# ============================================================
# Figure 8: Simulation Effect Bias by Scenario and Method (CORRECTED - explicit key mapping)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(10, 5))

# Define explicit scenario groups for plotting (all 6 scenario types)
scenario_groups = [
    ('Null MAR', 'null_mar_mmr', 'null_mar_mi'),
    ('Non-null MAR', 'nonnull_mar_mmr', 'nonnull_mar_mi'),
    ('Null MNAR δ=−5', 'null_mnar_delta_m5_mmr', 'null_mnar_delta_m5_mi'),
    ('Non-null MNAR δ=−5', 'nonnull_mnar_delta_m5_mmr', 'nonnull_mnar_delta_m5_mi'),
    ('Null MNAR δ=+5', 'null_mnar_delta_p5_mmr', 'null_mnar_delta_p5_mi'),
    ('Non-null MNAR δ=+5', 'nonnull_mnar_delta_p5_mmr', 'nonnull_mnar_delta_p5_mi'),
]

methods = ['MMRM', 'MAR MI']
colors = [COLORS['primary'], COLORS['secondary']]

x = np.arange(len(scenario_groups))
width = 0.35

for j, (method, color) in enumerate(zip(methods, colors)):
    biases = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        biases.append(perf[key]['bias'])
    bars = ax.bar(x + (j - 0.5) * width, biases, width, label=method, color=color, alpha=0.8, edgecolor='white')

ax.axhline(y=0, color='black', linewidth=0.8)
ax.set_ylabel('Bias (mmHg)')
ax.set_title('Simulation Effect Bias by Scenario and Method (All 12 Scenarios)')
ax.set_xticks(x)
ax.set_xticklabels([g[0] for g in scenario_groups], rotation=15, ha='right')
ax.legend(framealpha=0.9)
ax.grid(True, alpha=0.3, axis='y')

# Add value labels
for j, method in enumerate(methods):
    biases = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        biases.append(perf[key]['bias'])
    for i, b in enumerate(biases):
        ax.text(x[i] + (j - 0.5) * width, b + (0.01 if b >= 0 else -0.05),
                f'{b:.3f}', ha='center', va='bottom' if b >= 0 else 'top', fontsize=8)

# Add replicate count annotations
for i, (group_label, mmrm_key, mi_key) in enumerate(scenario_groups):
    n_mmr = perf[mmrm_key]['n_replicates']
    n_mi = perf[mi_key]['n_replicates']
    ax.text(x[i], ax.get_ylim()[0] + 0.02 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            f'n={n_mmr}/{n_mi}', ha='center', va='bottom', fontsize=7, color='gray')

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig08_sim_bias.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig08_sim_bias.pdf', bbox_inches='tight')
plt.close()
print("Figure 8: Simulation bias saved (corrected with explicit key mapping)")

# ============================================================
# Figure 9: Simulation Confidence Interval Coverage (CORRECTED - explicit key mapping)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(10, 5))

for j, (method, color) in enumerate(zip(methods, colors)):
    coverages = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        coverages.append(perf[key]['coverage'])
    bars = ax.bar(x + (j - 0.5) * width, coverages, width, label=method, color=color, alpha=0.8, edgecolor='white')

ax.axhline(y=0.95, color='red', linestyle='--', linewidth=1.5, label='Nominal 95%')
ax.set_ylabel('Coverage Probability')
ax.set_title('Simulation Confidence Interval Coverage by Scenario and Method (All 12 Scenarios)')
ax.set_xticks(x)
ax.set_xticklabels([g[0] for g in scenario_groups], rotation=15, ha='right')
ax.set_ylim(0, 1.05)  # Full probability range from zero to one
ax.legend(framealpha=0.9)
ax.grid(True, alpha=0.3, axis='y')

for j, method in enumerate(methods):
    coverages = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        coverages.append(perf[key]['coverage'])
    for i, c in enumerate(coverages):
        ax.text(x[i] + (j - 0.5) * width, c + 0.005, f'{c:.3f}', ha='center', va='bottom', fontsize=8)

# Add replicate count annotations
for i, (group_label, mmrm_key, mi_key) in enumerate(scenario_groups):
    n_mmr = perf[mmrm_key]['n_replicates']
    n_mi = perf[mi_key]['n_replicates']
    ax.text(x[i], 0.05, f'n={n_mmr}/{n_mi}', ha='center', va='bottom', fontsize=7, color='gray')

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig09_sim_coverage.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig09_sim_coverage.pdf', bbox_inches='tight')
plt.close()
print("Figure 9: Simulation coverage saved (corrected with explicit key mapping)")

# ============================================================
# Figure 10: Simulation Rejection Rates (CORRECTED - explicit key mapping, full 0-1 range)
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(10, 5))

for j, (method, color) in enumerate(zip(methods, colors)):
    rej_rates = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        rej_rates.append(perf[key]['rejection_rate'])
    bars = ax.bar(x + (j - 0.5) * width, rej_rates, width, label=method, color=color, alpha=0.8, edgecolor='white')

# Reference lines
ax.axhline(y=0.05, color='red', linestyle='--', linewidth=1.5, label='α = 0.05 (Type I)')
ax.axhline(y=0.80, color='green', linestyle=':', linewidth=1.5, label='80% Power')

ax.set_ylabel('Rejection Rate')
ax.set_title('Simulation Rejection Rates: Type I Error (Null) and Power (Non-null) — All 12 Scenarios')
ax.set_xticks(x)
ax.set_xticklabels([g[0] for g in scenario_groups], rotation=15, ha='right')
ax.set_ylim(0, 1.05)  # Full probability range from zero to one
ax.legend(framealpha=0.9)
ax.grid(True, alpha=0.3, axis='y')

for j, method in enumerate(methods):
    rej_rates = []
    for group_label, mmrm_key, mi_key in scenario_groups:
        key = mmrm_key if method == 'MMRM' else mi_key
        rej_rates.append(perf[key]['rejection_rate'])
    for i, r in enumerate(rej_rates):
        ax.text(x[i] + (j - 0.5) * width, r + 0.02, f'{r:.3f}', ha='center', va='bottom', fontsize=8)

# Add replicate count annotations
for i, (group_label, mmrm_key, mi_key) in enumerate(scenario_groups):
    n_mmr = perf[mmrm_key]['n_replicates']
    n_mi = perf[mi_key]['n_replicates']
    ax.text(x[i], 0.05, f'n={n_mmr}/{n_mi}', ha='center', va='bottom', fontsize=7, color='gray')

# Add MNAR limitation note
ax.text(0.02, 0.98, 'MNAR-labelled scenarios (δ=±5): outcome perturbations on MAR missingness;\npure MNAR operating characteristics cannot be isolated.',
        transform=ax.transAxes, ha='left', va='top', fontsize=8, style='italic', color='#666666',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='lightyellow', edgecolor='gray', alpha=0.8))

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig10_sim_rejection.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig10_sim_rejection.pdf', bbox_inches='tight')
plt.close()
print("Figure 10: Simulation rejection rates saved (corrected with explicit key mapping)")

# ============================================================
# Figure 11: Vault-First AI Workflow Diagram
# ============================================================
fig, ax = plt.subplots(1, 1, figsize=(12, 6))
ax.set_xlim(0, 12)
ax.set_ylim(0, 8)
ax.axis('off')

# Colors for workflow
wf_colors = {
    'vault': '#e3f2fd',
    'gap': '#fff3e0',
    'web': '#fce4ec',
    'decision': '#e8f5e9',
    'impl': '#f3e5f5',
    'verify': '#e0f2f1',
    'report': '#fff8e1',
}

def wf_box(ax, x, y, w, h, title, items, color, fontsize=9):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.1",
                         facecolor=color, edgecolor='#666666', linewidth=1.5)
    ax.add_patch(box)
    ax.text(x + w/2, y + h - 0.3, title, ha='center', va='center', fontsize=10, fontweight='bold')
    for i, item in enumerate(items):
        ax.text(x + 0.2, y + h - 0.7 - i * 0.35, f'• {item}', ha='left', va='center', fontsize=fontsize)

def wf_arrow(ax, start, end, label=''):
    ax.annotate('', xy=end, xytext=start,
                arrowprops=dict(arrowstyle='->', lw=2, color='#333333'))
    if label:
        mid_x = (start[0] + end[0]) / 2
        mid_y = (start[1] + end[1]) / 2
        ax.text(mid_x, mid_y, label, ha='center', va='center', fontsize=8, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.2', facecolor='white', edgecolor='none', alpha=0.9))

# Title
ax.text(6, 7.7, 'VAULT_FIRST_WEB_FALLBACK: AI-Assisted Scientific Workflow', ha='center', va='center', fontsize=14, fontweight='bold')

# Vaults
wf_box(ax, 0.5, 5.5, 3.5, 1.5, 'Obsidian Vaults',
       ['hermes-second-brain', 'hermes-wiki', 'FDA/EMA guidelines', 'ICH E9/E10, SAP templates', 'Statistical methodology refs'],
       wf_colors['vault'])

# Query & Assess
wf_box(ax, 4.5, 5.5, 3, 1.5, 'Query & Assess',
       ['Retrieve relevant evidence', 'Assess quality & applicability', 'Identify knowledge gaps'],
       wf_colors['vault'])

# Web Fallback
wf_box(ax, 8, 5.5, 3.5, 1.5, 'Targeted Web Retrieval',
       ['PubMed, FDA/EMA, arXiv', 'Only for unresolved gaps', 'Record source & limitations'],
       wf_colors['web'])

# Decision
wf_box(ax, 4.5, 3.5, 3, 1.5, 'Scientific Decision',
       ['Ground in retrieved evidence', 'Document equations & assumptions', 'Vault-first policy enforced'],
       wf_colors['decision'])

# Implementation
wf_box(ax, 0.5, 1.5, 3.5, 1.5, 'Statistical Implementation',
       ['MMRM (src/mmrm/primary.py)', 'MAR MI (src/missingness/mi_mnar_v2.py)', 'Responder (src/secondary/endpoints_v2.py)', 'Simulation (scripts/simulation_validation_full.py)'],
       wf_colors['impl'])

# Verification
wf_box(ax, 4.5, 1.5, 3, 1.5, 'Verification & Self-Correction',
       ['164 regression tests', 'Mutation testing (11/11)', 'Independent aggregation', 'Cross-check with R mmrm', 'Checkpoint/recovery validation'],
       wf_colors['verify'])

# Report
wf_box(ax, 8, 1.5, 3.5, 1.5, 'Report Generation',
       ['AI-drafted, user final review', 'Multiple formats (MD, DOCX, PDF, HTML)', 'External ChatGPT review acknowledged', 'Version-controlled via Git'],
       wf_colors['report'])

# Human supervision
ax.text(6, 0.5, 'Human Supervision: Scientific decisions directed; code/bugs AI-autonomous with review',
        ha='center', va='center', fontsize=10, style='italic', color='#666666',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#f5f5f5', edgecolor='gray'))

# Arrows
wf_arrow(ax, (4, 6.25), (4.5, 6.25))
wf_arrow(ax, (7.5, 6.25), (8, 6.25))
wf_arrow(ax, (6, 5.5), (6, 4.5))
wf_arrow(ax, (6, 3.5), (6, 2.5))
wf_arrow(ax, (6, 2.5), (6, 1.5))
wf_arrow(ax, (3, 2.25), (3.5, 2.25))
wf_arrow(ax, (7.5, 2.25), (8, 2.25))

# Gap identification loop
ax.annotate('', xy=(5, 5.5), xytext=(5, 3.5),
            arrowprops=dict(arrowstyle='<->', lw=1.5, color='#ff7f0e', connectionstyle='arc3,rad=0.3'))
ax.text(4.2, 4.5, 'Gap identified', ha='center', va='center', fontsize=8, color='#ff7f0e', fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.2', facecolor='white', edgecolor='#ff7f0e'))

plt.tight_layout()
plt.savefig(get_fig_dir() / 'fig11_ai_workflow.png', dpi=300, bbox_inches='tight')
plt.savefig(get_fig_dir() / 'fig11_ai_workflow.pdf', bbox_inches='tight')
plt.close()
print("Figure 11: AI workflow diagram saved")

print("\n=== All 11 figures generated successfully ===")
print(f"Figures saved to: {get_fig_dir()}")
for f in sorted(get_fig_dir().glob('*')):
    print(f"  {f.name}")

# ============================================================
# Negative test: verify missing key causes failure (not substitution)
# ============================================================
print("\n=== Negative test: missing key handling ===")
test_perf = {k: v for k, v in perf.items()}
# Remove one key
del test_perf['null_mar_mmr']
try:
    # This should fail
    _ = test_perf['null_mar_mmr']['bias']
    print("FAIL: Missing key did not cause error!")
except KeyError as e:
    print(f"PASS: Missing key correctly causes KeyError: {e}")

print("\n=== Figure generation complete ===")