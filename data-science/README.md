# Colatrack — Data Science

Pipeline that produces the synthetic data and the predictive maintenance models used by the backend.

## Pipeline

Run in this order (from any folder, paths are relative to the script):

| Step | Script | Input | Output |
| --- | --- | --- | --- |
| 1. Dataset generation | [generate_dataset.py](generate_dataset.py) | — | `data/industrial_iot_timeseries.csv`, `data/industrial_incidents.csv` |
| 2. Exploratory analysis | [eda_analysis.py](eda_analysis.py) | `data/` | `outputs/eda/*.png`, `outputs/eda/stats_*.csv` |
| 3. EDA PDF report | [generate_pdf_report.py](generate_pdf_report.py) | `outputs/eda/`, `assets/dejavu-fonts/` | `../docs/Rapport_Phase1_EDA_Colatrack.pdf` |
| 4. Model training | [train_models.py](train_models.py) | `data/` | `../backend/app/ml_models/*.joblib`, `outputs/reports/ml_metrics.json` |
| 5. Inference test | [inference_engine.py](inference_engine.py) | `../backend/app/ml_models/` | console output |

The models are written **directly into the backend** (`backend/app/ml_models/`): that is the only
copy, loaded by the API at startup.

## Dataset

- 6 months of operation (January → July 2026), one measurement every 5 minutes for each of the
  2 machines: **105,408 rows** and **43 incidents**.
- Simulates sensor noise, progressive wear, day/night and seasonal cycles, physical correlations
  between sensors, and a 24–72 h drift before each incident.
- Fixed random seed (42): the dataset is reproducible.

## Models

| Model | Role | Test results |
| --- | --- | --- |
| Isolation Forest (+ scaler) | Anomaly detection, per machine | — (unsupervised) |
| XGBoost | Probability of failure within 24 h, per machine | ROC-AUC 0.995 (osmosis) / 0.989 (filling) |
| Gradient Boosting Regressor | Health index, per machine | MAE 1.0 / 1.3 |
| Random Forest / Logistic Regression (+ scaler) | Quality risk (filling machine) | Accuracy 83%, ROC-AUC 0.81 |

Full metrics: [outputs/reports/ml_metrics.json](outputs/reports/ml_metrics.json).
Feature engineering is detailed in [docs/rapport_feature_engineering.md](../docs/rapport_feature_engineering.md) (in French).

## Structure

```text
data-science/
├── data/              # Generated CSV datasets
├── outputs/
│   ├── eda/           # EDA charts and statistics
│   └── reports/       # Model metrics (ml_metrics.json)
├── assets/
│   └── dejavu-fonts/  # Fonts used for the PDF report
└── *.py               # Pipeline scripts
```

## Dependencies

```bash
pip install pandas numpy scipy matplotlib seaborn scikit-learn==1.6.1 "xgboost<3" imbalanced-learn joblib fpdf2
```

The `scikit-learn` and `xgboost` versions must match the backend's (see
`backend/requirements.txt`), otherwise the API cannot load the models.
