"""Telco Customer Churn data pipeline (Prefect).

Business problem: a telecom operator loses revenue when customers churn. This
pipeline ingests customer records, cleans them, and runs exploratory analysis
so the business can see which factors (contract, tenure, charges, ...) are
associated with churn.

Steps (assignment 1.2 - 1.5):
    ingest_data -> preprocess_data -> eda_* tasks -> publish_summary
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless backend: safe for workers / schedulers
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from prefect import flow, get_run_logger, task  # noqa: E402
from prefect.artifacts import (  # noqa: E402
    create_markdown_artifact,
    create_table_artifact,
)
from scipy.stats import chi2_contingency  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.preprocessing import MinMaxScaler  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "telco_churn.csv"
OUT_DIR = ROOT / "outputs" / "latest"
DATA_URL = (
    "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/"
    "master/data/Telco-Customer-Churn.csv"
)
TARGET = "Churn"
NUMERIC_COLS = ["tenure", "MonthlyCharges", "TotalCharges"]


# --------------------------------------------------------------------------- #
# 1.2 Data ingestion
# --------------------------------------------------------------------------- #
@task(name="ingest-data", retries=2, retry_delay_seconds=5)
def ingest_data(path: Path = DATA_PATH) -> pd.DataFrame:
    logger = get_run_logger()
    if path.exists():
        logger.info("Reading dataset from local file %s", path)
        df = pd.read_csv(path)
    else:
        logger.warning("Local file missing, downloading from %s", DATA_URL)
        df = pd.read_csv(DATA_URL)
    logger.info("Ingested %d rows x %d columns", *df.shape)
    if len(df) < 1000:
        raise ValueError(f"Dataset too small for the experiment: {len(df)} rows")
    return df


# --------------------------------------------------------------------------- #
# 1.3 Pre-processing
# --------------------------------------------------------------------------- #
@task(name="preprocess-data")
def preprocess_data(raw: pd.DataFrame) -> dict:
    logger = get_run_logger()
    df = raw.copy()

    # TotalCharges arrives as text; blank strings (new customers) become NaN.
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")

    # Summary statistics
    summary = df[NUMERIC_COLS + ["SeniorCitizen"]].describe().round(2)
    logger.info("Summary statistics:\n%s", summary.to_string())

    # Data types
    dtypes = df.dtypes.astype(str)
    logger.info("Data types: %s", dtypes.to_dict())

    # Missing values (before)
    missing_before = df.isna().sum()
    missing_before = missing_before[missing_before > 0]
    logger.info("Missing values before imputation: %s", missing_before.to_dict() or "none")

    # Impute numeric columns with the median
    numeric = df.select_dtypes(include="number").columns
    for col in numeric:
        if df[col].isna().any():
            median = df[col].median()
            df[col] = df[col].fillna(median)
            logger.info("Imputed %s with median=%.2f", col, median)
    missing_after = int(df.isna().sum().sum())
    logger.info("Missing values after imputation: %d", missing_after)

    # Normalise numeric features to [0, 1]
    normalized = df.copy()
    normalized[NUMERIC_COLS] = MinMaxScaler().fit_transform(df[NUMERIC_COLS])
    logger.info(
        "Normalised %s to [0,1]: min=%s max=%s",
        NUMERIC_COLS,
        normalized[NUMERIC_COLS].min().round(2).tolist(),
        normalized[NUMERIC_COLS].max().round(2).tolist(),
    )

    return {
        "clean": df,
        "normalized": normalized,
        "summary": summary,
        "dtypes": dtypes,
        "missing_before": missing_before.to_dict(),
        "missing_after": missing_after,
    }


# --------------------------------------------------------------------------- #
# 1.4 Exploratory data analysis
# --------------------------------------------------------------------------- #
def _cramers_v(a: pd.Series, b: pd.Series) -> float:
    table = pd.crosstab(a, b)
    chi2 = chi2_contingency(table, correction=False)[0]
    n = table.values.sum()
    r, k = table.shape
    return float(np.sqrt(chi2 / (n * (min(r, k) - 1)))) if min(r, k) > 1 else 0.0


@task(name="eda-correlation")
def eda_correlation(df: pd.DataFrame) -> dict:
    logger = get_run_logger()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Numeric <-> numeric (Pearson), including the churn flag as 0/1
    num = df[NUMERIC_COLS + ["SeniorCitizen"]].copy()
    num["Churn_flag"] = (df[TARGET] == "Yes").astype(int)
    corr = num.corr().round(3)
    logger.info("Pearson correlation matrix:\n%s", corr.to_string())

    plt.figure(figsize=(6, 5))
    sns.heatmap(corr, annot=True, cmap="coolwarm", vmin=-1, vmax=1)
    plt.title("Numeric correlation matrix")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "correlation_heatmap.png", dpi=110)
    plt.close()

    # Categorical <-> categorical (Cramer's V against churn)
    cat_cols = [
        c for c in df.select_dtypes(exclude="number").columns if c not in ("customerID", TARGET)
    ]
    cramers = (
        pd.Series({c: _cramers_v(df[c], df[TARGET]) for c in cat_cols})
        .sort_values(ascending=False)
        .round(3)
    )
    logger.info("Cramer's V vs %s (top 5): %s", TARGET, cramers.head(5).to_dict())

    plt.figure(figsize=(7, 6))
    cramers.sort_values().plot.barh(color="#4c72b0")
    plt.xlabel("Cramer's V with Churn")
    plt.title("Categorical association with churn")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "categorical_association.png", dpi=110)
    plt.close()

    return {
        "pearson": corr,
        "cramers_v": cramers,
        "top_numeric": corr["Churn_flag"].drop("Churn_flag").round(3).to_dict(),
    }


@task(name="eda-binning-encoding")
def eda_binning_encoding(df: pd.DataFrame) -> pd.DataFrame:
    logger = get_run_logger()
    work = df.copy()

    # Binning: tenure (months) into customer lifecycle groups
    work["tenure_bin"] = pd.cut(
        work["tenure"],
        bins=[-1, 12, 24, 48, 72],
        labels=["0-12m", "13-24m", "25-48m", "49-72m"],
    )
    # Binning: monthly charges into quartiles
    work["charges_bin"] = pd.qcut(
        work["MonthlyCharges"], q=4, labels=["Low", "Mid", "High", "Premium"]
    )
    logger.info("tenure_bin counts: %s", work["tenure_bin"].value_counts().to_dict())
    logger.info("charges_bin counts: %s", work["charges_bin"].value_counts().to_dict())

    # Encoding: binary target as 0/1, remaining categoricals via one-hot
    work["Churn"] = (work["Churn"] == "Yes").astype(int)
    work = work.drop(columns=["customerID"])
    cat_cols = work.select_dtypes(exclude="number").columns.tolist()
    encoded = pd.get_dummies(work, columns=cat_cols, drop_first=True, dtype=int)
    logger.info("Encoded %d categorical columns -> %d model features", len(cat_cols), encoded.shape[1] - 1)
    return encoded


@task(name="eda-feature-importance")
def eda_feature_importance(encoded: pd.DataFrame) -> pd.Series:
    logger = get_run_logger()
    X, y = encoded.drop(columns=[TARGET]), encoded[TARGET]
    model = RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1)
    model.fit(X, y)
    importance = pd.Series(model.feature_importances_, index=X.columns).sort_values(ascending=False)
    logger.info("Top 5 features: %s", importance.head(5).round(3).to_dict())

    plt.figure(figsize=(7, 5))
    importance.head(10).sort_values().plot.barh(color="#55a868")
    plt.xlabel("Random-forest importance")
    plt.title("Top 10 features for predicting churn")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "feature_importance.png", dpi=110)
    plt.close()
    return importance


@task(name="eda-visualisations")
def eda_visualisations(df: pd.DataFrame) -> list[str]:
    logger = get_run_logger()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Univariate
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    df[TARGET].value_counts().plot.bar(ax=axes[0], color=["#4c72b0", "#c44e52"])
    axes[0].set_title("Churn distribution")
    sns.histplot(df["tenure"], bins=30, ax=axes[1], color="#4c72b0")
    axes[1].set_title("Tenure (months)")
    sns.histplot(df["MonthlyCharges"], bins=30, ax=axes[2], color="#55a868")
    axes[2].set_title("Monthly charges")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "univariate.png", dpi=110)
    plt.close()

    # Bivariate
    fig, axes = plt.subplots(1, 3, figsize=(16, 4))
    sns.countplot(data=df, x="Contract", hue=TARGET, ax=axes[0])
    axes[0].set_title("Churn by contract type")
    sns.boxplot(data=df, x=TARGET, y="MonthlyCharges", ax=axes[1])
    axes[1].set_title("Monthly charges vs churn")
    sns.boxplot(data=df, x=TARGET, y="tenure", ax=axes[2])
    axes[2].set_title("Tenure vs churn")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "bivariate.png", dpi=110)
    plt.close()

    files = sorted(p.name for p in OUT_DIR.glob("*.png"))
    logger.info("Saved charts: %s", files)
    return files


@task(name="eda-churn-by-segment")
def eda_churn_by_segment(
    df: pd.DataFrame, columns: tuple[str, ...] = ("PaymentMethod", "InternetService")
) -> dict:
    logger = get_run_logger()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    churned = (df[TARGET] == "Yes").astype(int)
    rates = {
        col: (churned.groupby(df[col]).mean() * 100).round(2).sort_values()
        for col in columns
    }

    fig, axes = plt.subplots(1, len(columns), figsize=(7 * len(columns), 4))
    axes = np.atleast_1d(axes)
    for ax, (col, rate) in zip(axes, rates.items()):
        rate.plot.barh(ax=ax, color="#c44e52")
        ax.set_xlabel("Churn rate (%)")
        ax.set_title(f"Churn rate by {col}")
        top_cat = rate.idxmax()
        logger.info("Highest churn in %s: %s (%.1f%%)", col, top_cat, rate.max())
    plt.tight_layout()
    plt.savefig(OUT_DIR / "churn_by_segment.png", dpi=110)
    plt.close(fig)

    return {col: rate.to_dict() for col, rate in rates.items()}


# --------------------------------------------------------------------------- #
# Publish results to the Prefect Cloud dashboard
# --------------------------------------------------------------------------- #
@task(name="publish-summary")
def publish_summary(prep: dict, eda: dict, importance: pd.Series, raw_rows: int, seconds: float) -> dict:
    logger = get_run_logger()
    churn_rate = float((prep["clean"][TARGET] == "Yes").mean())
    top5 = importance.head(5).round(4)

    create_table_artifact(
        key="feature-importance",
        table=[{"feature": k, "importance": float(v)} for k, v in importance.head(10).items()],
        description="Top-10 random-forest feature importances",
    )
    create_table_artifact(
        key="summary-statistics",
        table=prep["summary"].reset_index().rename(columns={"index": "stat"}).to_dict("records"),
        description="Summary statistics of numeric columns",
    )
    create_markdown_artifact(
        key="run-report",
        markdown=(
            "# Telco churn pipeline run\n\n"
            f"- Rows ingested: **{raw_rows}**\n"
            f"- Missing values before / after imputation: "
            f"**{sum(prep['missing_before'].values())} / {prep['missing_after']}**\n"
            f"- Churn rate: **{churn_rate:.1%}**\n"
            f"- Strongest numeric correlation with churn: "
            f"**{max(eda['top_numeric'], key=lambda k: abs(eda['top_numeric'][k]))}**\n"
            f"- Top features: {', '.join(top5.index)}\n"
            f"- Runtime: **{seconds:.1f}s**\n"
        ),
        description="Run report",
    )

    metrics = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": raw_rows,
        "churn_rate": round(churn_rate, 4),
        "missing_before": prep["missing_before"],
        "missing_after": prep["missing_after"],
        "top_features": top5.to_dict(),
        "runtime_seconds": round(seconds, 2),
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    logger.info("Run summary: %s", metrics)
    return metrics


# --------------------------------------------------------------------------- #
# 1.5 DataOps: the flow that gets scheduled every 2 minutes
# --------------------------------------------------------------------------- #
@flow(name="telco-churn-pipeline", log_prints=True)
def telco_churn_pipeline() -> dict:
    start = time.perf_counter()
    raw = ingest_data()
    prep = preprocess_data(raw)
    eda = eda_correlation(prep["clean"])
    encoded = eda_binning_encoding(prep["clean"])
    importance = eda_feature_importance(encoded)
    eda_visualisations(prep["clean"])
    eda_churn_by_segment(prep["clean"])
    return publish_summary(prep, eda, importance, len(raw), time.perf_counter() - start)


if __name__ == "__main__":
    print(json.dumps(telco_churn_pipeline(), indent=2))
