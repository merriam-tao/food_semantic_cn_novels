"""Traditional Chinese Stage 3: Comparative frequency analysis wrapper.

Reuses scripts/08_frequency_analysis.py functions directly with Traditional
Chinese seeds, labels, and output_traditional/ directory.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402
from scripts.utils import setup_logger  # noqa: E402

orig_freq = importlib.import_module("scripts.08_frequency_analysis")


def _configure_module() -> None:
    orig_freq.config = cfg
    orig_freq.NOVEL_ORDER = list(cfg.NOVEL_ORDER)
    orig_freq.SEED_ORDER = list(cfg.ALL_SEEDS)
    orig_freq.RICE_SEEDS = list(cfg.RICE_SEEDS)
    orig_freq.WHEAT_SEEDS = list(cfg.WHEAT_SEEDS)
    orig_freq.NOVEL_LABELS = dict(cfg.NOVEL_LABELS)
    orig_freq.SEED_LABELS = dict(cfg.SEED_LABELS)


def run_frequency_analysis() -> None:
    """Run Stage 3 comparative frequency analysis into output_traditional/."""
    paths = cfg.ensure_output_directories()
    _configure_module()
    logger = setup_logger("08_frequency_traditional", paths["logs_dir"])
    logger.info("Starting Traditional Chinese Stage 3 comparative frequency analysis.")

    output_dir = paths["output_dir"]
    figures_dir = paths["figures_dir"]

    meta_df = pd.read_csv(paths["metadata_csv"], encoding="utf-8-sig")
    stats_df = pd.read_csv(output_dir / "corpus_statistics.csv", encoding="utf-8-sig")
    target_df = pd.read_csv(output_dir / "target_occurrences.csv", encoding="utf-8-sig")
    candidates_df = pd.read_csv(output_dir / "target_candidates.csv", encoding="utf-8-sig")
    ambiguous_df = pd.read_csv(output_dir / "ambiguous_occurrences.csv", encoding="utf-8-sig")
    lexicon_df = pd.read_csv(paths["food_lexicon_csv"], encoding="utf-8-sig")

    orig_freq.configure_chinese_font(logger)
    lex_tokens = orig_freq.verify_tokenized_denominators(paths["tokenized_dir"], stats_df, logger)
    orig_freq.check_occurrence_integrity(target_df, lexicon_df, logger)

    tables = orig_freq.build_frequency_tables(
        target_df=target_df,
        candidates_df=candidates_df,
        ambiguous_df=ambiguous_df,
        meta_df=meta_df,
        stats_df=stats_df,
        lex_tokens=lex_tokens,
        output_dir=output_dir,
        logger=logger,
    )
    orig_freq.generate_figures(tables, figures_dir, logger)

    logger.info("Traditional Chinese Stage 3 frequency analysis complete.")
    print("\n=== frequency_by_category.csv ===")
    print(tables["category"].to_string(index=False))
    print("\n=== frequency_by_seed.csv ===")
    print(tables["seed"].to_string(index=False))


if __name__ == "__main__":
    run_frequency_analysis()
