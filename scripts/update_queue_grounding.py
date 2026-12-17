#!/usr/bin/env python3
"""
Update work queue grounding classifications based on LOCAL_ONLY evidence retrieval.
"""

import json
from pathlib import Path

queue_path = Path('audit/work_queue.json')
with open(queue_path) as f:
    queue = json.load(f)

# Grounding classifications from evidence retrieval
grounding_map = {
    # Data integrity - computationally verified
    'REQ-DATA-01': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-02': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-03': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-04': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-05': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-06': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-07': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-DATA-08': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',

    # Populations - knowledge gap
    'REQ-POP-01': 'KNOWLEDGE_GAP',
    'REQ-POP-02': 'KNOWLEDGE_GAP',
    'REQ-POP-03': 'KNOWLEDGE_GAP',
    'REQ-POP-04': 'KNOWLEDGE_GAP',

    # Estimand - knowledge gap
    'REQ-ESTIMAND-01': 'KNOWLEDGE_GAP',

    # Primary analysis - knowledge gap for MMRM, partial for reporting
    'REQ-PRIM-01': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-PRIM-02': 'KNOWLEDGE_GAP',
    'REQ-PRIM-03': 'KNOWLEDGE_GAP',
    'REQ-PRIM-04': 'KNOWLEDGE_GAP',
    'REQ-PRIM-05': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-PRIM-06': 'PARTIAL',
    'REQ-PRIM-07': 'KNOWLEDGE_GAP',
    'REQ-PRIM-08': 'KNOWLEDGE_GAP',

    # Missing data - knowledge gaps
    'REQ-MISS-01': 'COMPUTATIONALLY_VERIFIED_BUT_GROUNDING_INCOMPLETE',
    'REQ-MISS-02': 'KNOWLEDGE_GAP',
    'REQ-MISS-03': 'KNOWLEDGE_GAP',
    'REQ-MISS-04': 'KNOWLEDGE_GAP',
    'REQ-MISS-05': 'KNOWLEDGE_GAP',
    'REQ-MISS-06': 'KNOWLEDGE_GAP',
    'REQ-MISS-07': 'KNOWLEDGE_GAP',
    'REQ-MISS-08': 'KNOWLEDGE_GAP',

    # Secondary endpoints - knowledge gaps
    'REQ-SEC-01': 'KNOWLEDGE_GAP',
    'REQ-SEC-02': 'KNOWLEDGE_GAP',
    'REQ-SEC-03': 'PARTIAL',
    'REQ-SEC-04': 'KNOWLEDGE_GAP',

    # Safety - partial for Newcombe
    'REQ-SAFE-01': 'PARTIAL',
    'REQ-SAFE-02': 'KNOWLEDGE_GAP',
    'REQ-SAFE-03': 'KNOWLEDGE_GAP',

    # Subgroups - partial
    'REQ-SUB-01': 'PARTIAL',
    'REQ-SUB-02': 'KNOWLEDGE_GAP',

    # Simulation - knowledge gaps
    'REQ-SIM-01': 'KNOWLEDGE_GAP',
    'REQ-SIM-02': 'KNOWLEDGE_GAP',
    'REQ-SIM-03': 'KNOWLEDGE_GAP',
    'REQ-SIM-04': 'KNOWLEDGE_GAP',

    # Tables/Figures - knowledge gaps
    'REQ-TABLE-01': 'KNOWLEDGE_GAP',
    'REQ-TABLE-02': 'KNOWLEDGE_GAP',
    'REQ-TABLE-03': 'KNOWLEDGE_GAP',
    'REQ-TABLE-04': 'KNOWLEDGE_GAP',
    'REQ-TABLE-05': 'KNOWLEDGE_GAP',
    'REQ-TABLE-06': 'KNOWLEDGE_GAP',
    'REQ-FIG-01': 'KNOWLEDGE_GAP',
    'REQ-FIG-02': 'KNOWLEDGE_GAP',
    'REQ-FIG-03': 'KNOWLEDGE_GAP',
    'REQ-FIG-04': 'KNOWLEDGE_GAP',

    # Reproducibility - knowledge gaps
    'REQ-REPRO-01': 'KNOWLEDGE_GAP',
    'REQ-REPRO-02': 'KNOWLEDGE_GAP',
    'REQ-REPRO-03': 'KNOWLEDGE_GAP',
    'REQ-REPRO-04': 'KNOWLEDGE_GAP',
    'REQ-REPRO-05': 'KNOWLEDGE_GAP',
    'REQ-REPRO-06': 'KNOWLEDGE_GAP',

    # Metadata/Dictionary - partial
    'REQ-META-01': 'PARTIAL',
    'REQ-DICT-01': 'PARTIAL',

    # References - knowledge gap
    'REQ-REF-01': 'KNOWLEDGE_GAP',

    # Evidence mode - verified and locally grounded
    'REQ-EVID-01': 'VERIFIED_AND_LOCALLY_GROUNDED',

    # Simulation requirements
    'SIM-01': 'KNOWLEDGE_GAP',
    'SIM-02': 'KNOWLEDGE_GAP',
    'SIM-03': 'KNOWLEDGE_GAP',
    'SIM-04': 'KNOWLEDGE_GAP',
}

# Update queue items
for item in queue['items']:
    source_id = item['source_id']
    if source_id in grounding_map:
        item['grounding'] = grounding_map[source_id]
    else:
        # Default for any new items
        item['grounding'] = 'NOT_EVALUATED'

# Save updated queue
with open(queue_path, 'w') as f:
    json.dump(queue, f, indent=2)

print(f"Updated {len(queue['items'])} queue items with grounding classifications")
from collections import Counter
print(Counter(item['grounding'] for item in queue['items']))
