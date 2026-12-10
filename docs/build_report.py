"""Build the Group 21 report (21.docx) from real pipeline outputs and captured API samples.

Run:  python docs/build_report.py [--out PATH/TO/21.docx]
Inputs : outputs/latest/*.png, outputs/latest/metrics.json, docs/api_samples.json,
         screenshots/<name>.png (optional; a placeholder box is used when missing)
Output : 21.docx in the repo root unless --out is given
"""
import argparse
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "latest"
SHOTS = ROOT / "screenshots"
GROUP = "21"
REPO = "https://github.com/jjayakrishnan/telco-churn-prefect"
VIDEO_LINK = "[PASTE GOOGLE DRIVE VIDEO LINK HERE]"
DASHBOARD = (
    "https://app.prefect.cloud/account/43627c2f-e000-4952-9d09-4fefe05f9905/"
    "workspace/7051e4f9-e91a-4f2b-8c8e-38fbd28135bd/deployments"
)
STREAMLIT_URL = "https://g21-telco-churn.streamlit.app"

MEMBERS = [
    ("LOHAR NILESH CHANDRAKANT MEENA", "nileshlohar"),
    ("JAYAKRISHNAN J", "jjayakrishnan"),
    ("S NAVEEN KUMAR", "mesnaveen"),
    ("MUDRAS AMEY N", "mudrasamey"),
]
BITS_IDS = {
    "nileshlohar": "2025AA05156",
    "jjayakrishnan": "2025AA05072",
    "mesnaveen": "2025AA05014",
    "mudrasamey": "2025AA05442",
}

metrics = json.loads((OUT / "metrics.json").read_text())
samples = json.loads((ROOT / "docs" / "api_samples.json").read_text())

doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9)
    s.top_margin = s.bottom_margin = Inches(0.8)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def h(text, level=1):
    return doc.add_heading(text, level=level)


def p(text="", bold=False, italic=False):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.bold, run.italic = bold, italic
    return para


def bullets(items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def table(header, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(text)
        r.bold = True
        shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = str(text)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return t


def code(text):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)


def figure(path, caption, width=6.3):
    if Path(path).exists():
        doc.add_picture(str(path), width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        placeholder(f"MISSING IMAGE: {Path(path).name}")
    c = p(caption, italic=True)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def screenshot(name, caption, width=6.3):
    """Insert screenshots/<name>.png, or a clearly marked placeholder to be replaced."""
    path = SHOTS / f"{name}.png"
    if path.exists():
        figure(path, caption, width)
    else:
        placeholder(f"SCREENSHOT TO ADD: {caption}  (save as screenshots/{name}.png)")
        c = p(caption, italic=True)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def placeholder(text):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade(cell, "FFF2CC")
    cell.text = ""
    r = cell.paragraphs[0].add_run(text)
    r.bold = True
    r.font.color.rgb = RGBColor(0x9C, 0x57, 0x00)
    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(3):
        cell.add_paragraph()


# --------------------------------------------------------------------------- #
# Title
# --------------------------------------------------------------------------- #
t = doc.add_heading("AIMLCZG549 API-driven Cloud Native Solutions", 0)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
s = p("Assignment I: Telco Customer Churn Data Pipeline on Prefect Cloud with API Access", bold=True)
s.alignment = WD_ALIGN_PARAGRAPH.CENTER
s = p(f"Group {GROUP}")
s.alignment = WD_ALIGN_PARAGRAPH.CENTER

table(["Name", "BITS ID", "GitHub"], [(n, BITS_IDS[g], g) for n, g in MEMBERS], widths=[3.4, 1.6, 1.4])
bullets(
    [
        f"Code repository: {REPO}",
        f"Prefect Cloud dashboard: {DASHBOARD}",
        f"Streamlit application: {STREAMLIT_URL}",
        f"Demo video: {VIDEO_LINK}",
    ]
)

# --------------------------------------------------------------------------- #
h("1. Business understanding (1.1)")
p(
    "A telecom operator earns recurring revenue from subscribers, and every customer who leaves "
    "(churns) is revenue lost and costly to replace. The business question is: which customer "
    "characteristics (contract type, tenure, charges, services, payment method) are associated "
    "with churn, so that retention offers can be targeted at the customers most at risk?"
)
p(
    "The deliverable is an automated, cloud-orchestrated data pipeline that ingests the customer "
    "records, cleans them, analyses them and publishes the results every two minutes, together "
    "with an API-driven view of the running application."
)

h("2. Data ingestion (1.2)")
table(
    ["Item", "Value"],
    [
        ("Dataset", "Telco Customer Churn (IBM sample dataset, also published on Kaggle)"),
        ("Records / columns", f"{metrics['rows']:,} rows x 21 columns"),
        ("Target", "Churn (Yes / No); churn rate " + f"{metrics['churn_rate']:.1%}"),
        ("Numeric features", "tenure, MonthlyCharges, TotalCharges, SeniorCitizen"),
        ("Categorical features", "gender, Partner, Dependents, PhoneService, MultipleLines, InternetService, "
         "OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies, "
         "Contract, PaperlessBilling, PaymentMethod"),
        ("Source in the pipeline", "data/telco_churn.csv in the repository; the task falls back to downloading the "
         "public copy if the file is missing, retries twice on failure and aborts if fewer than 1,000 rows load"),
    ],
    widths=[1.8, 4.6],
)
p(
    f"{metrics['rows']:,} records comfortably exceed what is needed for a meaningful analysis, and the "
    "mix of numeric and categorical columns allows every technique in the assignment to be applied."
)

# --------------------------------------------------------------------------- #
h("3. Architecture")
p(
    "The pipeline is a single Prefect flow made of tasks. A deployment runs it every 120 seconds from a "
    "local process started with Prefect's serve() (no work pool or worker is needed); Prefect Cloud stores the run history, logs and artifacts and shows them on its dashboard. "
    "A Streamlit application, hosted on Streamlit Community Cloud, calls the Prefect Cloud REST API to display "
    "the application details."
)
code(
    "Kaggle / IBM CSV\n"
    "      |\n"
    "      v\n"
    "[ingest-data] -> [preprocess-data] -> [eda-correlation] -> [eda-binning-encoding]\n"
    "                                          -> [eda-feature-importance] -> [eda-visualisations]\n"
    "                                          -> [eda-churn-by-segment] -> [publish-summary]\n"
    "      |   (flow: telco-churn-pipeline, deployment: telco-churn-every-2-min, interval 120 s)\n"
    "      v\n"
    "Prefect Cloud (runs, logs, artifacts, dashboard)  <---- REST API ---->  Streamlit app / Bruno"
)

# --------------------------------------------------------------------------- #
h("4. Data pre-processing (1.3)")
bullets(
    [
        "Summary statistics are produced with describe() for tenure, MonthlyCharges, TotalCharges and SeniorCitizen "
        "(for example mean tenure 32.4 months, mean monthly charge 64.76) and written to the run log.",
        "Data types are listed for all 21 columns. TotalCharges is read as text, so it is converted to numeric; "
        "blank entries (new customers) become missing values.",
        "Missing-value check: 11 missing values, all in TotalCharges, before imputation; 0 after.",
        "Imputation: the missing TotalCharges values are filled with the column median (1397.47).",
        "Normalisation: tenure, MonthlyCharges and TotalCharges are min-max scaled to the range [0, 1] "
        "(verified min 0.0 and max 1.0 in the log).",
    ]
)
screenshot("run_logs_preprocess", "Figure 1: Prefect Cloud log of the preprocess-data task (statistics, dtypes, imputation)")

# --------------------------------------------------------------------------- #
h("5. Exploratory data analysis (1.4)")
h("5.1 Correlation coefficients", 2)
p(
    "Pearson correlations among the numeric features and the churn flag show that tenure is the strongest "
    "numeric signal (-0.35: longer-standing customers churn less), followed by TotalCharges (-0.20), "
    "MonthlyCharges (+0.19) and SeniorCitizen (+0.15). Tenure and TotalCharges are highly correlated "
    "with each other (0.83), as expected because total charges accumulate over time."
)
figure(OUT / "correlation_heatmap.png", "Figure 2: Numeric correlation matrix", 4.4)
h("5.2 Categorical associations", 2)
p(
    "For categorical features the association with churn is measured with Cramer's V (chi-square based, 0 to 1). "
    "Contract type is the strongest (0.41), followed by OnlineSecurity (0.35), TechSupport (0.34), "
    "InternetService (0.32) and PaymentMethod (0.30)."
)
figure(OUT / "categorical_association.png", "Figure 3: Cramer's V of each categorical feature with churn", 4.8)
h("5.3 Binning and encoding", 2)
bullets(
    [
        "Binning: tenure is cut into four lifecycle groups (0-12, 13-24, 25-48, 49-72 months; counts 2,186 / 1,024 / 1,594 / 2,239). "
        "MonthlyCharges is cut into quartiles (Low, Mid, High, Premium; about 1,760 customers each).",
        "Encoding: the target is mapped to 0/1 and the remaining 17 categorical columns (15 original plus the 2 bins) "
        "are one-hot encoded, giving 36 model features.",
    ]
)
h("5.4 Feature importance", 2)
top = metrics["top_features"]
p(
    "A random forest (150 trees) is fitted on the encoded data and its feature importances are ranked. "
    "The top five are: "
    + ", ".join(f"{k} ({v:.3f})" for k, v in top.items())
    + ". Spending and tenure dominate, with fibre-optic internet and electronic-check payment next."
)
figure(OUT / "feature_importance.png", "Figure 4: Top-10 feature importances", 4.8)
h("5.5 Univariate and bivariate analysis", 2)
figure(OUT / "univariate.png", "Figure 5: Univariate distributions (churn, tenure, monthly charges)")
figure(OUT / "bivariate.png", "Figure 6: Bivariate views (churn by contract, monthly charges and tenure by churn)")
p(
    "Interpretation (churn rates computed from the data): month-to-month customers churn at 42.7% versus 11.3% "
    "on one-year and 2.8% on two-year contracts. Customers in their first 12 months churn at 47.4%, falling to "
    "9.5% after 48 months. Customers paying more than about 70 per month churn at 33% to 38%, against 11% for the "
    "cheapest quarter of customers."
)

# --------------------------------------------------------------------------- #
h("6. DataOps: automation, scheduling and monitoring (1.5)")
bullets(
    [
        "The steps of sections 4 and 5 are Prefect tasks in one flow, telco-churn-pipeline.",
        "A deployment, telco-churn-every-2-min, runs the flow on an interval schedule of 120 seconds "
        "(the API confirms: interval 120.0 s, status READY).",
        "Every task logs through the Prefect run logger; run state, duration and logs are stored in Prefect Cloud.",
        "The flow publishes three artifacts to the dashboard on every run: a markdown run report, a feature-importance "
        "table and a summary-statistics table.",
        f"Each run completes in about 5 to 6 seconds in Prefect Cloud (all 8 tasks). The runtime recorded inside the flow "
        f"({metrics['runtime_seconds']} s in the last local run) stops the timer before the final publish-summary task, so it is slightly lower.",
    ]
)
screenshot("dashboard_runs", "Figure 7: Prefect Cloud dashboard showing runs every 2 minutes")
screenshot("deployment_schedule", "Figure 8: Deployment page showing the 2-minute (120 s) interval schedule")
screenshot("flow_run_graph", "Figure 9: A flow run with all tasks Completed (timeline / task graph)")
screenshot("run_logs", "Figure 10: Log view of a scheduled run")
screenshot("artifacts", "Figure 11: Artifacts published by a run (run report and tables)")

# --------------------------------------------------------------------------- #
h("7. API access (Sub-Objective 2)")
h("7.1 Built-in APIs used (3.1)", 2)
p(
    "Prefect Cloud exposes a REST API for every object in the workspace. The base URL is "
    "https://api.prefect.cloud/api/accounts/{account_id}/workspaces/{workspace_id}, and every call carries "
    "the header Authorization: Bearer <API key>. The API key is stored as a secret and is never committed."
)
table(
    ["Request", "Method and path", "Returns"],
    [
        ("Health check", "GET /health", "Workspace health"),
        ("Flows", "POST /flows/filter", "Registered flows"),
        ("Deployments", "POST /deployments/filter", "Deployment, status and schedule"),
        ("Flow runs", "POST /flow_runs/filter", "Run states and durations"),
        ("Logs", "POST /logs/filter", "Log lines of a run"),
        ("Work pools", "POST /work_pools/filter", "Work pools (none for a served deployment)"),
        ("Artifacts", "POST /artifacts/filter", "Artifacts published by runs"),
    ],
    widths=[1.5, 2.6, 2.3],
)

h("7.2 Application details displayed (3.2)", 2)
p(
    "The Streamlit application reads the API live and shows more than the four required details: "
    "(1) API health, (2) registered flow, (3) deployment with its 120-second schedule and status, "
    "(4) recent flow runs with state and duration, (5) success rate and average duration, "
    "(6) logs of a selected run, (7) work pools and (8) published artifacts."
)
screenshot("streamlit_top", "Figure 12: Streamlit application, health metrics and flow/deployment details")
screenshot("streamlit_runs", "Figure 13: Streamlit application, recent runs, logs, work pools and artifacts")

h("7.3 API testing and documentation (3.3)", 2)
p(
    "The APIs were tested with Bruno (an API client). The collection in the repository (bruno/telco-churn-prefect-api/) has eight "
    "requests, each with a status-code assertion. The same calls were also executed from Python while "
    "building the application; the table below lists the results captured from the live workspace. "
    "The table has nine rows because it also includes the invalid-API-key test (401)."
)
rows = []
for sm in samples:
    expected = {"Negative: unknown flow id": "404 Not Found", "Negative: invalid API key": "401 Unauthorized"}.get(
        sm["name"], "200 OK"
    )
    ok = "PASS" if str(sm["status"]) == expected.split()[0] else "FAIL"
    rows.append((sm["name"], f"{sm['method']} {sm['path']}", expected, sm["status"], f"{sm['elapsed_ms']} ms", ok))
table(["Test", "Request", "Expected", "Actual", "Time", "Result"], rows, widths=[1.6, 2.1, 0.9, 0.5, 0.6, 0.5])

pick = {s["name"]: s for s in samples}
for name in ("List deployments", "Recent flow runs", "Negative: unknown flow id"):
    sm = pick.get(name)
    if not sm:
        continue
    h(f"Sample: {name}", 3)
    code(f"{sm['method']} {sm['path']}\nAuthorization: Bearer ****\n" + (json.dumps(sm["request_body"], indent=2) if sm["request_body"] else ""))
    code(f"HTTP {sm['status']}  ({sm['elapsed_ms']} ms)\n" + json.dumps(sm["response"], indent=2)[:1800])

screenshot("bruno_health", "Figure 14: Bruno, GET /health returning 200")
screenshot("bruno_deployments", "Figure 15: Bruno, POST /deployments/filter returning 200 with the 120 s schedule")
screenshot("bruno_runs", "Figure 16: Bruno, POST /flow_runs/filter returning 200")
screenshot("bruno_404", "Figure 17: Bruno, negative test returning 404")
screenshot("bruno_401", "Figure 18: Negative test with an invalid key returning 401 (optional)")

# --------------------------------------------------------------------------- #
h("8. Contribution of each group member")
CONTRIBUTIONS = {
    "nileshlohar": (
        "Exploratory analysis. Added the eda-churn-by-segment Prefect task (churn rate by PaymentMethod and "
        "InternetService, saved as a bar chart) and wired it into the flow. Wrote the EDA notes (docs/eda_notes.md) "
        "in his own words. Found that churn is concentrated in electronic-check payers (45.3%) and "
        "fiber-optic customers (41.9%)."
    ),
    "jjayakrishnan": (
        "Project lead and integration. Built the base pipeline, Streamlit API page and Bruno collection. "
        "Deployed the flow to Prefect Cloud on a 120-second schedule, deployed the Streamlit application, "
        "captured the Prefect Cloud and Streamlit screenshots, reviewed and merged the group's pull requests, "
        "built this report and recorded the video together with the group."
    ),
    "mesnaveen": (
        "Ingestion and pre-processing. Wrote ten unit tests for ingestion and pre-processing (blank TotalCharges "
        "imputation, missing-value report, median value, min-max scaling, rejection of datasets under 1,000 rows, "
        "input not modified, and more) and the pre-processing notes (docs/preprocessing_notes.md)."
    ),
    "mudrasamey": (
        "API testing and quality assurance. Wrote five mocked unit tests for the Prefect API client, ran the "
        "Bruno requests against the live workspace and captured the evidence screenshots (health, deployments, "
        "runs, 404 and 401), and checked the report against the code and the sampled API responses "
        "(docs/REPORT_REVIEW.md)."
    ),
}
table(
    ["Member", "GitHub", "Contribution"],
    [(n, g, CONTRIBUTIONS[g]) for n, g in MEMBERS],
    widths=[1.6, 1.0, 3.8],
)

h("9. Tools and AI assistance")
p(
    "Tools: Python 3.14, Prefect 3 (Prefect Cloud), pandas, scikit-learn, scipy, matplotlib, seaborn, "
    "Streamlit, Bruno, GitHub. The pipeline and application code were written with the assistance of an AI "
    "coding assistant (Claude) and reviewed, run and deployed by the group."
)

h("10. How to reproduce")
code(
    f"git clone {REPO}\n"
    "cd telco-churn-prefect\n"
    "python3 -m venv .venv && source .venv/bin/activate\n"
    "pip install -r requirements.txt\n"
    "prefect cloud login\n"
    "python pipeline/serve.py            # runs the flow every 2 minutes\n"
    "streamlit run app/streamlit_app.py  # API view (needs the three PREFECT_* secrets)"
)

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=ROOT / f"{GROUP}.docx", help="where to write the report")
dest = parser.parse_args().out.expanduser().resolve()
doc.save(dest)
print("saved", dest)
