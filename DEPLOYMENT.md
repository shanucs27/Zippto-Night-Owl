# Deployment and submission — Windows step by step

**Important:** The competition screenshot specifies a PUBLIC GitHub repo created after 21 Dec 2026, 12:00 AM IST; report and dashboard must open without login. Deadline: 27 Dec 2026, 11:59 PM IST. Links lock on submit. Do not submit before verifying all three.

## 1. Extract the project and run it locally

1. Download the project ZIP and extract it in Downloads or a folder such as `C:\Projects`.
2. Open the extracted `zippto-night-owl` folder in VS Code (File → Open Folder).
3. In Terminal → New Terminal (PowerShell), run:
   ```powershell
   py -3.12 --version
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
   If Python 3.12 is not installed, install it from https://www.python.org/downloads/ and check Add Python to PATH. If `py` is unavailable but `python --version` gives 3.12, use `python -m venv .venv`.
4. Open http://localhost:8501 (or the URL printed in terminal). Choose Night in Hour band. Confirm **29,343 orders**, **−₹21.52 CM/order**, **85.72% repeat**.
5. Change cities, groups, weeks, stores; verify pages. Press Ctrl+C to stop the server.

## 2. Independently reproduce and learn the analysis

Keep original competition dataset ZIP in the parent folder, never copy it into the GitHub repo. Run:
```powershell
.\.venv\Scripts\python.exe pipeline.py --zip "..\1797833337810-zippto_night_owl_v1.1.zip"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_project.py
.\.venv\Scripts\python.exe tests/test_dashboard.py
.\.venv\Scripts\python.exe report/build_report.py
```
If the archive is elsewhere use its actual complete path in quotes. Read `WALKTHROUGH.md`, inspect the first several raw duplicate pairs yourself, and check the queries in `sql/answers.sql`. You should be able to explain the decisions without relying on the report. Check contest policy on publishing derived data and AI use; the checkbox requires a truthful personal attestation.

## 3. Create the NEW public GitHub repo

1. Open https://github.com/new while logged into **your** account.
2. Owner = your account; Repository name = `zippto-night-owl`.
3. Description: `End-to-end grocery night delivery decision analysis, experiment readout and Streamlit dashboard`.
4. Choose **Public**. Leave README, .gitignore and license unchecked (files already included; don't grant a license for dataset without authority). Click Create repository.
5. In the extracted folder terminal:
   ```powershell
   git init -b main
   git add .
   git status
   git commit -m "Build reproducible Zippto Night Owl analytics project"
   git remote add origin https://github.com/YOUR_USERNAME/zippto-night-owl.git
   git push -u origin main
   ```
   Substitute YOUR_USERNAME (e.g. only if your actual account is shanucs27). If Git asks for identity:
   ```powershell
   git config user.name "Your Name"
   git config user.email "Your GitHub email or noreply address"
   ```
   Run commit again. If Git asks for browser login, authenticate via Git Credential Manager. Never paste access tokens into chat or source files.
6. Refresh repo and verify the PDF, `app.py`, `data/`, `results/`, `sql/`, `pipeline.py` and `requirements.txt` are present. `.streamlit/config.toml` should also be tracked; the dataset raw ZIP, SQLite, venv and secrets must not be tracked.
7. Public repository link: copy the exact URL from browser. Example, not a verified link: `https://github.com/YOUR_USERNAME/zippto-night-owl`.

Alternative: on a fresh GitHub repo, click "uploading an existing file", drag all extracted project files (including folders, hidden config if available) from inside the project, then Commit changes. Git CLI is recommended because it preserves directory structure and hidden config.

## 4. Deploy on Streamlit Community Cloud (free)

1. Open https://share.streamlit.io/.
2. Sign in / sign up with GitHub and authorize repository access.
3. Click **Create app** → **Yup, I have an app**.
4. Enter:
   - Repository: `YOUR_USERNAME/zippto-night-owl`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: choose a unique available subdomain (e.g., `zippto-night-owl-yourusername`).
5. In Advanced settings select **Python 3.12** if offered. No secrets are needed. Click Deploy.
6. Wait for build to finish. In case of failure, click Manage app / logs, read the first actual error. Confirm dependencies and file names are committed exactly. Refresh once deployment is ready.
7. Copy the generated `https://...streamlit.app` URL. Open a new Incognito window and verify without login. App settings → Sharing should be "This app is public and searchable" (public repo apps default public).
8. Test default and Night-only KPIs, experiment and forecasts. If the app sleeps after inactivity, wake it and re-check prior to submission. Do not use localhost as the dashboard link.

Official docs:
- https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
- https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app

## 5. Public report link

Open `report/Zippto_Night_Owl_Report.pdf` inside your GitHub repository. Copy the URL from the address bar:
`https://github.com/YOUR_USERNAME/zippto-night-owl/blob/main/report/Zippto_Night_Owl_Report.pdf`

Or copy the direct raw URL via the GitHub Raw/Download button. The GitHub file page also allows visitors to see/download the PDF. Open in Incognito to confirm. Page 1 is the CFO memo. If GitHub PDF rendering is unavailable, upload the PDF to Google Drive, set General access → Anyone with the link → Viewer, and use that verified link.

## 6. Fill the India AI Open form

| Form field | What to paste |
|---|---|
| Repository with your SQL or notebook | Your actual new public repo URL |
| Live dashboard link | Your actual deployed Streamlit URL |
| Report link | Your actual public PDF URL |
| What you built, in 3 lines | Use the draft below only once you have personally reviewed and customized it |

Suggested 3-line description (accurately disclose AI assistance):

Built an AI-assisted Zippto Night Owl analysis with reproducible Python/SQLite cleaning, all 12 SQL answers, margin and randomized experiment tests.
Streamlit dashboard filters city, hour band, week and experiment; report includes CFO memo, novelty, spillover and demand forecast.
Next: test targeted delivery fees and consolidate loss-making store-nights while monitoring incremental margin.

Verify all three links with a logged-out browser. Review organizer terms and the personal-work attestation; only confirm if the work as completed and disclosed satisfies the rules. Do not claim analysis was unaided. Submit only after your own validation.

## 7. Small fixes after deployment

Edit files locally, run tests, then from project folder:
```powershell
git add .
git commit -m "Refine dashboard and validation"
git push
```
Streamlit Community Cloud will redeploy updates. Before the competition submission locks, ensure the final commit and all links are correct.
