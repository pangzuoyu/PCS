import React from 'react';
import ReactDOM from 'react-dom/client';
import { App as AntdApp, ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { antdTheme } from './styles/theme';
import App from './App';
import { isMockMode } from './mocks/mode';
import './styles/tokens.css';

// Dev 环境挂载 MSW worker；prod 构建时本 if 块被 tree-shake 移除
//
// ⚠️ `VITE_ENABLE_MOCK=false` ⇒ **不挂 MSW** ⇒ 请求打到真后端
// （真后端 E2E 用；vite proxy 已把 /api 代理到 `VITE_API_PROXY_TARGET`）。
async function bootstrap() {
  if (isMockMode()) {
    const { worker } = await import('./mocks/browser');
    await worker.start({
      onUnhandledRequest: 'bypass',
      serviceWorker: { url: '/mockServiceWorker.js' },
    });
  }
  ReactDOM.createRoot(document.getElementById('root')!).render(
    <React.StrictMode>
      <ConfigProvider locale={zhCN} theme={antdTheme}>
        <AntdApp>
          <App />
        </AntdApp>
      </ConfigProvider>
    </React.StrictMode>,
  );
}

bootstrap();