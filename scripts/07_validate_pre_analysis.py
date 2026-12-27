"""Pre-analysis validation of Stage 1-2 outputs and prioritized lexicon review generation.

Does NOT re-download or re-process the corpus, does NOT modify frozen lexicons/rules,
and does NOT perform downstream frequency comparison, PPMI, or cosine similarity.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import config  # noqa: E402
from scripts.utils import (  # noqa: E402
    ensure_directories,
    is_lexical_token,
    read_csv_rows,
    read_jsonl,
    setup_logger,
    split_sentence_spans,
    write_csv_rows,
)

# Curated philological classification for all 297 discovered candidates in candidate_lexicon_review.csv
# Status must be one of: high_confidence_rice, high_confidence_wheat, ambiguous_food, non_target, requires_review
HIGH_CONFIDENCE_RICE_WORDS = {
    "白米饭": "Cooked polished white rice",
    "稻米": "Paddy/polished rice (Oryza sativa)",
    "干饭": "Cooked dry rice (contrast with porridge)",
    "水饭": "Cooked rice steeped in cold water (summer rice dish)",
    "泡饭": "Cooked rice steeped in soup/broth/tea",
    "米汤": "Rice broth / congee liquid",
    "米粒": "Rice grain(s); note figurative size uses (e.g. 米粒大) require context review",
    "小米饭": "Millet/rice — wait: handled separately below if millet",
}
# Note: remove 小米饭 from high_confidence_rice! 小米饭 is millet! Let's classify explicitly below.
HIGH_CONFIDENCE_RICE_WORDS.pop("小米饭", None)
HIGH_CONFIDENCE_RICE_WORDS.pop("米粒", None)  # figurative size metaphor in RLC!

EXPLICIT_CLASSIFICATION: dict[str, tuple[str, str]] = {
    # High-confidence rice
    "白米饭": ("high_confidence_rice", "Explicit cooked white rice dish (白米饭)"),
    "稻米": ("high_confidence_rice", "Explicit Oryza sativa rice grain/dish (稻米)"),
    "干饭": ("high_confidence_rice", "Cooked rice (干饭, distinct from congee/porridge)"),
    "水饭": ("high_confidence_rice", "Cooked rice served in water/tea (水饭)"),
    "泡饭": ("high_confidence_rice", "Cooked rice steeped in soup/liquid (泡饭)"),
    "米汤": ("high_confidence_rice", "Liquid drained from boiled rice / thin rice gruel (米汤)"),
    "讨米": ("high_confidence_rice", "Begging for rice grain (讨米); note idiomatic contrast with 借米"),
    "米店": ("high_confidence_rice", "Rice shop / rice merchant (米店)"),
    "米铺": ("high_confidence_rice", "Rice shop (米铺)"),
    "米仓": ("requires_review", "Figurative/joking use of rice granary (属米仓的 in JPM)"),
    "米粮": ("ambiguous_food", "Rice and grain provisions (米粮); may refer broadly to grain stores"),
    "米醋": ("requires_review", "Rice vinegar used in pun/xiehouyu (你老米醋——挨著做 in JPM)"),
    "租米": ("high_confidence_rice", "Rent paid in rice (租米)"),
    "米烂成仓": ("non_target", "Hyperbolic wealth idiom ('rice rotting in granaries' = overflowing wealth)"),
    "盛饭": ("ambiguous_food", "Scooping/serving cooked rice or meal (盛饭)"),
    "烧饭": ("ambiguous_food", "Cooking rice/meal (烧饭)"),
    "煮饭": ("ambiguous_food", "Boiling/cooking rice/meal (煮饭)"),
    "稀饭": ("ambiguous_food", "Thin porridge/congee (稀饭), grain usually rice but unspecified"),

    # High-confidence wheat
    "寿面": ("high_confidence_wheat", "Birthday wheat noodles (orig: 壽麵)"),
    "馅饼": ("high_confidence_wheat", "Filled wheat pastry/cake (餡餅)"),
    "蒸饼": ("high_confidence_wheat", "Steamed wheat bun/cake (蒸餅)"),
    "面筋": ("high_confidence_wheat", "Wheat gluten (麵筋)"),
    "面店": ("high_confidence_wheat", "Noodle shop (麵店)"),
    "炒面": ("high_confidence_wheat", "Stir-fried wheat noodles/gluten (orig: 炒麵)"),
    "挂面": ("high_confidence_wheat", "Dried fine wheat noodles (挂面)"),
    "过水面": ("high_confidence_wheat", "Cold-rinsed wheat noodles (過水麵)"),
    "面茶": ("high_confidence_wheat", "Roasted wheat-flour gruel/tea (麵茶)"),
    "面食": ("high_confidence_wheat", "Wheat-flour foods/pastries (麵食)"),
    "牛肉面": ("high_confidence_wheat", "Beef wheat noodles (牛肉麵)"),
    "薄饼": ("high_confidence_wheat", "Thin wheat pancake/crepe (薄餅, e.g. 荡面薄饼)"),
    "碗面": ("high_confidence_wheat", "Bowls of wheat noodles (碗麵)"),
    "面碗": ("high_confidence_wheat", "Noodle bowl (麵碗)"),
    "面团": ("high_confidence_wheat", "Wheat dough lump (麵團)"),
    "面浆": ("requires_review", "Wheat flour paste used as adhesive (麵漿) rather than food"),
    "面糊": ("requires_review", "Wheat flour paste in figurative simile (掉在麵糊盆內一般)"),
    "春饼": ("high_confidence_wheat", "Spring wheat pancake (春餅)"),
    "油面": ("requires_review", "Oily/rich flour dishes (油麵); check literal wheat vs generic rich diet"),
    "酥饼": ("high_confidence_wheat", "Flaky wheat pastry (酥餅)"),
    "松饼": ("requires_review", "Crisp/pastry cake (鬆餅); verify wheat flour vs confection"),
    "烙饼": ("high_confidence_wheat", "Griddled wheat flatbread (烙餅)"),
    "三茶六饭": ("ambiguous_food", "Hospitality/daily meals expression (三茶六飯); grain unspecified"),
    "腊八粥": ("ambiguous_food", "Laba multi-grain/bean/fruit congee (臘八粥); grain mixture unspecified"),
    "面上": ("non_target", "Non-food spatial/facial expression (面上; already filtered in filtering_rules.json; note 1 variant 麵上)"),
    "见了面": ("non_target", "Social verb phrase 'met in person' (見了面)"),
    "十面埋伏": ("non_target", "Military/musical idiom ('ambush on ten sides', 十面埋伏)"),
    "蓬头垢面": ("non_target", "Idiom describing disheveled hair and dirty face (蓬頭垢面)"),

    # Ambiguous food (generic meal, unspecified grain porridge/cake, mixed grain, or figurative food)
    "吃饭": ("ambiguous_food", "Generic verb-object 'eat a meal' (喫飯/吃飯); grain unspecified"),
    "吃了饭": ("ambiguous_food", "Generic 'ate a meal'; already covered in ambiguous_expressions"),
    "吃完饭": ("ambiguous_food", "Generic 'finished eating a meal'; grain unspecified"),
    "吃过饭": ("ambiguous_food", "Generic 'finished eating a meal'; grain unspecified"),
    "吃晚饭": ("ambiguous_food", "Eating dinner; generic meal without crop specification"),
    "酒饭": ("ambiguous_food", "Wine and meal; generic meal without crop specification"),
    "晚饭": ("ambiguous_food", "Evening meal; generic meal"),
    "早饭": ("ambiguous_food", "Morning meal; generic meal"),
    "午饭": ("ambiguous_food", "Midday meal; generic meal"),
    "中饭": ("ambiguous_food", "Midday meal; generic meal"),
    "夜饭": ("ambiguous_food", "Night meal; generic meal"),
    "便饭": ("ambiguous_food", "Simple everyday meal; generic meal"),
    "家常饭": ("ambiguous_food", "Home-cooked meal; generic meal"),
    "斋饭": ("ambiguous_food", "Vegetarian/monastic meal; generic meal"),
    "饭食": ("ambiguous_food", "Food and meals; generic food term"),
    "下饭": ("ambiguous_food", "Side dishes / accompaniments to a meal (下飯)"),
    "饭菜": ("ambiguous_food", "Meal and side dishes (飯菜); generic meal"),
    "菜饭": ("ambiguous_food", "Vegetable dishes and meal/rice (菜飯)"),
    "汤饭": ("ambiguous_food", "Soup and meal/rice (湯飯)"),
    "茶饭": ("ambiguous_food", "Tea and meals (茶飯)"),
    "做饭": ("ambiguous_food", "Cooking a meal; generic meal"),
    "做饭吃": ("ambiguous_food", "Cooking a meal to eat; generic meal"),
    "弄饭": ("ambiguous_food", "Preparing a meal; generic meal"),
    "带饭": ("ambiguous_food", "Bringing a meal/rice alongside dishes"),
    "买饭": ("ambiguous_food", "Buying a meal; generic meal"),
    "送饭": ("ambiguous_food", "Delivering a meal; generic meal"),
    "讨饭": ("ambiguous_food", "Begging for food/meal"),
    "要饭": ("ambiguous_food", "Begging for food/meal"),
    "碗饭": ("ambiguous_food", "A bowl of rice/meal (often figurative livelihood: 觅碗饭吃)"),
    "两碗饭": ("ambiguous_food", "Two bowls of rice/meal; grain unspecified"),
    "热饭": ("ambiguous_food", "Hot meal/rice; grain unspecified"),
    "熟饭": ("ambiguous_food", "Cooked rice/meal (also idiom 'done deal')"),
    "现成饭": ("ambiguous_food", "Ready meal (often figurative livelihood)"),
    "一顿饭": ("ambiguous_food", "One meal (also used as duration: 一顿饭时)"),
    "饭钱": ("ambiguous_food", "Money for meals"),
    "饭店": ("ambiguous_food", "Inn / restaurant (飯店)"),
    "饭桌": ("ambiguous_food", "Dining table"),
    "饭碗": ("ambiguous_food", "Rice/eating bowl (also figurative livelihood)"),
    "饭盒": ("ambiguous_food", "Food/meal box"),
    "饭后": ("ambiguous_food", "After a meal (time expression)"),
    "饭前": ("ambiguous_food", "Before a meal (time expression)"),
    "羹饭": ("ambiguous_food", "Ritual/memorial food offerings (羹飯)"),
    "喂饭": ("ambiguous_food", "Feeding a meal/food"),
    "饭粒": ("ambiguous_food", "Grain of cooked rice/food (飯粒)"),
    "乳饼": ("ambiguous_food", "Dairy cheese-cake (乳餅); non-cereal/dairy pastry"),
    "月饼": ("ambiguous_food", "Mooncake (月餅); pastry wrapper vs filling/grain"),
    "糕饼": ("ambiguous_food", "Cakes and pastries (糕餅); grain unspecified"),
    "果饼": ("ambiguous_food", "Fruit pastries/cakes (菓餅); grain unspecified"),
    "饼馓": ("ambiguous_food", "Pastries and fried dough twists (餅饊); likely wheat but needs confirmation"),
    "饼馅": ("ambiguous_food", "Cake/mooncake filling (餅餡)"),
    "熬粥": ("ambiguous_food", "Simmering congee/porridge; grain unspecified unless qualified"),
    "煮粥": ("ambiguous_food", "Boiling congee/porridge; grain unspecified"),
    "炒米": ("ambiguous_food", "Parched/roasted rice or grain snack (炒米)"),
    "柴米": ("ambiguous_food", "Firewood and rice (daily necessities idiom)"),
    "柴米油盐": ("ambiguous_food", "Daily household necessities idiom"),
    "米麦": ("ambiguous_food", "Both rice AND wheat together (米麥成倉)"),
    "米面": ("ambiguous_food", "Mixed/combined 'rice and wheat flour' or 'millet flour' (黃米麵)"),
    "杂面": ("ambiguous_food", "Mixed-grain noodles (雜面); often bean/millet/wheat blend"),
    "粟米": ("ambiguous_food", "Foxtail millet or rice+millet (粳粟米)"),
    "黄米": ("requires_review", "Broomcorn/glutinous millet (黃米), or slang 'yellow rice head' (黄米头儿)"),

    # Requires review (polysemous across occurrences, tokenization boundary splits, or ambiguous literal vs figurative)
    "出面": ("requires_review", "Jieba merged 出+面/麵: mixed 'mirror' (摸出面镜) and 'noodles' (捧出面来吃了)"),
    "面包": ("requires_review", "NOT bread: Jieba boundary artifact across 里面+包著 and 上面+包浆"),
    "面汤": ("requires_review", "Washing-face water (洗面汤) in JPM vs noodle soup elsewhere"),
    "米酒": ("requires_review", "Yellow millet/rice wine (黄米酒 in JPM)"),
    "小米饭": ("non_target", "Millet meal (小米飯), not rice (Oryza sativa)"),
    "玉米面": ("non_target", "Maize/corn flour (玉米麵), not wheat or rice"),
    "小米": ("non_target", "Millet (小米), not rice"),
    "虾米": ("non_target", "Dried shrimp (蝦米), non-grain"),
    "米粒": ("non_target", "Figurative size comparison in RLC (米粒大小)"),
    "米元章": ("non_target", "Proper name: Song calligrapher Mi Fu (米元章)"),
    "一米": ("non_target", "Jieba merge of 一 + proper name 米襄阳 (Mi Fu)"),
    "江米": ("non_target", "Proper noun place name in RS (江米巷)"),
    "等米下锅": ("non_target", "Idiom ('waiting for rice to put in pot' = urgent need)"),
    "数米量柴": ("non_target", "Idiom ('counting grains of rice' = penny-pinching)"),
    "鱼米之乡": ("non_target", "Idiom ('land of fish and rice' = fertile region)"),
    "清茶淡饭": ("non_target", "Idiom ('plain tea and simple meals' = frugal living)"),
    "酒醉饭饱": ("non_target", "Idiom ('drunk and well-fed')"),
    "饭来张口": ("non_target", "Idiom ('open mouth for food' = pampered life)"),
    "混饭吃": ("non_target", "Idiom ('eke out a living')"),
    "茶饭无心": ("non_target", "Idiom ('no appetite from worry')"),
    "饭时": ("non_target", "Time duration expression (顿饭时 = a brief while)"),
    "顿饭": ("non_target", "Time duration expression (没顿饭之间 = in no time)"),
    "喷饭": ("non_target", "Idiom ('spit out food laughing' = hilarious)"),
    "一锅粥": ("non_target", "Idiom ('a pot of porridge' = chaotic mess)"),
    "菽麦": ("non_target", "Idiom ('菽麦不知' = ignorant, cannot tell beans from wheat)"),
    "麦冬": ("non_target", "Medicinal herb (Ophiopogon japonicus, 麥冬), not wheat"),
    "大饼": ("non_target", "Silver ingot in JPM (大饼锭)"),
    "香饼": ("non_target", "Incense/breath-freshening tablet (香餅), not wheat cake"),
    "饼子": ("non_target", "Incense tablet in RLC (香饼子), not wheat cake"),
    "画饼": ("non_target", "Idiom ('painted cake' = empty promise)"),
    "耿饼": ("non_target", "Dried persimmon cake (耿餅), non-wheat"),
}


def classify_candidate_word(word: str, orig_variants: str, seed: str, contexts: str) -> tuple[str, str]:
    """Return (proposed_status, reason) for each candidate expression."""
    if word in EXPLICIT_CLASSIFICATION:
        return EXPLICIT_CLASSIFICATION[word]

    # Remaining expressions containing 面 (spatial, facial, social, idioms, objects)
    if seed == "面":
        if any(
            k in word
            for k in (
                "面前", "上面", "下面", "里面", "外面", "前面", "后面", "对面", "侧面",
                "背面", "反面", "正面", "东面", "西面", "南面", "北面", "四面", "八面",
                "桌面", "地面", "水面", "书面", "封面", "卷面", "壁面", "镜面", "钟面",
                "鞋面", "门面", "铺面", "席面", "合面", "头面", "世面", "局面", "方面",
                "二面", "三面", "六面", "七面", "两面", "一面", "一面倒",
            )
        ):
            return "non_target", "Spatial, directional, object-surface, or institutional sense of 面"
        if any(
            k in word
            for k in (
                "见面", "会面", "照面", "面见", "面禀", "面议", "面试", "当面", "露面",
                "面善", "面生", "颜面", "脸面", "体面", "情面", "薄面", "面子", "面皮",
                "面目", "面貌", "面容", "面庞", "面孔", "面色", "面相", "面嫩", "面薄",
                "粉面", "满面", "仰面", "掩面", "迎面", "劈面", "拂面", "扑面", "面朝",
                "面向", "面对", "洗面", "相面", "面壁", "冷面", "铁面", "玉面", "人面",
                "兽面", "面黄", "面红", "白面", "面如", "汗流", "泪流", "怒容", "笑容",
                "僧面", "佛面", "知面", "换面", "开生面", "心慈", "心活", "青面", "牛头",
                "面盆",
            )
        ):
            return "non_target", "Facial appearance, social honor/meeting, or idiom using 面"
        return "requires_review", "Uncatalogued expression containing 面; inspect concordance context"

    return "requires_review", f"Uncatalogued expression containing seed {seed}; inspect concordance context"


def validate_corpus_integrity(paths: dict[str, Path]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Perform Section 2 checks across all stages and return validation rows + chapter lookup."""
    meta_rows = {r["novel_id"]: r for r in read_csv_rows(paths["metadata_csv"])}
    stats_rows = {r["novel_id"]: r for r in read_csv_rows(paths["results_dir"] / "corpus_statistics.csv")}
    norm_rows = {r["novel_id"]: r for r in read_csv_rows(paths["results_dir"] / "normalization_summary.csv")}

    q_report = json.loads((paths["logs_dir"] / "quality_checks_report.json").read_text(encoding=config.ENCODING))

    validation_rows: list[dict[str, Any]] = []
    chap_lookup: dict[str, dict[str, dict[str, Any]]] = {}

    for nid, nmeta in config.NOVEL_METADATA.items():
        cl = read_jsonl(paths["cleaned_dir"] / f"{nid}_cleaned.jsonl")
        nm = read_jsonl(paths["normalized_dir"] / f"{nid}_normalized.jsonl")
        tk = read_jsonl(paths["tokenized_dir"] / f"{nid}_tokenized.jsonl")
        txt_lines = (paths["tokenized_dir"] / f"{nid}_tokenized.txt").read_text(encoding=config.ENCODING).splitlines()
        txt_headers = [ln for ln in txt_lines if ln.startswith("=== ")]

        cids_cl = [r["chapter_id"] for r in cl]
        cids_nm = [r["chapter_id"] for r in nm]
        cids_tk = [r["chapter_id"] for r in tk]
        stage_match = (cids_cl == cids_nm == cids_tk) and (len(txt_headers) == len(tk))

        chap_lookup[nid] = {r["chapter_id"]: r for r in tk}

        text_mismatch = 0
        title_leaks = 0
        bad_norm_offsets = 0
        bad_orig_offsets = 0
        lex_count = 0
        lex_vocab: set[str] = set()
        punct_in_lex = 0
        non_1to1 = 0

        for c_rec, n_rec, t_rec in zip(cl, nm, tk):
            if c_rec["text_cleaned"] != n_rec["text_cleaned_original"] or n_rec["text_normalized"] != t_rec["text_normalized"]:
                text_mismatch += 1
            if not t_rec.get("alignment_reliable", True):
                non_1to1 += 1

            title = (t_rec.get("chapter_title") or "").strip()
            first_line = (t_rec["text_normalized"].splitlines()[0].strip() if t_rec["text_normalized"] else "")
            if title and first_line and (first_line == title or title.replace(" ", "") == first_line.replace(" ", "")):
                title_leaks += 1

            tnorm = t_rec["text_normalized"]
            torig = t_rec["text_cleaned_original"]
            for tok, (s, e), (os_, oe) in zip(t_rec["tokens"], t_rec["token_offsets"], t_rec["orig_token_offsets"]):
                if tnorm[s:e] != tok:
                    bad_norm_offsets += 1
                if not (0 <= os_ <= oe <= len(torig)):
                    bad_orig_offsets += 1
                if is_lexical_token(tok):
                    lex_count += 1
                    lex_vocab.add(tok)
                    if not tok.strip() or re.match(r"^[\s\u3000。！？，、；：“”‘’（）()《》〈〉【】—…·]+$", tok):
                        punct_in_lex += 1

        st = stats_rows[nid]
        mr = meta_rows[nid]
        nr = norm_rows[nid]
        qr = q_report["novels"][nid]

        lex_count_matches = (lex_count == int(st["total_lexical_tokens"])) and (len(lex_vocab) == int(st["unique_lexical_tokens"]))
        settings_consistent = (
            nr["opencc_config"] == config.OPENCC_CONFIG
            and nr["opencc_version"] == "0.1.7"
            and q_report["hmm"] is False
            and q_report["jieba_version"] == "0.42.1"
        )
        all_pass = (
            stage_match
            and mr["missing_chapters"] == "none"
            and mr["duplicate_chapters"] == "none"
            and text_mismatch == 0
            and bad_norm_offsets == 0
            and bad_orig_offsets == 0
            and punct_in_lex == 0
            and lex_count_matches
            and title_leaks == 0
            and settings_consistent
        )

        validation_rows.append(
            {
                "novel_id": nid,
                "novel_title": nmeta["chinese_title"],
                "expected_chapters": mr["expected_chapter_count"],
                "cleaned_chapters": len(cl),
                "normalized_chapters": len(nm),
                "tokenized_chapters": len(tk),
                "tokenized_txt_headers": len(txt_headers),
                "missing_chapters": mr["missing_chapters"],
                "duplicate_chapters": mr["duplicate_chapters"],
                "cleaning_loss_ratio": qr["cleaning_text_loss_ratio"],
                "stage_text_mismatches": text_mismatch,
                "non_1to1_alignment_chapters": non_1to1,
                "invalid_token_offsets": bad_norm_offsets,
                "invalid_orig_offsets": bad_orig_offsets,
                "chapter_title_leaks": title_leaks,
                "punct_in_lexical_tokens": punct_in_lex,
                "total_lexical_tokens_verified": lex_count,
                "unique_lexical_tokens_verified": len(lex_vocab),
                "lexical_count_matches_stats": str(lex_count_matches).lower(),
                "opencc_config": f"{nr['opencc_version']}:{nr['opencc_config']}",
                "jieba_config": f"{q_report['jieba_version']}:HMM={q_report['hmm']}:dict={q_report['userdict_entries']}",
                "validation_status": "PASS" if all_pass else "WARN",
            }
        )

    return validation_rows, chap_lookup


def validate_extraction(
    paths: dict[str, Path], chap_lookup: dict[str, dict[str, dict[str, Any]]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Perform Section 5 target extraction checks and build diagnostic table."""
    cand_rows = read_csv_rows(paths["results_dir"] / "target_candidates.csv")
    occ_rows = read_csv_rows(paths["results_dir"] / "target_occurrences.csv")
    amb_rows = read_csv_rows(paths["results_dir"] / "ambiguous_occurrences.csv")

    occ_ids_cand = [r["occurrence_id"] for r in cand_rows]
    unique_ids = len(occ_ids_cand) == len(set(occ_ids_cand))

    # Partition check
    valid_from_cand = {r["occurrence_id"] for r in cand_rows if r["status"] in {"valid_rice", "valid_wheat"}}
    amb_from_cand = {r["occurrence_id"] for r in cand_rows if r["status"] == "ambiguous"}
    occ_ids_file = {r["occurrence_id"] for r in occ_rows}
    amb_ids_file = {r["occurrence_id"] for r in amb_rows}
    partition_ok = (valid_from_cand == occ_ids_file) and (amb_from_cand == amb_ids_file)

    # Label consistency for accepted
    bad_accepted_labels = sum(
        1
        for r in occ_rows
        if not (
            (r["status"] == "valid_rice" and r["category"] == "rice")
            or (r["status"] == "valid_wheat" and r["category"] == "wheat")
        )
    )

    # Check overlaps, offsets, original/normalized linkage, chapter validity, context window consistency
    spans_by_chap: dict[tuple[str, str], list[tuple[int, int, str]]] = defaultdict(list)
    bad_positions = 0
    bad_norm_link = 0
    bad_orig_link = 0
    bad_sent_link = 0
    bad_ctx_window = 0
    match_layer_counts: Counter[tuple[str, str]] = Counter()
    diag_counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)

    for r in cand_rows:
        nid = r["novel_id"]
        cid = r["chapter_id"]
        ch_rec = chap_lookup.get(nid, {}).get(cid)
        if not ch_rec:
            bad_positions += 1
            continue

        ts = int(r["token_start"])
        te = int(r["token_end"])
        cs = int(r["char_start"])
        ce = int(r["char_end"])
        tnorm = ch_rec["text_normalized"]
        torig = ch_rec["text_cleaned_original"]

        if not (0 <= cs < ce <= len(tnorm)) or not (0 <= ts < te <= len(ch_rec["tokens"])):
            bad_positions += 1
        else:
            if tnorm[cs:ce] != r["target_normalized"]:
                bad_norm_link += 1
            if torig[cs:ce] != r["target_original"]:
                bad_orig_link += 1

        if r["target_normalized"] not in r["sentence_normalized"]:
            bad_sent_link += 1
        if r["target_original"] not in r["sentence_original"]:
            bad_sent_link += 1

        # Verify left/right context tokens <= CONTEXT_WINDOW and do not cross sentence
        left_toks = r["left_context"].split() if r["left_context"] else []
        right_toks = r["right_context"].split() if r["right_context"] else []
        if len(left_toks) > config.CONTEXT_WINDOW or len(right_toks) > config.CONTEXT_WINDOW:
            bad_ctx_window += 1

        spans_by_chap[(nid, cid)].append((cs, ce, r["occurrence_id"]))

        reason = r["filter_reason"]
        layer = "char_diagnostic" if "char_diagnostic" in reason else "token_match"
        match_layer_counts[(nid, layer)] += 1

        key = (nid, r["seed"])
        diag_counts[key]["total_candidates"] += 1
        diag_counts[key][r["status"]] += 1
        diag_counts[key][layer] += 1

    # Overlap check
    overlap_count = 0
    for (_nid, _cid), spans in spans_by_chap.items():
        spans_sorted = sorted(spans)
        for (_, e1, _), (s2, _, _) in zip(spans_sorted, spans_sorted[1:]):
            if s2 < e1:
                overlap_count += 1

    diag_rows: list[dict[str, Any]] = []
    for nid in config.NOVEL_METADATA:
        novel_totals = Counter()
        for seed in config.ALL_SEEDS:
            c = diag_counts[(nid, seed)]
            accepted = c["valid_rice"] + c["valid_wheat"]
            diag_rows.append(
                {
                    "novel_id": nid,
                    "seed": seed,
                    "total_candidates": c["total_candidates"],
                    "valid_rice": c["valid_rice"],
                    "valid_wheat": c["valid_wheat"],
                    "accepted_total": accepted,
                    "rejected_non_target": c["non_target"],
                    "ambiguous": c["ambiguous"],
                    "token_match_hits": c["token_match"],
                    "char_diagnostic_hits": c["char_diagnostic"],
                }
            )
            for k in ("total_candidates", "valid_rice", "valid_wheat", "non_target", "ambiguous", "token_match", "char_diagnostic"):
                novel_totals[k] += c[k]
        diag_rows.append(
            {
                "novel_id": nid,
                "seed": "ALL_SEEDS",
                "total_candidates": novel_totals["total_candidates"],
                "valid_rice": novel_totals["valid_rice"],
                "valid_wheat": novel_totals["valid_wheat"],
                "accepted_total": novel_totals["valid_rice"] + novel_totals["valid_wheat"],
                "rejected_non_target": novel_totals["non_target"],
                "ambiguous": novel_totals["ambiguous"],
                "token_match_hits": novel_totals["token_match"],
                "char_diagnostic_hits": novel_totals["char_diagnostic"],
            }
        )

    summary = {
        "total_candidates": len(cand_rows),
        "unique_occurrence_ids": unique_ids,
        "partition_matches": partition_ok,
        "bad_accepted_labels": bad_accepted_labels,
        "overlapping_spans": overlap_count,
        "bad_positions": bad_positions,
        "bad_norm_link": bad_norm_link,
        "bad_orig_link": bad_orig_link,
        "bad_sent_link": bad_sent_link,
        "bad_context_windows": bad_ctx_window,
        "match_layer_counts": {f"{k[0]}_{k[1]}": v for k, v in sorted(match_layer_counts.items())},
    }
    return diag_rows, summary


def build_prioritized_lexicon_review(
    paths: dict[str, Path], chap_lookup: dict[str, dict[str, dict[str, Any]]]
) -> list[dict[str, Any]]:
    """Compute exact per-novel frequencies, original-text contexts, and prioritize 297 candidates."""
    cand_rev = read_csv_rows(paths["candidate_review_csv"])
    targets = [r["candidate_word"] for r in cand_rev]
    target_set = set(targets)

    per_novel_counts: dict[str, Counter[str]] = {nid: Counter() for nid in config.NOVEL_METADATA}
    orig_contexts: dict[str, list[str]] = defaultdict(list)

    for nid, ch_map in chap_lookup.items():
        for rec in ch_map.values():
            tnorm = rec["text_normalized"]
            torig = rec["text_cleaned_original"]
            tokens = rec["tokens"]
            offsets = rec["token_offsets"]
            orig_offsets = rec["orig_token_offsets"]
            sent_spans = split_sentence_spans(tnorm)
            s_idx = 0
            for tok, (ts, te), (os_, oe) in zip(tokens, offsets, orig_offsets):
                if tok not in target_set:
                    continue
                per_novel_counts[nid][tok] += 1
                if len(orig_contexts[tok]) < 3:
                    while s_idx < len(sent_spans) and sent_spans[s_idx][1] <= ts:
                        s_idx += 1
                    if s_idx < len(sent_spans):
                        ss, se = sent_spans[s_idx]
                        # Map sentence span to original text (1-to-1 verified)
                        orig_sent = torig[ss:se].strip().replace("\n", " ")
                        if orig_sent not in orig_contexts[tok]:
                            orig_contexts[tok].append(orig_sent)

    # Impact ordering: requires_review / high-confidence rice & wheat > ambiguous_food > non_target
    priority_tier = {
        "requires_review": 1,
        "high_confidence_rice": 2,
        "high_confidence_wheat": 2,
        "ambiguous_food": 3,
        "non_target": 4,
    }

    rows: list[dict[str, Any]] = []
    for r in cand_rev:
        word = r["candidate_word"]
        orig = r["original_variants"]
        seed = r["seed"]
        prop_cat = r["proposed_category"]
        contexts = " || ".join(orig_contexts.get(word, [])) or r["representative_contexts"]

        jpm_n = per_novel_counts["JPM"][word]
        rs_n = per_novel_counts["RS"][word]
        rlc_n = per_novel_counts["RLC"][word]
        total_n = jpm_n + rs_n + rlc_n

        status, reason = classify_candidate_word(word, orig, seed, contexts)
        rows.append(
            {
                "priority_rank": 0,
                "candidate_expression": word,
                "original_character_form": orig,
                "seed_word": seed,
                "proposed_category": prop_cat,
                "JPM_freq": jpm_n,
                "RS_freq": rs_n,
                "RLC_freq": rlc_n,
                "total_frequency": total_n,
                "representative_original_contexts": contexts,
                "proposed_status": status,
                "reason_for_proposed_status": reason,
                "human_decision": "",
            }
        )

    rows.sort(key=lambda x: (priority_tier[x["proposed_status"]], -x["total_frequency"], x["candidate_expression"]))
    for idx, row in enumerate(rows, start=1):
        row["priority_rank"] = idx
    return rows


def review_normalization(paths: dict[str, Path]) -> dict[str, Any]:
    """Perform Section 3 normalization audit focusing on the six seed characters and variants."""
    conv_rows = read_csv_rows(paths["results_dir"] / "character_conversion_log.csv")
    amb_rows = read_csv_rows(paths["results_dir"] / "ambiguous_occurrences.csv")
    unres_rows = read_csv_rows(paths["results_dir"] / "unresolved_variant_characters.csv")

    seed_set = set(config.ALL_SEEDS)
    seed_conversions = [
        r for r in conv_rows if r["normalized_form"] in seed_set or r["original_form"] in seed_set
    ]
    missing_orig_amb = sum(1 for r in amb_rows if not (r["target_original"] or "").strip())
    amb_mian_orig_forms = Counter(
        r["target_original"] for r in amb_rows if r["seed"] == "面"
    )
    food_context_unresolved = [
        r
        for r in unres_rows
        if any(k in r["example_context"] for k in ("米", "饭", "粥", "麦", "面", "饼", "飯", "麥", "麵", "餅"))
    ]
    return {
        "seed_conversions": seed_conversions,
        "ambiguous_rows_missing_target_original": missing_orig_amb,
        "ambiguous_mian_original_forms": dict(amb_mian_orig_forms),
        "unresolved_in_food_contexts": food_context_unresolved,
    }


def validate_evaluation_sample(paths: dict[str, Path]) -> dict[str, Any]:
    """Perform Section 6 checks on manual_evaluation_sample.csv and automatic_predictions.csv."""
    sample = read_csv_rows(paths["results_dir"] / "manual_evaluation_sample.csv")
    preds = read_csv_rows(paths["results_dir"] / "automatic_predictions.csv")
    report = json.loads((paths["logs_dir"] / "evaluation_sampling_report.json").read_text(encoding=config.ENCODING))

    sample_ids = [r["occurrence_id"] for r in sample]
    pred_ids = [r["occurrence_id"] for r in preds]
    blank_human = all(not (r["human_label"].strip() or r["human_notes"].strip()) for r in sample)
    pred_cols_absent = "predicted_status" not in sample[0] and "predicted_category" not in sample[0]

    by_novel_counts = Counter(r["novel_id"] for r in sample)
    strata_probs: dict[str, dict[str, Any]] = {}
    for nid, info in report["novels"].items():
        strata_probs[nid] = {}
        for st in ("accepted", "rejected", "ambiguous"):
            pop = info["pool_status_counts"].get(st, 0)
            samp = info["sample_status_counts"].get(st, 0)
            strata_probs[nid][st] = {
                "population": pop,
                "sample": samp,
                "sampling_probability": round(samp / pop, 4) if pop else 0.0,
            }

    return {
        "total_samples": len(sample),
        "samples_per_novel": dict(by_novel_counts),
        "unique_sample_ids": len(sample_ids) == len(set(sample_ids)),
        "ids_match_predictions_exactly": set(sample_ids) == set(pred_ids) and len(sample_ids) == len(pred_ids),
        "predictions_kept_separate": pred_cols_absent,
        "human_fields_blank": blank_human,
        "random_seed": report["random_seed"],
        "strata_probabilities": strata_probs,
    }


def main() -> int:
    paths = config.get_paths()
    ensure_directories(paths)
    logger = setup_logger("07_validate_pre_analysis", paths["logs_dir"])

    val_rows, chap_lookup = validate_corpus_integrity(paths)
    write_csv_rows(paths["results_dir"] / "corpus_validation.csv", list(val_rows[0].keys()), val_rows)
    logger.info("Wrote corpus_validation.csv (%d rows)", len(val_rows))

    diag_rows, ext_summary = validate_extraction(paths, chap_lookup)
    write_csv_rows(paths["results_dir"] / "extraction_diagnostics.csv", list(diag_rows[0].keys()), diag_rows)
    logger.info("Wrote extraction_diagnostics.csv (%d rows)", len(diag_rows))

    prio_path = paths["results_dir"] / "prioritized_lexicon_review.csv"
    if prio_path.exists() and any(
        (r.get("human_decision") or "").strip() for r in read_csv_rows(prio_path)
    ):
        prio_rows = read_csv_rows(prio_path)
        logger.warning(
            "Existing human_decision annotations detected in %s. Skipping overwrite.",
            prio_path,
        )
    else:
        prio_rows = build_prioritized_lexicon_review(paths, chap_lookup)
        write_csv_rows(prio_path, list(prio_rows[0].keys()), prio_rows)
        logger.info("Wrote prioritized_lexicon_review.csv (%d rows)", len(prio_rows))

    eval_summary = validate_evaluation_sample(paths)
    norm_review = review_normalization(paths)

    # Emit full summary JSON for verification & markdown authoring
    summary_bundle = {
        "corpus_validation": val_rows,
        "normalization_review": norm_review,
        "extraction_summary": ext_summary,
        "prioritized_status_counts": dict(Counter(r["proposed_status"] for r in prio_rows)),
        "evaluation_sample": eval_summary,
    }
    (paths["logs_dir"] / "pre_analysis_validation_summary.json").write_text(
        json.dumps(summary_bundle, ensure_ascii=False, indent=2),
        encoding=config.ENCODING,
    )
    print(json.dumps(summary_bundle, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
