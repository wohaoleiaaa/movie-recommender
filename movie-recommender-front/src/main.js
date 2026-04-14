import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'
import './styles/utilities.css'

const debounce = (fn, delay) => {
  let timer = null
  return (...args) => {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => fn(...args), delay)
  }
}

const NativeResizeObserver = window.ResizeObserver
window.ResizeObserver = class ResizeObserver extends NativeResizeObserver {
  constructor(callback) {
    super(debounce(callback, 30))
  }
}

const app = createApp(App)
app.use(ElementPlus)
app.use(router)
app.mount('#app')
