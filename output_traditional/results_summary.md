# Results Summary (Traditional Chinese Pipeline)

---

## Brief Summary

Across the three Ming–Qing novels (**275 chapters**, **1,235,904 lexical tokens**), **693** accepted rice- and wheat-related occurrences were extracted (**460 rice**, **233 wheat**). Rice exceeds wheat in every novel, and normalized density follows `JPM > RS > RLC`. Within-vocabulary shares are broadly balanced (~64%–68% rice vs. ~32%–36% wheat). Cross-novel contextual cosine similarities (`w=5`, shared vocabulary `V = 353`) are low across all pairs: `RS_Rice–RLC_Rice` (`0.0498`) is highest for rice, and `RS_Wheat–RLC_Wheat` (`0.0782`) is highest for wheat.

---

## Table 1 — Corpus Statistics

| Novel | Title | Chapters | Cleaned Chars | Lexical Tokens | Accepted Targets |
| --- | --- | ---: | ---: | ---: | ---: |
| `JPM` | 金瓶梅 (*Jin Ping Mei*) | 100 | 860,896 | 528,769 | 424 |
| `RS` | 儒林外史 (*The Scholars*) | 55 | 323,850 | 195,758 | 133 |
| `RLC` | 紅樓夢 (*Dream of the Red Chamber*) | 120 | 851,411 | 511,377 | 136 |
| **Total** | — | **275** | **2,036,157** | **1,235,904** | **693** |

---

## Table 2 — Normalized Frequencies & Ratios (per 10,000 Lexical Tokens)

| Novel | Rice Count | Wheat Count | Rice NF / 10k | Wheat NF / 10k | R/W Ratio | Rice Share | Wheat Share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `JPM` | 283 | 141 | 5.3521 | 2.6666 | 2.0071 | 66.75% | 33.25% |
| `RS` | 85 | 48 | 4.3421 | 2.4520 | 1.7708 | 63.91% | 36.09% |
| `RLC` | 92 | 44 | 1.7991 | 0.8604 | 2.0909 | 67.65% | 32.35% |

---

## Table 3 — Seed-Level Counts

| Novel | `米` | `飯` | `粥` | `麥` | `麵` | `餅` | `other_wheat` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `JPM` | 108 | 93 | 82 | 1 | 53 | 79 | 8 |
| `RS` | 68 | 10 | 7 | 1 | 29 | 9 | 9 |
| `RLC` | 41 | 19 | 32 | 0 | 18 | 9 | 17 |

---

## Table 4 — Top-5 Contextual Associations (PPMI, Window = ±5, `V = 353`)

| Novel | Category | Top 5 Context Words (`n`, PPMI) |
| --- | --- | --- |
| `JPM` | Rice | `放` (9, `1.22`), `鍋` (7, `1.22`), `役` (6, `1.22`), `割` (5, `1.22`), `家中` (5, `1.22`) |
| `JPM` | Wheat | `兩隻` (6, `2.10`), `壽桃` (6, `2.10`), `武大` (6, `2.10`), `喜` (4, `2.10`), `一副` (3, `2.10`) |
| `RS` | Rice | `船家` (4, `3.12`), `養` (4, `3.12`), `剩下` (3, `3.12`), `參` (3, `3.12`), `圓` (3, `3.12`) |
| `RS` | Wheat | `三十個` (3, `3.92`), `三個` (3, `3.51`), `饅頭` (4, `3.34`), `捧` (5, `3.24`), `喫` (17, `3.05`) |
| `RLC` | Rice | `喝` (4, `3.18`), `半碗` (7, `3.18`), `出沒` (3, `3.18`), `太太` (3, `3.18`), `他們` (4, `2.86`) |
| `RLC` | Wheat | `聽見` (3, `4.45`), `庵` (11, `4.21`), `等` (5, `2.69`), `子` (4, `2.55`), `一個` (3, `2.13`) |

---

## Table 5 — Cross-Novel Cosine Similarity & Window Robustness (`w=5` vs. `w=10`)

| Category | Pair | `w=5` | `w=10` (Full) | `w=10` (Common) | `|Δ|` (Full) |
| --- | --- | ---: | ---: | ---: | ---: |
| Rice | `JPM_Rice vs. RS_Rice` | 0.0015 | 0.0037 | 0.0044 | 0.0022 |
| Rice | `JPM_Rice vs. RLC_Rice` | 0.0135 | 0.0220 | 0.0352 | 0.0085 |
| Rice | `RS_Rice vs. RLC_Rice` | 0.0498 | 0.0301 | 0.0502 | 0.0197 |
| Wheat | `JPM_Wheat vs. RS_Wheat` | 0.0510 | 0.0315 | 0.0430 | 0.0195 |
| Wheat | `JPM_Wheat vs. RLC_Wheat` | 0.0155 | 0.0054 | 0.0102 | 0.0101 |
| Wheat | `RS_Wheat vs. RLC_Wheat` | 0.0782 | 0.0259 | 0.0488 | 0.0523 |

---

## Table 6 — Intrinsic Extraction Evaluation (Binary Strict, `n = 180`)

| Scope | Weighting | Sample `n` | Precision | Recall | F1 | Accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `OVERALL` | weighted | 180 | 0.8912 | 0.3038 | 0.4531 | 0.7454 |
| `OVERALL` | unweighted | 180 | 0.8833 | 0.5521 | 0.6795 | 0.7222 |
| `JPM` | weighted | 60 | 0.9000 | 0.3605 | 0.5148 | 0.7232 |
| `RS` | weighted | 60 | 0.8500 | 0.2905 | 0.4330 | 0.6964 |
| `RLC` | weighted | 60 | 0.9000 | 0.2029 | 0.3311 | 0.7916 |

---

