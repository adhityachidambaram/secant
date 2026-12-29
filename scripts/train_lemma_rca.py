import json
import time
import pathlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest, RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.model_selection import GroupKFold

ROOT = pathlib.Path(__file__).resolve().parent.parent
METRICS_DIR = ROOT / "data" / "lemma_rca_extracted" / "Metrics_Data"
OUT_DIR = ROOT / "outputs" / "lemma_rca_results"
GRAPHS_DIR = OUT_DIR / "graphs"
GRAPHS_DIR.mkdir(parents=True, exist_ok=True)

def load_incidents(max_rows_per_file=50000):
    frames = []
    for inc_dir in sorted(METRICS_DIR.iterdir()):
        if not inc_dir.is_dir():
            continue
        csvs = list(inc_dir.rglob("*.csv"))
        if not csvs:
            continue
        df = pd.read_csv(csvs[0], nrows=max_rows_per_file)
        df.columns = [c.strip() for c in df.columns]
        if "Latency" not in df.columns or "label" not in df.columns:
            continue
        df = df[["timeStamp", "Latency", "label"]].copy()
        df["Latency"] = pd.to_numeric(df["Latency"], errors="coerce")
        df["service"] = df["label"].astype(str).str.split(".").str[0].str.strip()
        df = df.dropna(subset=["Latency"]).reset_index(drop=True)
        lat = df["Latency"]
        df["roll_mean_5"] = lat.rolling(5, min_periods=1).mean()
        df["roll_std_5"] = lat.rolling(5, min_periods=1).std().fillna(0.0)
        df["roll_mean_15"] = lat.rolling(15, min_periods=1).mean()
        df["roll_std_15"] = lat.rolling(15, min_periods=1).std().fillna(0.0)
        df["delta_1"] = lat.diff(1).fillna(0.0)
        df["zscore_15"] = (lat - df["roll_mean_15"]) / (df["roll_std_15"] + 1e-6)
        df["incident"] = inc_dir.name
        frames.append(df)
    return pd.concat(frames, ignore_index=True)

def main():
    df = load_incidents(max_rows_per_file=50000)
    features = ["Latency", "roll_mean_5", "roll_std_5", "roll_mean_15", "roll_std_15", "delta_1", "zscore_15"]
    X = df[features].values
    le = LabelEncoder()
    y = le.fit_transform(df["service"].values)
    class_names = list(le.classes_)

    print(f"Loaded {len(df)} rows across {df['incident'].nunique()} incidents. Classes: {class_names}")

    # 1. Comparison models, not Secant: guess the service from latency features alone (one incident held out at a time)
    clf_models = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, class_weight="balanced")),
        "Random Forest": RandomForestClassifier(n_estimators=50, random_state=42, class_weight="balanced", n_jobs=-1),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=50, random_state=42),
    }

    gkf = GroupKFold(n_splits=df["incident"].nunique())
    groups = df["incident"].values
    cls_results = {}
    best_cm = None
    best_name = None
    best_acc = -1.0

    for name, model in clf_models.items():
        t0 = time.perf_counter()
        y_pred = np.zeros_like(y)
        for train_idx, test_idx in gkf.split(X, y, groups=groups):
            model.fit(X[train_idx], y[train_idx])
            y_pred[test_idx] = model.predict(X[test_idx])
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        acc = accuracy_score(y, y_pred)
        prec = precision_score(y, y_pred, average="macro", zero_division=0)
        rec = recall_score(y, y_pred, average="macro", zero_division=0)
        f1 = f1_score(y, y_pred, average="macro", zero_division=0)
        cls_results[name] = {
            "accuracy": round(float(acc), 4),
            "precision_macro": round(float(prec), 4),
            "recall_macro": round(float(rec), 4),
            "f1_macro": round(float(f1), 4),
            "eval_time_ms": round(elapsed_ms, 2),
        }
        print(f"{name:22s} | Acc={acc:.4f} | F1={f1:.4f} | Time={elapsed_ms:.0f}ms")
        if acc > best_acc:
            best_acc = acc
            best_name = name
            best_cm = confusion_matrix(y, y_pred)

    # 2. Unsupervised Anomaly Detection (3-Sigma & Isolation Forest)
    z_anom = (np.abs(df["zscore_15"].values) > 3.0).astype(int)
    iso = IsolationForest(contamination=0.01, random_state=42, n_jobs=-1)
    iso_pred = (iso.fit_predict(X) == -1).astype(int)
    anom_results = {
        "3-Sigma (Z-Score > 3)": {"anomaly_rate_pct": round(float(z_anom.mean() * 100), 2), "flagged_points": int(z_anom.sum())},
        "Isolation Forest (1%)": {"anomaly_rate_pct": round(float(iso_pred.mean() * 100), 2), "flagged_points": int(iso_pred.sum())},
    }

    counts = np.bincount(y, minlength=len(class_names))
    most = int(counts.argmax())
    summary = {
        "what_this_is": ("Simple comparison models trained on latency features only, scored with one incident held out at a time. "
                         "They are not Secant, and Secant was not run on LEMMA-RCA."),
        "dataset": "LEMMA-RCA (Product_Review_Preprocessed)",
        "incidents": sorted(df["incident"].unique().tolist()),
        "samples_evaluated": int(len(df)),
        "classes": class_names,
        "classification_models": cls_results,
        "anomaly_detection": anom_results,
        "most_common_service": {"service": class_names[most], "share": round(float(counts[most] / counts.sum()), 4),
                                "note": "Always guessing this one service scores this accuracy; a model has learned something only if it beats it."},
    }
    (OUT_DIR / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Graph 1: Model Comparison (Accuracy, Precision, Recall, F1)
    names = list(cls_results.keys())
    accs = [cls_results[n]["accuracy"] for n in names]
    f1s = [cls_results[n]["f1_macro"] for n in names]
    precs = [cls_results[n]["precision_macro"] for n in names]
    x = np.arange(len(names))
    w = 0.25
    plt.figure(figsize=(9, 5))
    plt.bar(x - w, accs, w, label="Accuracy", color="#1565c0")
    plt.bar(x, precs, w, label="Precision (Macro)", color="#ef6c00")
    plt.bar(x + w, f1s, w, label="F1-Score (Macro)", color="#2e7d32")
    share = summary["most_common_service"]["share"]
    plt.axhline(share, color="#555555", ls="--", lw=1, label=f"Always guessing {class_names[most]} ({share:.2f})")
    plt.ylim(0, 1.1)
    plt.xticks(x, names)
    plt.ylabel("Score")
    plt.title("Simple comparison models on LEMMA-RCA latency only (not Secant)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(GRAPHS_DIR / "lemma_rca_model_comparison.png", dpi=180)
    plt.close()

    # Graph 2: Confusion Matrix for Best Model
    plt.figure(figsize=(6, 5))
    plt.imshow(best_cm, cmap="Blues")
    plt.title(f"{best_name} on latency only (not Secant)")
    plt.colorbar()
    tick_marks = np.arange(len(class_names))
    plt.xticks(tick_marks, class_names, rotation=20, ha="right")
    plt.yticks(tick_marks, class_names)
    for i in range(best_cm.shape[0]):
        for j in range(best_cm.shape[1]):
            plt.text(j, i, str(best_cm[i, j]), ha="center", va="center", color="white" if best_cm[i, j] > best_cm.max() / 2 else "black")
    plt.ylabel("True Service")
    plt.xlabel("Predicted Service")
    plt.tight_layout()
    plt.savefig(GRAPHS_DIR / "lemma_rca_confusion_matrix.png", dpi=180)
    plt.close()

    # Graph 3: Incident Latency Timeline with 3-Sigma Anomalies
    first_inc = sorted(df["incident"].unique())[0]
    sub = df[df["incident"] == first_inc].iloc[:2000].reset_index(drop=True)
    sub_anom = sub[np.abs(sub["zscore_15"]) > 3.0]
    plt.figure(figsize=(11, 4))
    plt.plot(sub.index, sub["Latency"], color="#1e88e5", lw=1, label="Latency")
    plt.scatter(sub_anom.index, sub_anom["Latency"], color="#d32f2f", s=20, zorder=4, label="3-Sigma Anomaly")
    plt.xlabel("Time Step (First 2,000 samples)")
    plt.ylabel("Latency")
    plt.title(f"LEMMA-RCA incident {first_inc}: raw latency with a simple 3-sigma rule (not Secant)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(GRAPHS_DIR / "lemma_rca_incident_timeline.png", dpi=180)
    plt.close()

    print("Saved results and 3 graphs to", OUT_DIR)

if __name__ == "__main__":
    main()
