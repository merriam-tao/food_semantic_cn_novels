"""Traditional Chinese Stages 5 & 6: Evaluation, robustness, and report materials wrapper.

Reuses scripts/10_evaluation_and_robustness.py directly with Traditional Chinese
config and output_traditional/ paths.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402
from scripts.utils import read_csv_rows, setup_logger  # noqa: E402

orig_eval_rob = importlib.import_module("scripts.10_evaluation_and_robustness")
ctx_trad = importlib.import_module("scripts_traditional.09_contextual_traditional")


def _configure_modules() -> None:
    ctx_trad._configure_module()
    orig_eval_rob.config = cfg
    orig_eval_rob.stage4 = ctx_trad.orig_ctx
    orig_eval_rob.NOVEL_ORDER = list(cfg.NOVEL_ORDER)


def run_evaluation_and_robustness() -> None:
    """Run intrinsic evaluation (if annotated), w=10 robustness, and report tables."""
    paths = cfg.ensure_output_directories()
    _configure_modules()
    logger = setup_logger("10_evaluation_traditional", paths["logs_dir"])

    sample_path = paths["output_dir"] / "manual_evaluation_sample.csv"
    if not sample_path.exists():
        raise FileNotFoundError(
            f"Evaluation sample not found: {sample_path}. Run the 'extract' stage first."
        )

    rows = read_csv_rows(sample_path)
    missing = sum(1 for r in rows if not (r.get("human_label") or "").strip())
    if missing > 0:
        logger.warning(
            "Manual evaluation sample has %d/%d unannotated rows in %s. "
            "Complete human_label annotations before running intrinsic evaluation.",
            missing,
            len(rows),
            sample_path,
        )
        print(
            f"\n[CHECKPOINT] {sample_path} still has {missing}/{len(rows)} blank human_label entries.\n"
            "Complete manual annotation first, then rerun:\n"
            "  python run_pipeline_traditional.py --stage evaluate\n"
        )
        return

    orig_eval_rob.main()


if __name__ == "__main__":
    run_evaluation_and_robustness()
