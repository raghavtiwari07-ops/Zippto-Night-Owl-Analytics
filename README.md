# Zippto Night Owl — India AI Open Round 2

Reproducible analysis of the midnight delivery pilot, using the supplied v1.1 data.

## Run locally
Python 3.10+ recommended.
```bash
pip install -r requirements.txt
python pipeline.py
streamlit run app.py
```
The pipeline creates `outputs/analysis.sqlite`, `outputs/answers.csv`, `outputs/queries.sql`, audit and experiment results. The SQLite database is generated locally and excluded from Git. Run the pipeline before executing the SQL. The dashboard reads the source CSVs directly. See REPORT.pdf / REPORT.md for assumptions, decision and limitations. `outputs/city_hour_economics.csv` and `outputs/city_audit.csv` are analysis snapshots.

## Deploy dashboard
Create a public GitHub repository after the brief unlocks. Upload all project contents (not the outer ZIP). On Streamlit Community Cloud, connect the repository and select `app.py` as the entry point; deploy and verify the public URL in an incognito window. Submit that URL, the public repository URL and a public link to REPORT.pdf. No live deployment has been performed by this project package.

## Submission description
Analyzed Zippto's night delivery pilot with reproducible cleaning, SQL and user-level experiment analysis.
Built a Streamlit dashboard with city, time, week and experiment filters, plus a CFO decision memo.
The analysis recommends a targeted pilot rather than blanket free delivery, given negative night contribution and fading frequency lift.

## Files
- `pipeline.py`: cleaning, SQLite queries, experiment inference and output generation
- `app.py`: interactive dashboard
- `REPORT.pdf` / `REPORT.md`: decision, methods, results and AI judgment
- `outputs/answers.csv`: 12 answers with their SQL
- `outputs/experiment.json`: experiment estimates and weekly rates
- `outputs/audit.json`: reconciliation
- Source CSVs and cost sheet: supplied data (cost sheet transcribed from provided screenshot).




## Live Dashboard

[Open Zippto Night Owl Dashboard](https://zippto-night-owl-analytics-g4dxvek37blg7cbybtxbuf.streamlit.app/)
