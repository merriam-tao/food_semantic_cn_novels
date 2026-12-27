"""Traditional Chinese evaluation sampling adapter.

Reuses scripts/06_prepare_evaluation.py with config_traditional paths and seeds.
Protects any existing manual annotations in output_traditional/manual_evaluation_sample.csv.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402

orig_eval = importlib.import_module("scripts.06_prepare_evaluation")


def run_evaluation_sampling(pilot: bool = False) -> None:
    """Run existing stratified blind evaluation sampling for Traditional Chinese."""
    cfg.ensure_output_directories()
    orig_eval.config = cfg
    orig_eval.run_evaluation_sampling(pilot=pilot)


if __name__ == "__main__":
    run_evaluation_sampling(pilot=False)
