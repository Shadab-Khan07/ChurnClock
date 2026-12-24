# Verification record

## Executed locally

| Check | Result |
| --- | --- |
| File and schema | SHA-256 matched the original audit. Unique IDs, counts, flags, missingness, age flags and outcome constraints passed. |
| Offline fit | Both research and simulated training commands completed on CPU. The final Cox runs completed with convergence warnings configured as errors. Rerunning research training reproduced the selected curves and reported metrics to displayed precision. |
| Clean install | Installed requirements.txt into a new Linux Python 3.12 virtual environment. pip check passed. |
| App and scoring suite | 10 tests passed in each edition. The private suite exercised 37 research and 11 simulated combinations, including boundary days, remaining medians and partial horizons. |
| Training checks | Two additional tests passed for tied-event survival, censoring weights and an all-censored sample. |
| Streamlit server | Local HTTP health endpoint returned OK. All six pages loaded and navigation worked. |
| End-to-end | Headless Chromium opened both editions, changed tenure to 820, downloaded the example and profile catalogues, uploaded eight valid rows plus one invalid row and downloaded the ranked report. The invalid row was retained. Plan comparison, confidence bands and the performance selector were exercised. |
| Layout | Checked 1440 × 960 desktop and 390 × 850 overview in Chromium. No horizontal document overflow at the tested mobile width. |

## Repeat the tests

From the project root, using the same Python environment as the app, run the following.

```bash
python -m pip check
python -m unittest discover -s tests -v
```

For the two optional training tests first install training.txt.

```bash
python -m unittest discover -s tests -p "check_training.py" -v
```

For the optional browser test install Playwright in a development environment, then install Chromium. Start the app in one terminal and run tests/browser.py in a second terminal from the root.

```bash
python -m pip install playwright
python -m playwright install chromium
python -m streamlit run app.py --server.port 8512 --server.address 127.0.0.1
```

```bash
python tests/browser.py
```

The browser test also accepts CHROME_PATH for an existing Chromium executable and APP_URL for an alternative local port. The verification environment used a separately installed headless Chromium executable. Browser tools are optional and excluded from the hosted application dependencies.

## Boundaries

Windows batch execution, the user's laptop, Safari, physical phones, external hosting, concurrent load, production privacy controls and future-cohort accuracy were not tested. The app checks CSV structure, safe aliases and numeric limits, but users must supply correct baseline values and genuinely active accounts. It cannot detect a plan switch from a single row. Static model summaries are specific to this sample and version. Never use live personal data on a public demo.
