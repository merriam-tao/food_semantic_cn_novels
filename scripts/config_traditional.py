"""Centralized configuration for the Traditional Chinese literary corpus analysis pipeline.

Preserves all original experimental parameters, raw/cleaned corpus files, and
simplified-pipeline outputs. All outputs from this pipeline are written to
separate Traditional Chinese directories (output_traditional/, data/processed_traditional/,
logs_traditional/).
"""

from pathlib import Path

# ==============================================================================
# Core paths (relative to this config file so the project is portable on Windows)
# ==============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
# Reuse existing cleaned corpus files that preserve Traditional Chinese characters
CLEANED_DATA_DIR = PROJECT_ROOT / "data" / "processed" / "cleaned"
METADATA_CSV = PROJECT_ROOT / "data" / "corpus_metadata.csv"

# Separate intermediate & output directories (never overwrite previous results)
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed_traditional"
NORMALIZED_DIR = PROCESSED_DIR / "normalized"
TOKENIZED_DIR = PROCESSED_DIR / "tokenized"

LEXICON_DIR = PROJECT_ROOT / "lexicon_traditional"
OUTPUT_DIR = PROJECT_ROOT / "output_traditional"
FIGURES_DIR = OUTPUT_DIR / "figures"
#REPORT_MATERIALS_DIR = OUTPUT_DIR / "report_materials"
LOGS_DIR = PROJECT_ROOT / "logs_traditional"

# ==============================================================================
# Dictionary and lexicon paths
# ==============================================================================

# Jieba traditional Chinese dictionary (download dict.txt.big per README_TRADITIONAL.md)
JIEBA_BIG_DICT_PATH = LEXICON_DIR / "dict.txt.big"
# Optional fallback to Jieba's built-in dict.txt ONLY if explicitly allowed
ALLOW_DEFAULT_JIEBA_DICT_FALLBACK = False

USERDICT_TXT = LEXICON_DIR / "jieba_userdict.txt"
FOOD_LEXICON_CSV = LEXICON_DIR / "food_lexicon.csv"
VARIANT_MAP_CSV = LEXICON_DIR / "variant_character_map.csv"
FILTERING_RULES_JSON = LEXICON_DIR / "filtering_rules.json"
CONTEXT_STOPWORDS_TXT = LEXICON_DIR / "context_stopwords.txt"
CANDIDATE_REVIEW_CSV = OUTPUT_DIR / "candidate_lexicon_review.csv"

# Raw novel source paths (only used if --recollect-from-raw is explicitly passed)
NOVEL_PATHS = {
    "JPM": RAW_DATA_DIR / "JPM_github",
    "RS": RAW_DATA_DIR / "RS_github",
    "RLC": RAW_DATA_DIR / "RLC_github",
}

# ==============================================================================
# Normalization settings (NO traditional-to-simplified conversion)
# ==============================================================================

ENCODING = "utf-8"
UNICODE_NORMALIZATION = "NFC"
USE_OPENCC = False  # Explicitly disabled for the Traditional Chinese pipeline

# Historical character variant mapping is optional and OFF by default.
# Even when enabled, only rows with approved=true in variant_character_map.csv
# are applied, and semantically distinct characters below are NEVER mapped.
ENABLE_VARIANT_MAPPING = False
PROTECTED_DISTINCT_CHARS = frozenset({"麵", "面", "穀", "谷", "薑", "姜"})

# ==============================================================================
# Tokenization settings (Jieba, CPU-only, deterministic)
# ==============================================================================

JIEBA_HMM = False
JIEBA_CUT_ALL = False

# ==============================================================================
# Lexicon seeds and preserved experimental parameters
# ==============================================================================

SEED_WORDS = {
    "rice": ["米", "飯", "粥"],
    "wheat": ["麥", "麵", "餅"],
}
RICE_SEEDS = ["米", "飯", "粥"]
WHEAT_SEEDS = ["麥", "麵", "餅"]
ALL_SEEDS = ["米", "飯", "粥", "麥", "麵", "餅"]
SEED_TO_DEFAULT_CATEGORY = {
    "米": "rice",
    "飯": "rice",
    "粥": "rice",
    "麥": "wheat",
    "麵": "wheat",
    "餅": "wheat",
}

NOVEL_ORDER = ["JPM", "RS", "RLC"]

# Experimental parameters preserved verbatim from the original pipeline
RANDOM_SEED = 42
CONTEXT_WINDOW = 5
ROBUSTNESS_WINDOW = 10
MIN_POOLED_FREQ = 3
MIN_CELL_FREQ_FOR_PPMI = 3
LOW_SUPPORT_OCC_THRESHOLD = 3

# Quality-check and sampling parameters preserved verbatim
PILOT_CHAPTER_COUNT = 1
TOKENIZATION_REVIEW_PER_NOVEL = 10
EVAL_SAMPLE_PER_NOVEL = 60
MIN_CHAPTER_CHARS_WARNING = 300
MAX_CHAPTER_CHARS_WARNING = 40000

# ==============================================================================
# Novel metadata (Traditional Chinese titles)
# ==============================================================================

NOVEL_METADATA = {
    "JPM": {
        "novel_id": "JPM",
        "chinese_title": "金瓶梅",
        "english_title": "Jin Ping Mei",
        "author": "蘭陵笑笑生 (Lanling Xiaoxiaosheng)",
        "historical_period": "Ming Dynasty",
        "expected_chapter_count": 100,
    },
    "RS": {
        "novel_id": "RS",
        "chinese_title": "儒林外史",
        "english_title": "The Scholars",
        "author": "吳敬梓 (Wu Jingzi)",
        "historical_period": "Qing Dynasty",
        "expected_chapter_count": 55,
    },
    "RLC": {
        "novel_id": "RLC",
        "chinese_title": "紅樓夢",
        "english_title": "Dream of the Red Chamber",
        "author": "曹雪芹 (Cao Xueqin) et al.",
        "historical_period": "Qing Dynasty",
        "expected_chapter_count": 120,
    },
}

NOVEL_LABELS = {
    "JPM": "JPM\n金瓶梅\n(Jin Ping Mei)",
    "RS": "RS\n儒林外史\n(The Scholars)",
    "RLC": "RLC\n紅樓夢\n(Dream of the Red Chamber)",
}

NOVEL_LEGEND = {
    "JPM": "JPM — 金瓶梅 (Jin Ping Mei)",
    "RS": "RS — 儒林外史 (The Scholars)",
    "RLC": "RLC — 紅樓夢 (Dream of the Red Chamber)",
}

NOVEL_SHORT = {
    "JPM": "JPM\n(金瓶梅)",
    "RS": "RS\n(儒林外史)",
    "RLC": "RLC\n(紅樓夢)",
}

SEED_LABELS = {
    "米": "米\n(Rice grain)",
    "飯": "飯\n(Cooked rice)",
    "粥": "粥\n(Congee)",
    "麥": "麥\n(Wheat grain)",
    "麵": "麵\n(Wheat flour/noodle)",
    "餅": "餅\n(Flatbread/pastry)",
}

ROW_DISPLAY_LABELS = {
    "JPM_Rice": "JPM Rice\n(金瓶梅·稻米)",
    "JPM_Wheat": "JPM Wheat\n(金瓶梅·小麥)",
    "RS_Rice": "RS Rice\n(儒林外史·稻米)",
    "RS_Wheat": "RS Wheat\n(儒林外史·小麥)",
    "RLC_Rice": "RLC Rice\n(紅樓夢·稻米)",
    "RLC_Wheat": "RLC Wheat\n(紅樓夢·小麥)",
}


def get_paths() -> dict[str, Path]:
    """Return resolved directory and file paths matching the original config.get_paths() interface."""
    return {
        "project_root": PROJECT_ROOT,
        "raw_dir": RAW_DATA_DIR,
        "processed_dir": PROCESSED_DIR,
        "output_dir": OUTPUT_DIR,
        "data_dir": PROJECT_ROOT / "data",
        "cleaned_dir": CLEANED_DATA_DIR,
        "normalized_dir": NORMALIZED_DIR,
        "tokenized_dir": TOKENIZED_DIR,
        "lexicon_dir": LEXICON_DIR,
        "results_dir": OUTPUT_DIR,
        "figures_dir": FIGURES_DIR,
        "report_materials_dir": REPORT_MATERIALS_DIR,
        "logs_dir": LOGS_DIR,
        "metadata_csv": METADATA_CSV,
        "food_lexicon_csv": FOOD_LEXICON_CSV,
        "variant_map_csv": VARIANT_MAP_CSV,
        "userdict_txt": USERDICT_TXT,
        "filtering_rules_json": FILTERING_RULES_JSON,
        "candidate_review_csv": CANDIDATE_REVIEW_CSV,
        "stopwords_txt": CONTEXT_STOPWORDS_TXT,
        "jieba_big_dict": JIEBA_BIG_DICT_PATH,
    }


def ensure_output_directories() -> dict[str, Path]:
    """Create only Traditional Chinese intermediate/output/log directories."""
    paths = get_paths()
    for key in (
        "processed_dir",
        "normalized_dir",
        "tokenized_dir",
        "lexicon_dir",
        "output_dir",
        "figures_dir",
        "report_materials_dir",
        "logs_dir",
    ):
        paths[key].mkdir(parents=True, exist_ok=True)
    return paths
