# Table 4 — Intrinsic Extraction Evaluation (Pre-Revision Stage 2 Baseline)

*Binary strict target detection (`valid_rice` + `valid_wheat` positive; `non_target` + `ambiguous` negative). Weighted estimates reconstruct the candidate pool from `evaluation_sampling_report.json`.*

| scope | weighting | sample_n | effective_weight_sum | precision | recall | f1 | accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OVERALL | weighted | 180 | 5449.0 | 0.8912 | 0.3038 | 0.4531 | 0.7454 |
| OVERALL | unweighted | 180 | 180.0 | 0.8833 | 0.5521 | 0.6795 | 0.7222 |
| JPM | weighted | 60 | 2519.0 | 0.9 | 0.3605 | 0.5148 | 0.7232 |
| JPM | unweighted | 60 | 60.0 | 0.9 | 0.5 | 0.6429 | 0.6667 |
| RS | weighted | 60 | 836.0 | 0.85 | 0.2905 | 0.433 | 0.6964 |
| RS | unweighted | 60 | 60.0 | 0.85 | 0.5312 | 0.6538 | 0.7 |
| RLC | weighted | 60 | 2094.0 | 0.9 | 0.2029 | 0.3311 | 0.7916 |
| RLC | unweighted | 60 | 60.0 | 0.9 | 0.6429 | 0.75 | 0.8 |
