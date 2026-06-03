from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from data_service import (
    ARTIFACTS_DIR,
    CATEGORY_LABELS_ZH,
    RAW_CATEGORICAL_FEATURES,
    RAW_FEATURES,
    RAW_NUMERIC_FEATURES,
    TARGET_LABELS_ZH,
    TARGET_ORDER,
    add_derived_features,
)


MODEL_PATH = ARTIFACTS_DIR / "best_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
SCHEMA_PATH = ARTIFACTS_DIR / "feature_schema.json"
LABEL_MAPPING_PATH = ARTIFACTS_DIR / "label_mapping.json"


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_model() -> Any:
    if not MODEL_PATH.exists():
        raise FileNotFoundError("尚未训练模型，请先运行 backend/train_models.py")
    return joblib.load(MODEL_PATH)


def validate_payload(payload: dict[str, Any], schema: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    cleaned: dict[str, Any] = {}
    schema_fields = {field["name"]: field for field in schema.get("fields", [])}
    for feature in RAW_FEATURES:
        if feature not in payload:
            errors.append(f"缺少字段: {feature}")
            continue
        field = schema_fields.get(feature)
        value = payload[feature]
        if feature in RAW_NUMERIC_FEATURES:
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                errors.append(f"{field['label']} 必须是数字")
                continue
            min_value = float(field["min"])
            max_value = float(field["max"])
            if numeric_value < min_value or numeric_value > max_value:
                errors.append(f"{field['label']} 应在 {min_value} 到 {max_value} 之间")
            cleaned[feature] = numeric_value
        elif feature in RAW_CATEGORICAL_FEATURES:
            allowed = {option["value"] for option in field.get("options", [])}
            if value not in allowed:
                errors.append(f"{field['label']} 取值不合法")
                continue
            cleaned[feature] = value
    if errors:
        return None, errors
    return cleaned, []


def predict(payload: dict[str, Any], model: Any, schema: dict[str, Any]) -> dict[str, Any]:
    cleaned, errors = validate_payload(payload, schema)
    if errors:
        return {"ok": False, "errors": errors}

    frame = add_derived_features(pd.DataFrame([cleaned]))
    prediction = str(model.predict(frame)[0])
    probabilities: list[dict[str, Any]] = []
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(frame)[0]
        class_to_proba = {str(cls): float(prob) for cls, prob in zip(model.classes_, proba)}
        probabilities = [
            {
                "label": label,
                "label_zh": TARGET_LABELS_ZH[label],
                "probability": round(class_to_proba.get(label, 0.0), 6),
            }
            for label in TARGET_ORDER
        ]

    bmi = float(frame.loc[0, "BMI"])
    return {
        "ok": True,
        "prediction": prediction,
        "prediction_zh": TARGET_LABELS_ZH.get(prediction, prediction),
        "bmi": round(bmi, 2),
        "description": f"模型预测该样本属于“{TARGET_LABELS_ZH.get(prediction, prediction)}”，BMI 指数约为 {bmi:.2f}。",
        "probabilities": probabilities,
        "input_zh": {
            key: CATEGORY_LABELS_ZH.get(str(value), value) for key, value in cleaned.items()
        },
    }
