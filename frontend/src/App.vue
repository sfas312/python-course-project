<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <Activity class="brand-icon" :size="24" />
        <div>
          <strong>肥胖风险预测</strong>
          <span>生活习惯可视化分析</span>
        </div>
      </div>
      <nav class="nav-list">
        <button
          v-for="item in navItems"
          :key="item.key"
          class="nav-item"
          :class="{ active: activeView === item.key }"
          type="button"
          @click="activeView = item.key"
        >
          <component :is="item.icon" :size="18" />
          <span>{{ item.label }}</span>
        </button>
      </nav>
    </aside>

    <main class="workspace">
      <header class="topbar">
        <div>
          <p class="eyebrow">Python 课程设计</p>
          <h1>基于机器学习的肥胖风险等级预测与生活习惯可视化分析系统</h1>
        </div>
        <div class="status-pill" :class="{ online: health?.status === 'ok' }">
          <Server :size="16" />
          <span>{{ health?.status === 'ok' ? 'API 在线' : 'API 检查中' }}</span>
        </div>
      </header>

      <section v-if="loading" class="message-panel">数据加载中...</section>
      <section v-else-if="error" class="message-panel error">{{ error }}</section>

      <template v-else>
        <section v-if="activeView === 'overview'" class="view-grid">
          <article class="metric-card accent-green">
            <span>样本数量</span>
            <strong>{{ overview.rows }}</strong>
            <small>UCI Obesity Levels Dataset</small>
          </article>
          <article class="metric-card accent-blue">
            <span>原始特征</span>
            <strong>{{ overview.raw_feature_count }}</strong>
            <small>身体指标与生活习惯</small>
          </article>
          <article class="metric-card accent-orange">
            <span>预测类别</span>
            <strong>{{ overview.target_count }}</strong>
            <small>原始肥胖风险等级</small>
          </article>
          <article class="metric-card accent-red">
            <span>最佳模型</span>
            <strong>{{ overview.best_model?.name || '-' }}</strong>
            <small>F1: {{ formatPercent(overview.best_model?.f1_macro) }}</small>
          </article>

          <article class="chart-card wide">
            <div class="section-title">
              <BarChart3 :size="18" />
              <h2>肥胖等级样本分布</h2>
            </div>
            <BaseChart :option="targetDistributionOption" />
          </article>

          <article class="table-panel wide">
            <div class="section-title">
              <ListChecks :size="18" />
              <h2>模型训练与特征工程概况</h2>
            </div>
            <div class="summary-list">
              <div>
                <span>训练集</span>
                <strong>{{ models.train_size }} 条</strong>
              </div>
              <div>
                <span>测试集</span>
                <strong>{{ models.test_size }} 条</strong>
              </div>
              <div>
                <span>缺失值</span>
                <strong>{{ overview.missing_values }}</strong>
              </div>
              <div>
                <span>冗余特征</span>
                <strong>{{ models.dropped_features?.length || 0 }} 个</strong>
              </div>
            </div>
            <div v-if="models.dropped_features?.length" class="note-strip">
              已按相关性阈值 {{ models.correlation_threshold }} 删除冗余特征：
              <span v-for="item in models.dropped_features" :key="item.feature">
                {{ item.feature_zh }} 与 {{ item.kept_zh }} 相关系数 {{ item.correlation }}
              </span>
            </div>
          </article>
        </section>

        <section v-if="activeView === 'preview'" class="view-grid">
          <article class="table-panel wide">
            <div class="section-title">
              <Table2 :size="18" />
              <h2>数据预处理后表格预览</h2>
            </div>
            <div class="note-strip">
              <span v-for="note in preview.notes" :key="note">{{ note }}</span>
            </div>
            <div class="data-table-wrap">
              <table class="data-table">
                <thead>
                  <tr>
                    <th v-for="column in preview.columns" :key="column.name">{{ column.label }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, index) in preview.rows" :key="index">
                    <td v-for="column in preview.columns" :key="column.name">
                      {{ formatCell(row[column.name]) }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </article>
        </section>

        <section v-if="activeView === 'visualization'" class="view-grid">
          <article class="control-panel wide">
            <div class="section-title">
              <SlidersHorizontal :size="18" />
              <h2>交互控件</h2>
            </div>
            <div class="controls-grid">
              <label class="form-field compact">
                <span>类别维度</span>
                <select v-model="vizCategory">
                  <option
                    v-for="item in charts.interactive_options?.category_dimensions"
                    :key="item.value"
                    :value="item.value"
                  >
                    {{ item.label }}
                  </option>
                </select>
              </label>
              <label class="form-field compact">
                <span>最小样本量：{{ vizMinCount }}</span>
                <input v-model.number="vizMinCount" :max="interactiveMaxCount" min="0" step="5" type="range" />
              </label>
              <label class="form-field compact">
                <span>数值特征</span>
                <select v-model="vizNumeric">
                  <option
                    v-for="item in charts.interactive_options?.numeric_dimensions"
                    :key="item.value"
                    :value="item.value"
                  >
                    {{ item.label }}
                  </option>
                </select>
              </label>
            </div>
          </article>

          <article class="chart-card half">
            <div class="section-title">
              <BarChart3 :size="18" />
              <h2>{{ interactiveCategoryTitle }}</h2>
            </div>
            <BaseChart :option="interactiveCategoryOption" />
          </article>
          <article class="chart-card half">
            <div class="section-title">
              <LineChart :size="18" />
              <h2>{{ numericByTargetTitle }}</h2>
            </div>
            <BaseChart :option="numericByTargetOption" />
          </article>
          <article class="chart-card half">
            <div class="section-title">
              <Users :size="18" />
              <h2>性别与肥胖等级交叉分布</h2>
            </div>
            <BaseChart :option="genderStackOption" />
          </article>
          <article class="chart-card half">
            <div class="section-title">
              <Route :size="18" />
              <h2>主要交通方式分布</h2>
            </div>
            <BaseChart :option="transportPieOption" />
          </article>
          <article class="chart-card wide">
            <div class="section-title">
              <Grid2X2 :size="18" />
              <h2>数值特征相关性热力图</h2>
            </div>
            <BaseChart :option="correlationOption" />
          </article>
          <article class="chart-card half">
            <div class="section-title">
              <LineChart :size="18" />
              <h2>年龄分组平均体重</h2>
            </div>
            <BaseChart :option="ageWeightOption" />
          </article>
          <article class="chart-card half">
            <div class="section-title">
              <Dumbbell :size="18" />
              <h2>运动频率与电子设备使用</h2>
            </div>
            <BaseChart :option="activityOption" />
          </article>
        </section>

        <section v-if="activeView === 'models'" class="view-grid">
          <article class="chart-card wide">
            <div class="section-title">
              <BrainCircuit :size="18" />
              <h2>五种机器学习模型指标对比</h2>
            </div>
            <BaseChart :option="modelCompareOption" />
          </article>
          <article class="chart-card wide">
            <div class="section-title">
              <Table2 :size="18" />
              <h2>最佳模型混淆矩阵</h2>
            </div>
            <BaseChart :option="confusionOption" />
          </article>
          <article class="table-panel wide">
            <div class="section-title">
              <ClipboardList :size="18" />
              <h2>模型评估表</h2>
            </div>
            <table class="model-table">
              <thead>
                <tr>
                  <th>模型</th>
                  <th>Accuracy</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="model in models.models" :key="model.name">
                  <td>{{ model.name }}</td>
                  <td>{{ formatPercent(model.accuracy) }}</td>
                  <td>{{ formatPercent(model.precision_macro) }}</td>
                  <td>{{ formatPercent(model.recall_macro) }}</td>
                  <td>{{ formatPercent(model.f1_macro) }}</td>
                </tr>
              </tbody>
            </table>
          </article>
        </section>

        <section v-if="activeView === 'predict'" class="predict-layout">
          <form class="predict-form" novalidate @submit.prevent="submitPrediction">
            <div class="section-title">
              <ScanLine :size="18" />
              <h2>肥胖等级预测</h2>
            </div>
            <div class="form-grid">
              <label v-for="field in schema.fields" :key="field.name" class="form-field">
                <span>{{ field.label }}</span>
                <input
                  v-if="field.type === 'number'"
                  v-model.number="form[field.name]"
                  :min="field.min"
                  :max="field.max"
                  :step="field.step"
                  type="number"
                />
                <select v-else v-model="form[field.name]">
                  <option v-for="option in field.options" :key="option.value" :value="option.value">
                    {{ option.label }}
                  </option>
                </select>
              </label>
            </div>
            <button class="primary-button" type="submit" :disabled="submitting">
              <Send :size="18" />
              <span>{{ submitting ? '预测中' : '开始预测' }}</span>
            </button>
            <p v-if="predictError" class="form-error">{{ predictError }}</p>
          </form>

          <aside class="prediction-panel">
            <div v-if="prediction?.ok" class="result-box">
              <span>预测结果</span>
              <strong>{{ prediction.prediction_zh }}</strong>
              <small>BMI {{ prediction.bmi }}</small>
              <p>{{ prediction.description }}</p>
            </div>
            <div v-else class="empty-result">
              <ScanSearch :size="38" />
              <span>等待预测结果</span>
            </div>
            <BaseChart v-if="prediction?.probabilities?.length" :option="probabilityOption" />
          </aside>
        </section>

        <section v-if="activeView === 'api'" class="view-grid">
          <article class="table-panel wide">
            <div class="section-title">
              <FileJson :size="18" />
              <h2>API 文档与测试</h2>
            </div>
            <table class="model-table">
              <thead>
                <tr>
                  <th>方法</th>
                  <th>路径</th>
                  <th>说明</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="endpoint in apiDocs.endpoints" :key="endpoint.path">
                  <td>{{ endpoint.method }}</td>
                  <td><code>{{ endpoint.path }}</code></td>
                  <td>{{ endpoint.description }}</td>
                </tr>
              </tbody>
            </table>
            <div class="api-test">
              <label class="form-field compact">
                <span>选择接口</span>
                <select v-model="apiTestEndpoint">
                  <option value="/api/health">/api/health</option>
                  <option value="/api/overview">/api/overview</option>
                  <option value="/api/data-preview?limit=5">/api/data-preview?limit=5</option>
                  <option value="/api/models">/api/models</option>
                  <option value="/api/feature-schema">/api/feature-schema</option>
                </select>
              </label>
              <button class="primary-button" type="button" @click="runApiTest">
                <Send :size="18" />
                <span>测试接口</span>
              </button>
            </div>
            <pre class="json-view">{{ apiTestResult }}</pre>
          </article>
        </section>
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  Activity,
  BarChart3,
  BrainCircuit,
  ClipboardList,
  Dumbbell,
  FileJson,
  Grid2X2,
  LayoutDashboard,
  LineChart,
  ListChecks,
  Route,
  ScanLine,
  ScanSearch,
  Send,
  Server,
  SlidersHorizontal,
  Table2,
  Users
} from 'lucide-vue-next'
import BaseChart from './components/BaseChart.vue'

const navItems = [
  { key: 'overview', label: '首页概览', icon: LayoutDashboard },
  { key: 'preview', label: '数据预览', icon: Table2 },
  { key: 'visualization', label: '数据可视化', icon: BarChart3 },
  { key: 'models', label: '模型对比', icon: BrainCircuit },
  { key: 'predict', label: '等级预测', icon: ScanLine },
  { key: 'api', label: 'API 测试', icon: FileJson }
]

const activeView = ref('overview')
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const predictError = ref('')
const health = ref(null)
const overview = ref({})
const charts = ref({})
const models = ref({})
const schema = ref({ fields: [] })
const preview = ref({ columns: [], rows: [], notes: [] })
const apiDocs = ref({ endpoints: [] })
const prediction = ref(null)
const form = reactive({})
const vizCategory = ref('NObeyesdad')
const vizNumeric = ref('BMI')
const vizMinCount = ref(0)
const apiTestEndpoint = ref('/api/overview')
const apiTestResult = ref('')

const colors = ['#2f9e8f', '#4b75b9', '#f08a4b', '#d95d59', '#7a6fce', '#5f8f3e', '#c05f8a']

async function fetchJson(url, options) {
  const response = await fetch(url, options)
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.errors?.join('；') || data.message || `${url} 请求失败`)
  }
  return data
}

function initForm() {
  for (const field of schema.value.fields) {
    form[field.name] = field.type === 'number' ? field.mean : field.default
  }
}

function formatPercent(value) {
  if (value === undefined || value === null) return '-'
  return `${(Number(value) * 100).toFixed(2)}%`
}

function formatCell(value) {
  if (typeof value === 'number') return Number(value).toFixed(Number.isInteger(value) ? 0 : 3)
  return value
}

function baseTooltip() {
  return {
    trigger: 'axis',
    axisPointer: { type: 'shadow' }
  }
}

const targetDistributionOption = computed(() => ({
  color: [colors[0]],
  tooltip: baseTooltip(),
  grid: { left: 48, right: 22, bottom: 72, top: 28 },
  xAxis: {
    type: 'category',
    data: charts.value.target_distribution?.map((item) => item.label_zh) || [],
    axisLabel: { rotate: 22, color: '#56616f' }
  },
  yAxis: { type: 'value', axisLabel: { color: '#56616f' }, splitLine: { lineStyle: { color: '#edf1f4' } } },
  series: [
    {
      type: 'bar',
      data: charts.value.target_distribution?.map((item) => item.count) || [],
      barWidth: 28,
      itemStyle: { borderRadius: [4, 4, 0, 0] }
    }
  ]
}))

const interactiveItems = computed(() => {
  const items = charts.value.category_distributions?.[vizCategory.value]?.items || []
  return items.filter((item) => item.value >= vizMinCount.value)
})

const interactiveMaxCount = computed(() => {
  const items = charts.value.category_distributions?.[vizCategory.value]?.items || []
  return Math.max(10, ...items.map((item) => item.value))
})

const interactiveCategoryTitle = computed(() => {
  const label = charts.value.category_distributions?.[vizCategory.value]?.label || '类别维度'
  return `${label}分布（可交互）`
})

const interactiveCategoryOption = computed(() => ({
  color: [colors[1]],
  tooltip: baseTooltip(),
  grid: { left: 48, right: 22, bottom: 72, top: 28 },
  xAxis: {
    type: 'category',
    data: interactiveItems.value.map((item) => item.name),
    axisLabel: { rotate: 24, color: '#56616f' }
  },
  yAxis: { type: 'value', axisLabel: { color: '#56616f' }, splitLine: { lineStyle: { color: '#edf1f4' } } },
  series: [
    {
      type: 'bar',
      data: interactiveItems.value.map((item) => item.value),
      barWidth: 26,
      itemStyle: { borderRadius: [4, 4, 0, 0] }
    }
  ]
}))

const numericByTargetTitle = computed(() => {
  const label = charts.value.numeric_by_target?.[vizNumeric.value]?.label || '数值特征'
  return `各肥胖等级平均${label}`
})

const numericByTargetOption = computed(() => {
  const data = charts.value.numeric_by_target?.[vizNumeric.value]
  return {
    color: [colors[2]],
    tooltip: baseTooltip(),
    grid: { left: 48, right: 22, bottom: 72, top: 28 },
    xAxis: {
      type: 'category',
      data: data?.targets || [],
      axisLabel: { rotate: 24, color: '#56616f' }
    },
    yAxis: { type: 'value', axisLabel: { color: '#56616f' }, splitLine: { lineStyle: { color: '#edf1f4' } } },
    series: [{ type: 'line', smooth: true, symbolSize: 8, data: data?.values || [] }]
  }
})

const genderStackOption = computed(() => ({
  color: [colors[1], colors[3]],
  tooltip: baseTooltip(),
  legend: { top: 0 },
  grid: { left: 44, right: 18, bottom: 74, top: 42 },
  xAxis: {
    type: 'category',
    data: charts.value.gender_by_target?.targets || [],
    axisLabel: { rotate: 24, color: '#56616f' }
  },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#edf1f4' } } },
  series:
    charts.value.gender_by_target?.series?.map((serie) => ({
      ...serie,
      type: 'bar',
      stack: 'total',
      barWidth: 24,
      itemStyle: { borderRadius: 3 }
    })) || []
}))

const transportPieOption = computed(() => ({
  color: colors,
  tooltip: { trigger: 'item' },
  legend: { bottom: 0, left: 'center' },
  series: [
    {
      type: 'pie',
      radius: ['38%', '68%'],
      center: ['50%', '42%'],
      data: charts.value.transport_distribution || [],
      label: { formatter: '{b}\n{d}%' }
    }
  ]
}))

const correlationOption = computed(() => ({
  tooltip: { position: 'top' },
  grid: { left: 96, right: 28, bottom: 86, top: 24 },
  xAxis: {
    type: 'category',
    data: charts.value.correlation_heatmap?.features || [],
    axisLabel: { rotate: 35, color: '#56616f' },
    splitArea: { show: true }
  },
  yAxis: {
    type: 'category',
    data: charts.value.correlation_heatmap?.features || [],
    axisLabel: { color: '#56616f' },
    splitArea: { show: true }
  },
  visualMap: {
    min: -1,
    max: 1,
    calculable: true,
    orient: 'horizontal',
    left: 'center',
    bottom: 4,
    inRange: { color: ['#4b75b9', '#f7f7f0', '#d95d59'] }
  },
  series: [
    {
      type: 'heatmap',
      data: charts.value.correlation_heatmap?.values || [],
      label: { show: false },
      emphasis: { itemStyle: { shadowBlur: 8, shadowColor: 'rgba(30, 38, 48, 0.18)' } }
    }
  ]
}))

const ageWeightOption = computed(() => ({
  color: [colors[2]],
  tooltip: baseTooltip(),
  grid: { left: 48, right: 20, bottom: 46, top: 24 },
  xAxis: { type: 'category', data: charts.value.age_weight_trend?.groups || [], axisLabel: { color: '#56616f' } },
  yAxis: { type: 'value', axisLabel: { color: '#56616f' }, splitLine: { lineStyle: { color: '#edf1f4' } } },
  series: [
    {
      type: 'line',
      smooth: true,
      data: charts.value.age_weight_trend?.weights || [],
      areaStyle: { opacity: 0.16 },
      symbolSize: 8
    }
  ]
}))

const activityOption = computed(() => ({
  color: [colors[0], colors[4]],
  tooltip: baseTooltip(),
  legend: { top: 0 },
  grid: { left: 46, right: 18, bottom: 74, top: 42 },
  xAxis: {
    type: 'category',
    data: charts.value.activity_by_target?.map((item) => item.label) || [],
    axisLabel: { rotate: 24, color: '#56616f' }
  },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#edf1f4' } } },
  series: [
    {
      name: '运动频率',
      type: 'bar',
      data: charts.value.activity_by_target?.map((item) => item.average_faf) || []
    },
    {
      name: '电子设备时间',
      type: 'bar',
      data: charts.value.activity_by_target?.map((item) => item.average_tue) || []
    }
  ]
}))

const modelCompareOption = computed(() => ({
  color: [colors[0], colors[2]],
  tooltip: baseTooltip(),
  legend: { top: 0 },
  grid: { left: 48, right: 28, bottom: 58, top: 44 },
  xAxis: {
    type: 'category',
    data: models.value.models?.map((item) => item.name) || [],
    axisLabel: { color: '#56616f' }
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 1,
    axisLabel: { formatter: (value) => `${Math.round(value * 100)}%`, color: '#56616f' },
    splitLine: { lineStyle: { color: '#edf1f4' } }
  },
  series: [
    { name: 'Accuracy', type: 'bar', data: models.value.models?.map((item) => item.accuracy) || [], barWidth: 22 },
    { name: 'F1 Macro', type: 'bar', data: models.value.models?.map((item) => item.f1_macro) || [], barWidth: 22 }
  ]
}))

const confusionOption = computed(() => {
  const labels = models.value.confusion_matrix?.labels_zh || []
  const matrix = models.value.confusion_matrix?.values || []
  const values = []
  matrix.forEach((row, y) => row.forEach((value, x) => values.push([x, y, value])))
  const maxValue = Math.max(1, ...values.map((item) => item[2] || 0))
  return {
    tooltip: {
      formatter: (params) => `预测：${labels[params.value[0]]}<br/>真实：${labels[params.value[1]]}<br/>数量：${params.value[2]}`
    },
    grid: { left: 84, right: 28, bottom: 78, top: 22 },
    xAxis: { type: 'category', data: labels, axisLabel: { rotate: 24, color: '#56616f' } },
    yAxis: { type: 'category', data: labels, axisLabel: { color: '#56616f' } },
    visualMap: {
      min: 0,
      max: maxValue,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 4,
      inRange: { color: ['#f7f7f0', '#2f9e8f'] }
    },
    series: [{ type: 'heatmap', data: values, label: { show: true } }]
  }
})

const probabilityOption = computed(() => ({
  color: [colors[3]],
  tooltip: baseTooltip(),
  grid: { left: 44, right: 18, bottom: 72, top: 24 },
  xAxis: {
    type: 'category',
    data: prediction.value?.probabilities?.map((item) => item.label_zh) || [],
    axisLabel: { rotate: 24, color: '#56616f' }
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 1,
    axisLabel: { formatter: (value) => `${Math.round(value * 100)}%`, color: '#56616f' },
    splitLine: { lineStyle: { color: '#edf1f4' } }
  },
  series: [
    {
      type: 'bar',
      data: prediction.value?.probabilities?.map((item) => item.probability) || [],
      barWidth: 24,
      itemStyle: { borderRadius: [4, 4, 0, 0] }
    }
  ]
}))

async function loadAll() {
  loading.value = true
  error.value = ''
  try {
    const [healthData, overviewData, previewData, chartData, modelData, schemaData, docsData] = await Promise.all([
      fetchJson('/api/health'),
      fetchJson('/api/overview'),
      fetchJson('/api/data-preview?limit=20'),
      fetchJson('/api/charts'),
      fetchJson('/api/models'),
      fetchJson('/api/feature-schema'),
      fetchJson('/api/api-docs')
    ])
    health.value = healthData
    overview.value = overviewData
    preview.value = previewData
    charts.value = chartData
    models.value = modelData
    schema.value = schemaData
    apiDocs.value = docsData
    vizCategory.value = chartData.interactive_options?.category_dimensions?.[0]?.value || 'NObeyesdad'
    vizNumeric.value = chartData.interactive_options?.numeric_dimensions?.find((item) => item.value === 'BMI')?.value || 'BMI'
    initForm()
    await runApiTest()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function submitPrediction() {
  submitting.value = true
  predictError.value = ''
  try {
    prediction.value = await fetchJson('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(form)
    })
  } catch (err) {
    prediction.value = null
    predictError.value = err.message
  } finally {
    submitting.value = false
  }
}

async function runApiTest() {
  const data = await fetchJson(apiTestEndpoint.value)
  apiTestResult.value = JSON.stringify(data, null, 2)
}

onMounted(loadAll)
</script>
