#!/usr/bin/env python3
"""
Configuration loader for VASOTONIN Analysis
Provides centralized path resolution and settings management.
"""

from __future__ import annotations
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
import os

# Global config cache
_config_cache: Dict[str, Any] = {}

def get_repo_root() -> Path:
    """Get the repository root directory."""
    # Start from this file's location and go up
    current = Path(__file__).resolve()
    while current.parent != current:
        if (current / ".git").exists():
            return current
        current = current.parent
    # Fallback: assume we're in scripts/ or src/
    return Path.cwd()

def load_config(config_name: str) -> Dict[str, Any]:
    """Load a YAML configuration file."""
    if config_name in _config_cache:
        return _config_cache[config_name]
    
    repo_root = get_repo_root()
    config_path = repo_root / "config" / f"{config_name}.yaml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    _config_cache[config_name] = config
    return config

def get_repo_root_path() -> Path:
    """Get the repository root as a Path object."""
    return get_repo_root()

def get_input_path(filename: str) -> Path:
    """Get path to a frozen input file."""
    repo_root = get_repo_root()
    return repo_root / "inputs" / "frozen" / filename

def get_output_dir(mode: str = None) -> Path:
    """Get output directory for a given mode.
    
    If mode is None, reads from WEB_OPEN_MODE environment variable
    (default: local_only).
    """
    if mode is None:
        mode = os.environ.get("WEB_OPEN_MODE", "local_only")
    repo_root = get_repo_root()
    return repo_root / "results" / mode

def get_evidence_dir(mode: str) -> Path:
    """Get evidence directory for a given mode."""
    repo_root = get_repo_root()
    return repo_root / "evidence" / mode

def get_config_value(config_name: str, key_path: str, default: Any = None) -> Any:
    """Get a nested configuration value using dot notation (e.g., 'mmrm.df_method')."""
    config = load_config(config_name)
    keys = key_path.split('.')
    value = config
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default
    return value

def resolve_vault_path(vault_id: str) -> Path:
    """Resolve a vault path from config."""
    if vault_id == "hermes-second-brain":
        return Path("~/hermes-second-brain/").expanduser().resolve()
    elif vault_id == "hermes-wiki":
        return Path("~/hermes-wiki/").expanduser().resolve()
    else:
        # Try to find in local_only config
        config = load_config("local_only")
        for vault in config.get("vaults", []):
            if vault["id"] == vault_id:
                return Path(vault["path"]).expanduser().resolve()
    raise ValueError(f"Unknown vault ID: {vault_id}")

# Default configuration values
DEFAULTS = {
    "mmrm": {
        "covariance": "unstructured",
        "estimation": "REML",
        "df_method": "kenward_roger",
        "fallback_covariance": "heterogeneous_ar1",
        "include_post_discontinuation": True,
        "include_post_rescue": True,
    },
    "mi": {
        "n_imputations": 100,
        "method": "PMM",
        "pooling": "Rubin_Barnard_Rubin",
        "outcomes": ["sbp_wk12", "dbp_wk12"],
    },
    "mnar": {
        "delta_grid": [-10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10],
        "j2r_imputations": 50,
    },
    "analysis": {
        "alpha": 0.05,
        "primary_endpoint": "sbp_wk12",
        "secondary_endpoints": ["dbp_wk12", "responder_wk12", "hr_wk12"],
        "multiplicity_method": "fixed_sequence",
    }
}

def get_default(category: str, key: str, default: Any = None) -> Any:
    """Get a default configuration value."""
    return DEFAULTS.get(category, {}).get(key, default)

# Initialize on import
REPO_ROOT = get_repo_root()