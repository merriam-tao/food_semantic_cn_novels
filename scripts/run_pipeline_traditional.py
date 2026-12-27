"""Main entry point for the Traditional Chinese literary corpus analysis pipeline.

Runs individual stages separately or sequentially, reusing existing original/cleaned
corpus files and core analysis implementations without modifying previous results.

Examples:
    python run_pipeline_traditional.py --stage validate
    python run_pipeline_traditional.py --stage preprocess
    python run_pipeline_traditional.py --stage review-checkpoint
    python run_pipeline_traditional.py --stage analyze
    python run_pipeline_traditional.py --stage all
"""

from __future__ import annotations

import argparse
import importlib
import sys
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402
from scripts.utils import read_csv_rows, setup_logger  # noqa: E402

STAGE_CHOICES = [
    "validate",
    "clean",
    "normalize",
    "tokenize",
    "extract",
    "review-checkpoint",
    "frequency",
    "context",
    "evaluate",
    "preprocess",
    "analyze",
    "all",
]


def stage_validate() -> bool:
    """Validate input corpus files, dictionaries, and output directory setup."""
    paths = cfg.ensure_output_directories()
    logger = setup_logger("run_pipeline_traditional", paths["logs_dir"])
    ok = True

    print("\n================ TRADITIONAL PIPELINE VALIDATION ================")
    print(f"PROJECT_ROOT:           {paths['project_root']}")
    print(f"CLEANED_DATA_DIR:       {paths['cleaned_dir']}")
    print(f"NORMALIZED_DIR:         {paths['normalized_dir']}")
    print(f"TOKENIZED_DIR:          {paths['tokenized_dir']}")
    print(f"OUTPUT_DIR:             {paths['output_dir']}")
    print(f"USE_OPENCC:             {cfg.USE_OPENCC} (must be False)")
    print(f"UNICODE_NORMALIZATION:  {cfg.UNICODE_NORMALIZATION}")
    print(f"ENABLE_VARIANT_MAPPING: {cfg.ENABLE_VARIANT_MAPPING}")
    print(f"PROTECTED_CHARS:        {''.join(sorted(cfg.PROTECTED_DISTINCT_CHARS))}")
    print(f"CONTEXT_WINDOW:         {cfg.CONTEXT_WINDOW} (robustness: {cfg.ROBUSTNESS_WINDOW})")
    print(f"RANDOM_SEED:            {cfg.RANDOM_SEED}")

    # Check cleaned corpus files (reused from previous run)
    print("\n--- Reused Cleaned Corpus Files ---")
    for nid in cfg.NOVEL_ORDER:
        fp = paths["cleaned_dir"] / f"{nid}_cleaned.jsonl"
        status = "OK" if fp.exists() else "MISSING"
        print(f"  [{status}] {fp}")
        if not fp.exists():
            ok = False

    # Check lexicon and dictionary files
    print("\n--- Traditional Lexicon & Dictionary Files ---")
    for label, fp, required in [
        ("food_lexicon.csv", paths["food_lexicon_csv"], True),
        ("jieba_userdict.txt", paths["userdict_txt"], True),
        ("filtering_rules.json", paths["filtering_rules_json"], True),
        ("variant_character_map.csv", paths["variant_map_csv"], True),
        ("context_stopwords.txt", paths["stopwords_txt"], True),
        ("dict.txt.big", paths["jieba_big_dict"], not cfg.ALLOW_DEFAULT_JIEBA_DICT_FALLBACK),
    ]:
        status = "OK" if fp.exists() else ("MISSING (REQUIRED)" if required else "MISSING (OPTIONAL)")
        print(f"  [{status}] {label}: {fp}")
        if required and not fp.exists():
            ok = False

    if not paths["jieba_big_dict"].exists():
        print(
            "\n[ACTION NEEDED] Download Jieba's Traditional Chinese dictionary dict.txt.big to:\n"
            f"  {paths['jieba_big_dict']}\n"
            "See README_TRADITIONAL.md for the exact PowerShell command."
        )

    print("=================================================================\n")
    logger.info("Validation finished: ready=%s", ok)
    return ok


def stage_clean_from_raw(pilot: bool = False) -> None:
    """Optional: re-collect and re-clean from data/raw/ using existing Scripts 01 & 02."""
    collect_mod = importlib.import_module("scripts.01_collect_corpus")
    clean_mod = importlib.import_module("scripts.02_clean_text")
    print("[INFO] Re-collecting and cleaning from data/raw/ using original scripts 01 & 02...")
    collected = collect_mod.run_collection(pilot=pilot)
    clean_mod.run_cleaning(collected, pilot=pilot)


def stage_review_checkpoint() -> bool:
    """Print manual review checklist and return True if manual evaluation is complete."""
    out = cfg.OUTPUT_DIR
    print("\n================ MANUAL ANNOTATION REVIEW CHECKPOINT ================")

    def _report_csv(name: str, check_col: str | None = None) -> tuple[int, int]:
        fp = out / name
        if not fp.exists():
            print(f"  [NOT YET GENERATED] {name}")
            return 0, 0
        rows = read_csv_rows(fp)
        if not check_col:
            print(f"  [REVIEW] {name}: {len(rows)} rows")
            return len(rows), 0
        blank = sum(1 for r in rows if not (r.get(check_col) or "").strip())
        print(f"  [REVIEW] {name}: {len(rows)} rows ({blank} blank '{check_col}')")
        return len(rows), blank

    _report_csv("unresolved_variant_characters.csv", "review_status")
    _report_csv("tokenization_review.csv", "manual_review")
    _report_csv("candidate_lexicon_review.csv")
    amb_n, _ = _report_csv("ambiguous_occurrences.csv")
    eval_n, eval_blank = _report_csv("manual_evaluation_sample.csv", "human_label")

    cand_fp = out / "target_candidates.csv"
    if cand_fp.exists():
        cands = read_csv_rows(cand_fp)
        by_st = Counter(r["status"] for r in cands)
        print(f"\n  Target candidate status breakdown ({len(cands)} total): {dict(by_st)}")

    print("\nBefore running downstream analysis:")
    print(f"  1. Review unresolved variants:   {out / 'unresolved_variant_characters.csv'}")
    print(f"  2. Review tokenization samples:  {out / 'tokenization_review.csv'}")
    print(f"  3. Review ambiguous occurrences: {out / 'ambiguous_occurrences.csv'} ({amb_n} rows)")
    print(f"  4. Annotate evaluation sample:   {out / 'manual_evaluation_sample.csv'}")
    print("  5. Resume downstream analysis with:")
    print("       python run_pipeline_traditional.py --stage analyze")
    print("=====================================================================\n")

    return eval_n > 0 and eval_blank == 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Traditional Chinese Literary Corpus Analysis Pipeline (CPU-only, local)"
    )
    parser.add_argument(
        "--stage",
        choices=STAGE_CHOICES,
        default="all",
        help="Pipeline stage to execute (default: all, stopping at manual review checkpoint).",
    )
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="Run a 1-chapter-per-novel pilot test (for preprocessing/extraction stages).",
    )
    parser.add_argument(
        "--skip-review-checkpoint",
        action="store_true",
        help="Continue past the manual review checkpoint in --stage all.",
    )
    args = parser.parse_args()

    stage = args.stage

    if stage == "validate":
        return 0 if stage_validate() else 1

    if stage == "clean":
        stage_clean_from_raw(pilot=args.pilot)
        return 0

    if stage in {"normalize", "preprocess", "all"}:
        norm_mod = importlib.import_module("scripts_traditional.03_normalize_traditional")
        norm_mod.run_normalization(pilot=args.pilot)
        if stage == "normalize":
            return 0

    if stage in {"tokenize", "preprocess", "all"}:
        tok_mod = importlib.import_module("scripts_traditional.04_tokenize_traditional")
        tok_mod.run_tokenization(pilot=args.pilot)
        if stage == "tokenize":
            return 0

    if stage in {"extract", "preprocess", "all"}:
        ext_mod = importlib.import_module("scripts_traditional.05_extract_traditional")
        eval_samp_mod = importlib.import_module("scripts_traditional.06_prepare_evaluation_traditional")
        ext_mod.run_extraction(pilot=args.pilot)
        eval_samp_mod.run_evaluation_sampling(pilot=args.pilot)
        if stage in {"extract", "preprocess"}:
            stage_review_checkpoint()
            return 0

    if stage == "review-checkpoint":
        ready = stage_review_checkpoint()
        return 0 if ready else 0

    if stage == "all" and not args.skip_review_checkpoint:
        stage_review_checkpoint()
        return 0

    if stage in {"frequency", "analyze", "all"}:
        freq_mod = importlib.import_module("scripts_traditional.08_frequency_traditional")
        freq_mod.run_frequency_analysis()
        if stage == "frequency":
            return 0

    if stage in {"context", "analyze", "all"}:
        ctx_mod = importlib.import_module("scripts_traditional.09_contextual_traditional")
        ctx_mod.run_contextual_analysis()
        if stage == "context":
            return 0

    if stage in {"evaluate", "analyze", "all"}:
        eval_rob_mod = importlib.import_module("scripts_traditional.10_evaluation_traditional")
        eval_rob_mod.run_evaluation_and_robustness()
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
