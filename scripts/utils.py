"""Shared utilities for logging, file I/O, CJK detection, and Chinese numeral parsing."""

from __future__ import annotations

import csv
import json
import logging
import re
import sys
from pathlib import Path
from typing import Any, Iterable

# Ensure project root is importable when scripts are invoked directly
PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config  # noqa: E402


CHINESE_DIGITS = {
    "零": 0,
    "〇": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "兩": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}
CHINESE_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000, "萬": 10000}

SENTENCE_END_CHARS = set("。！？；!?\n")
PUNCTUATION_AND_SPACE_RE = re.compile(
    r'^[\s\u3000\u2000-\u206F\u3000-\u303F\uFF00-\uFFEF!"#$%&\'()*+,\-./:;<=>?@\[\\\]^_`{|}~—…·•「」『』《》〈〉【】（）()“”‘’]+$'
)


def setup_logger(name: str, logs_dir: Path) -> logging.Logger:
    """Configure a UTF-8 file + console logger."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = logging.FileHandler(
        logs_dir / f"{name}.log", encoding=config.ENCODING
    )
    file_handler.setFormatter(formatter)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def ensure_directories(paths: dict[str, Path]) -> None:
    """Create output and intermediate directories using pathlib."""
    dir_keys = [
        "raw_dir",
        "processed_dir",
        "output_dir",
        "data_dir",
        "cleaned_dir",
        "normalized_dir",
        "tokenized_dir",
        "lexicon_dir",
        "results_dir",
        "logs_dir",
    ]
    for key in dir_keys:
        paths[key].mkdir(parents=True, exist_ok=True)


def is_cjk_char(ch: str) -> bool:
    """Return True if ch is a CJK Unified Ideograph (including extensions and compatibility)."""
    if len(ch) != 1:
        return False
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0x20000 <= cp <= 0x2A6DF
        or 0x2A700 <= cp <= 0x2B73F
        or 0x2B740 <= cp <= 0x2B81F
        or 0x2B820 <= cp <= 0x2CEAF
        or 0x2CEB0 <= cp <= 0x2EBEF
        or 0x30000 <= cp <= 0x3134F
        or 0xF900 <= cp <= 0xFAFF
        or 0x2F800 <= cp <= 0x2FA1F
    )


def count_cjk_chars(text: str) -> int:
    """Count CJK ideographs in text."""
    return sum(1 for ch in text if is_cjk_char(ch))


def is_lexical_token(token: str) -> bool:
    """Return True if a token contains lexical characters rather than pure punctuation/whitespace."""
    if not token or not token.strip():
        return False
    return not bool(PUNCTUATION_AND_SPACE_RE.match(token))


def parse_chinese_number(num_str: str) -> int | None:
    """Convert Arabic digits or Chinese chapter numerals (e.g., 一百二十) into an integer."""
    s = num_str.strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)

    total = 0
    section = 0
    current = 0
    has_digit = False
    for ch in s:
        if ch in CHINESE_DIGITS:
            current = CHINESE_DIGITS[ch]
            has_digit = True
        elif ch in CHINESE_UNITS:
            unit = CHINESE_UNITS[ch]
            if unit == 10000:
                section = (section + current) * unit
                total += section
                section = 0
                current = 0
            else:
                if current == 0 and unit == 10 and not has_digit:
                    current = 1
                section += current * unit
                current = 0
            has_digit = True
        else:
            return None
    return total + section + current


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a UTF-8 JSONL file into a list of dicts."""
    records: list[dict[str, Any]] = []
    with path.open("r", encoding=config.ENCODING) as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                records.append(json.loads(stripped))
    return records


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    """Write dicts to a UTF-8 JSONL file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=config.ENCODING) as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    """Read a UTF-8 CSV file as a list of dictionaries."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv_rows(
    path: Path, fieldnames: list[str], rows: Iterable[dict[str, Any]]
) -> None:
    """Write dictionaries to a UTF-8 CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=config.ENCODING, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def detect_and_read_text(path: Path) -> tuple[str, str]:
    """Read text file trying common Chinese encodings without modifying the source file."""
    raw_bytes = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "big5"):
        try:
            return raw_bytes.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace"), "utf-8-with-replacement"


def get_novel_stage_file(base_dir: Path, novel_id: str, suffix: str, pilot: bool) -> Path:
    """Return consistent per-novel stage output file path (separating pilot outputs)."""
    prefix = f"{novel_id}_pilot" if pilot else novel_id
    return base_dir / f"{prefix}_{suffix}"


def split_sentence_spans(text: str) -> list[tuple[int, int]]:
    """Split text into sentence/line character spans [start, end) preserving all offsets."""
    spans: list[tuple[int, int]] = []
    start = 0
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch in SENTENCE_END_CHARS:
            end = i + 1
            # Include trailing closing quotes/brackets attached to sentence ending punctuation
            while end < n and text[end] in "”’」』）】》〉\"'":
                end += 1
            if end > start:
                spans.append((start, end))
            start = end
            i = end
            continue
        i += 1
    if start < n:
        spans.append((start, n))
    return spans
