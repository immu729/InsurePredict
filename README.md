# InsurePredict

InsurePredict estimates whether an existing customer will express interest in a vehicle insurance offer. Campaign teams can score individual profiles or CSV lists, review model factors, and export the results. The interface shows stored scoring activity separately from historical labeled model evaluation.

![InsurePredict dashboard running with scored synthetic profiles](reports/screenshots/overview.png)

## Run locally

Use Python 3.12. The release ZIP includes the verified CSV, trained model and evaluation reports. If you are working from source alone, run the training commands below before starting the application.

```sh
cd InsurePredict
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 3000
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Open `http://127.0.0.1:3000/` and use **Individual Prediction → Fill synthetic example** to try a score. **Batch Prediction → Download CSV template** supplies the input headers and one synthetic row. A fresh workspace starts with an empty SQLite database. To create a separate workspace with model-scored synthetic profiles, stop the local server and run the following commands.

```sh
python -m scripts.seed_demo --db var/demo.sqlite3 --rows 80
INSURE_DB=var/demo.sqlite3 uvicorn app.main:app --host 127.0.0.1 --port 3000
```

On PowerShell, set `$env:INSURE_DB = "var/demo.sqlite3"` before running Uvicorn. The demo creates real scores with current execution timestamps. History labels each synthetic profile as **Demo**.

## Train and test

```sh
python -m scripts.fetch_data
python train.py --csv data/vehicle.csv
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Training uses the settings in [config/training.json](config/training.json). Use `--config path/to/settings.json` to run a separate experiment and `--artifacts path/to/artifacts` to choose its destination. Each successful run writes the fitted pipeline, metadata, evaluation curves, feature importance and EDA report under `artifacts/<version>/`, then atomically changes the `artifacts/current` pointer. Restart the server to activate a new version. Install and run from the repository root. Environment variables in [.env.example](.env.example) configure the artifact path and SQLite database. Keep Joblib artifacts from trusted sources.

Optional MongoDB ingestion uses a collection with the same columns as the CSV. Install `pymongo==4.13.0`, set `MONGO_URI` and `MONGO_DATABASE` in your environment or an untracked `.env`, then run `python train.py --mongo-collection vehicle`. MongoDB supplies training rows only. SQLite handles application storage in both modes.

## Data and methodology

The notebook in the original project identifies the public vehicle insurance cross-sell training CSV. The fetch script pins the mirror revision and verifies its SHA-256. We also verified the identical hash of `train.csv` from the Kaggle dataset listed under **CC0 1.0**. The source contains 381,109 historical profiles and 46,710 positive responses. The original data fields include demographics, licence status, anonymized region and sales channel codes, existing insurance, vehicle age and damage, annual premium, and customer tenure. The binary `Response` records stated interest in the offer. [Dataset and license](https://www.kaggle.com/datasets/annantkumarsingh/health-insurance-cross-sell-prediction-data) · [Pinned CSV mirror](https://raw.githubusercontent.com/vikashishere/YT-MLops-Proj1/1f0c38f94ad294bac4eb9a3272d62567f3ab026d/notebook/data.csv)

1. Validate required headers, categories, ranges and the binary target. Drop invalid rows, repeated IDs and conflicting IDs. Keep legitimate missing features for fold-local imputation. Exclude IDs from the feature matrix.
2. Group identical feature profiles before stratified splitting. Create a held-out test split and a separate calibration split. Keep the remaining rows for candidate fitting and cross-validation.
3. Fit median imputation and scaling for continuous variables, mode imputation for binary and categorical variables, and one-hot encoding for categories and identifier codes. Fold-local pipelines include each classifier and its imbalance weighting.
4. Tune Logistic Regression and Random Forest in 3-fold stratified group cross-validation. Select the largest validation average precision. Fit sigmoid probability calibration on the separate calibration split and choose the threshold that maximizes its F1.
5. Evaluate the selected model once on the test split. Store ROC, precision–recall, the confusion matrix, Brier score, log loss and the reliability curve. Estimate global feature importance on a fixed calibration sample using permutation loss in average precision.

Individual explanations replace one input at a time with the fitting split’s median or mode and report the score difference in percentage points. The dashboard displays the five largest absolute differences.

## Evaluation

See the [model evaluation and data audit](reports/MODEL_REPORT.md) for the exact artifact version, split sizes, comparison results, decision threshold, calibration and test metrics. The Model Analytics page reads the bundled report through the API.

![Model analytics and held-out evaluation in InsurePredict](reports/screenshots/model.png)

## Architecture

```mermaid
flowchart LR
    Input["CSV or optional MongoDB"] --> Validate["Schema validation and EDA"]
    Validate --> Train["Grouped splits, model search and calibration"]
    Train --> Joblib["Versioned Joblib pipeline and evaluation JSON"]
    Joblib --> API["FastAPI and Pydantic"]
    Dashboard["Responsive HTML, CSS and JavaScript"] <--> API
    API <--> SQLite["SQLite scores, batches and model metadata"]
```

| Component | Location |
| --- | --- |
| Training CLI and configuration | `train.py`, `config/training.json` |
| Data validation, model pipeline, evaluation | `src/components/`, `src/pipeline/training.py` |
| Inference, validation and persistence | `app/api/`, `app/schemas/`, `app/services/` |
| Dashboard | `app/templates/`, `app/static/` |
| Test suite | `tests/` |
| Screenshots and interview materials | `reports/`, `INTERVIEW_GUIDE.md` |

[Release verification](reports/VERIFICATION.md)

## API

Interactive OpenAPI is served at `http://127.0.0.1:3000/docs`. All endpoints accept or return JSON unless specified otherwise.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Model and storage readiness, with HTTP 503 when degraded |
| POST | `/predict` | One profile as a JSON object, plus estimated probability, class, model version and explanation |
| POST | `/predict/batch` | Multipart `file` with UTF-8 CSV, up to 2 MiB and 1,000 rows |
| GET | `/predict/template.csv` | Input headers and one synthetic example |
| GET | `/model/metrics` | Evaluation, curves, feature importance and candidate comparison |
| GET | `/model/info` | Model version, decision threshold, data hash and training settings |
| GET | `/analytics?days=7` | Counts, interest rate, vehicle ages and daily UTC volume |
| GET | `/predictions/history` | Paginated saved predictions with optional search, outcome and source filters |
| GET | `/predictions/history/export` | CSV download using the same filters |

```sh
curl -sS http://127.0.0.1:3000/predict -X POST -H 'Content-Type: application/json' \
  -d '{"Gender":"Female","Age":44,"Driving_License":1,"Region_Code":28,"Previously_Insured":0,"Vehicle_Age":"1-2 Year","Vehicle_Damage":"Yes","Annual_Premium":34000,"Policy_Sales_Channel":26,"Vintage":170}'
```

To submit a CSV, run `curl -sS -F file=@profiles.csv http://127.0.0.1:3000/predict/batch`. Remove target and customer ID columns from inference CSVs. Headers can be in any order. Invalid uploads return field and row details and write zero predictions. Stored records contain score metadata, vehicle age band and previous-insurance status. Input profiles and uploaded CSVs are discarded after scoring.

## Docker

Build from the release directory with a populated `artifacts/current` pointer. Use a named Docker volume to retain SQLite records.

```sh
docker build -t insurepredict .
docker run --rm -p 127.0.0.1:3000:3000 -v insurepredict-data:/app/var insurepredict
```

## Limitations and follow-up work

- The label reflects historical interest. Conversion and campaign lift require separate measurement. Codes and score calibration may drift across insurers, geographies or time periods.
- The split can group identical profiles but the public dataset lacks timestamps and cross-policy customer identifiers. A temporal split and recurring-customer validation require more data.
- Class weights and probability calibration address distinct issues. The operating threshold balances historical precision and recall using F1, so a campaign with explicit contact costs should choose a threshold on separate validation data.
- Gender, age and geographic codes warrant fairness review. Feature dependence can affect both kinds of explanation. A future review should include subgroup calibration, error rates and appropriately scoped policy controls.
- This is a locally hosted portfolio application. Shared production operation would require authentication, retention controls, and additional concurrency and load testing.
- Model promotion, retraining and monitoring are manual. Training produces a new version and the process loads that version on restart.

## Attribution

Based on **Vehicle-Insurance-Domain** by **Dipan Mondal**, copyright 2025, from the supplied snapshot `057924a604595bbcdc30a8d64e2307d0642d61fc`. The original [MIT License](LICENSE) is preserved verbatim. The source project provided a MongoDB ingestion pipeline, schema checks, SMOTEENN transformation, random forest training, Google Drive model handling and a FastAPI form. This revision preserves that domain and supported raw inputs while replacing the implementation with a separately testable local-first workflow. [Modification audit](reports/UPGRADE_NOTES.md)

The dashboard’s vehicle artwork was generated for this project. Inter is distributed under the [SIL Open Font License](app/static/INTER-OFL.txt). The dataset has its own license above.
