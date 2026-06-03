from __future__ import annotations

import json
import os

import joblib
import pandas as pd

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from data_service import (
    ARTIFACTS_DIR,
    RAW_CATEGORICAL_FEATURES,
    TARGET_COLUMN,
    TARGET_LABELS_ZH,
    TARGET_ORDER,
    build_feature_schema,
    load_dataset,
    select_numeric_features,
)
from model_service import (
    LABEL_MAPPING_PATH,
    METRICS_PATH,
    MODEL_PATH,
    SCHEMA_PATH,
    save_json,
)


RANDOM_STATE = 42


def make_preprocessor(numeric_features: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("numeric", StandardScaler(), numeric_features),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), RAW_CATEGORICAL_FEATURES),
        ]
    )


def make_models() -> dict[str, object]:
    return {
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE),
        "KNN": KNeighborsClassifier(n_neighbors=7),
        "Decision Tree": DecisionTreeClassifier(max_depth=12, min_samples_leaf=4, random_state=RANDOM_STATE),
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=None,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=1,
        ),
        "SVM": SVC(kernel="rbf", C=4.0, gamma="scale", probability=True, class_weight="balanced", random_state=RANDOM_STATE),
    }


def evaluate_model(y_true: pd.Series, y_pred: pd.Series) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
    }


def train() -> dict[str, object]:
    df = load_dataset()
    selected_numeric_features, dropped_features = select_numeric_features(df)
    selected_features = selected_numeric_features + RAW_CATEGORICAL_FEATURES
    X = df[selected_features]
    y = df[TARGET_COLUMN]
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    model_results: list[dict[str, object]] = []
    trained_pipelines: dict[str, Pipeline] = {}

    for name, estimator in make_models().items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", make_preprocessor(selected_numeric_features)),
                ("classifier", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)
        metrics = evaluate_model(y_test, y_pred)
        model_results.append({"name": name, **metrics})
        trained_pipelines[name] = pipeline

    best_result = max(model_results, key=lambda item: item["f1_macro"])
    best_name = str(best_result["name"])
    best_pipeline = trained_pipelines[best_name]
    best_pred = best_pipeline.predict(X_test)
    matrix = confusion_matrix(y_test, best_pred, labels=TARGET_ORDER)

    metrics_payload = {
        "best_model": best_result,
        "models": sorted(model_results, key=lambda item: item["f1_macro"], reverse=True),
        "confusion_matrix": {
            "labels": TARGET_ORDER,
            "labels_zh": [TARGET_LABELS_ZH[label] for label in TARGET_ORDER],
            "values": matrix.astype(int).tolist(),
        },
        "test_size": int(len(y_test)),
        "train_size": int(len(y_train)),
        "random_state": RANDOM_STATE,
        "selected_numeric_features": selected_numeric_features,
        "selected_features": selected_features,
        "dropped_features": dropped_features,
        "correlation_threshold": 0.9,
    }

    schema = build_feature_schema(df)
    schema["model_features"] = selected_features
    schema["selected_numeric_features"] = selected_numeric_features
    schema["dropped_features"] = dropped_features
    schema["correlation_threshold"] = 0.9
    label_mapping = {
        "target_order": TARGET_ORDER,
        "target_labels_zh": TARGET_LABELS_ZH,
    }

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)
    save_json(METRICS_PATH, metrics_payload)
    save_json(SCHEMA_PATH, schema)
    save_json(LABEL_MAPPING_PATH, label_mapping)
    return metrics_payload


if __name__ == "__main__":
    metrics = train()
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
