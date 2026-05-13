// 文件说明：前端入口文件：创建 Vue 应用并注册路由与全局插件。

import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'
import './styles/utilities.css'

// 函数说明：处理「debounce」相关逻辑。
const debounce = (fn, delay) => {
  let timer = null
  return (...args) => {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => fn(...args), delay)
  }
}

const NativeResizeObserver = window.ResizeObserver
if (NativeResizeObserver) {
  window.ResizeObserver = class ResizeObserver extends NativeResizeObserver {
    constructor(callback) {
      super(debounce(callback, 30))
    }
  }
}

// 函数说明：处理「mountFatalOverlay」相关逻辑。
const mountFatalOverlay = (title, detail) => {
  const id = '__fatal_overlay__'
  if (document.getElementById(id)) return

  const el = document.createElement('div')
  el.id = id
  el.style.cssText = [
    'position: fixed',
    'inset: 0',
    'z-index: 99999',
    'padding: 24px',
    'background: rgba(19, 24, 33, 0.92)',
    'color: #fff',
    'font-family: monospace',
    'white-space: pre-wrap',
    'overflow: auto'
  ].join(';')
  el.textContent = `${title}\n\n${detail || ''}`
  document.body.appendChild(el)
}

const app = createApp(App)
app.use(ElementPlus)
app.use(router)

app.config.errorHandler = (err, instance, info) => {
  console.error('Vue runtime error:', err, info, instance)
  mountFatalOverlay('前端运行时错误（Vue）', `${info || ''}\n${err?.stack || err?.message || err}`)
}

window.addEventListener('error', event => {
  console.error('Window error:', event.error || event.message)
  mountFatalOverlay('前端运行时错误（Window）', event.error?.stack || event.message || '')
})

window.addEventListener('unhandledrejection', event => {
  console.error('Unhandled promise rejection:', event.reason)
  mountFatalOverlay('前端运行时错误（Promise）', event.reason?.stack || event.reason?.message || String(event.reason || ''))
})

app.mount('#app')
