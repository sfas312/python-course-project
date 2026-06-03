# 肥胖风险等级预测与生活习惯可视化分析系统

## 运行环境

- 后端：Python、Flask、Pandas、Scikit-learn
- 前端：Vue3、Vite、ECharts
- 数据集：`data/obesity_levels/ObesityDataSet_raw_and_data_sinthetic.csv`

## 后端

```powershell
.\.venv\Scripts\python.exe backend\train_models.py
.\.venv\Scripts\python.exe backend\app.py
```

后端地址：`http://127.0.0.1:5000`

## 前端

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

前端地址：`http://127.0.0.1:5173`

## 功能模块

- 首页概览：样本量、特征数、目标类别、最佳模型指标
- 数据预览：展示清洗后数据表，包含 BMI 衍生特征
- 数据可视化：交互式类别维度图、数值特征均值图、性别交叉分布、交通方式分布、相关性热力图
- 模型对比：5 个机器学习模型指标对比和最佳模型混淆矩阵
- 等级预测：输入身体指标和生活习惯，返回肥胖风险等级和概率分布
- API 测试：展示接口列表，并支持页面内测试 GET 接口

## API 示例

```powershell
Invoke-WebRequest -Uri http://127.0.0.1:5000/api/overview -UseBasicParsing
Invoke-WebRequest -Uri http://127.0.0.1:5000/api/data-preview?limit=5 -UseBasicParsing
Invoke-WebRequest -Uri http://127.0.0.1:5000/api/models -UseBasicParsing
```

## 报告截图

运行截图已保存到 `screenshots/`：

- `01_data_preview.png`：数据预处理后的数据表
- `02_eda_heatmap.png`：探索性分析相关性热力图
- `03_api_test.png`：后端 API 测试
- `04_interactive_charts.png`：前端交互图表
- `05_predict_before.png`：模型预测输入界面
- `05_predict_after.png`：模型预测结果界面
