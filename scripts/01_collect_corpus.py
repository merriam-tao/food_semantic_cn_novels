"""Stage 1A: Corpus validation, respectful collection from Chinese Text Project, and metadata audit."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config  # noqa: E402
from scripts.utils import (  # noqa: E402
    detect_and_read_text,
    ensure_directories,
    parse_chinese_number,
    read_jsonl,
    setup_logger,
    write_csv_rows,
    write_jsonl,
)

CHAPTER_HEADING_RE = re.compile(
    r"^\s*(?:【?\s*)?(第\s*([一二三四五六七八九十百千万零〇兩两0-9]+)\s*[回囬章节卷](?:$|[\s\u3000:：]([^\r\n]*))|"
    r"Chapter\s+([0-9]+)\b([^\r\n]*))",
    re.MULTILINE,
)

CAPTCHA_OR_BLOCK_MARKERS = (
    "captcha",
    "recaptcha",
    "turnstile",
    "verify you are human",
    "are you human",
    "access denied",
    "rate limit",
    "too many requests",
    "robot check",
    "please log in to access",
    "err_requires_authentication",
    "請輸入驗證碼",
    "请输入验证码",
    "訪問頻率過高",
    "访问频率过高",
    "系統檢測到異常",
)


def extract_chapters_from_text(raw_text: str) -> list[dict[str, Any]]:
    """Split a plain-text novel into chapter dicts while preserving original text."""
    matches = list(CHAPTER_HEADING_RE.finditer(raw_text))
    if not matches:
        return [
            {
                "chapter_num": 1,
                "chapter_id": "001",
                "chapter_title": "",
                "text_original": raw_text,
            }
        ]

    chapters: list[dict[str, Any]] = []
    # Check if there is literary front matter (e.g. 序/楔子) before chapter 1; ignore pure e-book headers
    first_start = matches[0].start()
    preamble = raw_text[:first_start].strip()
    if len(preamble) > 200 and any(k in preamble for k in ("楔子", "自序", "原序", "序曰")):
        chapters.append(
            {
                "chapter_num": 0,
                "chapter_id": "000_preamble",
                "chapter_title": "PREAMBLE_OR_FRONT_MATTER",
                "text_original": raw_text[:first_start],
            }
        )

    for idx, m in enumerate(matches):
        body_start = m.end()
        body_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
        num_token = m.group(2) or m.group(4) or ""
        parsed_num = parse_chinese_number(num_token)
        chap_num = parsed_num if parsed_num is not None else (idx + 1)
        heading_line = m.group(0).strip()
        body_text = raw_text[body_start:body_end]
        chapters.append(
            {
                "chapter_num": chap_num,
                "chapter_id": f"{chap_num:03d}",
                "chapter_title": heading_line,
                "text_original": body_text,
            }
        )
    return chapters


def load_local_novel(novel_path: Path) -> tuple[list[dict[str, Any]], str, str, str]:
    """Load a local novel file or directory without modifying it.

    Returns (chapters, encoding_detected, edition_hint, raw_structure_type).
    """
    if novel_path.is_dir():
        files = sorted(
            [p for p in novel_path.iterdir() if p.is_file() and p.suffix.lower() in {".txt", ".html", ".htm", ".json", ".jsonl"}]
        )
        if not files:
            raise FileNotFoundError(f"No readable text/html/json files found in directory: {novel_path}")
        chapters: list[dict[str, Any]] = []
        encodings: set[str] = set()
        skipped_paratexts: list[str] = []
        for idx, fp in enumerate(files, start=1):
            if fp.suffix.lower() == ".jsonl":
                recs = read_jsonl(fp)
                chapters.extend(recs)
                encodings.add("utf-8")
            elif fp.suffix.lower() == ".json":
                data = json.loads(fp.read_text(encoding=config.ENCODING))
                if isinstance(data, list):
                    chapters.extend(data)
                else:
                    chapters.append(data)
                encodings.add("utf-8")
            else:
                text, enc = detect_and_read_text(fp)
                encodings.add(enc)
                if fp.suffix.lower() in {".html", ".htm"}:
                    soup = BeautifulSoup(text, "html.parser")
                    body_text = soup.body.get_text("\n", strip=True) if soup.body else soup.get_text("\n", strip=True)
                    lines = [ln.strip() for ln in body_text.splitlines() if ln.strip()]
                    first_line = lines[0] if lines else ""
                    m_chap = re.match(
                        r"^第\s*([一二三四五六七八九十百千万零〇兩两0-9]+)\s*[回囬章节卷](?:$|[\s\u3000:：](.*))",
                        first_line,
                    )
                    if not m_chap:
                        skipped_paratexts.append(fp.name)
                        continue
                    chap_num = parse_chinese_number(m_chap.group(1)) or (len(chapters) + 1)
                    if not (m_chap.group(2) and m_chap.group(2).strip()) and len(lines) > 1:
                        chap_title = f"{first_line} {lines[1]}"
                    else:
                        chap_title = first_line
                    chapters.append(
                        {
                            "chapter_num": chap_num,
                            "chapter_id": f"{chap_num:03d}",
                            "chapter_title": chap_title,
                            "text_original": text,
                        }
                    )
                else:
                    sub_chaps = extract_chapters_from_text(text)
                    if len(sub_chaps) == 1 and not sub_chaps[0]["chapter_title"]:
                        sub_chaps[0]["chapter_num"] = idx
                        sub_chaps[0]["chapter_id"] = f"{idx:03d}"
                        sub_chaps[0]["chapter_title"] = fp.stem
                    chapters.extend(sub_chaps)
        edition_note = f"local_dir ({len(chapters)} chapters"
        if skipped_paratexts:
            edition_note += f", {len(skipped_paratexts)} paratext/divider files excluded"
        edition_note += ")"
        return chapters, ",".join(sorted(encodings)), edition_note, "directory"

    suffix = novel_path.suffix.lower()
    if suffix == ".jsonl":
        recs = read_jsonl(novel_path)
        return recs, "utf-8", "local_jsonl", "jsonl"
    if suffix == ".json":
        text, enc = detect_and_read_text(novel_path)
        data = json.loads(text)
        chapters = data if isinstance(data, list) else data.get("chapters", [data])
        return chapters, enc, "local_json", "json"
    if suffix in {".html", ".htm"}:
        text, enc = detect_and_read_text(novel_path)
        soup = BeautifulSoup(text, "html.parser")
        plain = soup.get_text("\n")
        chapters = extract_chapters_from_text(plain)
        return chapters, enc, "local_html", "html"

    text, enc = detect_and_read_text(novel_path)
    chapters = extract_chapters_from_text(text)
    return chapters, enc, f"local_txt ({novel_path.name})", "txt"


def inspect_chapter_completeness(
    chapters: list[dict[str, Any]], expected_count: int | None
) -> tuple[int, str, str, int]:
    """Inspect chapter numbers and content hashes for missing or duplicate chapters."""
    numbered = [c for c in chapters if isinstance(c.get("chapter_num"), int) and c["chapter_num"] > 0]
    nums = [c["chapter_num"] for c in numbered]
    actual_count = len(numbered) if numbered else len(chapters)

    missing_list: list[int] = []
    if nums:
        upper = max(expected_count or 0, max(nums))
        present_set = set(nums)
        missing_list = [n for n in range(1, upper + 1) if n not in present_set]

    order_anomalies: list[str] = []
    for prev_n, curr_n in zip(nums, nums[1:]):
        if curr_n < prev_n:
            order_anomalies.append(f"{prev_n}->{curr_n}")

    num_counts = Counter(nums)
    dup_nums = [str(n) for n, cnt in sorted(num_counts.items()) if cnt > 1]

    # Also detect identical chapter bodies via content hash
    body_hashes: dict[str, list[str]] = {}
    for c in chapters:
        body = (c.get("text_original") or "").strip()
        if len(body) < 50:
            continue
        digest = hashlib.sha256(body.encode("utf-8", errors="ignore")).hexdigest()[:12]
        cid = str(c.get("chapter_id", "?"))
        body_hashes.setdefault(digest, []).append(cid)
    dup_bodies = ["=".join(ids) for ids in body_hashes.values() if len(ids) > 1]

    dup_summary_parts = []
    if dup_nums:
        dup_summary_parts.append("chapter_num:" + ",".join(dup_nums))
    if dup_bodies:
        dup_summary_parts.append("identical_body:" + ";".join(dup_bodies))
    if order_anomalies:
        dup_summary_parts.append("out_of_order:" + ",".join(order_anomalies))

    orig_char_count = sum(len(c.get("text_original") or "") for c in chapters)
    missing_str = ",".join(str(x) for x in missing_list) if missing_list else "none"
    dup_str = " | ".join(dup_summary_parts) if dup_summary_parts else "none"
    return actual_count, missing_str, dup_str, orig_char_count


def check_robots_allowed(url: str, user_agent: str) -> bool:
    """Check robots.txt permission before making automated HTTP requests."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        resp = requests.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            return rp.can_fetch(user_agent, url)
    except requests.RequestException:
        return True
    return True


def has_access_block(response: requests.Response) -> str | None:
    """Detect HTTP error codes, CAPTCHAs, or login/rate-limit walls without bypassing them."""
    if response.status_code in (401, 403, 429, 503):
        return f"HTTP {response.status_code}"
    lower = response.text.lower()
    for marker in CAPTCHA_OR_BLOCK_MARKERS:
        if marker in lower:
            return f"Blocked or verification marker detected: '{marker}'"
    return None


def collect_from_ctp(
    novel_id: str, url: str, raw_dir: Path, logger: Any
) -> tuple[list[dict[str, Any]] | None, str, str]:
    """Attempt respectful collection from a provided ctext.org URL.

    Returns (chapters_or_none, edition_info, status_note).
    Never bypasses CAPTCHA, login, or rate limits.
    """
    if config.is_placeholder(url) or not url.startswith(("http://", "https://")):
        return (
            None,
            "not_retrieved",
            "No valid local file and CTP_URLS contains an unfilled placeholder or invalid URL.",
        )

    if not check_robots_allowed(url, config.USER_AGENT):
        msg = f"[{novel_id}] robots.txt disallows automated fetching of {url}. Stopping automated download."
        logger.warning(msg)
        return None, "blocked_by_robots_txt", msg

    session = requests.Session()
    session.headers.update({"User-Agent": config.USER_AGENT})

    try:
        resp = session.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        msg = f"[{novel_id}] Network request failed for {url}: {exc}"
        logger.warning(msg)
        return None, "network_error", msg

    block_reason = has_access_block(resp)
    if block_reason:
        msg = (
            f"[{novel_id}] Access restricted at {url} ({block_reason}). "
            "Automated collection stopped per access rules. Please download the plain text "
            "manually in a browser and point NOVEL_PATHS['{novel_id}'] to the local file."
        )
        logger.warning(msg)
        return None, "access_restricted", msg

    resp.encoding = resp.apparent_encoding or "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    # Save raw index page unmodified for provenance
    index_out = raw_dir / f"{novel_id}_ctp_index.html"
    index_out.write_text(resp.text, encoding=config.ENCODING)

    # Extract chapter links inside CTP content area
    parsed_base = urlparse(url)
    base_prefix = parsed_base.path.rstrip("/")
    chapter_links: list[tuple[str, str]] = []
    seen_urls: set[str] = set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(url, href)
        p = urlparse(full_url)
        if p.netloc != parsed_base.netloc:
            continue
        if base_prefix and base_prefix in p.path and p.path.rstrip("/") != base_prefix:
            if full_url not in seen_urls and not any(x in p.path for x in ("login", "search", "dictionary", "faq")):
                seen_urls.add(full_url)
                chapter_links.append((a.get_text(" ", strip=True), full_url))

    if not chapter_links:
        # Check if the URL itself already holds full chapter text (e.g., single-page or plain text)
        text_div = soup.find(id="content3") or soup.find(id="content") or soup.body
        body_text = text_div.get_text("\n") if text_div else soup.get_text("\n")
        chapters = extract_chapters_from_text(body_text)
        if len(chapters) <= 1 and len(body_text.strip()) < 1000:
            msg = (
                f"[{novel_id}] Could not locate chapter links or full text at {url}. "
                "Please manually save the text locally and configure NOVEL_PATHS."
            )
            logger.warning(msg)
            return None, "no_chapters_detected", msg

        out_raw = raw_dir / f"{novel_id}_ctp_raw.jsonl"
        write_jsonl(out_raw, chapters)
        return chapters, "ctext_single_page", f"Saved unmodified raw text to {out_raw}"

    chapters: list[dict[str, Any]] = []
    raw_html_dir = raw_dir / f"{novel_id}_ctp_html"
    raw_html_dir.mkdir(parents=True, exist_ok=True)

    for idx, (link_title, chap_url) in enumerate(chapter_links, start=1):
        time.sleep(config.REQUEST_DELAY_SECONDS)
        try:
            c_resp = session.get(chap_url, timeout=config.REQUEST_TIMEOUT_SECONDS)
        except requests.RequestException as exc:
            logger.warning("[%s] Stopped at chapter %d (%s): %s", novel_id, idx, chap_url, exc)
            break

        c_block = has_access_block(c_resp)
        if c_block:
            logger.warning(
                "[%s] Access restricted at chapter %d (%s): %s. Stopping download.",
                novel_id,
                idx,
                chap_url,
                c_block,
            )
            return (
                None,
                "partial_access_restricted",
                f"Stopped at chapter {idx} due to {c_block}. Download manually instead.",
            )

        c_resp.encoding = c_resp.apparent_encoding or "utf-8"
        (raw_html_dir / f"{idx:03d}.html").write_text(c_resp.text, encoding=config.ENCODING)
        chapters.append(
            {
                "chapter_num": idx,
                "chapter_id": f"{idx:03d}",
                "chapter_title": link_title,
                "source_url": chap_url,
                "text_original": c_resp.text,
            }
        )

    if not chapters:
        return None, "empty_download", "No chapters were downloaded."

    out_raw = raw_dir / f"{novel_id}_ctp_raw.jsonl"
    write_jsonl(out_raw, chapters)
    return chapters, f"ctext_web ({len(chapters)} pages)", f"Downloaded {len(chapters)} chapters to {raw_html_dir}"


def run_collection(pilot: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Validate sources, collect/load novels, and write data/corpus_metadata.csv."""
    paths = config.get_paths()
    ensure_directories(paths)
    logger = setup_logger("01_collect_corpus", paths["logs_dir"])

    metadata_rows: list[dict[str, Any]] = []
    collected: dict[str, list[dict[str, Any]]] = {}
    today = dt.date.today().isoformat()

    for novel_id, meta in config.NOVEL_METADATA.items():
        local_raw_cfg = config.NOVEL_PATHS.get(novel_id, "")
        ctp_url = config.CTP_URLS.get(novel_id, "")
        local_path = None if config.is_placeholder(local_raw_cfg) else Path(local_raw_cfg).expanduser().resolve()

        chapters: list[dict[str, Any]] | None = None
        encoding_detected = ""
        edition = ""
        source_mode = ""
        notes = ""
        source_ref = ""

        if local_path is not None and local_path.exists():
            logger.info("[%s] Using existing local source without modifying: %s", novel_id, local_path)
            chapters, encoding_detected, edition, struct_type = load_local_novel(local_path)
            source_mode = f"local_{struct_type}"
            gh_url = getattr(config, "SOURCE_URLS", {}).get(novel_id, "")
            source_ref = gh_url or (str(local_path) if config.is_placeholder(ctp_url) else ctp_url)
            notes = f"Loaded directly from local path ({local_path})"
        else:
            if local_path is not None:
                logger.info("[%s] Local path does not exist yet: %s", novel_id, local_path)
            else:
                logger.info("[%s] NOVEL_PATHS[%s] not configured; checking CTP_URLS.", novel_id, novel_id)

            chapters, edition, notes = collect_from_ctp(novel_id, ctp_url, paths["raw_dir"], logger)
            encoding_detected = config.ENCODING if chapters else "unknown"
            source_mode = "ctp_download" if chapters else "missing_source"
            source_ref = ctp_url

        if chapters:
            actual_count, missing_str, dup_str, orig_chars = inspect_chapter_completeness(
                chapters, meta["expected_chapter_count"]
            )
            if pilot:
                # Keep first non-preamble chapter for pilot processing
                non_preamble = [c for c in chapters if c.get("chapter_num", 1) != 0]
                pilot_chaps = non_preamble[: config.PILOT_CHAPTER_COUNT] or chapters[:1]
                collected[novel_id] = pilot_chaps
            else:
                collected[novel_id] = chapters

            # Save a canonical raw-index JSONL reference in raw_dir ONLY if source was not already a local raw file
            # (We never overwrite user's local raw files!)
            logger.info(
                "[%s] chapters=%d (expected=%s), missing=%s, duplicates=%s, orig_chars=%d",
                novel_id,
                actual_count,
                meta["expected_chapter_count"],
                missing_str,
                dup_str,
                orig_chars,
            )
        else:
            actual_count = 0
            missing_str = "all"
            dup_str = "none"
            orig_chars = 0
            logger.error("[%s] Source unavailable: %s", novel_id, notes)

        metadata_rows.append(
            {
                "novel_id": novel_id,
                "chinese_title": meta["chinese_title"],
                "english_title": meta["english_title"],
                "author": meta["author"],
                "historical_period": meta["historical_period"],
                "source_url": source_ref,
                "text_edition": edition,
                "retrieval_date": today,
                "expected_chapter_count": meta["expected_chapter_count"],
                "actual_chapter_count": actual_count,
                "missing_chapters": missing_str,
                "duplicate_chapters": dup_str,
                "original_character_count": orig_chars,
                "encoding_detected": encoding_detected,
                "source_mode": source_mode,
                "notes": notes,
            }
        )

    fieldnames = [
        "novel_id",
        "chinese_title",
        "english_title",
        "author",
        "historical_period",
        "source_url",
        "text_edition",
        "retrieval_date",
        "expected_chapter_count",
        "actual_chapter_count",
        "missing_chapters",
        "duplicate_chapters",
        "original_character_count",
        "encoding_detected",
        "source_mode",
        "notes",
    ]
    write_csv_rows(paths["metadata_csv"], fieldnames, metadata_rows)
    logger.info("Wrote corpus metadata to %s", paths["metadata_csv"])
    return collected


if __name__ == "__main__":
    run_collection(pilot=False)
