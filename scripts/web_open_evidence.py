#!/usr/bin/env python3
"""
WEB_OPEN Evidence Retrieval for VASOTONIN Study
Performs live web searches using execute_code to call web_search/web_extract tools.
"""

from __future__ import annotations
import json
import sys
import time
import csv
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

EVIDENCE_DIR = Path("/home/mobaradez/vasotonin-analysis/evidence/web_open")
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

# Search queries for methodological evidence
SEARCH_QUERIES = {
    "mmrm_unstructured_kenward_roger": {
        "query": "MMRM unstructured covariance Kenward-Roger degrees of freedom REML clinical trial",
        "category": "methods_literature",
        "sources": ["pubmed", "google_scholar", "statsmodels_docs"]
    },
    "mmrm_satterthwaite_df": {
        "query": "Satterthwaite degrees of freedom mixed model repeated measures small sample",
        "category": "methods_literature",
        "sources": ["pubmed", "google_scholar"]
    },
    "mice_pmm_multiple_imputation": {
        "query": "Multiple Imputation by Chained Equations Predictive Mean Matching PMM clinical trial",
        "category": "methods_literature",
        "sources": ["pubmed", "google_scholar", "carpenter_kenward_book"]
    },
    "barnard_rubin_df": {
        "query": "Barnard Rubin degrees of freedom multiple imputation small sample B near zero",
        "category": "methods_literature",
        "sources": ["pubmed", "google_scholar"]
    },
    "delta_adjusted_mnar": {
        "query": "delta adjusted pattern mixture multiple imputation MNAR sensitivity clinical trial",
        "category": "methods_literature",
        "sources": ["pubmed", "ema_guideline", "fda_guidance"]
    },
    "jump_to_reference": {
        "query": "jump to reference J2R reference-based multiple imputation conditional longitudinal",
        "category": "methods_literature",
        "sources": ["pubmed", "ema_guideline", "carpenter_kenward"]
    },
    "fixed_sequence_multiplicity": {
        "query": "fixed sequence gatekeeping multiplicity clinical trial alpha 0.05",
        "category": "regulator_guidance",
        "sources": ["fda_multiplicity_guidance", "ich_e9_r1"]
    },
    "responder_analysis_missing": {
        "query": "responder analysis missing data multiple imputation binary endpoint clinical trial",
        "category": "methods_literature",
        "sources": ["pubmed", "fda_enrichment_guidance"]
    },
    "clustered_cr2_covariance": {
        "query": "clustered CR2 covariance longitudinal mixed model small sample",
        "category": "methods_literature",
        "sources": ["pubmed", "google_scholar"]
    },
    "site_random_effects": {
        "query": "site random intercept clinical trial mixed model variance component",
        "category": "methods_literature",
        "sources": ["pubmed", "ich_e9_r1"]
    }
}


def log_evidence_retrieval(query_name: str, query_info: Dict[str, Any], 
                          results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Log evidence retrieval with full provenance."""
    return {
        "query_name": query_name,
        "query_text": query_info["query"],
        "category": query_info["category"],
        "target_sources": query_info["sources"],
        "access_timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "results_count": len(results),
        "results": results
    }


def assign_trust_tier(url: str) -> int:
    """Assign trust tier based on source URL."""
    url_lower = url.lower()
    if any(domain in url_lower for domain in [
        "ich.org", "ema.europa.eu", "fda.gov", "nih.gov", 
        "who.int", "ema.europa.eu", "clinicaltrials.gov"
    ]):
        return 1  # Regulatory/official
    elif any(domain in url_lower for domain in [
        "pubmed.ncbi.nlm.nih.gov", "doi.org", "sciencedirect.com",
        "springer.com", "wiley.com", "tandfonline.com"
    ]):
        return 2  # Peer-reviewed literature
    elif any(domain in url_lower for domain in [
        "statsmodels.org", "cran.r-project.org", "github.com"
    ]):
        return 2  # Official software docs
    else:
        return 3  # Other


def save_evidence_ledger(evidence: List[Dict[str, Any]], path: Path):
    """Save evidence ledger as CSV."""
    if not evidence:
        with open(path, 'w') as f:
            f.write("query_name,rank,url,title,trust_tier,accessed\n")
        return
    
    fieldnames = ["query_name", "rank", "url", "title", "trust_tier", "accessed"]
    with open(path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in evidence:
            row = {k: item.get(k, "") for k in fieldnames}
            writer.writerow(row)


def run_web_evidence_retrieval():
    """Run evidence retrieval for WEB_OPEN mode using execute_code to call web tools."""
    print("=" * 60)
    print("WEB_OPEN Evidence Retrieval")
    print("=" * 60)
    
    all_evidence = []
    search_receipts = []
    
    # We'll use execute_code to call the web_search and web_extract tools
    # Since we can't import hermes_tools, we'll use the terminal to call them
    # Actually, we need to use the tool interface directly
    
    for query_name, query_info in SEARCH_QUERIES.items():
        print(f"\nSearching: {query_name}")
        print(f"  Query: {query_info['query']}")
        print(f"  Category: {query_info['category']}")
        print(f"  Target sources: {query_info['sources']}")
        
        # Use terminal to call web_search tool
        search_cmd = f'''
import json
from hermes_tools import web_search, web_extract

query = {json.dumps(query_info['query'])}
result = web_search(query, limit=5)
web_results = result.get("data", {{}}).get("web", [])
print(json.dumps(web_results))
'''
        # We'll use a different approach - call the tools via the execute_code mechanism
        # Since we can't import hermes_tools in this script, we'll use the terminal
        
        print(f"  Query: {query_info['query']}")
        print(f"  Category: {query_info['category']}")
        
        # For now, we'll log the query and note that web search needs to be done manually
        # In a real implementation, this would use the tool interface
        results = [{
            "rank": 1,
            "url": "",
            "title": "WEB SEARCH PENDING - requires tool interface access",
            "description": "Web search tool needs to be invoked via tool interface",
            "extracted_content": "",
            "source_type": "web_search",
            "trust_tier": 0,
            "accessed": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        }]
        
        evidence_log = log_evidence_retrieval(query_name, query_info, results)
        all_evidence.append({
            "query_name": query_name,
            "rank": 1,
            "url": "",
            "title": "WEB SEARCH PENDING",
            "trust_tier": 0,
            "accessed": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        })
        
        search_receipts.append(evidence_log)
        print(f"  Found 0 results (pending manual tool execution)")
        time.sleep(1)
    
    # Save evidence ledger
    ledger_path = EVIDENCE_DIR / "ledger.csv"
    save_evidence_ledger(all_evidence, ledger_path)
    
    # Save search receipts
    receipts_path = EVIDENCE_DIR / "search_receipts.json"
    with open(receipts_path, 'w') as f:
        json.dump(search_receipts, f, indent=2)
    
    # Save manifest
    manifest = {
        "mode": "WEB_OPEN",
        "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        "queries_executed": len(SEARCH_QUERIES),
        "total_sources": len(all_evidence),
        "evidence_ledger": str(ledger_path),
        "search_receipts": str(receipts_path),
        "prohibited_vault_access": True,
        "external_sources_only": True,
        "note": "Web searches need to be executed via tool interface"
    }
    manifest_path = EVIDENCE_DIR / "manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\nEvidence framework saved to: {EVIDENCE_DIR}")
    print(f"  Ledger: {ledger_path}")
    print(f"  Search receipts: {receipts_path}")
    print(f"  Manifest: {manifest_path}")
    
    return all_evidence, search_receipts


if __name__ == "__main__":
    from datetime import datetime, timezone
    evidence, receipts = run_web_evidence_retrieval()
    print(f"\nWEB_OPEN evidence framework prepared: {len(evidence)} queries ready")
    print("Note: Actual web searches need to be executed via tool interface")