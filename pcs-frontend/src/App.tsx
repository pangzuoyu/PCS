import { Navigate, RouterProvider, createBrowserRouter } from 'react-router-dom';

import ErrorBoundary from './components/ErrorBoundary';
import RequireAuth from './components/RequireAuth';
import RequireRole from './components/RequireRole';
import MainLayout from './layouts/MainLayout';
import DashboardPage from './pages/DashboardPage';
import LoginPage from './pages/LoginPage';
import NotFoundPage from './pages/NotFoundPage';

import {
  AllowableStressRoute,
  ApprovalPanelRoute,
  AssetListRoute,
  BeddRoute,
  CodeFormatRoute,
  CompanyTemplateRoute,
  EquipmentCodeRoute,
  CompanyEquipmentTemplateRoute,
  CoefficientEditorRoute,
  CvRoute,
  As2360Route,
  FlashRoute,
  FormulaEditorRoute,
  HeatRoute,
  PetroleumRoute,
  MerkelRoute,
  FlareRoute,
  FiltrationRoute,
  OpenChannelRoute,
  CostEstRoute,
  AaceClass4Route,
  ReportDefinitionListRoute,
  ReportDefinitionEditorRoute,
  ReportReviewQueueRoute,
  PendingApprovalsRoute,
  StatusRoute,
  ReportExecuteRoute,
  ReportStyleRoute,
  HeatingValueRoute,
  ImportWizardRoute,
  EquipmentListRoute,
  EquipListPublishRoute,
  PipeClassListRoute,
  PipeLineListRoute,
  PipeNetRoute,
  PipeRoute,
  PmsRoute,
  ProjectTemplateRoute,
  PropertySearchRoute,
  PsvRoute,
  PsvStandardProfileRoute,
  BreathingValveRoute,
  As1210OverpressureRoute,
  SurgePressureRoute,
  ThreePhaseSeparatorRoute,
  RestrictionRoute,
  TowerCurveRoute,
  PumpRoute,
  SaturationWaterContentRoute,
  SepEquipRoute,
  StreamDetailRoute,
  StreamListRoute,
  StreamManualWizardRoute,
  SymbolTableRoute,
  TemplateFileRoute,
  ToxicityRoute,
  VesselRoute,
  WizardRoute,
  CoolingWaterRoute,
  EnergySummaryAggregateRoute,
  AuditLogRoute,
  UserAdminRoute,
  ProjectAdminRoute,
  SystemSettingsRoute,
  ResultListRoute,
  DeliverableProgressRoute,
  SignatureMatrixRoute,
} from './pages/routeWrappers';

/**
 * 治理页的**允许角色**（照后端 `require_roles`）。
 *
 * ⚠️ **一份** ⇒ 四条路由共用 ⇒ 不会「一处改了一处没改」。
 */
const ADMIN_ONLY = ['SYSTEM_ADMIN'] as const;

const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  {
    path: '/',
    element: (
      <RequireAuth>
        <MainLayout />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <DashboardPage /> },

      // 基础配置（P0-P2）
      { path: 'config/asset-list', element: <AssetListRoute /> },
      { path: 'config/approval-panel', element: <ApprovalPanelRoute /> },
      { path: 'config/formula-editor', element: <FormulaEditorRoute /> },
      { path: 'config/template-file', element: <TemplateFileRoute /> },
      { path: 'config/coefficient-editor', element: <CoefficientEditorRoute /> },
      // ⚠️ **路径逐字**（SPEC §5.2 路由表）：`/config/project-templates`
      //    ⇒ ⇒ ⇒ **不是** `/config/templates`（那是「模板文件」）。
      // ⚠️ **治理页限 SYSTEM_ADMIN**（后端 `app/api/v1/project_templates.py`
      //    全端点 SYSTEM_ADMIN）⇒ ⇒ ⇒ 直接敲 URL 时给 403 页（裁决实施批 I · T4）。
      {
        path: 'config/project-templates',
        element: (
          <RequireRole roles={ADMIN_ONLY}>
            <ProjectTemplateRoute />
          </RequireRole>
        ),
      },

      // 物流
      { path: 'sim/streams', element: <StreamListRoute /> },
      // ⚠️ 手动创建向导（SPEC §7.7.3「手工」分支）—— 必须在 `sim/streams/:id`
      //    **之前**登记，否则「new」会被当成 stream_id。
      { path: 'sim/streams/new', element: <StreamManualWizardRoute /> },
      { path: 'sim/streams/:id', element: <StreamDetailRoute /> },
      { path: 'sim/import', element: <ImportWizardRoute /> },

      // 设备台账（P10-C · T3 · TODO-157）
      // ⚠️ **与「设备一览」(`/config/asset-list`) 是两件事**：
      //    前者列 `ConfigAsset`（配置资产：公式/模板/系数表）
      //    本页列 `EquipmentList`（设备台账：各模块同步过来的设备主数据）
      { path: 'equipment-list', element: <EquipmentListRoute /> },
      // ⚠️ **设备表发布向导**（批 3 · TODO-312 · ADR-0025）—— 权限**在页内自己判**
      //    （全局角色 **或** 项目内角色 · B3-1）⇒ ⇒ ⇒ 不套 `RequireRole`
      //    （它只认全局角色 ⇒ 纯项目内 `PROJECT_LEAD` 会被误判成无权）。
      { path: 'equipment-list/publish', element: <EquipListPublishRoute /> },

      // 管道等级
      { path: 'pipe-class', element: <PipeClassListRoute /> },
      { path: 'pipe-class/symbols', element: <SymbolTableRoute /> },
      { path: 'pipe-class/code-format', element: <CodeFormatRoute /> },
      { path: 'pipe-class/company-templates', element: <CompanyTemplateRoute /> },

      // 设备编号模板
      { path: 'equipment-code/code-format', element: <EquipmentCodeRoute /> },
      { path: 'equipment-code/company-templates', element: <CompanyEquipmentTemplateRoute /> },

      // 物性 / 许用应力 / 毒性爆炸
      { path: 'common/properties', element: <PropertySearchRoute /> },
      { path: 'common/stress', element: <AllowableStressRoute /> },
      { path: 'common/heating-value', element: <HeatingValueRoute /> },
      { path: 'common/toxicity', element: <ToxicityRoute /> },

      // 工艺计算
      { path: 'flash', element: <FlashRoute /> },
      { path: 'pipe', element: <PipeRoute /> },
      { path: 'pipe/line-list', element: <PipeLineListRoute /> },
      { path: 'pipe-net', element: <PipeNetRoute /> },
      // 批 C · 浪涌压力
      { path: 'pipe-net/surge-pressure', element: <SurgePressureRoute /> },
      { path: 'pump', element: <PumpRoute /> },

      // 设备计算（P5）
      { path: 'vessel', element: <VesselRoute /> },
      { path: 'sep-equip', element: <SepEquipRoute /> },
      // 批 C · 三相分离器
      { path: 'sep-equip/three-phase-separator', element: <ThreePhaseSeparatorRoute /> },
      // 批 C · 限流装置（三 Tab）
      { path: 'restriction', element: <RestrictionRoute /> },
      { path: 'psv', element: <PsvRoute /> },
      { path: 'psv/standard-profile', element: <PsvStandardProfileRoute /> },
      { path: 'psv/breathing-valve', element: <BreathingValveRoute /> },
      // 批 A 合并页（旧路由重定向 ⇒ 直达对应 Tab）
      { path: 'psv/api2000-normal-venting', element: <Navigate to="/psv/breathing-valve?tab=normal-venting" replace /> },
      { path: 'psv/api2000-emergency', element: <Navigate to="/psv/breathing-valve?tab=emergency" replace /> },
      { path: 'psv/as1210-overpressure', element: <As1210OverpressureRoute /> },
      { path: 'heat', element: <HeatRoute /> },
      { path: 'petroleum', element: <PetroleumRoute /> },

      // P8 REPORT_BUILDER
      { path: 'report/definitions', element: <ReportDefinitionListRoute /> },
      { path: 'report/definitions/:defId', element: <ReportDefinitionEditorRoute /> },
      // P10-I · T1：「待我审核」队列（审核者视角 · 只读 + 发布/忽略）
      { path: 'report/review', element: <ReportReviewQueueRoute /> },
      // 计算类记录待审核汇总队列
      { path: 'records/pending', element: <PendingApprovalsRoute /> },
      // P10-C · T1b：系统状态页（只读 · DB / Redis / 队列 / worker / LDAP）
      { path: 'status', element: <StatusRoute /> },
      { path: 'report/execute/:defId', element: <ReportExecuteRoute /> },
      { path: 'report/styles', element: <ReportStyleRoute /> },

      // 设备计算（P6-5 前端补课：CV + PSYCHRO 饱和水含量）
      { path: 'cv', element: <CvRoute /> },
      // 批 C · AS 2360.1.1 控制阀（Limit / Sizing）
      { path: 'cv/as-2360', element: <As2360Route /> },
      { path: 'psychro/saturation-water-content', element: <SaturationWaterContentRoute /> },

      // 设备计算（批 R · TODO-270：冷却塔 Merkel 冷却数）
      { path: 'cool-tower/merkel', element: <MerkelRoute /> },
      // 批 C · 冷却塔特性曲线
      { path: 'cool-tower/tower-curve', element: <TowerCurveRoute /> },

      // 工艺计算补齐：火炬系统 / 过滤 / 明渠 / 成本估算
      { path: 'flare', element: <FlareRoute /> },
      { path: 'filtration', element: <FiltrationRoute /> },
      { path: 'open-channel', element: <OpenChannelRoute /> },
      { path: 'cost-est', element: <CostEstRoute /> },
      { path: 'cost-est/aace-class4', element: <AaceClass4Route /> },

      // 公用工程（P7-6B 冷却水子表 / R1 §7.2 9 类水）
      { path: 'util/cooling-water', element: <CoolingWaterRoute /> },
      { path: 'util/energy-summary', element: <EnergySummaryAggregateRoute /> },

      // Audit Query（F-P2-009 Sprint 3 / Issue 7）
      { path: 'audit/logs', element: <AuditLogRoute /> },
      // ⚠️ **admin 三页限 SYSTEM_ADMIN**（后端 `admin_users.py` /
      //    `projects.py` / `system_settings.py` 全部 `require_roles(SYSTEM_ADMIN)`）
      //    ⇒ ⇒ ⇒ 直接敲 URL ⇒ 403 页（裁决实施批 I · T4）。
      {
        path: 'admin/users',
        element: (
          <RequireRole roles={ADMIN_ONLY}>
            <UserAdminRoute />
          </RequireRole>
        ),
      },
      // ⚠️ 「建项目」限 SYSTEM_ADMIN（前端隐藏 + 后端 `POST /projects` 鉴权）
      {
        path: 'admin/projects',
        element: (
          <RequireRole roles={ADMIN_ONLY}>
            <ProjectAdminRoute />
          </RequireRole>
        ),
      },
      // ⚠️ 「系统参数」限 SYSTEM_ADMIN（后端 GET/PUT 都限 SYSTEM_ADMIN）
      {
        path: 'admin/system-settings',
        element: (
          <RequireRole roles={ADMIN_ONLY}>
            <SystemSettingsRoute />
          </RequireRole>
        ),
      },

      // P9B-1 结果记录（SPEC §6.21：通用页 + 6 个模块描述符）
      { path: 'results/cool-tower', element: <ResultListRoute module="CoolingTowerResult" /> },
      { path: 'results/filtration', element: <ResultListRoute module="FiltrationResult" /> },
      { path: 'results/flare', element: <ResultListRoute module="FlareSystemResult" /> },
      { path: 'results/open-channel', element: <ResultListRoute module="OpenChannelResult" /> },
      { path: 'results/psychro', element: <ResultListRoute module="PsychroResult" /> },
      { path: 'results/cost-est', element: <ResultListRoute module="CostEstResult" /> },

      // P9B-1 交付物进度（SPEC §6.24）
      { path: 'deliverables/progress', element: <DeliverableProgressRoute /> },
  { path: 'deliverables/signature-matrices', element: <SignatureMatrixRoute /> },

      // 项目文档 / 向导
      { path: 'pms', element: <PmsRoute /> },
      { path: 'bedd', element: <BeddRoute /> },
      { path: 'wizard', element: <WizardRoute /> },

      // 未知路由（TODO-352）—— 放在 `/` 子路由内 ⇒ 已登录走布局 + 404 页，
      // 未登录仍由 RequireAuth 导到 /login（不是 React Router 默认错误页）。
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]);

export default function App() {
  return (
    <ErrorBoundary>
      <RouterProvider router={router} />
    </ErrorBoundary>
  );
}