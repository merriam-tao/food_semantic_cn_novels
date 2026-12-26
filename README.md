# food_lexicons_Chn_novels

# Report Materials: Traditional Chinese Results Summary & Comparison

*Generated from actual Traditional Chinese pipeline outputs in `output_traditional/` and compared directly against the previous OpenCC `t2s` normalized pipeline outputs in `output/`. All numbers correspond to Tables 1–5 in `output_traditional/report_materials/` and Figures 1–2 in `output_traditional/report_materials/figures/`.*

---

## Executive Takeaway: Are the Results Different?

**Yes at the preprocessing, evaluation, and fine-grained contextual levels, while macro-level lexical rankings remain largely stable.**

| Dimension | Verdict | Key Evidence (`Traditional` vs. `Normalized t2s`) |
| --- | --- | --- |
| **Cleaned character counts** | Identical | `2,036,157` total chars (`JPM` `860,896`; `RS` `323,850`; `RLC` `851,411`); `0` OpenCC conversions vs. `499,157` |
| **Tokenization (`dict.txt.big` vs. `dict.txt`)** | Slightly different | `1,235,904` vs. `1,233,158` lexical tokens (`+0.22%`); higher unique vocabulary in all 3 novels (`+289` / `+276` / `+462`) |
| **Macro lexical distribution (Stage 3)** | **Substantially consistent** | `645` accepted (`447` rice, `198` wheat) vs. `646` (`448` rice, `198` wheat); same novel rank `JPM > RS > RLC` |
| **Candidate pool & evaluation (Stages 2 & 5)** | **Moderately different** | Fewer `non_target` candidates (`3,905` vs. `4,521`), more `ambiguous` (`899` vs. `744`); weighted F1 `0.4601` vs. `0.3110` (precision `0.8819` vs. `0.9729`, recall `0.3112` vs. `0.1851`) |
| **Rice contextual similarity (`w=5`)** | **Consistent** | Identical rank order (`RS–RLC > JPM–RLC > JPM–RS`); values within `0.0008–0.0039` |
| **Wheat contextual similarity (`w=5` & `w=10`)** | **Different (sparsity-sensitive)** | `RS_Wheat vs. RLC_Wheat` drops to `0.0000` (vs. `0.0253` at `w=5`); at `w=10`, `JPM–RS` stays #1 in Traditional (`most_similar_changed=False`) |
| **Top contextual words (PPMI)** | **Notable orthographic/segmentation shifts** | Historical forms (`喫`, `裏`) and `dict.txt.big` splits change top collocations in `RS_Wheat` and `RLC_Wheat` |

---

## A. Corpus Preprocessing & Normalization

Both pipelines process the exact same cleaned Traditional Chinese chapter files (`275` chapters total: `JPM` `100`, `RS` `55`, `RLC` `120`) with identical cleaned character counts and zero non-1:1 alignment chapters.

| Novel | OpenCC `t2s` Changes (`output/`) | NFC Changes (`output_traditional/`) | Unresolved Variants (`Norm` → `Trad`) | Lexical Tokens (`Norm` → `Trad`) | Unique Tokens (`Norm` → `Trad`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `JPM` | 218,483 | 0 | 225 → **1,931** | 526,112 → **528,769** (+0.51%) | 23,944 → **24,233** |
| `RS` | 75,633 | 0 | 38 → **836** | 195,998 → **195,758** (-0.12%) | 14,219 → **14,495** |
| `RLC` | 205,041 | 0 | 8 → **2** | 511,048 → **511,377** (+0.06%) | 23,845 → **24,307** |

Because `USE_OPENCC = False` and `ENABLE_VARIANT_MAPPING = False` in `config_traditional.py`, semantically distinct characters (`麵`/`面`, `穀`/`谷`, `薑`/`姜`) are preserved verbatim. The jump in flagged unresolved variants in `JPM` (`1,931`) and `RS` (`836`) reflects unmapped historical orthography retained for transparent review rather than text corruption.

---

## B. Lexical Distribution (Stage 3)

Across `1,235,904` lexical tokens, the Traditional pipeline extracts **645 accepted occurrences** (**447 rice**, **198 wheat**) compared with **646** (**448 rice**, **198 wheat**) in the normalized pipeline.

| Novel | Rice Count (`Norm` → `Trad`) | Wheat Count (`Norm` → `Trad`) | Rice NF / 10k (`Norm` → `Trad`) | Wheat NF / 10k (`Norm` → `Trad`) | Rice/Wheat Ratio (`Norm` → `Trad`) | Rice Share % (`Norm` → `Trad`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `JPM` | 280 → **280** | 133 → **131** | 5.3221 → **5.2953** | 2.5280 → **2.4775** | 2.1053 → **2.1374** | 67.80 → **68.13** |
| `RS` | 76 → **75** | 36 → **39** | 3.8776 → **3.8313** | 1.8368 → **1.9923** | 2.1111 → **1.9231** | 67.86 → **65.79** |
| `RLC` | 92 → **92** | 29 → **28** | 1.8002 → **1.7991** | 0.5675 → **0.5475** | 3.1724 → **3.2857** | 76.03 → **76.67** |

Seed-level differences are small and localized:
- **`JPM`:** `米` (`104`), `飯` (`95`), `粥` (`81`), and `麥` (`0`) are unchanged; `麵` increases by 1 (`51` → `52`) and `餅` decreases by 3 (`82` → `79`).
- **`RS`:** `米` (`58`), `飯` (`10`), `麥` (`1`), and `餅` (`10`) are unchanged; `粥` decreases by 1 (`8` → `7`) and `麵` increases by 3 (`25` → `28`, NF `1.2755` → `1.4303`), shifting the `RS` rice/wheat ratio slightly down from `2.1111` to `1.9231`.
- **`RLC`:** `米` (`42`), `飯` (`18`), `粥` (`32`), `麥` (`0`), and `餅` (`9`) are unchanged; `麵` decreases by 1 (`20` → `19`).

Overall, the substantive comparative pattern — highest density in `JPM`, intermediate in `RS`, lowest and most rice-skewed in `RLC` — is **unchanged**.

---

## C. Contextual Associations (Stage 4, Window = ±5)

Using the identical ±5 lexical-token window, sentence/chapter boundaries, 193-word shared stopword list, pooled frequency threshold `≥ 3`, and post-PPMI cell filter `count ≥ 3`:
- **Shared vocabulary:** `334` retained context words (`1,618` total unique, `N = 3,877` events; `2,305` matrix sum; `253` nonzero PPMI cells) vs. `341` retained (`1,611` unique, `N = 3,913`; `2,363` matrix sum; `252` nonzero PPMI cells) in the normalized run.

### Top-3 Category-Level PPMI Associations

| Row | Traditional Top-3 (`n`, PPMI) | Normalized Top-3 (`n`, PPMI) | Difference |
| --- | --- | --- | --- |
| `JPM_Rice` | `放` (9, `1.1621`), `鍋` (7, `1.1621`), `奶奶` (6, `1.1621`) | `放` (9, `1.1498`), `锅` (8, `1.1498`), `奶奶` (6, `1.1498`) | Same top-3 words (`鍋` `n=7` vs. `8`) |
| `JPM_Wheat` | `兩隻` (6, `2.0937`), `壽桃` (6, `2.0937`), `武大` (6, `2.0937`) | `两只` (6, `2.1057`), `寿桃` (6, `2.1057`), `武大` (6, `2.1057`) | Identical top-3 terms & counts |
| `RS_Rice` | `船家` (4, `3.1426`), `養` (4, `3.1426`), `剩下` (3, `3.1426`) | `养` (4, `3.1896`), `船家` (4, `3.1896`), `剩下` (3, `3.1896`) | Identical top-3 terms (tied ceiling PPMI) |
| `RS_Wheat` | `捧` (5, `3.4925`), `喫` (17, `3.3038`), `裏` (6, `2.9482`) | `店里` (4, `3.3222`), `捧` (4, `3.3222`), `面` (5, `3.2816`) | **Shifted:** historical variants `喫`/`裏` and `dict.txt.big` segmentation replace `店里`/`面` |
| `RLC_Rice` | `喝` (4, `3.0620`), `出沒` (3, `3.0620`), `太太` (3, `3.0620`) | `半碗` (7, `3.0823`), `燕窝` (5, `3.0823`), `喝` (4, `3.0823`) | Tie-break shift at ceiling PPMI (`半碗`/`燕窩` remain in shared top-10) |
| `RLC_Wheat` | `子` (4, `3.3408`), `等` (4, `3.0413`), `道` (5, `2.3188`) | `等` (4, `2.8710`), `道` (5, `2.2360`), `吃` (11, `1.1511`) | **Shifted:** `4` nonzero features (vs. `3`), adds `子` |

* philological note:* In `RS_Wheat`, `喫` (17 occurrences) and `裏` (6 occurrences) surface in the top-3 because `context_stopwords.txt` lists `裡` (not the variant `裏`), and `喫` is intentionally unmapped without variant normalization. Adding `裏` to `context_stopwords.txt` is worth considering if you want `裏`/`裡` treated identically during stopword filtering.

---

## D. Cross-Novel Cosine Similarity (`w=5` & `w=10` Robustness)

| Category | Pair | `w=5` (`Norm` → `Trad`) | `w=10` Full (`Norm` → `Trad`) | `w=10` Common (`Trad`) |
| --- | --- | ---: | ---: | ---: |
| **Rice** | `JPM_Rice vs. RS_Rice` | 0.0032 → **0.0013** | 0.0051 → **0.0043** | 0.0056 |
| **Rice** | `JPM_Rice vs. RLC_Rice` | 0.0112 → **0.0104** | 0.0185 → **0.0174** | 0.0281 |
| **Rice** | `RS_Rice vs. RLC_Rice` | 0.0525 → **0.0486** | 0.0230 → **0.0246** | 0.0410 |
| **Wheat** | `JPM_Wheat vs. RS_Wheat` | 0.0564 → **0.0629** | 0.0558 → **0.0478** | 0.0710 |
| **Wheat** | `JPM_Wheat vs. RLC_Wheat` | 0.0269 → **0.0068** | 0.0057 → **0.0024** | 0.0044 |
| **Wheat** | `RS_Wheat vs. RLC_Wheat` | 0.0253 → **0.0000** | 0.0650 → **0.0356** | 0.0729 |

- **Rice is robust across both pipelines and both windows:** `RS_Rice vs. RLC_Rice` remains most similar and `JPM_Rice vs. RS_Rice` remains least similar (`most_similar_changed = False`, `least_similar_changed = False`).
- **Wheat shows sparsity-driven sensitivity:** `RLC_Wheat` has only `4` nonzero PPMI features (`98.80%` sparsity; vs. `3` / `99.12%` in Normalized), so `RS_Wheat vs. RLC_Wheat` drops to `0.0000` at `w=5` (no overlapping features with count ≥ 3). At `w=10` (pooled vocab `558`), `JPM_Wheat vs. RS_Wheat` **stays the most similar pair** in Traditional (`most_similar_changed = False`), whereas in Normalized it had flipped to `RS_Wheat vs. RLC_Wheat`.
- **Top-10 Jaccard overlap (`w=5` vs. `w=10`):** higher or equal in Traditional for 4 of 6 rows (`JPM_Rice` `0.4286` vs. `0.3333`; `JPM_Wheat` `0.4286` vs. `0.3333`; `RS_Rice` `0.3333`; `RLC_Rice` `0.2500`; `RLC_Wheat` `0.2727` vs. `0.1818`; `RS_Wheat` `0.2500` vs. `0.3333`).

---

## E. Candidate Pool & Intrinsic Evaluation (Stages 2 & 5)

Total extracted candidates dropped from **5,911** (Normalized) to **5,449** (Traditional):
- **Normalized:** `valid_rice=448`, `valid_wheat=198`, `ambiguous=744`, `non_target=4,521`
- **Traditional:** `valid_rice=447`, `valid_wheat=198`, `ambiguous=899`, `non_target=3,905`

### Binary Strict Target Detection (`manual_evaluation_sample.csv`, `n = 180`)

| Scope | Weighting | Precision (`Norm` → `Trad`) | Recall (`Norm` → `Trad`) | F1 (`Norm` → `Trad`) | Accuracy (`Norm` → `Trad`) |
| --- | --- | ---: | ---: | ---: | ---: |
| `OVERALL` | weighted | 0.9729 → **0.8819** | 0.1851 → **0.3112** | 0.3110 → **0.4601** | 0.7675 → **0.7550** |
| `OVERALL` | unweighted | 0.9500 → **0.8667** | 0.6064 → **0.5474** | 0.7403 → **0.6710** | 0.7778 → **0.7167** |
| `JPM` | weighted | 1.0000 → **0.9000** | 0.2116 → **0.3823** | 0.3493 → **0.5367** | 0.7476 → **0.7464** |
| `RS` | weighted | 1.0000 → **0.8500** | 0.2177 → **0.2905** | 0.3576 → **0.4330** | 0.7031 → **0.6964** |
| `RLC` | weighted | 0.8500 → **0.8500** | 0.1084 → **0.1938** | 0.1922 → **0.3156** | 0.8181 → **0.7887** |

### Error Profile Shift

| Error Category | Normalized (`n`, pool %) | Traditional (`n`, pool %) |
| --- | ---: | ---: |
| `conservative_ambiguous_or_missing_lexicon_entry` (FN) | 36 (`22.71%`) | 30 (`9.19%`) |
| `non_target_rule_false_negative` (FN) | 1 (`0.40%`) | 13 (`13.91%`) |
| `unspecified_grain_or_non_food_ambiguous` | 2 (`1.62%`) | 30 (`7.31%`) |
| `non_food_or_metaphorical_fp` (FP) | 3 (`0.15%`) | 8 (`1.40%`) |

*(Note: `output_traditional/automatic_predictions.csv` evaluates the post-lexicon Traditional extraction output directly against the annotated Traditional sample, whereas `output/automatic_predictions.csv` evaluated the pre-revision baseline, which accounts for much of the precision/recall shift alongside the `麵`/`面` separation.)*

---

## F. Summary & Methodological Note

The Traditional Chinese pipeline **reproduces the core literary finding** (rice > wheat across all three novels, `JPM > RS > RLC` in density, highest rice skew in `RLC`, and uniformly low cross-novel contextual cosine similarity with stable rice ranking) **without relying on lossy `t2s` conversion**. The main substantive differences are:
1. A cleaner, smaller candidate pool (`-462` candidates) by keeping `麵` distinct from `面`.
2. Slightly higher `RS_Wheat` counts (`39` vs. `36`) and lower `RLC_Wheat` similarity under extreme sparsity (`0.0000` at `w=5` between `RS_Wheat` and `RLC_Wheat`).
3. Orthographic and tokenization shifts in `RS_Wheat` top associations (`喫`, `裏` surfacing under `dict.txt.big` with variant mapping disabled).
