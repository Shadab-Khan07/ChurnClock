# ChurnClock

**Subscription retention intelligence** · [Shadab Khan](https://github.com/Shadab-Khan07) · [Portfolio](https://shadab-khan07.github.io/)

How likely is an active subscriber to leave over the next 30, 60 or 90 days? ChurnClock uses first-day billing information and time already subscribed to estimate the remaining survival curve. It can rank a CSV of active accounts, estimate one month of exposed revenue and show how the underlying model performed.

## Run locally

Use 64-bit Python 3.12. On Windows with the Python launcher, unzip the project, open the folder containing this README and double-click **start_windows.bat**. The first run downloads dependencies. Keep the terminal open while using the app. Press Ctrl+C to stop.

Manual setup in Windows PowerShell, from this folder, requires no activation script.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

On macOS or Linux use the following commands.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address localhost
```

Open [localhost:8501](http://localhost:8501) or the URL printed in the terminal. The saved model is already fitted. No GPU, API key, database server or original CSV is needed.

## Choose the correct edition

| Edition | Data and purpose |
| --- | --- |
| Private study | When private/model.json exists, the app loads the research fit and its aggregate results. Keep this folder local. |
| Public demo | With the private folder absent, the app reads demo/model.json. All displayed metrics and predictions come from 33,000 simulated starts. A banner identifies this mode. |

To force demo mode locally, set CHURNCLOCK_DEMO=1 before launch. Removing that setting restores automatic selection. Use the separate public ZIP for hosting. Never upload the private archive.

## Three-minute walkthrough

1. In **Executive overview**, compare the renewal curves and change assumed monthly USD to see how exposure scales.
2. In **Customer risk predictor**, select 30 days, 149 paid, auto-renew off. Compare signup with tenure 90. Only change tenure. Notice that remaining risk is conditional on continued subscription.
3. In **Bulk customer analysis**, use the eight fictional accounts. Download the ranking. Inspect the zero-code warning before prioritizing any contact.
4. In **Survival intelligence**, compare plan groups and toggle 95% confidence bands. Look for abrupt drops around renewal dates.
5. In **Model performance**, compare signup with subscribers already active at day 90. Check the calibration points and proportional hazards diagnostics.
6. In **About ChurnClock**, review the equation, assumptions and author links.

## Private research findings

The study used 100,000 unique first observed KKBox episodes. A holdout of 15,000 subscribers gave these signup results. These figures do not describe the simulated public app.

| Model | Validation IBS ↓ | Test IBS ↓ | Test C-index ↑ |
| --- | ---: | ---: | ---: |
| Pooled Kaplan–Meier | 0.2052 | 0.2034 | 0.5000 |
| Ridge Cox PH | 0.0942 | 0.0919 | 0.8694 |
| Cox with segment indicators | 0.0825 | 0.0807 | 0.8833 |
| **Segment Kaplan–Meier** | **0.0700** | **0.0683** | **0.8942** |

The selected estimator had the lowest validation integrated Brier score over days 1–90. The C-index uses 90-day risk. Among paid 30-day plans, concordance fell to 0.7243. The model cannot separate identical profiles at the same tenure. Reported performance comes from random splits within one historical sample. No calendar-time or external validation was possible.

## How it works

| Component | Responsibility |
| --- | --- |
| train.py | Checks the audited input, creates independent splits, fits four models and writes a small JSON artifact |
| clock/features.py | Defines allowed features, plan bands and training-only segment membership |
| clock/evaluation.py | Builds survival and censoring curves, calibration bins, Brier scores and concordance |
| sensitivity.py | Reproduces the plan-mix sensitivity check |
| clock/predict.py | Shares conditional scoring, support checks, CSV validation and export across the app |
| app.py and clock/ui.py | Render all six pages with Streamlit and Plotly |
| tests | Exercise model behavior, UI navigation, browser downloads and survival calculations |

The original SQLite queries and EDA remain in the owner's unmodified notebook. They are independent of serving. No embedded notebook outputs, customer records or original data files ship here.

## Documentation

- [Methodology, risks and reproducibility](docs/Methodology.md)
- [Local troubleshooting and free deployment](docs/Deployment.md)
- [Interview questions and demo script](docs/Interview.md)
- [Tests and known limitations](docs/Verification.md)

This is an educational prototype. Verify source permissions, billing definitions, prediction-time availability, consent and future-cohort calibration before using it with real subscribers.
