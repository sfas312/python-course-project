from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DATA_PATH = ROOT_DIR / "data" / "obesity_levels" / "ObesityDataSet_raw_and_data_sinthetic.csv"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
TARGET_COLUMN = "NObeyesdad"

RAW_NUMERIC_FEATURES = [
    "Age",
    "Height",
    "Weight",
    "FCVC",
    "NCP",
    "CH2O",
    "FAF",
    "TUE",
]

RAW_CATEGORICAL_FEATURES = [
    "Gender",
    "family_history_with_overweight",
    "FAVC",
    "CAEC",
    "SMOKE",
    "SCC",
    "CALC",
    "MTRANS",
]

DERIVED_NUMERIC_FEATURES = ["BMI"]
RAW_FEATURES = RAW_NUMERIC_FEATURES + RAW_CATEGORICAL_FEATURES
MODEL_NUMERIC_FEATURES = RAW_NUMERIC_FEATURES + DERIVED_NUMERIC_FEATURES
MODEL_FEATURES = MODEL_NUMERIC_FEATURES + RAW_CATEGORICAL_FEATURES
CORRELATION_THRESHOLD = 0.9

TARGET_LABELS_ZH = {
    "Insufficient_Weight": "体重不足",
    "Normal_Weight": "正常体重",
    "Overweight_Level_I": "超重一级",
    "Overweight_Level_II": "超重二级",
    "Obesity_Type_I": "肥胖一型",
    "Obesity_Type_II": "肥胖二型",
    "Obesity_Type_III": "肥胖三型",
}

FEATURE_LABELS_ZH = {
    "Gender": "性别",
    "Age": "年龄",
    "Height": "身高",
    "Weight": "体重",
    "family_history_with_overweight": "家族超重史",
    "FAVC": "是否经常摄入高热量食物",
    "FCVC": "蔬菜摄入频率",
    "NCP": "每日主餐次数",
    "CAEC": "两餐之间进食频率",
    "SMOKE": "是否吸烟",
    "CH2O": "每日饮水量",
    "SCC": "是否监测热量摄入",
    "FAF": "每周运动频率",
    "TUE": "每日电子设备使用时间",
    "CALC": "饮酒频率",
    "MTRANS": "主要交通方式",
    "NObeyesdad": "肥胖等级",
    "BMI": "BMI指数",
}

CATEGORY_LABELS_ZH = {
    "Female": "女",
    "Male": "男",
    "yes": "是",
    "no": "否",
    "Always": "总是",
    "Frequently": "经常",
    "Sometimes": "有时",
    "Automobile": "汽车",
    "Bike": "自行车",
    "Motorbike": "摩托车",
    "Public_Transportation": "公共交通",
    "Walking": "步行",
}

TARGET_ORDER = [
    "Insufficient_Weight",
    "Normal_Weight",
    "Overweight_Level_I",
    "Overweight_Level_II",
    "Obesity_Type_I",
    "Obesity_Type_II",
    "Obesity_Type_III",
]


def load_dataset() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"数据集不存在: {DATA_PATH}")
    df = pd.read_csv(DATA_PATH)
    return add_derived_features(df)


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["BMI"] = result["Weight"] / np.power(result["Height"], 2)
    return result


def to_zh_label(value: str) -> str:
    return TARGET_LABELS_ZH.get(value, CATEGORY_LABELS_ZH.get(value, value))


def target_distribution(df: pd.DataFrame) -> list[dict[str, Any]]:
    counts = df[TARGET_COLUMN].value_counts()
    return [
        {
            "label": label,
            "label_zh": TARGET_LABELS_ZH[label],
            "count": int(counts.get(label, 0)),
        }
        for label in TARGET_ORDER
    ]


def build_feature_schema(df: pd.DataFrame) -> dict[str, Any]:
    fields: list[dict[str, Any]] = []
    for feature in RAW_NUMERIC_FEATURES:
        series = df[feature]
        step = 0.01 if feature in {"Height", "Weight"} else 0.1
        fields.append(
            {
                "name": feature,
                "label": FEATURE_LABELS_ZH[feature],
                "type": "number",
                "min": round(float(series.min()), 3),
                "max": round(float(series.max()), 3),
                "mean": round(float(series.mean()), 3),
                "step": step,
            }
        )
    for feature in RAW_CATEGORICAL_FEATURES:
        options = sorted(df[feature].dropna().unique().tolist())
        fields.append(
            {
                "name": feature,
                "label": FEATURE_LABELS_ZH[feature],
                "type": "select",
                "options": [
                    {"value": option, "label": CATEGORY_LABELS_ZH.get(option, option)}
                    for option in options
                ],
                "default": options[0],
            }
        )
    return {
        "fields": fields,
        "raw_features": RAW_FEATURES,
        "model_features": MODEL_FEATURES,
        "numeric_features": MODEL_NUMERIC_FEATURES,
        "categorical_features": RAW_CATEGORICAL_FEATURES,
        "target": TARGET_COLUMN,
        "target_labels": [
            {"value": label, "label": TARGET_LABELS_ZH[label]} for label in TARGET_ORDER
        ],
    }


def select_numeric_features(df: pd.DataFrame, threshold: float = CORRELATION_THRESHOLD) -> tuple[list[str], list[dict[str, Any]]]:
    selected = list(MODEL_NUMERIC_FEATURES)
    dropped: list[dict[str, Any]] = []
    corr = df[MODEL_NUMERIC_FEATURES].corr().abs()

    # Prefer the derived BMI feature when it is redundant with raw Weight.
    priority = {feature: index for index, feature in enumerate(MODEL_NUMERIC_FEATURES)}
    priority["BMI"] = -1

    for i, first in enumerate(MODEL_NUMERIC_FEATURES):
        for second in MODEL_NUMERIC_FEATURES[i + 1 :]:
            value = float(corr.loc[first, second])
            if value <= threshold:
                continue
            drop_candidate = second if priority[first] <= priority[second] else first
            keep_candidate = first if drop_candidate == second else second
            if drop_candidate in selected:
                selected.remove(drop_candidate)
                dropped.append(
                    {
                        "feature": drop_candidate,
                        "feature_zh": FEATURE_LABELS_ZH.get(drop_candidate, drop_candidate),
                        "kept": keep_candidate,
                        "kept_zh": FEATURE_LABELS_ZH.get(keep_candidate, keep_candidate),
                        "correlation": round(value, 4),
                    }
                )
    return selected, dropped


def dataframe_overview(df: pd.DataFrame, metrics: dict[str, Any] | None = None) -> dict[str, Any]:
    best_model = None
    if metrics:
        best_model = metrics.get("best_model")
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "raw_feature_count": len(RAW_FEATURES),
        "model_feature_count": len(metrics.get("selected_features", MODEL_FEATURES)) if metrics else len(MODEL_FEATURES),
        "missing_values": int(df.isna().sum().sum()),
        "target_count": len(TARGET_ORDER),
        "target_distribution": target_distribution(df),
        "best_model": best_model,
    }


def preview_payload(df: pd.DataFrame, limit: int = 20) -> dict[str, Any]:
    columns = RAW_FEATURES + DERIVED_NUMERIC_FEATURES + [TARGET_COLUMN]
    preview = df[columns].head(limit).round(4)
    return {
        "columns": [
            {
                "name": column,
                "label": FEATURE_LABELS_ZH.get(column, TARGET_LABELS_ZH.get(column, column)),
            }
            for column in columns
        ],
        "rows": preview.to_dict(orient="records"),
        "total_rows": int(df.shape[0]),
        "shown_rows": int(preview.shape[0]),
        "notes": [
            "原始数据无缺失值。",
            "已新增 BMI = Weight / Height^2 作为衍生特征。",
            "模型训练阶段对数值特征做标准化，对类别特征做 One-Hot 编码。",
        ],
    }


def chart_payload(df: pd.DataFrame) -> dict[str, Any]:
    numeric_columns = MODEL_NUMERIC_FEATURES
    corr = df[numeric_columns].corr().round(3)
    gender_cross = (
        df.pivot_table(index=TARGET_COLUMN, columns="Gender", values="Age", aggfunc="count", fill_value=0)
        .reindex(TARGET_ORDER)
        .fillna(0)
    )
    mtrans_counts = df["MTRANS"].value_counts()
    age_bins = pd.cut(
        df["Age"],
        bins=[0, 18, 25, 35, 45, 60, 120],
        labels=["18岁以下", "18-25岁", "26-35岁", "36-45岁", "46-60岁", "60岁以上"],
        include_lowest=True,
    )
    age_group = df.assign(age_group=age_bins).groupby("age_group", observed=False)["Weight"].mean().round(2)
    category_columns = RAW_CATEGORICAL_FEATURES + [TARGET_COLUMN]
    category_distributions: dict[str, Any] = {}
    for column in category_columns:
        counts = df[column].value_counts()
        if column == TARGET_COLUMN:
            items = [
                {"name": TARGET_LABELS_ZH[label], "value": int(counts.get(label, 0))}
                for label in TARGET_ORDER
            ]
        else:
            items = [
                {
                    "name": CATEGORY_LABELS_ZH.get(str(name), str(name)),
                    "value": int(value),
                }
                for name, value in counts.items()
            ]
        category_distributions[column] = {
            "label": FEATURE_LABELS_ZH.get(column, column),
            "items": items,
        }

    numeric_by_target: dict[str, Any] = {}
    for column in numeric_columns:
        grouped = df.groupby(TARGET_COLUMN)[column].mean().reindex(TARGET_ORDER).round(3)
        numeric_by_target[column] = {
            "label": FEATURE_LABELS_ZH.get(column, column),
            "targets": [TARGET_LABELS_ZH[label] for label in TARGET_ORDER],
            "values": grouped.fillna(0).tolist(),
        }
    return {
        "target_distribution": target_distribution(df),
        "gender_by_target": {
            "targets": [TARGET_LABELS_ZH[label] for label in TARGET_ORDER],
            "series": [
                {
                    "name": CATEGORY_LABELS_ZH.get(gender, gender),
                    "data": [int(gender_cross.loc[label].get(gender, 0)) for label in TARGET_ORDER],
                }
                for gender in sorted(df["Gender"].unique())
            ],
        },
        "transport_distribution": [
            {
                "name": CATEGORY_LABELS_ZH.get(name, name),
                "value": int(value),
            }
            for name, value in mtrans_counts.items()
        ],
        "correlation_heatmap": {
            "features": [FEATURE_LABELS_ZH.get(col, col) if col != "BMI" else "BMI指数" for col in numeric_columns],
            "values": [
                [i, j, float(corr.iloc[i, j])]
                for i in range(len(numeric_columns))
                for j in range(len(numeric_columns))
            ],
        },
        "age_weight_trend": {
            "groups": age_group.index.astype(str).tolist(),
            "weights": age_group.fillna(0).tolist(),
        },
        "activity_by_target": [
            {
                "label": TARGET_LABELS_ZH[label],
                "average_faf": round(float(df.loc[df[TARGET_COLUMN] == label, "FAF"].mean()), 3),
                "average_tue": round(float(df.loc[df[TARGET_COLUMN] == label, "TUE"].mean()), 3),
            }
            for label in TARGET_ORDER
        ],
        "category_distributions": category_distributions,
        "numeric_by_target": numeric_by_target,
        "interactive_options": {
            "category_dimensions": [
                {"value": column, "label": FEATURE_LABELS_ZH.get(column, column)}
                for column in category_columns
            ],
            "numeric_dimensions": [
                {"value": column, "label": FEATURE_LABELS_ZH.get(column, column)}
                for column in numeric_columns
            ],
        },
    }
