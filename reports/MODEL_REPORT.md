# Model evaluation report

**Release model** · Random Forest · `20261210-090149-e0e02f`

## Data audit

The source CSV contains 381,109 records and matches SHA-256 `3b60d1072851756367817fb155e6e755ffa79509daa806720719bc395dfbea7d`. Validation retained 381,109 records with 46,710 positive responses (12.26%) and 334,399 negative responses. The audit counted 0 invalid records, 0 duplicate records, 0 rows with a conflicting identifier and 0 missing feature values in retained records.

| Feature | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Age | 20 | 36.0 | 85 |
| Annual Premium | 2,630 | 31,669.0 | 540,165 |
| Vintage | 10 | 154.0 | 299 |

The split used seed 42 and keeps identical feature profiles together.

| Partition | Rows | Role |
| --- | ---: | --- |
| Fit and model selection | 243,908 | Stratified group cross-validation and fitted candidate pipelines |
| Calibration | 60,981 | Fit sigmoid, set the threshold, and estimate permutation importance on a 5,000-row sample |
| Test | 76,220 | One final evaluation for the selected pipeline |

## Candidate comparison

Grid search selected on mean validation average precision across 3 folds.

| Candidate | Mean AP | AP fold SD | Mean ROC–AUC | Selected parameters |
| --- | ---: | ---: | ---: | --- |
| Logistic Regression | 0.3342 | 0.0044 | 0.8489 | `C=0.2` |
| Random Forest | 0.3592 | 0.0028 | 0.8543 | `max_depth=22`, `min_samples_leaf=12` |

## Held-out test results

The decision threshold is **0.263313**. A score at or above the threshold is classified as interested. The threshold maximizes F1 on the calibration split.

| Measure | Value |
| --- | ---: |
| Accuracy | 0.7847 |
| Precision | 0.3299 |
| Recall | 0.7370 |
| F1 | 0.4558 |
| ROC–AUC | 0.8545 |
| PR–AUC (average precision) | 0.3571 |
| Positive prevalence and AP baseline | 0.1223 |
| Brier score (calibrated) | 0.0871 |
| Brier score (before calibration) | 0.1695 |
| Log loss (calibrated) | 0.2667 |
| Log loss (before calibration) | 0.4621 |

| Actual response | Predicted not interested | Predicted interested |
| --- | ---: | ---: |
| Not interested | 52,943 | 13,955 |
| Interested | 2,452 | 6,870 |

The release JSON includes up to 320 sampled coordinates for the ROC and precision–recall plots. AUC and average precision are computed from the full set of test probabilities. The calibration plot compares quantile-binned predicted and observed response rates.

## Global feature importance

Values are mean average-precision loss from four independent feature shuffles in the calibration sample. A negative result means the shuffled feature slightly improved the measured score in this sample. Effects depend on the sample and correlated fields.

| Feature | AP loss | Repeat SD |
| --- | ---: | ---: |
| Vehicle damage | 0.09002 | 0.00939 |
| Customer age | 0.06068 | 0.00554 |
| Previously insured | 0.05538 | 0.00606 |
| Sales channel | 0.04391 | 0.00976 |
| Region code | 0.02496 | 0.01166 |
| Vehicle age | 0.01410 | 0.00564 |
| Gender | 0.00117 | 0.00106 |
| Customer tenure | 0.00051 | 0.00249 |
| Driving licence | -0.00061 | 0.00120 |
| Annual premium | -0.00171 | 0.00296 |

## Files

- [Evaluation JSON](../artifacts/20261210-090149-e0e02f/evaluation.json)
- [EDA JSON](../artifacts/20261210-090149-e0e02f/eda.json)
- [Versioned fitted pipeline](../artifacts/20261210-090149-e0e02f/pipeline.joblib)
- [Screenshot of model analytics](screenshots/model.png)
