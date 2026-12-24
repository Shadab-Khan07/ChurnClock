# Launch and share

## Windows laptop

1. Install 64-bit Python 3.12 with the Python launcher. Check with `py -3.12 --version` in PowerShell.
2. Extract the ZIP. Open the inner folder containing app.py. Do not run from inside the compressed archive.
3. Double-click start_windows.bat or run the README commands. The script creates a local environment and installs requirements once. Internet is needed for the first setup.
4. Open the localhost address printed in the terminal, usually [localhost:8501](http://localhost:8501). The private edition shows “KKBox · Private study”. The public version shows a synthetic banner.
5. Check the 30-day predictor, try the sample CSV and download the report. Stop with Ctrl+C.

If the launcher is missing, use a working Python 3.12 executable instead of py -3.12. For a busy port add `--server.port 8502` to the Streamlit command. For changed dependencies reinstall with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. If the private folder is absent, the synthetic banner is intentional. Do not substitute the demo model for the research fit or rename its file to hide the banner.

## Free public demo on Streamlit Community Cloud

1. Extract **ChurnClock_PublicDemo.zip** in a separate folder. It contains demo/model.json. Confirm there is no private folder, research PDF, notebook, user CSV or database. The only input CSV should be examples/synthetic_customers.csv. The .gitignore file is helpful with Git, but manual web uploads may bypass it.
2. Create a GitHub repository called ChurnClock. Put the **contents** of the extracted project folder at the repository root, including .streamlit/config.toml and the clock, demo, examples, tests and docs directories. Check that app.py and requirements.txt are visible at the root. Do not commit the ZIP itself.
3. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub. Choose **Create app** and the option for an existing app. Select the repository and branch, normally main. Set the entry point to app.py.
4. Select Python 3.12 in Advanced settings. No secrets are needed. Choose an available subdomain and deploy.
5. Open the assigned streamlit.app address in a signed-out browser. Confirm the synthetic banner, all six pages, a manual estimate and an example download. Keep the public upload workflow restricted to fictional examples in your demonstration. Hosting sends uploads to the server. This prototype has no account controls.
6. Add the working link to your portfolio with the label “Interactive demo with simulated data”. Keep the actual research results separately identified.

For a build failure, inspect the cloud logs and check the branch, repository root, Python version and requirements. A blank chart can indicate a stale browser cache. Missing demo/model.json requires restoring the bundled demo artifact. A static GitHub Pages site can link to this app. Python needs a running server.

[Official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

No external account is connected by the package. No deployment, domain reservation or public upload was performed.
