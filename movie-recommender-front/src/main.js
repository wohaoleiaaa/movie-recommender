// 屏蔽 ResizeObserver 死循环警告（永久解决弹窗）
const debounce = (fn, delay) => {
  let timer = null;
  return (...args) => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
};
const _resizeObserver = window.ResizeObserver;
window.ResizeObserver = class ResizeObserver extends _resizeObserver {
  constructor(callback) {
    super(debounce(callback, 30));
  }
};

// main.js
import { createApp } from 'vue'
import App from './App.vue'
// 引入Element Plus UI组件库
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
// 引入路由配置
import router from './router'

const app = createApp(App)
// 安装插件
app.use(ElementPlus)
app.use(router)
// 挂载应用
app.mount('#app')