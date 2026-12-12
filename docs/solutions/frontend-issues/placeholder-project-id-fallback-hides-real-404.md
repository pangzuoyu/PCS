---
module: pcs-frontend 项目作用域闸（src/pages/routeWrappers.tsx）
date: 2026-12-12
problem_type: frontend_issue
component: frontend / react
severity: high
symptoms:
  - "三个路由（`/sim/streams` · `/sim/streams/new` · `/psv/standard-profile`）用**占位** project id `00000000-0000-0000-0000-000000000001` 发请求"
  - "占位 id 在**测试里**也能命中 mock ⇒ ⇒ ⇒ **组件测试全绿** ⇒ ⇒ ⇒ 真后端下却是 **404**"
  - "页面 props 写 `projectId = PROJECT_ID`（默认值）⇒ ⇒ ⇒ **页面自己猜项目** ⇒ ⇒ ⇒ 没有作用域时也照样发请求"
root_cause: placeholder_fallback_makes_missing_scope_invisible
resolution_type: test_and_source_fix
framework_version: TypeScript 5.x / React 18 / antd 5.20 / zustand
related_components:
  - frontend
  - typescript
tags:
  - false-green
  - 404
  - project-scope
---

# 占位 project id 兜底 ⇒ ⇒ ⇒ **把「没有作用域」变成静默 404**

## 一、事实（批 A2 段二 · T7 落地前）

三个路由各自持有 `PROJECT_ID`（占位常量），页面 props 又写**默认值**：

```tsx
export function StreamListPage({ projectId = PROJECT_ID }: Props) { ... }
```

⇒ ⇒ ⇒ 三重问题叠在一起：

1. **路由层**不知道真实项目 id ⇒ ⇒ ⇒ 只能传占位；
2. **页面层**兜底 ⇒ ⇒ ⇒ 连「拿不到 id」这件事都被吞掉；
3. **测试**里占位 id 恰好能命中 mock handler ⇒ ⇒ ⇒ **断言全绿**。

⇒ ⇒ ⇒ 真后端：请求打到不存在的项目 ⇒ ⇒ ⇒ **404**（且用户看不出原因）。

## 二、根因

**「拿不到真 id」被默认值吞掉了。**

守恒律：**占位值只要能被 mock 命中，它在测试里就永远不会红。**
⇒ ⇒ ⇒ 真值必须从**唯一真相源**拿（这里是 `useProjectScope()`），
拿不到就**不发请求**，而不是**发一个假的**。

## 三、处置

### ① 路由层统一走闸门（形状照 `PipeLineListRoute`）

```tsx
function ProjectScopeGate({ testId, children }) {
  const { projectId, error: scopeError } = useProjectScope();
  if (scopeError) return <Alert type="warning" ... data-testid={`${testId}-scope-error`} />;
  if (!projectId) return <Alert type="info" ... data-testid={`${testId}-scope-loading`} />;
  return children(projectId);
}
```

⚠️ **没有「拿不到就发占位」这条分支** —— 这是修复的全部要害。

### ② 页面 props 改**必填**（同时改，去掉兜底）

```tsx
interface Props { projectId: string; }
export function StreamListPage({ projectId }: Props) { ... }
```

⚠️ **必须同批改**：只改路由不改 props ⇒ ⇒ ⇒ 页面里仍留着
`projectId = PROJECT_ID` 兜底 ⇒ ⇒ ⇒ **静默回退**。

### ③ 测试钉住「真 id」与「零请求」两条

- 有作用域 ⇒ 请求 URL 里**不含** `PLACEHOLDER_PROJECT_ID`
- 无作用域 ⇒ 出现 `*-scope-error` 且**一次请求都不发**

## 四、自证（**运行时插件 · 仓库零改动**）

在 vitest 配置里挂一个**内存变换**插件，把闸门交下去的 id 换成占位：

```ts
transform(code, id) {
  if (!id.includes('src/pages/routeWrappers.tsx')) return null;
  return { code: code.replace('return children(projectId);',
                             `return children('${PLACEHOLDER}');`), map: null };
}
```

⇒ ⇒ ⇒ 三条「真 id」断言**当场变红** ⇒ ⇒ ⇒ 证明这些断言**真的在管**
（而不是「反正绿的」）。

## 五、教训

> **占位值 = 假绿的温床**。任何「拿不到真值就用一个常量顶上」的地方，
> 都要问一句：**这个常量在测试里会不会命中 mock？**
> 会 ⇒ ⇒ ⇒ 这条路径在生产上就是 404，而测试**永远不会告诉你**。

## 六、延伸（批 A3-1 · T1-c · 2026-12-12）

上面处置的是**三个路由**；本批把**整个 `src/pages/`** 清零 ⇒ ⇒ ⇒
**12 个页面文件**（含 A2 段二遗留的 `routeWrappers.tsx` 3 处）。

⇒ ⇒ ⇒ 落地时暴露了**三条**新的坑：

### ① 拿不到作用域 ≠ 发占位 ⇒ ⇒ ⇒ 是「**零请求**」

页面自取数的写法统一成：

```tsx
const { projectId, workspaceId, error: scopeError } = useProjectScope();

useEffect(() => {
  if (!projectId) return;     // ⚠️ 拿不到 ⇒ **不发**（不是发占位）
  streamApi.listByProject(projectId).then(...);
}, [projectId]);                // ⚠️ 依赖是真值 ⇒ 换项目自动重取

if (scopeError || !projectId) {
  return <><PageHeader ... /><ScopeNotice error={scopeError} /></>;
}
```

⚠️ **依赖数组里放真值**（不是 `[]`）⇒ ⇒ ⇒ 换项目会重取。

### ② `workspace_id` **不得借 `project_id`**

旧写法 `project_id || PROJECT_ID` / `workspace_id || projId` 很常见 ⇒ ⇒ ⇒
**两个不同语义的 id 被绑在一起** ⇒ ⇒ ⇒ 请求体里的 `workspace_id`
其实是 project id ⇒ ⇒ ⇒ 后端 `resolve_workspace_project` 反查不到 ⇒ ⇒ ⇒ 404。

⇒ ⇒ ⇒ 本批改成 `??`（只取作用域真值）⇒ ⇒ ⇒ **缺作用域 ⇒ 硬阻断**（不发请求）。

### ③ 「切换即生效」= **提交时读**，不是 mount 时定格

```tsx
// ❌ mount 时定格
const [ws] = useState(() => scopeWorkspaceId);

// ✅ 提交时读当前值
const { workspaceId } = useProjectScope();
await api.import({ project_id: projectId, workspace_id: workspaceId });
```

⚠️ 页面在 **mount** 时把 workspace 抄进 `useState` ⇒ ⇒ ⇒ 顶栏切换后
**提交体还是旧 workspace** ⇒ ⇒ ⇒ 用户以为切换没生效。

⇒ ⇒ ⇒ 棘轮里必须有一条**「切换 ⇒ 下一次提交体的 `workspace_id` 跟着变」**
（`tests/pages/projectScopeRatchet.test.tsx`）⇒ ⇒ ⇒ 否则这条债**测不出来**。

### ④ 静态棘轮的**口径**

扫 `src/pages/**` 里**裸** `PROJECT_ID` 出现次数 = 0 ⇒ ⇒ ⇒ **必须排除**
`PLACEHOLDER_` / `MOCK_` / `VITE_` 前缀 ⇒ ⇒ ⇒ 否则 mock 自己的本地常量
（`src/mocks/seed/*.ts`）会**假红** ⇒ ⇒ ⇒ 棘轮第一次跑就被人注释掉 ⇒ ⇒ ⇒ 失效。
