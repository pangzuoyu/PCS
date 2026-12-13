/**
 * 前端常量统一来源（P5 frontend 收口 checklist 收口项 #1）。
 *
 * 替换前：
 * - DEV_BEARER 硬编码 3 处：`routeWrappers.tsx:75`、`MainLayout.tsx:82`、`AssetListPage.tsx:174`
 *
 * ⚠️ **本文件曾导出 `PROJECT_ID` / `PLACEHOLDER_PROJECT_ID`**（占位项目 id）
 * ⇒ ⇒ ⇒ 二者**零消费者**（`src/pages` 已清零 ⇒ ⇒ ⇒ 真项目 id 走
 * `useProjectScope()` ⇒ ⇒ ⇒ 提示走 `import.meta.env.VITE_PROJECT_ID`）
 * ⇒ ⇒ ⇒ **TODO-167 删掉** ⇒ ⇒ ⇒ 理由：留着 ⇒ ⇒ ⇒ 下一个人会 import 它 ⇒
 * ⇒ ⇒ ⇒ 拿它当**真项目 id** ⇒ ⇒ ⇒ 仪表盘两条 404 ⇒ ⇒ ⇒ **零消费者的常量
 * 是纯陷阱** ⇒ ⇒ ⇒ mock 侧要 id ⇒ ⇒ ⇒ 用 `src/mocks/seed/ids.ts` 的
 * `MOCK_PROJECT_ID`（名字说清它是 mock 世界的）。
 *
 * vite env vars 通过 `.env.development` / `.env.production` 注入；
 * 未注入时回退到既有默认值（保证 dev / prod 都能跑）。
 */

export const DEV_BEARER: string = `Bearer ${
  import.meta.env.VITE_DEV_TOKEN ?? 'mock-jwt-token'
}`;