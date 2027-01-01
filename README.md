# Traditional Chinese Corpus Analysis Pipeline

Local, CPU-only Windows pipeline adapted for **Traditional Chinese** text processing of *Jin Ping Mei* (`JPM`), *The Scholars* (`RS`), and *Dream of the Red Chamber* (`RLC`).

- **No OpenCC (`t2s`) conversion** — preserves original Traditional Chinese characters and semantic distinctions such as `麵`/`面`, `穀`/`谷`, and `薑`/`姜`.
- **No external APIs, cloud services, or GPU required.**
- **Preserves original files** — reuses `data/raw/` and `data/processed/cleaned/*_cleaned.jsonl` read-only and writes all new outputs to `output_traditional/`, `data/processed_traditional/`, and `logs_traditional/`.

## 1. Environment Setup

Tested on Windows with Python `3.14.3` (CPU-only virtual environment).

From the workspace root (`lab5/`):

```powershell
# Activate the existing virtual environment
.\.venv\Scripts\Activate.ps1

# (Optional) Or create a fresh virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 2. Installation Commands

```powershell
cd chinese_food_analysis
pip install -r requirements_traditional.txt
```

`opencc-python-reimplemented` is **not** required for this pipeline.

## 3. Dictionary Setup (`dict.txt.big`)

Jieba's default `dict.txt` is optimized for Simplified Chinese. Download Jieba's official Traditional Chinese dictionary `dict.txt.big` and save it to `lexicon_traditional/dict.txt.big`:

```powershell
cd chinese_food_analysis
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/fxsjy/jieba/master/extra_dict/dict.txt.big" -OutFile "lexicon_traditional\dict.txt.big"
```

Verify configuration and dictionary paths:

```powershell
python run_pipeline_traditional.py --stage validate
```

### Custom Dictionaries & Variant Mapping

All dictionaries are in `lexicon_traditional/`:
- `jieba_userdict.txt` — 91 Traditional Chinese food/compound entries loaded on top of `dict.txt.big`.
- `food_lexicon.csv` — 84 Traditional Chinese rice/wheat entries preserving prior human approval decisions (with `simplified_reference` and `original_variant` columns).
- `filtering_rules.json` — Traditional Chinese disambiguation rules preserving `麵` vs `面`.
- `context_stopwords.txt` — 193 shared Traditional Chinese grammatical stopwords (Stage 4).
- `variant_character_map.csv` — optional historical variant map. **All rows default to `approved=false` and `ENABLE_VARIANT_MAPPING = False` in `config_traditional.py`**, so no unverified mappings are applied. Protected distinct characters (`麵`, `面`, `穀`, `谷`, `薑`, `姜`) are **never** mapped.

## 4. Executing Individual Stages

All commands run from `chinese_food_analysis/`:

```powershell
# Validate paths, reused cleaned corpora, and dictionaries
python run_pipeline_traditional.py --stage validate

# (Optional) Re-collect & re-clean from data/raw/ — NOT needed if reusing existing cleaned JSONL
python run_pipeline_traditional.py --stage clean

# Stage 1C: Unicode NFC normalization + optional approved variant mapping (no OpenCC)
python run_pipeline_traditional.py --stage normalize

# Stage 1D-1E: Jieba tokenization with dict.txt.big + Traditional userdict
python run_pipeline_traditional.py --stage tokenize

# Stage 2: Target extraction, candidate discovery, and blind evaluation sampling
python run_pipeline_traditional.py --stage extract

# Inspect manual annotation checkpoint summary
python run_pipeline_traditional.py --stage review-checkpoint

# Stage 3: Comparative frequency analysis + Figures 1-3
python run_pipeline_traditional.py --stage frequency

# Stage 4: Context windows (±5), co-occurrence, PPMI, cosine similarity, KWIC + Figures 4-5
python run_pipeline_traditional.py --stage context

# Stages 5-6: Intrinsic evaluation, window robustness (±10), and report materials
python run_pipeline_traditional.py --stage evaluate
```

Add `--pilot` to `clean`, `normalize`, `tokenize`, `extract`, or `preprocess` to run a 1-chapter-per-novel smoke test.

## 5. Executing the Complete Pipeline

```powershell
# Step 1: Run preprocessing + extraction + sampling, then stop at manual review checkpoint
python run_pipeline_traditional.py --stage all

# Step 2 (after completing manual annotation): Run Stages 3-6
python run_pipeline_traditional.py --stage analyze
```

To bypass the automatic pause (not recommended before manual review):

```powershell
python run_pipeline_traditional.py --stage all --skip-review-checkpoint
```

## 6. Expected Output Files

Intermediate data (`data/processed_traditional/`):
- `normalized/{JPM,RS,RLC}_normalized.jsonl`
- `tokenized/{JPM,RS,RLC}_tokenized.{jsonl,txt}`

Logs (`logs_traditional/`):
- `quality_checks_report.json`
- `evaluation_sampling_report.json`
- Per-stage `.log` files

Analytical & review outputs (`output_traditional/`):
- Preprocessing & normalization: `normalization_summary.csv`, `character_conversion_log.csv`, `unresolved_variant_characters.csv`, `corpus_statistics.csv`, `tokenization_review.csv`
- Extraction & review: `target_candidates.csv`, `target_occurrences.csv`, `ambiguous_occurrences.csv`, `candidate_lexicon_review.csv`, `manual_evaluation_sample.csv`, `automatic_predictions.csv`
- Frequency (Stage 3): `frequency_by_expression.csv`, `frequency_by_seed.csv`, `frequency_by_category.csv`, `rice_wheat_ratios.csv`, `lexical_composition.csv`, `ambiguity_diagnostics.csv`, `figures/fig{1,2,3}_*.{png,pdf}`
- Context (Stage 4): `context_occurrences_w5.csv`, `shared_context_vocabulary.csv`, `cooccurrence_{seed,category}_w5.csv`, `ppmi_{seed,category}_w5.csv`, `top_associations_{seed,category}.csv`, `cosine_similarity_{rice,wheat,all}_w5.csv`, `context_vector_diagnostics.csv`, `kwic_association_examples.csv`, `figures/fig{4,5}_*.{png,pdf}`
- Evaluation & robustness (Stages 5–6): `extraction_evaluation.csv`, `extraction_confusion_matrix.csv`, `extraction_error_analysis.csv`, `cosine_similarity_{rice,wheat}_w10.csv`, `context_window_robustness.csv`, `top_association_overlap.csv`, `kwic_qualitative_review.csv`, `report_materials/table{1..5}_*.{csv,md}`

## 7. Resuming After Manual Annotation

After `--stage preprocess` or `--stage all` stops at the checkpoint:

1. Inspect `output_traditional/unresolved_variant_characters.csv`. Only enable `ENABLE_VARIANT_MAPPING = True` in `config_traditional.py` and set `approved=true` in `lexicon_traditional/variant_character_map.csv` for verified historical variants.
2. Review `output_traditional/tokenization_review.csv` and `output_traditional/ambiguous_occurrences.csv` (and `candidate_lexicon_review.csv`). If you update `lexicon_traditional/`, re-run `--stage extract`. Existing human annotations in `tokenization_review.csv` and `manual_evaluation_sample.csv` are automatically protected from overwrite.
3. Complete the `human_label` column (`valid_rice`, `valid_wheat`, `non_target`, or `ambiguous`) in `output_traditional/manual_evaluation_sample.csv`.
4. Check status and resume downstream analysis:

```powershell
python run_pipeline_traditional.py --stage review-checkpoint
python run_pipeline_traditional.py --stage analyze
```
