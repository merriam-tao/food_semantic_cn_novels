"""Traditional Chinese Stage 1C: Unicode NFC and optional conservative variant mapping.

Does NOT apply OpenCC traditional-to-simplified conversion.
Preserves semantically distinct characters (e.g., 麵/面, 穀/谷, 薑/姜).
Reuses existing cleaned corpus files under data/processed/cleaned/.
"""

from __future__ import annotations

import difflib
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402
from scripts.utils import (  # noqa: E402
    get_novel_stage_file,
    read_csv_rows,
    read_jsonl,
    setup_logger,
    write_csv_rows,
    write_jsonl,
)

# Historical/variant characters to flag for manual philological review
SUSPECT_VARIANT_CHARS = set("麪餠飰喫糆秔稬衚衖砲牀祕菓畧囬湏䖏筭羙")


def load_approved_variant_map(
    path: Path,
    enabled: bool,
    protected_chars: frozenset[str],
    logger: Any,
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Load optional variant mapping CSV.

    Only rows with approved=true are placed in `approved`, and only when
    `enabled=True`. Any mapping touching protected distinct characters is
    rejected and logged.
    """
    approved: dict[str, dict[str, str]] = {}
    unapproved: dict[str, dict[str, str]] = {}
    if not path.exists():
        logger.warning("Variant mapping file not found: %s", path)
        return approved, unapproved

    for row in read_csv_rows(path):
        src = (row.get("source_char") or "").strip()
        tgt = (row.get("target_char") or "").strip()
        if not src:
            continue
        entry = {
            "source_char": src,
            "target_char": tgt,
            "mapping_type": (row.get("mapping_type") or "").strip(),
            "source_reference": (row.get("source_reference") or "").strip(),
            "notes": (row.get("notes") or "").strip(),
        }
        # Never allow mapping FROM a protected semantically distinct character,
        # or directly between protected pairs (e.g. 麵<->面, 穀<->谷, 薑<->姜)
        if src in protected_chars:
            logger.warning(
                "Skipping protected distinct-character mapping: %s -> %s",
                src,
                tgt,
            )
            unapproved[src] = entry
            continue

        is_approved = (row.get("approved") or "").strip().lower() in {"true", "1", "yes", "y"}
        if enabled and is_approved and tgt:
            approved[src] = entry
        else:
            unapproved[src] = entry
    return approved, unapproved


def classify_unusual_char(ch: str, unapproved_map: dict[str, dict[str, str]]) -> str | None:
    """Classify compatibility ideographs, PUA, rare extensions, or unapproved variants."""
    cp = ord(ch)
    if ch in unapproved_map:
        return f"unapproved_variant_map ({unapproved_map[ch]['mapping_type']})"
    if 0xF900 <= cp <= 0xFAFF or 0x2F800 <= cp <= 0x2FA1F:
        return "unicode_compatibility_ideograph"
    if 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0x10FFFD:
        return "private_use_area_char"
    if 0x2E80 <= cp <= 0x2FDF:
        return "cjk_radical_or_kangxi_radical"
    if cp >= 0x20000:
        return "cjk_extension_b_or_higher"
    if ch == "\ufffd":
        return "unicode_replacement_char"
    if ch in SUSPECT_VARIANT_CHARS:
        return "historical_or_variant_watchlist"
    return None


def extract_snippet(text: str, pos: int, window: int = 12) -> str:
    """Extract a clean single-line context snippet around character index pos."""
    start = max(0, pos - window)
    end = min(len(text), pos + window + 1)
    return text[start:end].replace("\n", " ")


def build_span_alignment(orig_text: str, norm_text: str) -> list[list[int]]:
    """Build [norm_start, norm_end, orig_start, orig_end] opcodes when lengths differ."""
    sm = difflib.SequenceMatcher(None, orig_text, norm_text, autojunk=False)
    return [[j1, j2, i1, i2] for _tag, i1, i2, j1, j2 in sm.get_opcodes()]


def normalize_chapter_traditional(
    text_cleaned: str,
    approved_map: dict[str, dict[str, str]],
    unapproved_map: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Apply Unicode NFC + formatting normalization + optional approved variants."""
    # Formatting normalization: standardize line endings
    text_fmt = text_cleaned.replace("\r\n", "\n").replace("\r", "\n")

    # Step 1: Unicode NFC normalization (no OpenCC conversion!)
    text_nfc = unicodedata.normalize(cfg.UNICODE_NORMALIZATION, text_fmt)

    # Step 2: Optional approved historical variant mappings only
    if approved_map:
        text_norm = "".join(approved_map[ch]["target_char"] if ch in approved_map else ch for ch in text_nfc)
    else:
        text_norm = text_nfc

    # Step 3: Alignment check & conversion audit
    length_diff = len(text_norm) - len(text_cleaned)
    alignment_reliable = len(text_nfc) == len(text_cleaned) and len(text_norm) == len(text_cleaned)

    conversions: list[tuple[str, str, str, str, str]] = []
    if alignment_reliable:
        for idx, (orig_ch, nfc_ch, norm_ch) in enumerate(zip(text_cleaned, text_nfc, text_norm)):
            if orig_ch != norm_ch:
                src = "approved_variant_map" if norm_ch != nfc_ch else f"unicode_{cfg.UNICODE_NORMALIZATION.lower()}"
                conversions.append(
                    (
                        orig_ch,
                        norm_ch,
                        src,
                        extract_snippet(text_cleaned, idx),
                        extract_snippet(text_norm, idx),
                    )
                )
        span_alignment: list[list[int]] = []
    else:
        span_alignment = build_span_alignment(text_cleaned, text_norm)
        for j1, j2, i1, i2 in span_alignment:
            orig_seg = text_cleaned[i1:i2]
            norm_seg = text_norm[j1:j2]
            if orig_seg != norm_seg:
                conversions.append(
                    (
                        orig_seg,
                        norm_seg,
                        "length_changing_alignment_nfc",
                        extract_snippet(text_cleaned, i1),
                        extract_snippet(text_norm, j1),
                    )
                )

    # Step 4: Flag unresolved / compatibility / historical watchlist chars
    unresolved: list[tuple[str, str, str]] = []
    for idx, ch in enumerate(text_norm):
        cat = classify_unusual_char(ch, unapproved_map)
        if cat:
            unresolved.append((ch, cat, extract_snippet(text_norm, idx)))

    return {
        "text_normalized": text_norm,
        "alignment_reliable": alignment_reliable,
        "length_diff": length_diff,
        "span_alignment": span_alignment,
        "conversions": conversions,
        "unresolved": unresolved,
    }


def run_normalization(pilot: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Normalize existing cleaned Traditional Chinese chapters without OpenCC t2s."""
    paths = cfg.ensure_output_directories()
    logger = setup_logger("03_normalize_traditional", paths["logs_dir"])

    approved_map, unapproved_map = load_approved_variant_map(
        paths["variant_map_csv"],
        enabled=cfg.ENABLE_VARIANT_MAPPING,
        protected_chars=cfg.PROTECTED_DISTINCT_CHARS,
        logger=logger,
    )
    logger.info(
        "Traditional normalization: OpenCC=DISABLED | Unicode=%s | "
        "ENABLE_VARIANT_MAPPING=%s | approved_applied=%d | unapproved_flagged=%d | protected=%s",
        cfg.UNICODE_NORMALIZATION,
        cfg.ENABLE_VARIANT_MAPPING,
        len(approved_map),
        len(unapproved_map),
        "".join(sorted(cfg.PROTECTED_DISTINCT_CHARS)),
    )

    normalized_corpus: dict[str, list[dict[str, Any]]] = {}
    summary_rows: list[dict[str, Any]] = []
    conversion_log_rows: list[dict[str, Any]] = []
    unresolved_rows: list[dict[str, Any]] = []

    for novel_id in cfg.NOVEL_ORDER:
        in_path = get_novel_stage_file(paths["cleaned_dir"], novel_id, "cleaned.jsonl", pilot)
        if not in_path.exists():
            logger.warning("[%s] Cleaned file not found: %s", novel_id, in_path)
            continue

        chapters = read_jsonl(in_path)
        norm_records: list[dict[str, Any]] = []
        conv_counts: Counter[tuple[str, str, str]] = Counter()
        conv_examples: dict[tuple[str, str, str], tuple[str, str]] = {}
        unres_counts: Counter[tuple[str, str]] = Counter()
        unres_examples: dict[tuple[str, str], str] = {}

        total_orig_chars = 0
        total_norm_chars = 0
        total_changed_chars = 0
        unaligned_chapters: list[str] = []

        for rec in chapters:
            text_cleaned = rec["text_cleaned"]
            res = normalize_chapter_traditional(text_cleaned, approved_map, unapproved_map)
            total_orig_chars += len(text_cleaned)
            total_norm_chars += len(res["text_normalized"])
            total_changed_chars += len(res["conversions"])

            if not res["alignment_reliable"]:
                unaligned_chapters.append(rec["chapter_id"])

            for orig_s, norm_s, src, ex_o, ex_n in res["conversions"]:
                key = (orig_s, norm_s, src)
                conv_counts[key] += 1
                if key not in conv_examples:
                    conv_examples[key] = (ex_o, ex_n)

            for ch, cat, ex in res["unresolved"]:
                ukey = (ch, cat)
                unres_counts[ukey] += 1
                if ukey not in unres_examples:
                    unres_examples[ukey] = ex

            norm_records.append(
                {
                    "novel_id": novel_id,
                    "chapter_id": rec["chapter_id"],
                    "chapter_title": rec["chapter_title"],
                    "text_cleaned_original": text_cleaned,
                    "text_normalized": res["text_normalized"],
                    "alignment_reliable": res["alignment_reliable"],
                    "length_diff": res["length_diff"],
                    "span_alignment": res["span_alignment"],
                }
            )

        out_path = get_novel_stage_file(paths["normalized_dir"], novel_id, "normalized.jsonl", pilot)
        write_jsonl(out_path, norm_records)
        normalized_corpus[novel_id] = norm_records

        summary_rows.append(
            {
                "novel_id": novel_id,
                "unicode_normalization": cfg.UNICODE_NORMALIZATION,
                "opencc_enabled": str(cfg.USE_OPENCC).lower(),
                "variant_mapping_enabled": str(cfg.ENABLE_VARIANT_MAPPING).lower(),
                "approved_mappings_applied": len(approved_map),
                "chapters_processed": len(norm_records),
                "cleaned_char_count": total_orig_chars,
                "normalized_char_count": total_norm_chars,
                "length_change": total_norm_chars - total_orig_chars,
                "changed_character_occurrences": total_changed_chars,
                "unique_conversion_pairs": len(conv_counts),
                "unresolved_variant_occurrences": sum(unres_counts.values()),
                "unique_unresolved_characters": len({k[0] for k in unres_counts}),
                "chapters_with_non_1to1_alignment": ",".join(unaligned_chapters) if unaligned_chapters else "none",
            }
        )

        for (orig_s, norm_s, src), freq in conv_counts.most_common():
            ex_o, ex_n = conv_examples[(orig_s, norm_s, src)]
            conversion_log_rows.append(
                {
                    "novel_id": novel_id,
                    "original_form": orig_s,
                    "normalized_form": norm_s,
                    "frequency": freq,
                    "mapping_source": src,
                    "example_original_context": ex_o,
                    "example_normalized_context": ex_n,
                }
            )

        for (ch, cat), freq in unres_counts.most_common():
            suggested = unapproved_map[ch]["target_char"] if ch in unapproved_map else ""
            unresolved_rows.append(
                {
                    "novel_id": novel_id,
                    "character": ch,
                    "unicode_codepoint": f"U+{ord(ch):04X}",
                    "unicode_name": unicodedata.name(ch, "UNKNOWN"),
                    "category": cat,
                    "frequency": freq,
                    "example_context": unres_examples[(ch, cat)],
                    "suggested_target": suggested,
                    "review_status": "pending_manual_review",
                }
            )

        logger.info(
            "[%s] Normalized %d chapters -> %s | changed_chars=%d, length_diff=%d, unique_unresolved=%d",
            novel_id,
            len(norm_records),
            out_path,
            total_changed_chars,
            total_norm_chars - total_orig_chars,
            len({k[0] for k in unres_counts}),
        )

    write_csv_rows(
        paths["results_dir"] / "normalization_summary.csv",
        [
            "novel_id",
            "unicode_normalization",
            "opencc_enabled",
            "variant_mapping_enabled",
            "approved_mappings_applied",
            "chapters_processed",
            "cleaned_char_count",
            "normalized_char_count",
            "length_change",
            "changed_character_occurrences",
            "unique_conversion_pairs",
            "unresolved_variant_occurrences",
            "unique_unresolved_characters",
            "chapters_with_non_1to1_alignment",
        ],
        summary_rows,
    )
    write_csv_rows(
        paths["results_dir"] / "character_conversion_log.csv",
        [
            "novel_id",
            "original_form",
            "normalized_form",
            "frequency",
            "mapping_source",
            "example_original_context",
            "example_normalized_context",
        ],
        conversion_log_rows,
    )
    write_csv_rows(
        paths["results_dir"] / "unresolved_variant_characters.csv",
        [
            "novel_id",
            "character",
            "unicode_codepoint",
            "unicode_name",
            "category",
            "frequency",
            "example_context",
            "suggested_target",
            "review_status",
        ],
        unresolved_rows,
    )
    return normalized_corpus


if __name__ == "__main__":
    run_normalization(pilot=False)
