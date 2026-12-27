"""Stage 1B: Conservative text cleaning preserving literary content, poems, and chapter boundaries."""

from __future__ import annotations

import hashlib
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config  # noqa: E402
from scripts.utils import (  # noqa: E402
    ensure_directories,
    get_novel_stage_file,
    setup_logger,
    write_jsonl,
)

# Clearly identifiable ctext.org / webpage boilerplate patterns (line-level)
BOILERPLATE_LINE_PATTERNS = [
    re.compile(r"^\s*中國哲學書電子化計劃\s*$"),
    re.compile(r"^\s*中国哲学书电子化计划\s*$"),
    re.compile(r"^\s*Chinese Text Project\s*$", re.IGNORECASE),
    re.compile(r"https?://(?:ctext\.org|www\.ctext\.org|www\.sxcnw\.org|m\.sxcnw\.org|www\.isyd\.net)\S*", re.IGNORECASE),
    re.compile(r"小说下载尽在.*书香中文网"),
    re.compile(r"^\s*-{5,}.*-{5,}\s*$"),
    re.compile(r"^\s*-*《全本校对》-*\s*$"),
    re.compile(r"^\s*本书由爱上阅读的网友搜集整理"),
    re.compile(r"^\s*声明：本书来自互联网"),
    re.compile(r"^\s*敬告：请在下载后的24小时内删除"),
    re.compile(r"^\s*[（(]本章完[)）]\s*$"),
    re.compile(r"^\s*(?:Copyright|版權所有|版权所有)\b.*$", re.IGNORECASE),
    re.compile(r"^\s*(?:跳轉至|跳转至|上一回|下一回|返回目錄|返回目录|打開字典|打开字典|電子圖書館|电子图书馆)\s*$"),
    re.compile(r"^\s*(?:先秦兩漢|先秦两汉|宋明|清代|維基|维基|討論區|讨论区)\s*$"),
]

# Clearly editorial bracketed annotations (e.g. "【校】...", "[校勘记：...]")
CLEAR_EDITORIAL_ANNOTATION_RE = re.compile(
    r"(?:【\s*(?:校|校記|校记|校勘|按|案|編者按|编者按|注|註)\s*[：:]?[^】]{1,200}】|"
    r"\[\s*(?:校|校記|校记|校勘|Editor'?s?\s*note)\s*[：:]?[^\]]{1,200}\])",
    re.IGNORECASE,
)

# Ambiguous bracketed or parenthetical notes (could be literary commentary/interlinear text)
AMBIGUOUS_ANNOTATION_RE = re.compile(r"(?:【[^】]{2,120}】|〔[^〕]{2,120}〕|\[\s*[^\]\d]{2,120}\s*\])")

# Chapter title line if accidentally repeated at top of chapter body
REPEAT_TITLE_LINE_RE = re.compile(
    r"^\s*(?:第\s*[一二三四五六七八九十百千万零〇兩两0-9]+\s*[回囬章节卷][^\r\n]*|Chapter\s+[0-9]+[^\r\n]*)\s*$"
)

HTML_LOOKALIKE_RE = re.compile(r"<(?:!DOCTYPE|html|head|body|div|p|br|span|table|tr|td|a|script|style)\b", re.IGNORECASE)


def remove_invisible_control_chars(text: str) -> tuple[str, int]:
    """Remove invisible control/format characters while keeping newlines and tabs."""
    kept: list[str] = []
    removed = 0
    for ch in text:
        if ch in ("\n", "\r", "\t"):
            kept.append(ch)
            continue
        cat = unicodedata.category(ch)
        if cat in ("Cc", "Cf"):
            removed += 1
            continue
        kept.append(ch)
    return "".join(kept), removed


def strip_html_if_present(raw_text: str) -> tuple[str, bool]:
    """Extract main literary text from HTML if HTML tags are detected."""
    if not HTML_LOOKALIKE_RE.search(raw_text):
        return raw_text, False

    soup = BeautifulSoup(raw_text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
        tag.decompose()

    # Prefer ctext content paragraphs (td.ctext) if present to avoid translation/UI chrome
    ctext_cells = soup.select("td.ctext")
    if ctext_cells:
        paragraphs = [cell.get_text("", strip=True) for cell in ctext_cells if cell.get_text(strip=True)]
        return "\n".join(paragraphs), True

    # Prefer ctext content containers if present
    main_container = (
        soup.find(id="content3")
        or soup.find(id="content2")
        or soup.find(id="content")
        or soup.body
        or soup
    )
    # Remove known CTP navigation/menu divs if present
    for cls_name in ("menubar", "navigation", "ctext_nav", "noprint", "copyright"):
        for node in main_container.find_all(class_=cls_name):
            node.decompose()

    return main_container.get_text("\n"), True


def clean_chapter_text(
    text_original: str, chapter_title: str
) -> tuple[str, list[str], dict[str, int]]:
    """Clean one chapter conservatively, preserving dialogue, poems, and rare characters."""
    flags: list[str] = []
    stats = {"html_stripped": 0, "control_chars_removed": 0, "boilerplate_lines_removed": 0, "editorial_notes_removed": 0}

    working, had_html = strip_html_if_present(text_original)
    if had_html:
        stats["html_stripped"] = 1

    # Normalize line endings before line-level filtering
    working = working.replace("\r\n", "\n").replace("\r", "\n")
    working, ctrl_removed = remove_invisible_control_chars(working)
    stats["control_chars_removed"] = ctrl_removed

    # Remove clearly identifiable editorial annotations; flag ambiguous bracketed passages
    working, ed_count = CLEAR_EDITORIAL_ANNOTATION_RE.subn("", working)
    stats["editorial_notes_removed"] = ed_count

    ambiguous_matches = AMBIGUOUS_ANNOTATION_RE.findall(working)
    if ambiguous_matches:
        sample_notes = "; ".join(ambiguous_matches[:3])
        flags.append(f"ambiguous_bracketed_passage_retained: {sample_notes}")

    # Line-by-line cleaning preserving paragraph structure
    cleaned_lines: list[str] = []
    norm_title = re.sub(r"\s+", "", chapter_title or "")
    lines_list = working.split("\n")
    skip_next_subtitle = False
    for idx, line in enumerate(lines_list):
        # Strip leading/trailing spaces/fullwidth spaces per line, collapse internal multi-spaces
        stripped = re.sub(r"[ \t\u3000]+", " ", line).strip()

        if any(pat.search(stripped) for pat in BOILERPLATE_LINE_PATTERNS):
            stats["boilerplate_lines_removed"] += 1
            continue

        if skip_next_subtitle:
            skip_next_subtitle = False
            if stripped and norm_title and re.sub(r"\s+", "", stripped) in norm_title:
                continue

        # Exclude repeated chapter title (or split 2-line calibre_5 title) at start of body
        if idx < 4 and stripped:
            comp = re.sub(r"\s+", "", stripped)
            if norm_title and comp == norm_title:
                continue
            if REPEAT_TITLE_LINE_RE.match(stripped) and len(stripped) < 80:
                if norm_title and comp in norm_title and comp != norm_title:
                    skip_next_subtitle = True
                continue

        cleaned_lines.append(stripped)

    # Rejoin hard-wrapped mid-sentence lines (e.g. 36-char line breaks in plain-text editions)
    terminal_chars = set("。！？；：.!?”’」』")
    leading_punct = set("，。！？；：、”’」』")
    merged_lines: list[str] = []
    for stripped in cleaned_lines:
        if not stripped:
            merged_lines.append("")
            continue
        if merged_lines and merged_lines[-1]:
            prev = merged_lines[-1]
            prev_last = prev[-1]
            should_join = (
                stripped[0] in leading_punct
                or (prev_last not in terminal_chars and prev_last not in "，、" and len(prev) >= 26)
                or (prev_last in "，、" and 30 <= len(prev) <= 45)
            )
            if should_join:
                merged_lines[-1] = prev + stripped
                continue
        merged_lines.append(stripped)

    # Collapse 3+ consecutive newlines to 2 (preserving paragraph boundaries)
    cleaned_text = "\n".join(merged_lines)
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text).strip()

    if "\ufffd" in cleaned_text:
        flags.append("contains_unicode_replacement_char")
    if re.search(r"<[a-zA-Z][^>]{0,60}>", cleaned_text):
        flags.append("possible_residual_html_or_angle_brackets")

    return cleaned_text, flags, stats


def run_cleaning(
    collected: dict[str, list[dict[str, Any]]], pilot: bool = False
) -> dict[str, list[dict[str, Any]]]:
    """Clean collected chapters for all novels and write JSONL outputs."""
    paths = config.get_paths()
    ensure_directories(paths)
    logger = setup_logger("02_clean_text", paths["logs_dir"])

    cleaned_corpus: dict[str, list[dict[str, Any]]] = {}

    for novel_id, chapters in collected.items():
        seen_hashes: dict[str, str] = {}
        novel_records: list[dict[str, Any]] = []
        total_ctrl = 0
        total_bp = 0
        total_ed = 0
        flagged_chapters = 0

        for idx, chap in enumerate(chapters, start=1):
            chap_id = str(chap.get("chapter_id") or f"{idx:03d}")
            chap_title = str(chap.get("chapter_title") or "").strip()
            text_orig = str(chap.get("text_original") or "")

            text_cleaned, flags, stats = clean_chapter_text(text_orig, chap_title)
            total_ctrl += stats["control_chars_removed"]
            total_bp += stats["boilerplate_lines_removed"]
            total_ed += stats["editorial_notes_removed"]

            # Detect duplicate chapter content transparently (do not silently drop!)
            if len(text_cleaned) >= 50:
                digest = hashlib.sha256(text_cleaned.encode("utf-8")).hexdigest()[:16]
                if digest in seen_hashes:
                    flags.append(f"duplicate_content_of_chapter_{seen_hashes[digest]}")
                    logger.warning(
                        "[%s] Chapter %s has identical cleaned text to chapter %s (retained and flagged).",
                        novel_id,
                        chap_id,
                        seen_hashes[digest],
                    )
                else:
                    seen_hashes[digest] = chap_id

            if not text_cleaned.strip():
                flags.append("empty_cleaned_chapter")

            if flags:
                flagged_chapters += 1

            novel_records.append(
                {
                    "novel_id": novel_id,
                    "chapter_id": chap_id,
                    "chapter_title": chap_title,
                    "text_original": text_orig,
                    "text_cleaned": text_cleaned,
                    "review_flags": flags,
                }
            )

        out_path = get_novel_stage_file(paths["cleaned_dir"], novel_id, "cleaned.jsonl", pilot)
        write_jsonl(out_path, novel_records)
        cleaned_corpus[novel_id] = novel_records
        logger.info(
            "[%s] Cleaned %d chapters -> %s | ctrl_removed=%d, boilerplate_lines=%d, editorial_notes=%d, flagged=%d",
            novel_id,
            len(novel_records),
            out_path,
            total_ctrl,
            total_bp,
            total_ed,
            flagged_chapters,
        )

    return cleaned_corpus


if __name__ == "__main__":
    import importlib

    collect_mod = importlib.import_module("scripts.01_collect_corpus")
    collected_data = collect_mod.run_collection(pilot=False)
    run_cleaning(collected_data, pilot=False)
