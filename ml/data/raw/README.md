# v9 corrected synthetic dataset and model evaluation

- Generated from unchanged v4 source; earlier versions are preserved.
- Fixed certification mapping: `3+` maps to conservative lower-bound count 3 (normalized 0.75), not zero.
- All category mappings are exhaustive and unexpected categories stop generation.
- Retains v6 weights to isolate the correction; target intercept calibrated to v4 target prevalence.
- 3-fold CV compares Logistic Regression C=0.1, 1, 10 on a reproducible 6,000-row sample from training only.
- Best LR is fitted on the full 59,999-row training partition; held-out 15,000 rows are not used for selection.
- Outputs include model, test metrics, calibration, subgroup summaries, permutation importance and mapping audit.

**Critical:** Labels are synthetic. Metrics only measure recovery of assumed simulation patterns, not real-world internship prediction. Obtain verified student outcomes before any real deployment claim.
