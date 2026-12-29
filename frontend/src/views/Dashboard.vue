<template>
  <div class="dash">
    <div class="header">
      <h2>📊 知识洞察看板</h2>
      <span class="time">最近分析时间：{{ latestRunAt }}</span>
    </div>

    <div class="grid">
      <div class="stat-card"><div class="label">总提问数</div><div class="value">{{ data.total_questions || 0 }}</div></div>
      <div class="stat-card"><div class="label">平均耗时</div><div class="value">{{ Math.round(data.avg_latency_ms || 0) }} <small>ms</small></div></div>
      <div class="stat-card"><div class="label">低召回次数</div><div class="value">{{ data.low_recall_count || 0 }}</div></div>
      <div class="stat-card"><div class="label">引用命中率</div><div class="value">{{ Math.round((data.citation_hit_rate || 0) * 100) }}%</div></div>
    </div>

    <div class="panel">
      <div ref="chartRef" style="width: 100%; height: 320px;"></div>
    </div>

    <div class="two-col">
      <div class="panel">
        <h3>低召回问题清单（知识库缺口）</h3>
        <ul v-if="data.low_recall_questions?.length">
          <li v-for="(q, i) in data.low_recall_questions" :key="i">{{ q }}</li>
        </ul>
        <p v-else class="muted">暂无低召回问题</p>
      </div>

      <div class="panel">
        <h3>文档主题聚类与总结</h3>
        <div v-for="(words, k) in data.topics" :key="k" class="topic-row">
          <span class="topic-id">主题{{ k }}（{{ topicName(words) }}）</span>
          <span>{{ words.join('、') }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const props = defineProps({ user: Object })
const chartRef = ref(null)
const latestRunAt = ref('-')
const data = ref({})

const TOPIC_RULES = [
  { name: '违纪处分', keys: ['处分', '警告', '记过', '开除', '留校察看', '违纪'] },
  { name: '考试与教学差错', keys: ['考试', '考场', '作弊', '考核', '教学差错', '教学事故'] },
  { name: '奖助学金与资助', keys: ['资助', '奖学金', '助学金', '困难', '奖助'] },
  { name: '学籍与转专业', keys: ['转专业', '专业', '学业', '学籍', '学位'] },
  { name: '学工与校园安全', keys: ['宿舍', '军训', '安全', '消防', '文明宿舍'] },
  { name: '申诉与处理程序', keys: ['申诉', '复议', '复查', '委员会', '处理'] }
]

function topicName(words) {
  if (!words || !words.length) return '综合主题'
  const joined = words.join('')
  for (const r of TOPIC_RULES) {
    if (r.keys.some(k => joined.includes(k))) return r.name
  }
  return '综合制度'
}

onMounted(async () => {
  const res = await axios.get('/api/analytics/latest')
  data.value = res.data
  latestRunAt.value = res.data._run_at || '-'
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: Object.keys(data.value.daily_trend || {}) },
    yAxis: { type: 'value' },
    series: [{
      type: 'line', smooth: true,
      areaStyle: { color: 'rgba(37,99,235,.15)' },
      lineStyle: { color: '#2563eb', width: 3 },
      itemStyle: { color: '#2563eb' },
      data: Object.values(data.value.daily_trend || {})
    }]
  })
})
</script>

<style scoped>
.dash { display: flex; flex-direction: column; gap: 18px; }
.header { display: flex; justify-content: space-between; align-items: baseline; }
.time { color: #64748b; font-size: 13px; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.stat-card { background: rgba(255,255,255,.96); border-radius: 14px; padding: 18px; box-shadow: 0 3px 14px rgba(0,0,0,.05); }
.label { color: #64748b; font-size: 13px; margin-bottom: 6px; }
.value { font-size: 26px; font-weight: 700; color: #1e3a8a; }
.panel { background: rgba(255,255,255,.96); border-radius: 14px; padding: 18px; box-shadow: 0 3px 14px rgba(0,0,0,.05); }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.topic-row { margin: 8px 0; font-size: 13px; line-height: 1.6; }
.topic-id { background: #e0e7ff; color: #3730a3; padding: 2px 8px; border-radius: 999px; margin-right: 6px; }
.muted { color: #9ca3af; }
</style>