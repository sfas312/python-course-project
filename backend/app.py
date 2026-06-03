from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS

from data_service import chart_payload, dataframe_overview, load_dataset, preview_payload
from model_service import METRICS_PATH, SCHEMA_PATH, load_json, load_model, predict


app = Flask(__name__)
CORS(app)


def metrics_payload() -> dict:
    return load_json(METRICS_PATH)


def schema_payload() -> dict:
    return load_json(SCHEMA_PATH)


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "obesity-risk-api"})


@app.get("/api/overview")
def overview():
    df = load_dataset()
    return jsonify(dataframe_overview(df, metrics_payload()))


@app.get("/api/charts")
def charts():
    df = load_dataset()
    return jsonify(chart_payload(df))


@app.get("/api/models")
def models():
    return jsonify(metrics_payload())


@app.get("/api/feature-schema")
def feature_schema():
    return jsonify(schema_payload())


@app.get("/api/data-preview")
def data_preview():
    df = load_dataset()
    limit = request.args.get("limit", default=20, type=int)
    limit = max(1, min(limit, 100))
    return jsonify(preview_payload(df, limit))


@app.get("/api/api-docs")
def api_docs():
    return jsonify(
        {
            "title": "肥胖风险等级预测系统 API",
            "base_url": "http://127.0.0.1:5000",
            "endpoints": [
                {"method": "GET", "path": "/api/health", "description": "服务状态检查"},
                {"method": "GET", "path": "/api/overview", "description": "样本量、缺失值、类别分布和最佳模型摘要"},
                {"method": "GET", "path": "/api/data-preview?limit=20", "description": "预处理后的数据表预览"},
                {"method": "GET", "path": "/api/charts", "description": "ECharts 可视化与交互控件所需数据"},
                {"method": "GET", "path": "/api/models", "description": "五种模型评估指标和最佳模型混淆矩阵"},
                {"method": "GET", "path": "/api/feature-schema", "description": "预测表单字段、范围和类别选项"},
                {"method": "POST", "path": "/api/predict", "description": "提交身体指标与生活习惯，返回肥胖风险等级预测"},
            ],
            "curl_examples": [
                "curl http://127.0.0.1:5000/api/overview",
                "curl http://127.0.0.1:5000/api/data-preview?limit=5",
            ],
        }
    )


@app.post("/api/predict")
def predict_api():
    payload = request.get_json(silent=True) or {}
    model = load_model()
    schema = schema_payload()
    result = predict(payload, model, schema)
    status_code = 200 if result.get("ok") else 400
    return jsonify(result), status_code


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
