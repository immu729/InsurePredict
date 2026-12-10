# Release verification

The release uses Random Forest model `20261210-090149-e0e02f` and the independently checksummed, 381,109-row source CSV.

| Check | Result |
| --- | --- |
| Full training CLI | Exit 0. Validated the public CSV, compared both candidates, calibrated the winner, evaluated 76,220 held-out profiles, and published the Joblib pipeline, EDA and evaluation JSON. |
| Pytest | **13 passed** on the release artifact. Covered split isolation, preprocessing, model reload and explanation consistency, input validation, upload validation and limits, transaction behavior, history filters and export, readiness, routes, and OpenAPI. |
| Chromium | Passed the six dashboard routes at desktop size, valid and invalid batch uploads, sorting and downloads, history search and pagination, chart controls, and mobile layout and navigation. |
| Docker | Built the non-root image, verified API health and model scoring in the container, and verified persisted SQLite history across a restart using a named volume. |
| Source attribution | The upgraded MIT license is byte-for-byte identical to the license in the supplied ZIP. The Kaggle training CSV matches the pinned public mirror byte-for-byte. |

The Cloud Python runtime emitted multiprocessing resource-tracker cleanup messages after the full training run published the model and exited successfully. Reload tests, Chromium, and Docker verified the resulting artifact. Docker needed the Cloud proxy’s CA through a temporary BuildKit secret during dependency installation. The release Dockerfile uses normal package verification.

The optional MongoDB reader requires a collection and connection settings. Verification used CSV training and the default SQLite application store.

## Browser captures

- [Overview](screenshots/overview.png)
- [Individual prediction](screenshots/individual.png)
- [Batch prediction](screenshots/batch.png)
- [Model analytics](screenshots/model.png)
- [Prediction history](screenshots/history.png)
- [About](screenshots/about.png)
- [Mobile overview](screenshots/mobile.png)

The screenshots use model predictions from synthetic profiles. Metrics come from the real held-out dataset.
