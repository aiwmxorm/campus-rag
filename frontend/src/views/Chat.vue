<template>
  <div class="chat-wrap">
    <div class="chat-panel">
      <div class="chat-header">
        <span>南华大学教务智能问答</span>
        <button class="clear-btn" @click="clearChat">清空对话</button>
      </div>

      <div class="chat-list" ref="listRef">
        <div v-if="!messages.length" class="welcome">
          <img src="/campus.jpg" class="campus-img" alt="南华大学校园" />
          <h3>你好，我是南华大学教务助手</h3>
          <p class="sub">可以问我转专业、学位、学业分段、教学差错等问题；知识库没有时会自动尝试学校官网补充。</p>
          <div class="examples">
            <button v-for="(ex, i) in examples" :key="i" class="example-btn" @click="quickAsk(ex)">
              {{ ex }}
            </button>
          </div>
        </div>

        <div v-for="(msg, i) in messages" :key="i" class="msg" :class="msg.role">
          <div class="avatar">{{ msg.role === 'user' ? '我' : 'AI' }}</div>
          <div class="bubble">
            <div class="text">{{ msg.content }}</div>
            <div v-if="msg.citations && msg.citations.length" class="cites">
              <span v-for="c in msg.citations" :key="c.filename + c.page" class="cite-tag">
                📄 {{ c.filename }} · 第{{ c.page }}页
              </span>
            </div>
          </div>
        </div>

        <div v-if="loading" class="msg assistant">
          <div class="avatar">AI</div>
          <div class="bubble typing">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
            <span class="typing-text">{{ loadingText }}</span>
          </div>
        </div>
      </div>

      <div class="input-row">
        <input
          v-model="question"
          @keyup.enter="ask"
          :disabled="loading"
          placeholder="输入问题，回车发送..."
        />
        <button @click="ask" :disabled="loading">{{ loading ? '处理中...' : '发送' }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, onBeforeUnmount, watch } from 'vue'
import axios from 'axios'

const examples = [
  '南华大学转专业需要满足什么条件？',
  '学士学位授予对绩点有什么要求？',
  '学生学业分段管理是怎么分段的？',
  '教学差错事故怎么认定和处理？',
  '国家奖学金评审条件是什么？'
]

const messages = ref([])
const question = ref('')
const loading = ref(false)
const loadingText = ref('正在检索知识库并生成回答...')
const listRef = ref(null)
const pendingQuestion = ref(null)

onMounted(() => {
  const saved = localStorage.getItem('chat_messages')
  if (saved) {
    try {
      const arr = JSON.parse(saved)
      // 清理上次异常中断留下的孤立用户消息（末尾是 user 且没有配对回答）
      if (arr.length && arr[arr.length - 1].role === 'user') {
        arr.push({
          role: 'assistant',
          content: '（上次提问在页面切换时被中断，已自动取消，请重新提问。）',
          citations: []
        })
      }
      messages.value = arr
    } catch {}
  }
  scrollBottom()
})

onBeforeUnmount(() => {
  // 切页面时如果还有请求在跑，补一条说明，避免回来看到问了一半
  if (loading.value && pendingQuestion.value) {
    messages.value.push({
      role: 'assistant',
      content: '（页面切换，本次请求已中断，请重新提问。）',
      citations: []
    })
    loading.value = false
    pendingQuestion.value = null
  }
})

watch(messages, (val) => {
  localStorage.setItem('chat_messages', JSON.stringify(val))
}, { deep: true })

async function scrollBottom() {
  await nextTick()
  if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight
}

function clearChat() {
  messages.value = []
  localStorage.removeItem('chat_messages')
}

function quickAsk(q) {
  question.value = q
  ask()
}

async function ask() {
  if (!question.value.trim() || loading.value) return
  const q = question.value.trim()
  pendingQuestion.value = q
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  loading.value = true
  loadingText.value = '正在检索知识库并生成回答...'
  scrollBottom()

  try {
    let res = await axios.post('/api/chat/ask', { question: q, user_id: 2 })

    if (res.data.low_recall) {
      loadingText.value = '知识库未命中，正在南华大学官网搜索并补充...'
      scrollBottom()
      try {
        const crawlRes = await axios.post('/api/crawl/search', { question: q, limit: 2 })
        if (crawlRes.data.crawled > 0) {
          loadingText.value = '已抓取新网页，重新生成回答...'
          scrollBottom()
          res = await axios.post('/api/chat/ask', { question: q, user_id: 2 })
        }
      } catch (err) {
        console.log('auto crawl failed', err)
      }
    }

    messages.value.push({
      role: 'assistant',
      content: res.data.answer,
      citations: res.data.citations
    })
    } catch (e) {
    messages.value.push({
      role: 'assistant',
      content: '请求失败：' + (e.response?.data?.detail || e.message || '未知错误'),
      citations: []
    })
  } finally {
    loading.value = false
    pendingQuestion.value = null
    scrollBottom()
  }
}
</script>

<style scoped>
.chat-wrap { display: flex; justify-content: center; }
.chat-panel {
  width: 100%; max-width: 860px; height: calc(100vh - 130px);
  background: #fff; border-radius: 16px; box-shadow: 0 6px 24px rgba(0,0,0,.07);
  display: flex; flex-direction: column; overflow: hidden;
}
.chat-header {
  padding: 14px 20px; border-bottom: 1px solid #f0f0f0;
  display: flex; justify-content: space-between; align-items: center;
  font-weight: 700; color: #1e3a8a; font-size: 15px;
}
.clear-btn { background: #f1f5f9; color: #475569; padding: 6px 12px; font-size: 12px; }
.chat-list { flex: 1; overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 16px; }

.welcome { text-align: center; padding: 10px 20px 30px; }
.campus-img {
  width: 100%; max-height: 260px; object-fit: cover; object-position: center 20%;
  border-radius: 12px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(0,0,0,.08);
}
.welcome h3 { margin: 8px 0; color: #1e3a8a; }
.welcome .sub { font-size: 13px; color: #6b7280; margin-bottom: 16px; }
.examples { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
.example-btn { background: #eef2ff; color: #3730a3; font-size: 13px; padding: 7px 12px; border-radius: 999px; }
.example-btn:hover { background: #e0e7ff; }

.msg { display: flex; gap: 10px; }
.msg.user { flex-direction: row-reverse; }
.avatar {
  width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; font-size: 13px; color: #fff; font-weight: 700; flex-shrink: 0;
}
.msg.user .avatar { background: #2563eb; }
.msg.assistant .avatar { background: #10b981; }
.bubble { max-width: 76%; padding: 12px 15px; border-radius: 14px; line-height: 1.7; }
.msg.user .bubble { background: #2563eb; color: #fff; }
.msg.assistant .bubble { background: #f3f4f6; }
.text { white-space: pre-wrap; font-size: 14px; }
.cites { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
.cite-tag { font-size: 12px; background: #e0e7ff; color: #3730a3; padding: 2px 8px; border-radius: 999px; }
.typing { display: flex; align-items: center; gap: 6px; }
.dot { width: 6px; height: 6px; background: #6b7280; border-radius: 50%; animation: bounce 1.2s infinite; }
.dot:nth-child(2) { animation-delay: .2s; }
.dot:nth-child(3) { animation-delay: .4s; }
@keyframes bounce { 0%,60%,100%{transform:translateY(0);opacity:.5} 30%{transform:translateY(-5px);opacity:1} }
.typing-text { font-size: 13px; color: #6b7280; margin-left: 6px; }
.input-row { display: flex; gap: 10px; padding: 14px; border-top: 1px solid #eee; }
.input-row input { flex: 1; }
</style>