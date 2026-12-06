/**
 * **mock 通道**的判定（一处真相源）。
 *
 * ## 为什么抽出来
 *
 * `src/main.tsx` 决定「要不要挂 MSW」，而「要不要**恢复** mock 会话」是
 * **同一个判据** ⇒ ⇒ ⇒ 两处各写一遍 ⇒ ⇒ ⇒ 迟早分叉
 * （真后端通道误恢复 ⇒ 把 mock 用户塞进真后端 ⇒ **越权**）。
 *
 * ⚠️ `VITE_ENABLE_MOCK=false` ⇒ **不挂 MSW** ⇒ 请求打到**真后端**
 * （`npm run e2e:real` / `playwright.config.ts` 的 `real-backend` 项目）
 * ⇒ ⇒ ⇒ 那时**绝不能**恢复 mock 会话。
 */
export function isMockMode(): boolean {
  return import.meta.env.DEV && import.meta.env.VITE_ENABLE_MOCK !== 'false';
}
