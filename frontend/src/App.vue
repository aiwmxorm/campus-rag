<template>
  <div class="app">
    <header class="topbar">
      <div class="brand">
        <img src="/logo.png" class="logo" alt="南华大学" />
        <span>南华大学 · 教务智能问答与知识洞察</span>
      </div>

      <nav v-if="user">
        <button :class="{ active: page === 'chat' }" @click="page = 'chat'">智能问答</button>
        <button :class="{ active: page === 'docs' }" @click="page = 'docs'">文档管理</button>
        <button :class="{ active: page === 'dashboard' }" @click="page = 'dashboard'">知识看板</button>
        <span class="user-tag">{{ user.username }}（{{ user.role === 'admin' ? '管理员' : '普通用户' }}）</span>
        <button class="logout" @click="logout">退出</button>
      </nav>
    </header>

    <main class="main">
      <div v-if="!user" class="login-card">
        <h2>系统登录</h2>
        <p class="hint">请选择身份登录，演示账号如下：</p>

        <div class="role-box">
          <div class="role-item">
            <b>普通用户</b>
            <span>账号：student　密码：123456</span>
            <button @click="quickLogin('student', '123456')">普通用户登录</button>
          </div>
          <div class="role-item admin">
            <b>管理员</b>
            <span>账号：admin　密码：admin123</span>
            <button @click="quickLogin('admin', 'admin123')">管理员登录</button>
          </div>
        </div>

        <div class="divider">或手动输入</div>

        <input v-model="username" placeholder="用户名" />
        <input v-model="password" type="password" placeholder="密码" @keyup.enter="login" />
        <button class="manual-btn" @click="login">登录</button>
        <p class="err">{{ error }}</p>
      </div>

      <template v-else>
        <Chat v-if="page === 'chat'" :user="user" />
        <Docs v-if="page === 'docs'" :user="user" />
        <Dashboard v-if="page === 'dashboard'" :user="user" />
      </template>
    </main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import Chat from './views/Chat.vue'
import Docs from './views/Docs.vue'
import Dashboard from './views/Dashboard.vue'

const page = ref('chat')
const user = ref(null)
const username = ref('')
const password = ref('')
const error = ref('')

async function quickLogin(u, p) {
  username.value = u
  password.value = p
  await login()
}

async function login() {
  error.value = ''
  try {
    const res = await axios.post('/api/auth/login', {
      username: username.value,
      password: password.value
    })
    if (res.data.error) {
      error.value = res.data.error
      return
    }
    user.value = {
      username: username.value,
      role: res.data.role,
      user_id: res.data.user_id,
      token: res.data.token
    }
    // 用 sessionStorage，刷新/新开标签页都要重新登录
    sessionStorage.setItem('user_info', JSON.stringify(user.value))
  } catch {
    error.value = '登录失败，请检查后端服务'
  }
}

function logout() {
  user.value = null
  sessionStorage.removeItem('user_info')
}
</script>

<style scoped>
.app { min-height: 100vh; position: relative; isolation: isolate; }
.app::before {
  content: ""; position: fixed; inset: 0;
  background: url('/campus.jpg') center/cover no-repeat;
  filter: blur(6px) brightness(1.06);
  opacity: 0.18; z-index: -1; transform: scale(1.05);
}
.topbar {
  height: 60px; background: rgba(255,255,255,.92); backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 24px; box-shadow: 0 1px 8px rgba(0,0,0,.06);
  position: sticky; top: 0; z-index: 10;
}
.brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 17px; color: #1e3a8a; }
.logo { width: 34px; height: 34px; object-fit: contain; }
nav { display: flex; gap: 8px; align-items: center; }
nav button { background: transparent; color: #4b5563; }
nav button.active { background: #2563eb; color: #fff; }
.user-tag { font-size: 13px; color: #475569; margin-left: 6px; }
.logout { background: #f1f5f9; color: #475569; }

.main { padding: 24px; max-width: 1200px; margin: 0 auto; }

.login-card {
  max-width: 440px; margin: 60px auto; background: rgba(255,255,255,.96);
  border-radius: 16px; padding: 26px; box-shadow: 0 8px 30px rgba(0,0,0,.08);
  display: flex; flex-direction: column; gap: 12px;
}
.login-card h2 { margin: 0; color: #1e3a8a; text-align: center; }
.hint { font-size: 13px; color: #64748b; text-align: center; margin: 0; }

.role-box { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 6px 0; }
.role-item {
  border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px;
  display: flex; flex-direction: column; gap: 6px; background: #f8fafc;
}
.role-item.admin { background: #eff6ff; border-color: #bfdbfe; }
.role-item b { color: #1e3a8a; font-size: 14px; }
.role-item span { font-size: 12px; color: #475569; }
.role-item button { margin-top: 4px; padding: 8px 10px; font-size: 13px; }

.divider { text-align: center; color: #94a3b8; font-size: 12px; margin: 4px 0; }
.manual-btn { background: #0f766e; }
.manual-btn:hover { background: #115e59; }
.err { color: #ef4444; font-size: 13px; min-height: 18px; margin: 0; text-align: center; }
</style>