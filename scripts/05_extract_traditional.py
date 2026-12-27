"""Traditional Chinese Stage 2: Target extraction & candidate discovery.

Reuses the existing implementation in scripts/05_extract_targets.py with
Traditional Chinese config, seeds, and lexicon files. Outputs go to
output_traditional/.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402

orig_extract = importlib.import_module("scripts.05_extract_targets")


def run_extraction(pilot: bool = False) -> list[dict[str, Any]]:
    """Run existing extraction logic configured for Traditional Chinese."""
    cfg.ensure_output_directories()
    orig_extract.config = cfg
    orig_extract.SEED_TO_DEFAULT_CATEGORY = dict(cfg.SEED_TO_DEFAULT_CATEGORY)
    return orig_extract.run_extraction(pilot=pilot)


if __name__ == "__main__":
    run_extraction(pilot=False)
