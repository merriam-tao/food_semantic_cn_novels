"""Traditional Chinese Stage 1D & 1E: Jieba tokenization with dict.txt.big.

Reuses tokenization, offset-tracking, and review-sampling functions from
scripts/04_tokenize.py while configuring Jieba with dict.txt.big and the
Traditional Chinese custom food dictionary.
"""

from __future__ import annotations

import importlib
import json
import random
import sys
from pathlib import Path
from typing import Any

import jieba

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config_traditional as cfg  # noqa: E402
from scripts.utils import (  # noqa: E402
    count_cjk_chars,
    get_novel_stage_file,
    is_lexical_token,
    read_csv_rows,
    read_jsonl,
    setup_logger,
    write_csv_rows,
    write_jsonl,
)

# Reuse tested helpers from the original Stage 1D script
orig_tok = importlib.import_module("scripts.04_tokenize")


def build_traditional_tokenizer(logger: Any) -> tuple[jieba.Tokenizer, str, int]:
    """Initialize Jieba with dict.txt.big and Traditional Chinese userdict."""
    big_dict = cfg.JIEBA_BIG_DICT_PATH
    if big_dict.exists():
        tokenizer = jieba.Tokenizer(dictionary=str(big_dict))
        dict_used = str(big_dict)
    elif cfg.ALLOW_DEFAULT_JIEBA_DICT_FALLBACK:
        logger.warning(
            "dict.txt.big not found at %s; falling back to default Jieba dict.txt "
            "(ALLOW_DEFAULT_JIEBA_DICT_FALLBACK=True).",
            big_dict,
        )
        tokenizer = jieba.Tokenizer()
        dict_used = "jieba_default_dict.txt"
    else:
        raise FileNotFoundError(
            f"Traditional Chinese Jieba dictionary not found at:\n  {big_dict}\n"
            "Download dict.txt.big from the official Jieba repository:\n"
            "  https://raw.githubusercontent.com/fxsjy/jieba/master/extra_dict/dict.txt.big\n"
            "and place it at the path above (see README_TRADITIONAL.md)."
        )

    tokenizer.initialize()
    userdict_entries = 0
    if cfg.USERDICT_TXT.exists():
        tokenizer.load_userdict(str(cfg.USERDICT_TXT))
        userdict_entries = sum(
            1
            for line in cfg.USERDICT_TXT.read_text(encoding=cfg.ENCODING).splitlines()
            if line.strip() and not line.strip().startswith("#")
        )
    else:
        logger.warning("User dictionary not found: %s", cfg.USERDICT_TXT)

    return tokenizer, dict_used, userdict_entries


def run_tokenization(pilot: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Tokenize Traditional Chinese normalized chapters using dict.txt.big."""
    paths = cfg.ensure_output_directories()
    logger = setup_logger("04_tokenize_traditional", paths["logs_dir"])

    # Point original module's config ref to config_traditional so HMM matches
    orig_tok.config = cfg

    jieba_ver = orig_tok.get_jieba_version()
    tokenizer, dict_used, userdict_entries = build_traditional_tokenizer(logger)
    logger.info(
        "Jieba version=%s | dict=%s | HMM=%s | userdict=%s (%d entries)",
        jieba_ver,
        dict_used,
        cfg.JIEBA_HMM,
        cfg.USERDICT_TXT,
        userdict_entries,
    )

    meta_by_id: dict[str, dict[str, str]] = {}
    if paths["metadata_csv"].exists():
        for row in read_csv_rows(paths["metadata_csv"]):
            meta_by_id[row["novel_id"]] = row

    norm_summary_by_id: dict[str, dict[str, str]] = {}
    norm_sum_path = paths["results_dir"] / "normalization_summary.csv"
    if norm_sum_path.exists():
        for row in read_csv_rows(norm_sum_path):
            norm_summary_by_id[row["novel_id"]] = row

    rng = random.Random(cfg.RANDOM_SEED)
    tokenized_corpus: dict[str, list[dict[str, Any]]] = {}
    stats_rows: list[dict[str, Any]] = []
    review_rows: list[dict[str, Any]] = []
    quality_report: dict[str, Any] = {
        "pipeline": "traditional_chinese",
        "jieba_version": jieba_ver,
        "jieba_dict": dict_used,
        "hmm": cfg.JIEBA_HMM,
        "userdict_entries": userdict_entries,
        "pilot_mode": pilot,
        "novels": {},
    }

    for novel_id, meta in cfg.NOVEL_METADATA.items():
        in_path = get_novel_stage_file(paths["normalized_dir"], novel_id, "normalized.jsonl", pilot)
        if not in_path.exists():
            logger.warning("[%s] Normalized file not found: %s", novel_id, in_path)
            continue

        norm_chapters = read_jsonl(in_path)
        tok_records: list[dict[str, Any]] = []
        txt_blocks: list[str] = []

        total_cleaned_chars = 0
        total_norm_chars = 0
        total_cjk_chars = 0
        total_lexical_tokens = 0
        vocab: set[str] = set()

        empty_chapters: list[str] = []
        short_chapters: list[str] = []
        long_chapters: list[str] = []
        residual_html_chapters: list[str] = []
        encoding_error_chapters: list[str] = []
        total_invalid_offsets = 0

        for rec in norm_chapters:
            chap_id = rec["chapter_id"]
            chap_title = rec["chapter_title"]
            text_orig = rec["text_cleaned_original"]
            text_norm = rec["text_normalized"]
            align_ok = bool(rec.get("alignment_reliable", True))
            span_align = rec.get("span_alignment", [])

            tokens, offsets, orig_offsets, readable_lines, invalid_offs = orig_tok.tokenize_chapter(
                tokenizer, text_norm, align_ok, span_align
            )
            total_invalid_offsets += invalid_offs

            total_cleaned_chars += len(text_orig)
            total_norm_chars += len(text_norm)
            total_cjk_chars += count_cjk_chars(text_norm)

            lex_tokens = [t for t in tokens if is_lexical_token(t)]
            total_lexical_tokens += len(lex_tokens)
            vocab.update(lex_tokens)

            if not text_norm.strip():
                empty_chapters.append(chap_id)
            elif len(text_norm) < cfg.MIN_CHAPTER_CHARS_WARNING:
                short_chapters.append(f"{chap_id}({len(text_norm)})")
            if len(text_norm) > cfg.MAX_CHAPTER_CHARS_WARNING:
                long_chapters.append(f"{chap_id}({len(text_norm)})")
            if orig_tok.RESIDUAL_HTML_RE.search(text_norm):
                residual_html_chapters.append(chap_id)
            if "\ufffd" in text_norm:
                encoding_error_chapters.append(chap_id)

            txt_blocks.append(f"=== {chap_id} {chap_title} ===\n" + "\n".join(readable_lines))
            tok_records.append(
                {
                    "novel_id": novel_id,
                    "chapter_id": chap_id,
                    "chapter_title": chap_title,
                    "text_cleaned_original": text_orig,
                    "text_normalized": text_norm,
                    "tokens": tokens,
                    "token_offsets": offsets,
                    "orig_token_offsets": orig_offsets,
                    "alignment_reliable": align_ok,
                }
            )

        out_jsonl = get_novel_stage_file(paths["tokenized_dir"], novel_id, "tokenized.jsonl", pilot)
        out_txt = get_novel_stage_file(paths["tokenized_dir"], novel_id, "tokenized.txt", pilot)
        write_jsonl(out_jsonl, tok_records)
        out_txt.write_text("\n\n".join(txt_blocks) + "\n", encoding=cfg.ENCODING)
        tokenized_corpus[novel_id] = tok_records

        m_row = meta_by_id.get(novel_id, {})
        ns_row = norm_summary_by_id.get(novel_id, {})
        orig_char_count = int(m_row.get("original_character_count") or total_cleaned_chars)
        norm_changes = int(ns_row.get("changed_character_occurrences") or 0)
        unres_count = int(ns_row.get("unresolved_variant_occurrences") or 0)
        unexpected_loss = (
            (orig_char_count - total_cleaned_chars) / orig_char_count
            if (not pilot and orig_char_count > 0)
            else 0.0
        )

        stats_rows.append(
            {
                "novel_id": novel_id,
                "novel_title": f"{meta['chinese_title']} ({meta['english_title']})",
                "chapter_count": len(tok_records),
                "original_character_count": orig_char_count if not pilot else total_cleaned_chars,
                "cleaned_character_count": total_cleaned_chars,
                "normalized_character_count": total_norm_chars,
                "chinese_character_count": total_cjk_chars,
                "total_lexical_tokens": total_lexical_tokens,
                "unique_lexical_tokens": len(vocab),
                "normalized_character_changes": norm_changes,
                "unresolved_variant_count": unres_count,
            }
        )

        quality_report["novels"][novel_id] = {
            "empty_chapters": empty_chapters,
            "missing_chapters": m_row.get("missing_chapters", "unknown"),
            "duplicate_chapters": m_row.get("duplicate_chapters", "unknown"),
            "encoding_error_chapters": encoding_error_chapters,
            "cleaning_text_loss_ratio": round(unexpected_loss, 4),
            "residual_html_chapters": residual_html_chapters,
            "abnormally_short_chapters": short_chapters,
            "abnormally_long_chapters": long_chapters,
            "unresolved_variant_occurrences": unres_count,
            "invalid_token_offsets": total_invalid_offsets,
        }

        sampled = orig_tok.sample_passages_for_review(
            novel_id, tok_records, rng, cfg.TOKENIZATION_REVIEW_PER_NOVEL
        )
        review_rows.extend(sampled)
        logger.info(
            "[%s] Tokenized %d chapters -> %s | lexical_tokens=%d, unique=%d, invalid_offsets=%d",
            novel_id,
            len(tok_records),
            out_jsonl,
            total_lexical_tokens,
            len(vocab),
            total_invalid_offsets,
        )

    write_csv_rows(
        paths["results_dir"] / "corpus_statistics.csv",
        [
            "novel_id",
            "novel_title",
            "chapter_count",
            "original_character_count",
            "cleaned_character_count",
            "normalized_character_count",
            "chinese_character_count",
            "total_lexical_tokens",
            "unique_lexical_tokens",
            "normalized_character_changes",
            "unresolved_variant_count",
        ],
        stats_rows,
    )
    review_path = paths["results_dir"] / "tokenization_review.csv"
    if orig_tok.has_existing_tokenization_review(review_path):
        logger.warning(
            "Existing manual annotations detected in %s. Skipping overwrite to protect human work.",
            review_path,
        )
    else:
        write_csv_rows(
            review_path,
            [
                "novel_id",
                "chapter_id",
                "original_passage",
                "normalized_passage",
                "tokenized_passage",
                "manual_review",
                "error_type",
                "notes",
            ],
            review_rows,
        )
    (paths["logs_dir"] / "quality_checks_report.json").write_text(
        json.dumps(quality_report, ensure_ascii=False, indent=2),
        encoding=cfg.ENCODING,
    )
    return tokenized_corpus


if __name__ == "__main__":
    run_tokenization(pilot=False)
