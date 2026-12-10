# InsurePredict interview guide

## Opening explanation

InsurePredict is a vehicle insurance cross-sell decision-support project. It estimates the probability that an existing customer expresses interest in an offer. I built a reproducible classifier comparison, a versioned inference artifact, a FastAPI service, and a browser dashboard that supports individual and bulk scoring. The release includes the measured evaluation and the commands needed to reproduce it.

## Questions to prepare for

### Why did you measure average precision?

Only about 12.3% of the historical records express interest. A majority-class classifier can score highly on accuracy while finding zero interested customers. Average precision summarizes positive-class precision across recall levels. Its no-skill baseline is the positive prevalence. ROC–AUC measures ranking across both classes, while calibrated probability and threshold metrics answer separate operational questions.

### How did you prevent leakage?

I excluded customer identifiers from the model and grouped identical raw profiles so they could not cross split boundaries. A stratified group split held out final evaluation rows before training. A second group split provided the calibration set. Candidate search used stratified group folds on the fitting split. Each fold fit its own preprocessing and class weights. The calibration partition drove the sigmoid and F1 threshold. The selected pipeline was evaluated on the untouched test set.

### How were features and imbalance handled?

Continuous age, premium and tenure use median imputation and standard scaling. Binary licence and coverage flags use mode imputation. Unordered region and channel codes use one-hot encoding along with the string categories. Class-weighted logistic regression provides an interpretable baseline. The nonlinear forest models interactions such as vehicle age, insurance status and channel. Class weighting avoids generating synthetic categorical combinations, while sigmoid calibration corrects base-score probability distortion on separately labeled data.

### Why report both calibration and threshold quality?

Two models can produce similar rankings with very different probabilities. Brier score, log loss and the reliability plot describe probability quality. Precision, recall and F1 describe decisions after applying a threshold. The chosen threshold maximizes F1 on the calibration set. A real business threshold could incorporate expected uplift and contact costs after measuring both.

### What do the explanations mean?

Permutation importance measures the change in average precision after shuffling one feature in a fixed, labeled sample. A local factor measures the score change relative to a median or mode reference while holding other inputs fixed. Local effects are sensitivity calculations. Interacting and correlated variables mean effects need not add up and cannot establish causation.

### What happens when an API call scores a customer?

Pydantic validates the raw feature contract. FastAPI passes ordered features through the same fitted preprocessing and probability calibration used in evaluation. The service computes the class at the stored threshold, optionally derives local changes and commits the score to SQLite with a model version. A batch validates all rows before scoring, then commits the batch and predictions as one transaction. The UI reads aggregate activity and history from those records.

### How would you deploy or maintain it?

Train through the CLI using fixed seeds and a checksummed source. Keep evaluation and the Joblib predictor together under a versioned path and publish the active pointer atomically. Serve trusted, compatible artifacts from a non-root Docker image and persist SQLite with a volume. Validate a replacement on labeled data, compare metrics and load it on restart. A live deployment would add authentication, a drift review process, an outcome feedback loop and subgroup evaluation.

## Resume-ready descriptions

- Built a vehicle insurance cross-sell application with scikit-learn, FastAPI, SQLite and a responsive dashboard for individual and CSV batch scoring, model explanations and prediction exports.
- Designed a reproducible training pipeline with stratified grouped validation, class-weighted model selection, probability calibration and a versioned Joblib release.
- Tested model reload consistency, invalid inputs, atomic batch persistence, and six dashboard routes in Chromium, including responsive layout and navigation checks.

The measured scores and dataset sizes for a quantified bullet are in the [model report](reports/MODEL_REPORT.md).
