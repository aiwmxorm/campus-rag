<template>
  <div class="card">
    <h2>文档管理</h2>

    <template v-if="user.role === 'admin'">
      <div class="toolbar">
        <input type="file" @change="onFile" accept=".pdf,.docx" />
        <input v-model="domain" placeholder="领域标签，如：学位/转专业" style="width:220px" />
        <button @click="upload">上传并解析</button>
        <span class="status">{{ status }}</span>
      </div>

      <div class="crawl-box">
        <h3>🌐 网页爬虫采集（南华大学公开网页）</h3>
        <div class="toolbar">
          <input v-model="crawlUrl" placeholder="粘贴公开通知页 URL，如 https://xgb.usc.edu.cn/info/1019/5650.htm" style="flex:1" />
          <input v-model="crawlTag" placeholder="标签" style="width:140px" />
          <button @click="crawl">抓取入库</button>
        </div>
        <p v-if="crawlMsg" class="status">{{ crawlMsg }}</p>
      </div>

      <div class="toolbar">
        <button @click="runBatch">触发批处理分析</button>
        <span class="status">{{ batchMsg }}</span>
      </div>
    </template>

    <p v-else class="readonly-tip">普通用户仅可查看文档列表，上传/采集/删除/批处理仅管理员可操作。</p>

    <table class="table">
      <thead>
        <tr><th>ID</th><th>文件名 / URL</th><th>领域</th><th>来源</th><th>状态</th><th>分块数</th><th v-if="user.role === 'admin'">操作</th></tr>
      </thead>
      <tbody>
        <tr v-for="d in docs" :key="d.id">
          <td>{{ d.id }}</td>
          <td class="ellipsis">{{ d.filename }}</td>
          <td><span class="tag">{{ d.domain_tag }}</span></td>
          <td>{{ d.source_type }}</td>
          <td>{{ d.parse_status }}</td>
          <td>{{ d.chunk_count }}</td>
          <td v-if="user.role === 'admin'"><button class="danger" @click="del(d.id)">删除</button></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const props = defineProps({ user: Object })

const docs = ref([])
const file = ref(null)
const domain = ref('通用')
const status = ref('')
const crawlUrl = ref('')
const crawlTag = ref('学工通知')
const crawlMsg = ref('')
const batchMsg = ref('')

onMounted(load)
async function load() {
  const res = await axios.get('/api/docs/list')
  docs.value = res.data
}
function onFile(e) { file.value = e.target.files[0] }
async function upload() {
  if (!file.value) return
  const form = new FormData()
  form.append('file', file.value)
  form.append('domain_tag', domain.value)
  status.value = '上传解析中...'
  const res = await axios.post('/api/docs/upload', form)
  status.value = `完成：${res.data.chunks} 个分块`
  await load()
}
async function crawl() {
  if (!crawlUrl.value.trim()) return
  crawlMsg.value = '抓取中...'
  try {
    const res = await axios.post('/api/crawl/url', { url: crawlUrl.value, domain_tag: crawlTag.value })
    if (res.data.error) crawlMsg.value = '失败：' + res.data.error
    else { crawlMsg.value = `成功：${res.data.chunks} 个分块`; await load() }
  } catch { crawlMsg.value = '请求异常' }
}
async function del(id) {
  await axios.delete(`/api/docs/${id}`)
  await load()
}
async function runBatch() {
  batchMsg.value = '已触发批处理...'
  await axios.post('/api/analytics/run')
  setTimeout(() => batchMsg.value = '批处理已触发，稍后刷新看板查看', 1500)
}
</script>

<style scoped>
.card { background: rgba(255,255,255,.96); border-radius: 16px; padding: 22px; box-shadow: 0 4px 18px rgba(0,0,0,.06); }
.toolbar { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 12px 0; }
.status { color: #2563eb; font-size: 13px; }
.crawl-box { background: #f8fafc; border-radius: 12px; padding: 14px; margin: 16px 0; }
.readonly-tip { background: #fef3c7; color: #92400e; padding: 10px 14px; border-radius: 10px; font-size: 13px; }
.table { width: 100%; border-collapse: collapse; }
.table th, .table td { padding: 10px 8px; border-bottom: 1px solid #eee; text-align: left; font-size: 14px; }
.table th { color: #64748b; }
.ellipsis { max-width: 320px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tag { background: #e0e7ff; color: #3730a3; padding: 2px 8px; border-radius: 999px; font-size: 12px; }
.danger { background: #ef4444; padding: 6px 10px; }
</style>