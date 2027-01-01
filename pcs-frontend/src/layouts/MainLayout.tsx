import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Layout, Menu, Space, Tooltip, Typography } from 'antd';
import { BellOutlined } from '@ant-design/icons';
import type { MenuProps } from 'antd';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/auth';
import { NotificationCenter } from '../components/common/NotificationCenter';
import {
  notificationsApi,
  type NotificationItem,
} from '../api/notifications';
import { todosApi, type TodoItem } from '../api/todos';
import { healthApi } from '../api/health';
import { RealtimeStatusBanner } from '../components/common/RealtimeStatusBanner';
import { ProjectSelector } from '../components/common/ProjectSelector';
import { useDegradation } from '../store/degradation';
import { useProjectScopeStore } from '../store/projectScope';
import { canPublish } from '../constants/equipPublish';

const { Header, Content, Sider } = Layout;

type MenuItem = Required<MenuProps>['items'][number];

function group(label: string, key: string, children: MenuItem[]): MenuItem {
  return { type: 'group', label, key, children };
}

/** 设计/计算模块的后端 ACL 白名单（各计算 / 配置端点同口径）。 */
const DESIGN_ROLES: readonly string[] = ['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'];

/** 可读物流的角色（与后端 `streams` 读端点 ACL 同口径；CHECKER 可读不可写）。 */
const STREAM_READ_ROLES: readonly string[] = [
  'DESIGNER',
  'PROCESS_CONTROLLER',
  'CHECKER',
  'REVIEWER',
  'APPROVER',
  'SYSTEM_ADMIN',
];

/** 可读记录/结果的角色（与后端 `_guard.RECORD_READ_ROLES` 同口径）。 */
const RECORD_READ_ROLES: readonly string[] = [
  'DESIGNER',
  'PROCESS_CONTROLLER',
  'CHECKER',
  'REVIEWER',
  'APPROVER',
  'SYSTEM_ADMIN',
];

/** 可查看计算待审核队列的角色（与 `GET /records/pending-approvals` 同口径）。 */
const APPROVAL_QUEUE_ROLES: readonly string[] = [
  'CHECKER',
  'REVIEWER',
  'APPROVER',
  'SYSTEM_ADMIN',
];

/** 可查看报表待审队列的角色（与后端 `REVIEW_ROLES` 同口径）。 */
const REVIEW_ROLES: readonly string[] = ['REVIEWER', 'APPROVER', 'SYSTEM_ADMIN'];

/** 可读交付物/签署矩阵的角色（与后端 `deliverables._READ_ROLES` 同口径）。 */
const DELIVERABLE_READ_ROLES: readonly string[] = [
  'DESIGNER',
  'PROCESS_CONTROLLER',
  'REVIEWER',
  'APPROVER',
  'CHECKER',
  'SYSTEM_ADMIN',
];

/**
 * 菜单项 —— **按角色**生成（SPEC §5.1「菜单项隐藏」）。
 *
 * ⚠️ 各模块的入口与后端 `require_roles` 同口径：无权限的人**看不到入口**
 * （而不是点进去吃 403）—— 例如 CHECKER 可读物流但不能设计/计算，
 * 就只能看到物流一览、交付物等可读入口。
 *
 * @param role 当前全局角色（`useAuth` 的 `role`）。
 * @param canPublishList 有没有设备表发布权（**全局角色 或 项目内角色** · B3-1）。
 */
function buildMenuItems(role: string | null, canPublishList: boolean): MenuItem[] {
  const isSystemAdmin = role === 'SYSTEM_ADMIN';
  const canDesign = role !== null && DESIGN_ROLES.includes(role);
  const canReadStreams = role !== null && STREAM_READ_ROLES.includes(role);
  const canReadRecords = role !== null && RECORD_READ_ROLES.includes(role);
  const canApproveQueue = role !== null && APPROVAL_QUEUE_ROLES.includes(role);
  const canReview = role !== null && REVIEW_ROLES.includes(role);
  const canReadDeliverables = role !== null && DELIVERABLE_READ_ROLES.includes(role);
  return [
  { key: '/', label: '仪表盘' },
  ...(canDesign
    ? [
        group('基础配置', 'config', [
          { key: '/config/asset-list', label: '设备一览' },
          { key: '/config/approval-panel', label: '审批面板' },
          { key: '/config/formula-editor', label: '公式编辑器' },
          { key: '/config/template-file', label: '模板文件' },
          { key: '/config/coefficient-editor', label: '系数表编辑器' },
          // ⚠️ 「项目模板」治理页（裁决实施批 F · TODO-314）—— 6 个端点
          //    （列全量 + 建 + 4 个动作）**全限 SYSTEM_ADMIN**（裁决 E3）
          //    ⇒ ⇒ ⇒ 普通用户**看不到入口**（而不是点进去吃 403）。
          //    ⚠️ SPEC §5.1 导航组「配置 (CONFIG)」列的就是「项目模板」。
          ...(isSystemAdmin ? [{ key: '/config/project-templates', label: '项目模板' }] : []),
        ]),
      ]
    : []),
  ...(canReadStreams
    ? [
        group('物流', 'sim', [
          { key: '/sim/streams', label: '物流一览' },
          ...(canDesign ? [{ key: '/sim/import', label: '导入向导' }] : []),
        ]),
      ]
    : []),
  ...(canApproveQueue
    ? [group('审批', 'approval', [{ key: '/records/pending', label: '计算待审核' }])]
    : []),
  // ⚠️ **「设备台账」与「设备一览」是两件事**（P10-C · T3 · TODO-157）：
  //    「设备一览」= 配置资产（ConfigAsset：公式/模板/系数表）
  //    「设备台账」= 设备主数据（EquipmentList：各模块同步过来的设备）
  //    ⚠️ 发布权可能来自项目内角色（如全局 VIEWER + 项目 PROJECT_LEAD）
  //    ⇒ 此时即使没有设计角色，也要保留发布入口。
  ...(canDesign || canPublishList
    ? [
        group('设备台账', 'equip', [
          ...(canDesign ? [{ key: '/equipment-list', label: '设备台账' }] : []),
          // ⚠️ **设备表发布向导**（批 3 · TODO-312）—— 发布端点的闸是
          //    「全局角色 **或** 项目内角色」⇒ ⇒ ⇒ 菜单**按同一口径**隐藏
          //    ⇒ ⇒ ⇒ 无权的人**看不到入口**（不是点进去吃 403）。
          ...(canPublishList ? [{ key: '/equipment-list/publish', label: '设备表发布' }] : []),
        ]),
      ]
    : []),
  ...(canDesign
    ? [
        group('管道等级', 'pipe-class', [
          { key: '/pipe-class', label: '等级一览' },
          { key: '/pipe-class/symbols', label: '管道编号及物流代码' },
          { key: '/pipe-class/code-format', label: '代码格式设计器' },
          { key: '/pipe-class/company-templates', label: '公司级管号模板' },
        ]),
        group('设备编号', 'equipment-code', [
          { key: '/equipment-code/code-format', label: '设备编号模板' },
          { key: '/equipment-code/company-templates', label: '公司级设备模板' },
        ]),
        group('物性', 'common', [
          { key: '/common/properties', label: '物性查询' },
          { key: '/common/stress', label: '许用应力' },
          { key: '/common/toxicity', label: '毒性爆炸' },
          { key: '/common/heating-value', label: '气体热值' },
          { key: '/petroleum', label: '石油馏分物性' },
        ]),
        group('工艺计算', 'calc', [
          { key: '/flash', label: '闪蒸' },
          { key: '/pipe', label: '管道计算' },
          { key: '/pipe/line-list', label: '管道一览表' },
          { key: '/pipe-net', label: '管网拓扑' },
          { key: '/pipe-net/surge-pressure', label: '浪涌压力' },
          { key: '/pump', label: '泵计算' },
          { key: '/vessel', label: '容器计算' },
          { key: '/sep-equip', label: '分离设备' },
          { key: '/sep-equip/three-phase-separator', label: '三相分离器' },
          { key: '/restriction', label: '限流装置' },
          { key: '/psv', label: '安全阀' },
          { key: '/psv/breathing-valve', label: '呼吸阀选型' },
          { key: '/psv/as1210-overpressure', label: 'AS1210 超压' },
          { key: '/heat', label: '换热器' },
          { key: '/cv', label: '控制阀' },
          { key: '/cv/as-2360', label: 'AS2360 控制阀' },
          { key: '/psychro/saturation-water-content', label: '饱和水含量' },
          // 批 R · TODO-270：冷却塔 Merkel 冷却数（独立新页面）
          { key: '/cool-tower/merkel', label: '冷却塔冷却数' },
          { key: '/cool-tower/tower-curve', label: '冷却塔特性曲线' },
          // 计算模块补齐：火炬系统 / 过滤 / 明渠 / 成本估算
          { key: '/flare', label: '火炬系统' },
          { key: '/filtration', label: '过滤计算' },
          { key: '/open-channel', label: '明渠计算' },
          { key: '/cost-est', label: '成本估算' },
          { key: '/cost-est/aace-class4', label: 'AACE Class 4 投资估算' },
        ]),
        group('公用工程', 'util', [
          { key: '/util/cooling-water', label: '冷却水子表' },
          { key: '/util/energy-summary', label: '综合能耗聚合' },
        ]),
      ]
    : []),
  group('运维', 'ops', [
    // P10-C · T1b：系统状态（**只读** · 不含敏感值）
    { key: '/status', label: '系统状态' },
  ]),
  group('报表', 'report', [
    { key: '/report/definitions', label: '报表定义' },
    // P10-I · T1：「待我审核」（审核者视角）—— 仅审核角色可见
    // （后端 `REVIEW_ROLES = REVIEWER / APPROVER / SYSTEM_ADMIN`）。
    ...(canReview ? [{ key: '/report/review', label: '待我审核' }] : []),
    { key: '/report/styles', label: '报表样式' },
  ]),
  ...(canReadRecords
    ? [
        group('结果记录', 'results', [
          { key: '/results/cool-tower', label: '冷却塔结果' },
          { key: '/results/filtration', label: '过滤结果' },
          { key: '/results/flare', label: '火炬系统结果' },
          { key: '/results/open-channel', label: '明渠结果' },
          { key: '/results/psychro', label: '湿空气结果' },
          ...(canDesign ? [{ key: '/results/cost-est', label: '成本估算结果' }] : []),
        ]),
      ]
    : []),
  ...(canReadDeliverables
    ? [
        group('交付物', 'deliverables', [
          { key: '/deliverables/progress', label: '签署进度' },
          { key: '/deliverables/signature-matrices', label: '签署矩阵' },
        ]),
      ]
    : []),
  // ⚠️ 组名从「审计」改成「**管理**」（R-8 · SPEC §7.20 的 ADMIN 项）——
  //    「用户管理」是 ADMIN 项 ⇒ 与审计日志同组。
  group('管理', 'admin', [
    // ⚠️ 「用户管理」**按角色显示**（SPEC §5.1「菜单项隐藏」）⇒
    //    SYSTEM_ADMIN 才能看见（三个端点都限 SYSTEM_ADMIN）。
    ...(isSystemAdmin
      ? [
          { key: '/admin/users', label: '用户管理' },
          // ⚠️ 「建项目」也限 SYSTEM_ADMIN（后端 `POST /projects` 同口径）
          { key: '/admin/projects', label: '建项目' },
          // ⚠️ 「系统参数」限 SYSTEM_ADMIN（后端 GET/PUT 都限 SYSTEM_ADMIN）
          { key: '/admin/system-settings', label: '系统参数' },
          // ⚠️ 「项目向导」也限 SYSTEM_ADMIN（2026-11-25 人裁）——
          //    向导第 1 步 `POST /projects`、第 2 步 `grant`、第 3 步
          //    `apply-template` **全是 SYSTEM_ADMIN 闸** ⇒ ⇒ ⇒ ⇒ 非管理员
          //    进去只会撞 403 ⇒ ⇒ ⇒ ⇒ 那就是「进去才发现没权限」。
          //    ⇒ ⇒ ⇒ ⇒ 挪进 admin 组 ⇒ ⇒ ⇒ **非管理员根本看不到入口**。
          { key: '/wizard', label: '项目向导' },
        ]
      : []),
    { key: '/audit/logs', label: '审计日志' },
  ]),
  ...(canReadRecords
    ? [
        group('项目文档', 'docs', [
          ...(canDesign ? [{ key: '/pms', label: 'PMS 规格' }] : []),
          { key: '/bedd', label: 'BEDD 文档' },
          // ⚠️ 「项目向导」**已挪进 admin 组**（2026-11-25 人裁）⇒ ⇒ ⇒
          //   向导第 1/2/3 步全是 SYSTEM_ADMIN 闸 ⇒ ⇒ ⇒ ⇒ 非管理员看不到入口。
        ]),
      ]
    : []),
  ];
}

/** 在菜单项里找 path 命中的条目（含父 group）。找不到返回 []。 */
function findSelectedKeys(menuItems: MenuItem[], pathname: string): string[] {
  for (const item of menuItems) {
    if (item && 'children' in item && item.children) {
      for (const c of item.children) {
        if (c && 'key' in c && c.key === pathname) {
          return [String(item.key), pathname];
        }
      }
    }
  }
  return [pathname];
}

export default function MainLayout() {
  const username = useAuth((s) => s.username);
  const role = useAuth((s) => s.role);
  const clear = useAuth((s) => s.clearSession);
  const resetProjectScope = useProjectScopeStore((s) => s.reset);
  // ⚠️ **发布权**（B3-1）= 全局角色 **或** **项目内**角色 ⇒ ⇒ ⇒ 菜单要读
  //    **当前项目**的那条授权（`user_projects.role_in_project`）。
  const scopeProjects = useProjectScopeStore((s) => s.projects);
  const currentProjectId = useProjectScopeStore((s) => s.currentProjectId);
  const roleInProject =
    scopeProjects.find((p) => p.projectId === currentProjectId)?.roleInProject ?? null;
  const nav = useNavigate();
  const location = useLocation();
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [todos, setTodos] = useState<TodoItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  // ⚠️ 降级横幅的文案取**后端 message 原文**（前端不拼接、不自造）。
  const degradationMessage = useDegradation((s) => s.message);
  // ⚠️ **实时推送状态**（SPEC §6.23）—— 数据源是 `GET /health` 的
  // `realtime` / `realtime_reason`。
  // ⚠️ 这条横幅必须有**宿主** ⇒ 组件只活在测试里 = 功能没交付
  // （最终评审 Important ④）⇒ 挂在顶栏，与降级横幅并列。
  const [realtime, setRealtime] = useState<{
    status: 'ok' | 'degraded';
    reason: string | null;
  }>({ status: 'ok', reason: null });

  useEffect(() => {
    // ⚠️ `/health` **始终 200**（后端约定）⇒ 只在**请求本身失败**时保持
    // 「ok」（不显示横幅）—— 拿不到状态**不等于**降级。
    let cancelled = false;
    const load = (): void => {
      void healthApi
        .get()
        .then((h) => {
          if (cancelled) return;
          setRealtime({
            status: h.realtime === 'degraded' ? 'degraded' : 'ok',
            reason: h.realtime_reason ?? null,
          });
        })
        .catch(() => {
          // offline / 未登录 ⇒ 不显示横幅（不是「已关闭」）
        });
    };
    load();
    const timer = setInterval(load, 60_000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    // ⚠️ **走 axios 实例**（`api`）而不是裸 `fetch`：
    // ① 实例带 token 拦截器 + 401 清会话；② 响应形状**逐字取契约**
    // （`{items, unread_count}`）—— 原来的裸 fetch 把响应**当数组**用
    // （`as Notification[]` 是类型断言，运行时零检查）⇒ 生产构建下
    // `notifications.filter` 抛 TypeError ⇒ **整个壳崩**（TODO-065）。
    void notificationsApi
      .list()
      .then((res) => {
        setNotifications(res.items);
        setUnreadCount(res.unread_count);
      })
      .catch(() => {/* offline */});
    // 待办**实时计算**（不落库）⇒ 每次挂载现拉，不缓存。
    void todosApi
      .list()
      .then((res) => setTodos(res.items))
      .catch(() => {/* offline */});
  }, []);

  const menuItems = buildMenuItems(role, canPublish(role, roleInProject));
  const selectedKeys = findSelectedKeys(menuItems, location.pathname);
  const openKeys = selectedKeys.length > 1 ? [selectedKeys[0]] : [];

  function onLogout() {
    clear();
    // ⚠️ **项目作用域也要清**（P10-H · T1）—— 否则**下一个登录的人**
    // 会继承上一个身份选的项目（store 是模块级的，跨登出还在）⇒ ⇒
    // 那是**跨身份的数据越界**。
    resetProjectScope();
    nav('/login');
  }

  return (
    <Layout style={{ height: '100vh', overflow: 'hidden' }}>
      <Header style={{ display: 'flex', alignItems: 'center', gap: 16, flexShrink: 0 }}>
        <Typography.Title level={4} style={{ color: '#fff', margin: 0 }}>
          PCS
        </Typography.Title>
        <div style={{ flex: 1 }} />
        {/* ⚠️ **项目切换**（SPEC §3.2 TopBar「项目切换：下拉，显示最近项目 + 搜索」）
            · P10-H · T1 · TODO-194）—— 全局项目作用域 ⇒ 换项目 = 换全局上下文。 */}
        <ProjectSelector />
        <Space>
          <Badge count={unreadCount} size="small" data-testid="notif-badge">
            <Button
              type="text"
              icon={<BellOutlined style={{ color: '#fff', fontSize: 18 }} />}
              data-testid="notif-bell"
              onClick={() => setNotifOpen(true)}
            />
          </Badge>
          <Typography.Text style={{ color: '#fff' }}>
            {username} ({role})
          </Typography.Text>
          {/* ⚠️ **AI 占位**（P10-A · UI-SPEC §顶栏「[AI] · 打开 AI 助手抽屉
              （P10 预留，先禁用并提示）」）⇒ 只做**禁用按钮 + 提示**，
              **不做抽屉**（抽屉是后续批次的事）。
              ⚠️ **禁用是硬要求** —— AI 端点现在一律 501 ⇒ 能点的按钮只会
              让人点出「AI功能即将上线」。
              ⚠️ Tooltip 包一层 `<span>`：antd 的 disabled 按钮不派发鼠标
              事件 ⇒ 不包 span 则 tooltip 永远不出现。 */}
          <Tooltip title="AI 助手（P10 预留，暂未开放）">
            <span>
              <Button
                disabled
                data-testid="ai-placeholder"
                aria-label="AI 助手（P10 预留，暂未开放）"
              >
                AI
              </Button>
            </span>
          </Tooltip>
          <Button onClick={onLogout}>登出</Button>
        </Space>
      </Header>
      {degradationMessage && (
        <Alert
          type="warning"
          showIcon
          data-testid="degradation-banner"
          message={degradationMessage}
          style={{ margin: '8px 24px 0' }}
        />
      )}
      {/* ⚠️ 实时推送降级（SPEC §6.23）—— 与「编辑锁降级」是**两回事**：
          一个是 Redis pub/sub 不可达（通知改轮询），一个是锁服务不可用
          （并发检测降级）。**都不阻断任何操作**。 */}
      <div style={{ margin: '8px 24px 0' }}>
        <RealtimeStatusBanner realtime={realtime.status} reason={realtime.reason} />
      </div>
      <Layout style={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
        <Sider width={220} style={{ overflowY: 'auto', height: '100%' }}>
          <Menu
            mode="inline"
            selectedKeys={selectedKeys}
            defaultOpenKeys={openKeys}
            items={menuItems}
            onClick={(e) => {
              if (typeof e.key === 'string' && e.key.startsWith('/')) nav(e.key);
            }}
          />
        </Sider>
        <Content style={{ padding: 24, overflowY: 'auto', height: '100%' }}>
          <Outlet />
        </Content>
      </Layout>

      <NotificationCenter
        open={notifOpen}
        onClose={() => setNotifOpen(false)}
        notifications={notifications}
        todos={todos}
        unreadCount={unreadCount}
        onItemClick={(id) => {
          // 标已读是**幂等**的服务端动作 ⇒ 标完**重新拉列表**，
          // 不要就地改本地 `read_at`（那会让计数与真值漂移）。
          void notificationsApi
            .markRead(id)
            .then(() => notificationsApi.list())
            .then((res) => {
              setNotifications(res.items);
              setUnreadCount(res.unread_count);
            })
            .catch(() => {/* offline */});
        }}
      />
    </Layout>
  );
}