/**
 * MainLayout 的通知接线测试（TODO-065 · P9A Z 收口实测发现）。
 *
 * ## 为什么有这条
 *
 * P9A 交付了真的 `GET /api/v1/notifications`，响应形状是
 * `{items: NotificationItemResponse[], unread_count: number}`（契约）。
 * 而 `MainLayout` 一直按**自己造的数组**消费它：
 *
 * ```ts
 * .then((j: Notification[]) => setNotifications(j))
 * ```
 *
 * `j` 是 `as Notification[]` 的**类型断言**，运行时**不做任何检查** ⇒
 * 真后端返回的对象被塞进 `useState<Notification[]>` ⇒
 * 下一行 `notifications.filter(...)` 抛 `TypeError` ⇒ **整个壳崩**
 * （MainLayout 是所有已登录页面的父级）。
 *
 * ⚠️ **dev 与浏览器 QA 全程看不见它** —— `main.tsx` 在 `import.meta.env.DEV`
 * 下恒挂 MSW，而 MSW 的 `/api/v1/notifications` handler 返回的是
 * `seedNotifications`（**前端自造形状的数组**）⇒ mock 把漂移**藏住了**。
 * ⇒ 生产构建（MSW 被 tree-shake 移除）才暴露。
 *
 * 本测试用 MSW node server 返**契约形状** ⇒ 就是生产的形状。
 *
 * ⚠️ **不 mock api 模块**：那会把这组测试变成「测 mock 的行为」。
 * 这里 mock 的是**服务端**，被测的是**我们怎么消费它的响应**。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

import MainLayout from '../../src/layouts/MainLayout';
import { useDegradation } from '../../src/store/degradation';
import { useAuth } from '../../src/store/auth';

/** 契约形状（`components['schemas']['NotificationListResponse']`）。 */
const CONTRACT_RESPONSE = {
  items: [
    {
      notification_id: '11111111-1111-1111-1111-111111111111',
      kind: 'SIGN_COMPLETED',
      title: 'Rev C 已签署',
      body: '校核 alice 已签署',
      detail: null,
      created_at: '2026-10-20T10:00:00+08:00',
      read_at: null,
    },
  ],
  unread_count: 1,
};

const server = setupServer(
  http.get('/api/v1/notifications', () => HttpResponse.json(CONTRACT_RESPONSE)),
  http.get('/api/v1/todos', () => HttpResponse.json({ items: [], total: 0 })),
  // ⚠️ `/health` 的 `realtime` —— 顶栏实时状态横幅的数据源（SPEC §6.23）。
  // **默认可变** ⇒ 各用例可改；`realtime=degraded` 时顶栏必须出现横幅。
  http.get('/api/v1/health', () =>
    HttpResponse.json({
      status: 'ok',
      database: 'up',
      realtime: healthState.realtime,
      realtime_reason: healthState.realtime_reason,
    }),
  ),
);

/** `/health` 的 realtime 状态（可变 ⇒ 各用例自己设）。 */
let healthState: { realtime: string; realtime_reason: string | null } = {
  realtime: 'ok',
  realtime_reason: null,
};

describe('MainLayout — 通知接线（TODO-065）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    vi.clearAllMocks();
    useDegradation.setState({ message: null });
  });

  it('后端返回契约形状时不得崩（红点取 unread_count，未读取 read_at）', async () => {
    // 崩的话这里就抛（React render error ⇒ 测试失败）。
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    // 契约形状下：未读数 = 1（来自 unread_count，不是前端数 items）。
    await waitFor(() => {
      expect(screen.getByTestId('notif-badge').textContent).toContain('1');
    });
  });
});


/**
 * 降级横幅（SPEC §6.21 P9A-LCK-004 · RF-6）。
 *
 * ⚠️ **横幅不阻断任何操作** —— 放行的是**体验**，拦住并发的是 DB 层的
 * `record_hash` 比对 ⇒ 降级时编辑**照常**可用。
 *
 * ⚠️ **文案取后端 message 原文** —— 「；本次编辑无冲突检测」这半句由后端按
 * **该表的保存路径是否已接上冲突检测**决定（ADR-0048 §⑤）
 * ⇒ 前端**不得**自行拼接、不得降级成一句全局提示。
 */
describe('MainLayout — 降级横幅（RF-6）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
  });

  it('degraded ⇒ 顶栏出现横幅，且文案**原样**取后端 message', async () => {
    // ⚠️ **走 `setMessage`**（生产代码用的正是它）—— 直接 `setState` 会
    // 把「setMessage 是空函数」那个 bug 彻底掩盖（浏览器 QA 实测踩过）。
    useDegradation.getState().setMessage(
      '锁服务不可用，保存时可能冲突；本次编辑无冲突检测',
    );
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('degradation-banner')).toBeTruthy());
    expect(screen.getByTestId('degradation-banner').textContent).toContain(
      '本次编辑无冲突检测',
    );
    // ⚠️ **不阻断**：壳照常渲染（通知铃铛仍在）
    expect(screen.getByTestId('notif-badge')).toBeTruthy();
  });

  it('无降级 ⇒ **不渲染**横幅（不是渲染一句自造全局提示）', async () => {
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.queryByTestId('degradation-banner')).toBeNull();
  });
});

/**
 * 实时状态横幅（SPEC §6.23 · 最终评审 Important ④）。
 *
 * ## 为什么这条测试存在
 *
 * `RealtimeStatusBanner` 组件**写好了、有测试**，却**没有任何宿主**渲染它
 * ⇒ §6.23 实际上**没交付**（组件只活在测试里 —— 本仓最怕的「假绿」形状）。
 *
 * ⇒ 顶栏（`MainLayout`）必须读 `/health` 的 `realtime` / `realtime_reason`
 * 并在 degraded 时渲染横幅。
 */
describe('MainLayout —— 实时状态横幅（SPEC §6.23）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    healthState = { realtime: 'ok', realtime_reason: null };
  });

  it('realtime=degraded ⇒ 顶栏出现横幅，且说「仍可收到通知」（不得说「已关闭」）', async () => {
    healthState = { realtime: 'degraded', realtime_reason: 'redis_unavailable' };
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByTestId('realtime-status-banner')).toBeTruthy());
    const text = screen.getByTestId('realtime-status-banner').textContent ?? '';
    expect(text).toContain('仍可收到通知');
    expect(text).not.toContain('已关闭');
    // ⚠️ `realtime_reason` 走**枚举映射** ⇒ 不得把原始英文码当文案
    expect(text).not.toContain('redis_unavailable');
  });

  it('realtime=ok ⇒ **不渲染**横幅', async () => {
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.queryByTestId('realtime-status-banner')).toBeNull();
  });
});


/**
 * 「管理」菜单组（P9B-2 · T7 · SPEC §7.20 · R-8）。
 *
 * ⚠️ **按角色隐藏**（SPEC §5.1「菜单项隐藏」）：「用户管理」对应的三个端点
 * （`/admin/users`、`/admin/users/{id}/disable`、`/admin/users/sync`）都限
 * SYSTEM_ADMIN ⇒ 普通用户**看不到入口**（而不是点进去吃 403）。
 *
 * ⚠️ 组名从「审计」改成「**管理**」—— 「用户管理」是 ADMIN 项 ⇒ 与审计日志同组。
 */
describe('MainLayout —— 「管理」菜单组（P9B-2 · T7）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
  });

  it('SYSTEM_ADMIN ⇒ 「用户管理」**出现**，且组名为「管理」', async () => {
    useAuth.setState({ role: 'SYSTEM_ADMIN', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.getByText('用户管理')).toBeTruthy();
    // ⚠️ 「建项目」也限 SYSTEM_ADMIN（后端 `POST /projects` 同口径）
    expect(screen.getByText('建项目')).toBeTruthy();
    expect(screen.getByText('审计日志')).toBeTruthy();
    expect(screen.getByText('管理')).toBeTruthy();
    // ⚠️ 批 F（TODO-314）：项目模板治理页**全端点限 SYSTEM_ADMIN** ⇒ 同口径隐藏
    expect(screen.getByText('项目模板')).toBeTruthy();
  });

  it('⚠️ 非 SYSTEM_ADMIN ⇒ 「用户管理」**不出现**（入口隐藏，不是进去吃 403）', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.queryByText('用户管理')).toBeNull();
    // ⚠️ 「建项目」同样**不出现**（建项目 = 管理动作）
    expect(screen.queryByText('建项目')).toBeNull();
    // ⚠️ 审计日志**对所有角色可见**（tab 内部再按角色禁用）
    expect(screen.getByText('审计日志')).toBeTruthy();
    // ⚠️ 「项目模板」治理页同口径 ⇒ 非 SYSTEM_ADMIN **看不到入口**
    expect(screen.queryByText('项目模板')).toBeNull();
  });
});

/**
 * 「设备表发布」菜单项（批 3 · `TODO-312` · B3-1）。
 *
 * ⚠️ **按角色隐藏**（同 SPEC §5.1 的口径）：发布端点的闸是
 * 「全局角色 **或** 项目内角色」⇒ ⇒ ⇒ 菜单**按同一口径**隐藏
 * ⇒ ⇒ ⇒ 无权的人**看不到入口**（而不是点进去吃 403）。
 */
describe('MainLayout —— 「设备表发布」菜单项（批 3 · TODO-312）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
  });

  it('有发布权的全局角色（DESIGNER）⇒ 菜单里**出现**「设备表发布」', async () => {
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.getByText('设备表发布')).toBeTruthy();
  });

  it('⚠️ 无发布权的全局角色（VIEWER）⇒ **不出现**（入口隐藏，不是进去吃 403）', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.queryByText('设备表发布')).toBeNull();
  });
});

/**
 * 顶栏 **AI 占位**（P10-A · Task T13 · UI-SPEC §顶栏）。
 *
 * ⚠️ **UI-SPEC 是前端 UI 的唯一编码依据**（项目 CLAUDE.md）⇒ UI-SPEC §顶栏
 * 写的是「顶栏 `[AI]` · 打开 AI 助手抽屉（**P10 预留，先禁用并提示**）」
 * ⇒ 本批只做**禁用按钮 + 提示**，**不做抽屉**
 * （SPEC §3.1.1 写的是「右下角悬浮图标 + 对话面板」⇒ 与 UI-SPEC 冲突
 * ⇒ 按 CLAUDE.md「以 UI-SPEC 为准并登记 SPEC 修订」处置）。
 *
 * ⚠️ **禁用是硬要求** —— AI 还没上线（端点一律 501）⇒ 一个能点的按钮
 * 只会让人点出「AI功能即将上线」的 501。
 */
describe('MainLayout —— 顶栏 AI 占位（P10-A · UI-SPEC §顶栏）', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
    useAuth.setState({ role: 'DESIGNER', accessToken: 'test-token' });
  });

  it('顶栏有 AI 按钮，但**禁用**并说明「预留」', async () => {
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    const btn = screen.getByTestId('ai-placeholder');
    expect(btn).toBeTruthy();
    // ⚠️ **禁用**（AI 未上线 ⇒ 点了只会拿到 501）
    expect((btn as HTMLButtonElement).disabled).toBe(true);
    expect(btn.textContent).toContain('AI');
    // ⚠️ **说明了「预留」**（用户不该猜为什么点不动）
    expect(btn.getAttribute('aria-label')).toContain('预留');
  });
});

/**
 * 非设计角色（如 CHECKER）的菜单隐藏（SPEC §3.3 / §5.1「菜单项隐藏」）。
 *
 * ⚠️ 物流/记录读端点放行 CHECKER ⇒ CHECKER 可见「物流一览」「BEDD 文档」
 * 「结果记录」「计算待审核」（只读），但导入向导/计算/配置/PMS 仍限
 * DESIGNER / PROCESS_CONTROLLER / SYSTEM_ADMIN。
 */
describe('MainLayout —— 非设计角色菜单隐藏', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
  });

  it('CHECKER ⇒ 可读物流/BEDD/结果/计算待审核，隐藏导入/计算/配置/PMS入口', async () => {
    useAuth.setState({ role: 'CHECKER', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    // 可读入口保留（物流只读 + 交付物 + 记录只读 + 待审核队列）
    expect(screen.getByText('物流一览')).toBeTruthy();
    expect(screen.getByText('签署进度')).toBeTruthy();
    expect(screen.getByText('签署矩阵')).toBeTruthy();
    expect(screen.getByText('报表定义')).toBeTruthy();
    expect(screen.getByText('BEDD 文档')).toBeTruthy();
    expect(screen.getByText('冷却塔结果')).toBeTruthy();
    expect(screen.getByText('计算待审核')).toBeTruthy();
    // 无权模块入口隐藏
    expect(screen.queryByText('导入向导')).toBeNull();
    expect(screen.queryByText('设备台账')).toBeNull();
    expect(screen.queryByText('闪蒸')).toBeNull();
    expect(screen.queryByText('设备一览')).toBeNull();
    expect(screen.queryByText('PMS 规格')).toBeNull();
    // 成本估算不支持审批流 ⇒ 仍只给设计角色
    expect(screen.queryByText('成本估算结果')).toBeNull();
    // CHECKER 不在报表审核角色中 ⇒ 不显示「待我审核」
    expect(screen.queryByText('待我审核')).toBeNull();
  });

  it.each(['REVIEWER', 'APPROVER'])(
    '%s ⇒ 可见物流一览（待审批物流入口）',
    async (role) => {
      useAuth.setState({ role, accessToken: 'test-token' });
      render(
        <MemoryRouter>
          <MainLayout />
        </MemoryRouter>,
      );

      await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
      expect(screen.getByText('物流一览')).toBeTruthy();
      expect(screen.getByText('BEDD 文档')).toBeTruthy();
      expect(screen.getByText('冷却塔结果')).toBeTruthy();
      expect(screen.getByText('计算待审核')).toBeTruthy();
      expect(screen.queryByText('导入向导')).toBeNull();
      expect(screen.queryByText('成本估算结果')).toBeNull();
    },
  );

  it('VIEWER ⇒ 无设计/交付物权限时对应分组整体隐藏', async () => {
    useAuth.setState({ role: 'VIEWER', accessToken: 'test-token' });
    render(
      <MemoryRouter>
        <MainLayout />
      </MemoryRouter>,
    );

    await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
    expect(screen.queryByText('物流一览')).toBeNull();
    expect(screen.queryByText('签署进度')).toBeNull();
    expect(screen.queryByText('设备台账')).toBeNull();
  });
});

describe('MainLayout —— 「待我审核」按审核角色显示', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'bypass' }));
  afterAll(() => server.close());
  beforeEach(() => {
    useDegradation.setState({ message: null });
  });

  it.each(['REVIEWER', 'APPROVER', 'SYSTEM_ADMIN'])(
    '%s ⇒ 显示「待我审核」',
    async (role) => {
      useAuth.setState({ role, accessToken: 'test-token' });
      render(
        <MemoryRouter>
          <MainLayout />
        </MemoryRouter>,
      );

      await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
      expect(screen.getByText('待我审核')).toBeTruthy();
      expect(screen.getByText('计算待审核')).toBeTruthy();
    },
  );

  it.each(['DESIGNER', 'PROCESS_CONTROLLER', 'CHECKER', 'VIEWER'])(
    '%s ⇒ 隐藏「待我审核」',
    async (role) => {
      useAuth.setState({ role, accessToken: 'test-token' });
      render(
        <MemoryRouter>
          <MainLayout />
        </MemoryRouter>,
      );

      await waitFor(() => expect(screen.getByTestId('notif-badge')).toBeTruthy());
      expect(screen.queryByText('待我审核')).toBeNull();
      if (role === 'CHECKER') {
        expect(screen.getByText('计算待审核')).toBeTruthy();
      } else {
        expect(screen.queryByText('计算待审核')).toBeNull();
      }
    },
  );
});
