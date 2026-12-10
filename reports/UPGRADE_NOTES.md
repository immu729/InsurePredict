# Upgrade audit

The uploaded snapshot was a Python FastAPI application with an HTML form, a MongoDB-backed training pipeline, an experiments notebook, a MongoDB setup notebook and Google Drive model distribution. It used a Random Forest and SMOTEENN. The ZIP contained schema configuration and the source CSV reference, while the CSV and a trained model were absent. The MIT license and Dipan Mondal attribution remain in the upgraded project.

| Original finding | Upgrade |
| --- | --- |
| The transformation separately resampled the held-out test set with SMOTEENN. | Grouped stratification preserves the original target distribution, and class weighting runs within the training folds. |
| The estimator fit fixed Random Forest parameters and reported limited threshold metrics. | Grid search compares Logistic Regression and Random Forest by mean validation average precision. A separate calibration set determines probability mapping and decision threshold. |
| Data transformation was repeated across training, evaluation and serving, with manually encoded vehicle age fields. | One serialized pipeline handles the raw customer inputs at inference and evaluation. |
| A GET route triggered long-running training and surfaced exception strings. | A training CLI manages model versions. API requests validate payloads and report structured errors. |
| Basic inference depended on cloud credentials and a remotely hosted model. | The default runtime uses Joblib and SQLite locally. MongoDB ingestion is optional and environment-configured. |
| Dockerfile and model configuration were empty. The requirements listed legacy cloud dependencies with loose version constraints. | A non-root container and pinned dependencies cover the working app. CLI configuration records seeds and search settings. |
| The dashboard was one HTML form with a binary result. | Six responsive pages provide probability, explanations, batch upload and export, historical activity, model reports and project details. |

The prior research notebooks remain in the original upload. Their useful data reference and feature definitions are carried into the reproducible fetch script, schema and README. They are replaced in the upgraded execution path by source-controlled training, aggregate data audit, and measured evaluation reports.
