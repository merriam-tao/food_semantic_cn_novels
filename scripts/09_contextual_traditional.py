"""Traditional Chinese Stage 4: Distributional context analysis wrapper.

Reuses scripts/09_contextual_analysis.py directly for context window extraction,
co-occurrence matrices, PPMI, cosine similarity, KWIC examples, and Figures 4-5.
All experimental parameters are read from config_traditional.py.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402

orig_ctx = importlib.import_module("scripts.09_contextual_analysis")


def _configure_module() -> None:
    orig_ctx.config = cfg
    orig_ctx.WINDOW_SIZE = cfg.CONTEXT_WINDOW
    orig_ctx.MIN_POOLED_FREQ = cfg.MIN_POOLED_FREQ
    orig_ctx.MIN_CELL_FREQ_FOR_PPMI = cfg.MIN_CELL_FREQ_FOR_PPMI
    orig_ctx.LOW_SUPPORT_OCC_THRESHOLD = cfg.LOW_SUPPORT_OCC_THRESHOLD
    orig_ctx.NOVEL_ORDER = list(cfg.NOVEL_ORDER)
    orig_ctx.SEED_ORDER = list(cfg.ALL_SEEDS)
    orig_ctx.RICE_SEEDS = list(cfg.RICE_SEEDS)
    orig_ctx.WHEAT_SEEDS = list(cfg.WHEAT_SEEDS)
    orig_ctx.SEED_ROW_ORDER = [f"{n}_{s}" for n in cfg.NOVEL_ORDER for s in cfg.ALL_SEEDS]
    orig_ctx.CAT_ROW_ORDER = [f"{n}_{c}" for n in cfg.NOVEL_ORDER for c in ["Rice", "Wheat"]]
    orig_ctx.RICE_ROW_ORDER = [f"{n}_Rice" for n in cfg.NOVEL_ORDER]
    orig_ctx.WHEAT_ROW_ORDER = [f"{n}_Wheat" for n in cfg.NOVEL_ORDER]
    orig_ctx.ROW_DISPLAY_LABELS = dict(cfg.ROW_DISPLAY_LABELS)
    orig_ctx.NOVEL_SHORT = dict(cfg.NOVEL_SHORT)


def run_contextual_analysis() -> None:
    """Run Stage 4 contextual analysis using the existing implementation."""
    cfg.ensure_output_directories()
    _configure_module()
    orig_ctx.main()


if __name__ == "__main__":
    run_contextual_analysis()
