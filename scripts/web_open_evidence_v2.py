#!/usr/bin/env python3
"""
WEB_OPEN Evidence Retrieval for VASOTONIN Study
Performs live web searches using the web_search tool via terminal calls.
"""

from __future__ import annotations
import json
import subprocess
import time
import csv
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any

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

def run_web_search(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Run web search using terminal command."""
    # Use a simple Python script to call web_search via execute_code
    # We'll use subprocess to run a Python script that calls web_search
    script = f'''
import json
from hermes_tools import web_search
query = {json.dumps(query)}
result = web_search(query, limit={limit})
web_results = result.get("data", {{}}).get("web", [])
print(json.dumps(web_results))
'''
    try:
        result = subprocess.run(
            ['/usr/bin/python3', '-c', script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            return json.loads(result.stdout.strip())
        else:
            print(f"Search error: {result.stderr}")
            return []
    except Exception as e:
        print(f"Search error: {e}")
        return []

def run_web_extract(urls: List[str]) -> List[Dict[str, Any]]:
    """Extract content from URLs using web_extract."""
    if not urls:
        return []
    script = f'''
import json
from hermes_tools import web_extract
urls = {json.dumps(urls)}
result = web_extract(urls)
print(json.dumps(result.get("results", [])))
'''
    try:
        result = subprocess.run(
            ['/usr/bin/python3', '-c', script],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0:
            return json.loads(result.stdout.strip())
        else:
            print(f"Extract error: {result.stderr}")
            return []
    except Exception as e:
        print(f"Extract error: {e}")
        return []

def run_web_evidence_retrieval():
    """Run evidence retrieval for WEB_OPEN mode."""
    print("=" * 60)
    print("WEB_OPEN Evidence Retrieval")
    print("=" * 60)
    
    all_evidence = []
    search_receipts = []
    
    for query_name, query_info in SEARCH_QUERIES.items():
        print(f"\nSearching: {query_name}")
        print(f"  Query: {query_info['query']}")
        print(f"  Category: {query_info['category']}")
        print(f"  Target sources: {query_info['sources']}")
        
        # Perform search
        web_results = run_web_search(query_info['query'], limit=5)
        
        # Extract content from top results
        urls = [r.get("url", "") for r in web_results[:3] if r.get("url")]
        extracted = run_web_extract(urls) if urls else []
        
        # Build result records
        results = []
        for i, (sr, ext) in enumerate(zip(web_results[:3], extracted)):
            if ext and "content" in ext:
                content = ext["content"]
            else:
                content = sr.get("description", "")
            
            results.append({
                "rank": i + 1,
                "url": sr.get("url", ""),
                "title": sr.get("title", ""),
                "description": sr.get("description", ""),
                "extracted_content": content[:5000] if content else "",
                "source_type": "web_search",
                "trust_tier": assign_trust_tier(sr.get("url", "")),
                "accessed": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            })
        
        evidence_log = log_evidence_retrieval(query_name, query_info, results)
        search_receipts.append(evidence_log)
        all_evidence.extend(results)
        
        print(f"  Found {len(results)} results")
        time.sleep(1)  # Rate limiting
    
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
        "evidence_ledger": str(EVIDENCE_DIR / "ledger.csv"),
        "search_receipts": str(EVIDENCE_DIR / "search_receipts.json"),
        "prohibited_vault_access": True,
        "external_sources_only": True
    }
    manifest_path = EVIDENCE_DIR / "manifest.json"
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\nEvidence saved to: {EVIDENCE_DIR}")
    print(f"  Ledger: {EVIDENCE_DIR / 'ledger.csv'}")
    print(f"  Search receipts: {EVIDENCE_DIR / 'search_receipts.json'}")
    print(f"  Manifest: {EVIDENCE_DIR / 'manifest.json'}")
    
    return all_evidence, search_receipts

if __name__ == "__main__":
    from datetime import datetime, timezone
    evidence, receipts = run_web_evidence_retrieval()
    print(f"\nWEB_OPEN evidence retrieval complete: {len(evidence)} sources retrieved")