# Table 5 — Context Window Robustness Summary (Window ±5 vs. ±10)

| category | pair | sim_w5 | sim_w10_full_vocab | abs_diff_w5_vs_w10_full | sim_w10_common_vocab | abs_diff_w5_vs_w10_common | most_similar_changed | least_similar_changed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rice | JPM_Rice vs RS_Rice | 0.0015 | 0.0037 | 0.0022 | 0.0044 | 0.0029 | False | False |
| rice | JPM_Rice vs RLC_Rice | 0.0135 | 0.022 | 0.0085 | 0.0352 | 0.0217 | False | False |
| rice | RS_Rice vs RLC_Rice | 0.0498 | 0.0301 | 0.0197 | 0.0502 | 0.0004 | False | False |
| wheat | JPM_Wheat vs RS_Wheat | 0.051 | 0.0315 | 0.0195 | 0.043 | 0.008 | True | False |
| wheat | JPM_Wheat vs RLC_Wheat | 0.0155 | 0.0054 | 0.0101 | 0.0102 | 0.0053 | True | False |
| wheat | RS_Wheat vs RLC_Wheat | 0.0782 | 0.0259 | 0.0523 | 0.0488 | 0.0294 | True | False |
