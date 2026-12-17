#!/usr/bin/env python3
"""
Update simulation queue items with historical evidence audit findings.
Does NOT mark any as VERIFIED - only documents what the historical evidence
can and cannot support per SAP §11.
"""

import json
from datetime import datetime, timezone

with open('/home/mobaradez/vasotonin-analysis/audit/work_queue.json') as f:
    queue = json.load(f)

# Historical evidence paths
HIST_FULL = "file:results/simulation/simulation_qualification_full.json (SHA256: b746333b70767821331dc32482a6f411f25d54733459cbb2aea21ab19e542dab)"
HIST_FAST = "file:results/simulation/simulation_qualification_fast.json (SHA256: 2af2cd8777a830c15de3cb13c22676b683b1998a235a4ae9a84ba0603afb556a)"
SRC_SCRIPT = "source:scripts/simulation_validation_full.py (SHA256: 477b6333d3de41809d8b9a7304b2790e01c1d2fa2ff14a86ad58ab2011fa72fc, commit 54e482b)"
SAP_S11 = "source:inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx:Section 11"

# Audit findings summary
AUDIT_NOTE = (
    "HISTORICAL SIMULATION EVIDENCE AUDIT (2026-12-08): "
    "2,500 replicates executed (1000 Type I + 1000 Coverage + 500 Power) at commit 54e482b. "
    "CRITICAL DEFECTS: (1) Treatment effect applied at last OBSERVED visit (y[-1]) not Week 12 "
    "for 32 subjects missing Week 12 (15 active-arm). Zero-effect simulations (Type I, Coverage) "
    "unaffected by defect since 0+0=0; non-zero-effect (Power) BIASED. "
    "(2) NO MNAR scenarios simulated (SAP §11 requires MAR AND MNAR). "
    "(3) Power evaluated at observed effect (-3.39) not design alternative (-6.0). "
    "(4) Effect bias NOT reported (SAP §11 requires it). "
    "(5) No replicate-level data preserved - cannot recompute bias or extended statistics. "
    "CONVERGENCE: 100% observed but only under single MAR-like missingness pattern. "
    "EVIDENCE RETAINED: Type I error=0.049, Coverage=0.949, Convergence=1.0 under observed MAR-like mechanism. "
    "EVIDENCE INVALID FOR SAP: MNAR conditions, effect bias, power at design alternative, "
    "treatment-policy estimand at Week 12 for missing subjects."
)

# Updates for each simulation queue item
updates = {
    'SIM-01': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical evidence: 1000 Type I error replicates (seeds 10000-10999), empirical α=0.049 "
            "within [0.04,0.06]. DEFECT: No MNAR scenarios (SAP §11 requires MAR AND MNAR). "
            "Zero-effect simulation so treatment-effect placement defect does not bias rejection rate. "
            "Only evaluates single observed MAR-like missingness pattern. "
            "Replicate-level data NOT preserved - cannot extend analysis. "
            "REQ-SIM-01 requires ≥2000 combined replicates under MAR AND MNAR - NOT SATISFIED."
        ),
        'next_action': 'Require new simulation with corrected treatment-effect placement, MNAR scenarios, and replicate-level persistence'
    },
    'SIM-02': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical evidence: 1000 Coverage replicates (seeds 20000-20999), empirical coverage=0.949 "
            "within [0.93,0.97]. DEFECT: No MNAR scenarios. Zero-effect simulation so placement defect "
            "does not bias coverage. Single MAR-like missingness pattern only. "
            "Replicate-level data NOT preserved. "
            "REQ-SIM-02 requires ≥2000 combined replicates under MAR AND MNAR - NOT SATISFIED."
        ),
        'next_action': 'Require new simulation with MNAR scenarios and replicate-level persistence'
    },
    'SIM-03': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical evidence: 500 Power replicates (seeds 30000-30499), power=0.96 at true_effect=-3.39. "
            "CRITICAL DEFECT: Treatment effect applied at LAST OBSERVED VISIT (y[-1]) not Week 12 "
            "for 15 active-arm subjects missing Week 12. This BIASES the treatment effect estimate. "
            "Power evaluated at OBSERVED effect (-3.39) not DESIGN ALTERNATIVE (-6.0 per SAP §11). "
            "Effect bias NOT reported (SAP §11 requires it). No MNAR scenarios. "
            "Replicate-level data NOT preserved - cannot compute bias post-hoc. "
            "REQ-SIM-03 requires power at true effect + effect bias under MAR AND MNAR - NOT SATISFIED."
        ),
        'next_action': 'Require new simulation with corrected Week 12 treatment-effect placement, design alternative effect, MNAR scenarios, bias reporting, replicate persistence'
    },
    'SIM-04': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical evidence: 100% convergence across all 2500 replicates. "
            "PARTIALLY INFORMATIVE: Convergence is a property of the MMRM fitter on these data patterns. "
            "DEFECT: Only tested under single observed MAR-like missingness pattern. "
            "SAP §11 requires evaluation under MAR AND MNAR conditions. "
            "REQ-SIM-04 requires convergence >95% under MAR AND MNAR - PARTIALLY SUPPORTED (MAR-like only)."
        ),
        'next_action': 'Require MNAR convergence evaluation in new simulation'
    },
    'REQ-SIM-01': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical: 1000 null replicates, Type I error=0.049 ∈ [0.04,0.06]. "
            "SAP §11 requires: ≥2000 combined null+non-null replicates under MAR AND MNAR, "
            "evaluating rejection rates, effect bias, coverage, convergence, Type-I error. "
            "DEFECTS: (a) Only 1000 null replicates (need ≥2000 combined); "
            "(b) NO MNAR scenarios simulated; "
            "(c) Effect bias not evaluated; "
            "(d) Single MAR-like missingness pattern only. "
            "Zero-effect simulations not biased by treatment-effect placement defect. "
            "FAILS SAP §11 on MNAR, replicate count (combined), effect bias, missingness conditions."
        ),
        'next_action': 'New simulation required: ≥2000 combined replicates, MAR+MNAR, effect bias reporting, replicate persistence'
    },
    'REQ-SIM-02': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical: 1000 null replicates, Coverage=0.949 ∈ [0.93,0.97]. "
            "SAP §11 requires coverage under MAR AND MNAR with ≥2000 combined replicates. "
            "DEFECTS: (a) NO MNAR scenarios; (b) Only 1000 null replicates (combined ≥2000 not met); "
            "(c) Single MAR-like pattern. "
            "Zero-effect simulation not biased by treatment-effect placement defect. "
            "FAILS SAP §11 on MNAR conditions and combined replicate count."
        ),
        'next_action': 'New simulation required with MNAR scenarios and ≥2000 combined replicates'
    },
    'REQ-SIM-03': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical: 500 alternative replicates, power=0.96 at true_effect=-3.39. "
            "SAP §11 requires: effect bias AND power under alternative, MAR AND MNAR, ≥2000 combined. "
            "CRITICAL DEFECTS: (a) Treatment effect applied at WRONG VISIT (last observed, not Week 12) "
            "for 15 active-arm missing Week 12 subjects - BIASES effect estimate; "
            "(b) Power at OBSERVED effect (-3.39) not DESIGN ALTERNATIVE (-6.0); "
            "(c) Effect bias NOT reported; "
            "(d) NO MNAR scenarios; "
            "(e) Only 500 alternative replicates; "
            "(f) No replicate-level data to recompute bias. "
            "FAILS SAP §11 on ALL key requirements for non-null scenario."
        ),
        'next_action': 'New simulation required: corrected Week 12 effect placement, design alternative effect, MNAR, bias reporting, ≥2000 combined, replicate persistence'
    },
    'REQ-SIM-04': {
        'state': 'PENDING',
        'grounding': 'KNOWLEDGE_GAP',
        'evidence': [HIST_FULL, HIST_FAST, SRC_SCRIPT, SAP_S11],
        'verification_notes': (
            "Historical: 100% convergence across 2500 replicates. "
            "SAP §11 requires convergence >95% under MAR AND MNAR. "
            "PARTIALLY SUPPORTED: Convergence demonstrated under single MAR-like pattern. "
            "DEFECT: NO MNAR convergence evaluation. "
            "This is the LEAST deficient simulation metric but still incomplete per SAP."
        ),
        'next_action': 'Add MNAR convergence evaluation in new simulation; convergence evidence partially retained'
    }
}

# Apply updates
for item in queue['items']:
    qid = item['queue_id']
    if qid in updates:
        u = updates[qid]
        item['state'] = u['state']
        item['grounding'] = u['grounding']
        item['evidence'] = u['evidence']
        item['verification_notes'] = u['verification_notes']
        item['next_action'] = u['next_action']
        # Add audit timestamp
        item['audit_timestamp'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

# Write back
with open('/home/mobaradez/vasotonin-analysis/audit/work_queue.json', 'w') as f:
    json.dump(queue, f, indent=2, default=str)

print("Queue updated successfully")
print(f"Updated {len(updates)} simulation queue items")