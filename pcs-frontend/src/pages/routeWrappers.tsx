/**
 * 路由层默认 fixtures 包装器（QA fix / ISSUE-002 + 11 组件实例化）
 *
 * P4.5 批 3 的页面以 mock props 形式写就，路由层挂载时会因缺 required data
 * prop 报 TS 错 / 运行时崩溃。本文件提供：
 * 1) 空 fixtures 占位（避免 TS 错）
 * 2) useEffect + MSW fetch 拉 seed 数据后重渲染（让 11 个共享组件实例化）
 *
 * 后续 P5-1 接真接口后由 data loader 替换；当前阶段 MSW devOnlyMockHandlers
 * 已覆盖 13 个端点（QA 11 组件实例化 P1）。
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { JSX } from 'react';
import { Alert, Button, Input, Modal, Select, Space, Typography } from 'antd';
import { useNavigate, useParams } from 'react-router-dom';

import { changeImpactApi } from '../api/changeImpact';
import { handleSessionOver } from '../api/client';
import { describePcsError, extractPcsError, isPermissionError } from '../api/errors';
import { streamApi, type LineageGraph } from '../api/stream';
import { configAssetsApi, type ConfigAssetDetail } from '../api/configAssets';
import { configTemplatesApi, type ConfigTemplateItem } from '../api/configTemplates';
import { useProjectScope } from '../hooks/useProjectScope';

import type { AllowableStress, ComponentProperty, ToxicityClass } from '../types/common';
import type { UiSchemaResponse } from '../components/common/SchemaForm';
import type { Stream } from '../types/stream';
import {
  buildApprovalSteps,
  buildSignatureMatrix,
  deriveChangeImpact,
  deriveConflicts,
  deriveSignatures,
} from './sim/streamDetailData';
import type { PipeClass } from '../types/pipeClass';
import type { PipeNetGraph } from '../types/pipeNet';
import type { ConfigAsset, ConfigCategory } from '../types/configAsset';
import type { PipeInput, PipeLineListRow, PipeResult } from '../types/pipe';
import { DEV_BEARER } from '../constants/env';
import { STREAM_101 } from '../mocks/seed/ids';

// 页面本地的辅助类型，从源文件复制定义（路由层仅传空数组，不深耦合）
type StreamLite = {
  stream_id: string;
  tag: string;
  description?: string;
  temperature_k?: number | null;
  pressure_kpa?: number | null;
  mass_flow_kg_s?: number | null;
  sign_status?: string;
};
type PipeClassLite = {
  pipe_class_id: string;
  code: string;
  material?: string;
  material_standard?: string;
  base_material?: string | null;
  class_name?: string;
  schedule?: string;
  sch_series_json?: Record<string, string> | null;
  dn_series_json?: { min?: number | null; max?: number | null } | null;
};

import { BeddPage } from './bedd/BeddPage';
import { AllowableStressPage } from './common/AllowableStressPage';
import { HeatingValuePage } from './common/HeatingValuePage';
import { PropertySearchPage } from './common/PropertySearchPage';
import { ToxicityExplosivityPage } from './common/ToxicityExplosivityPage';
import { CvComputePage } from './cv/CvComputePage';
import { MerkelPage } from './cool_tower/MerkelPage';
import { SaturationWaterContentPage } from './psychro/SaturationWaterContentPage';
import { FlareComputePage } from './flare/FlareComputePage';
import { FiltrationComputePage } from './filtration/FiltrationComputePage';
import { OpenChannelComputePage } from './open_channel/OpenChannelComputePage';
import { CostEstComputePage } from './cost_est/CostEstComputePage';
import { AaceClass4Page } from './cost_est/AaceClass4Page';
import { BreathingValveHubPage } from './psv/BreathingValveHubPage';
import { As1210OverpressurePage } from './psv/As1210OverpressurePage';
// 批 C 页面
import { SurgePressurePage } from './pipe_net/SurgePressurePage';
import { ThreePhaseSeparatorPage } from './sep_equip/ThreePhaseSeparatorPage';
import { As2360Page } from './cv/As2360Page';
import { RestrictionPage } from './restriction/RestrictionPage';
import { TowerCurvePage } from './cool_tower/TowerCurvePage';
import { ApprovalPanelPage, type PendingApproval } from './config/ApprovalPanelPage';
import { AssetListPage } from './config/AssetListPage';
import { CoefficientTableEditorPage, type CoefficientRow } from './config/CoefficientTableEditorPage';
import { contentToRows, rowsToContent } from './config/coefficientMapping';
import { FormulaEditor, FormulaEditorPage } from './config/FormulaEditorPage';
import { contentToFormula, emptyFormula, formulaToContent } from './config/formulaMapping';
import { ProjectTemplatePage } from './config/ProjectTemplatePage';
import { TemplateFilePage } from './config/TemplateFilePage';
import { FlashComputePage } from './flash/FlashComputePage';
import { EquipmentListPage } from './equip/EquipmentListPage';
import { EquipListPublishPage } from './equip/EquipListPublishPage';
import { PipeComputePage } from './pipe/PipeComputePage';
import { PipeLineListPage } from './pipe/PipeLineListPage';
import { CodeFormatDesignerPage } from './pipe_class/CodeFormatDesignerPage';
import { EquipmentCodeDesignerPage } from './equipment_code/EquipmentCodeDesignerPage';
import { PipeClassListPage } from './pipe_class/PipeClassListPage';
import { SymbolTablePage } from './pipe_class/SymbolTablePage';
import { PipeNetTopologyPage } from './pipe_net/PipeNetTopologyPage';
import { readTopology, saveTopology } from './pipe_net/storage';
import { PsvComputePage } from './psv/PsvComputePage';
import { PsvStandardProfilePage } from './psv/PsvStandardProfilePage';
import { PumpComputePage } from './pump/PumpComputePage';
import { PmsPage } from './pms/PmsPage';
import { SepEquipComputePage } from './sep_equip/SepEquipComputePage';
import { ImportWizardPage } from './sim/ImportWizardPage';
import { StreamDetailPage } from './sim/StreamDetailPage';
import { StreamListPage } from './sim/StreamListPage';
import { useAuth } from '../store/auth';
import { VesselComputePage } from './vessel/VesselComputePage';
import { ProjectWizardPage } from './wizard/ProjectWizardPage';

/** `useFetch` 的请求超时（15s）—— 超时后进入**失败态**，不再无限期「加载中…」。 */
const FETCH_TIMEOUT_MS = 15_000;

/** 取错误体里的 `code`（401 判定要靠它区分「会话结束」与「二次认证失败」）。 */
async function errorCodeOf(r: Response): Promise<string | undefined> {
  try {
    const data = (await r.json()) as { code?: string } | undefined;
    return data?.code;
  } catch {
    return undefined;
  }
}

/** `useFetch` 的返回形状。 */
interface FetchState<T> {
  data: T;
  /** 失败原因（`null` ⇒ 没失败）。 */
  error: string | null;
  loading: boolean;
}

/**
 * 路由层的**第二条 HTTP 通道**（第一条是 axios）。
 *
 * ⚠️ **它与 axios 的差别正是本函数存在的原因**（P10-F · 评审 #9）：
 * - 401 走 **`handleSessionOver`**（`src/api/client.ts`）⇒ ⇒ 与 axios
 *   **同一份真相源**（含 `SESSION_OVER_CODES` 白名单）。
 * - 失败态**与加载态长得不一样** ⇒ 后端 500 / 网络断了 / 超时，都有话说。
 * - 请求带 **`AbortSignal`** + 15s 超时 ⇒ 卸载时能取消，定时器会清。
 */
/**
 * @param enabled 条件未满足时**不发请求**（P10-C · T2）。
 *
 * ⚠️ **为什么需要它**：有些端点的 URL **依赖另一个请求的结果**
 * （如「先解析项目 id ⇒ 再按项目取管道一览表」）⇒ ⇒ 在 id 还没拿到时
 * 发请求 ⇒ 只会拿到 404（占位 id）或空路径 ⇒ ⇒ 不如**不发**。
 */
function useFetch<T>(path: string, initial: T, enabled = true): FetchState<T> & { reload: () => void } {
  const [data, setData] = useState<T>(initial);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  /** 递增触发重新请求（写操作后刷新用）。 */
  const [reloadTick, setReloadTick] = useState(0);
  // ⚠️ **`initial` 不进依赖** —— 它多半是内联字面量（`[]` / `null`）
  // ⇒ ⇒ 每次渲染都是新引用 ⇒ ⇒ 进依赖 ⇒ effect 每次渲染都重跑 ⇒ ⇒ 无限请求。
  // ⇒ ⇒ 用 ref 留住**第一次**的那份（重置时也用它）。
  const initialRef = useRef(initial);
  useEffect(() => {
    // ⚠️ **条件不满足 ⇒ 零请求**（且状态回落到「没加载过」的初始态）。
    if (!enabled) {
      setError(null);
      setLoading(false);
      setData(initialRef.current);
      return;
    }
    let cancelled = false;
    let timedOut = false;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, FETCH_TIMEOUT_MS);
    // ⚠️ **path 变了 ⇒ 状态必须重置**（P10-F · 整支评审 C1）——
    // React Router **复用同一个组件实例**（`/streams/:id` 换 id 时）⇒ ⇒
    // `useState` 不会自动重置 ⇒ ⇒ 上一条请求的失败态 / 旧数据会**粘住**
    // ⇒ ⇒ 详情页停在一个**假的**失败提示上（新数据永远不显示），
    // 或者把**上一条物流的数据**显示在当前 URL 下。
    // ⚠️ 与 bug-2043 同一形状（Router 复用实例 ⇒ state 留着上一页的行）。
    setError(null);
    setLoading(true);
    setData(initialRef.current);
    // ⚠️ **用会话里的真 token**（P10-B · T7 · bug-2169）——
    // `DEV_BEARER` 是**写死的假 token**（`Bearer mock-jwt-token`）
    // ⇒ ⇒ 真后端通道下 **401** ⇒ 物流详情页 / 设备一览页**永远停在「加载中…」**
    // ⇒ ⇒ mock 通道里 MSW **不校验 token** ⇒ 这条缺陷一直隐形。
    // ⇒ 没会话时（未登录）才回退 `DEV_BEARER`（保持既有开发流程不变）。
    const token = useAuth.getState().accessToken;
    const authorization = token ? `Bearer ${token}` : DEV_BEARER;
    void (async () => {
      try {
        const r = await fetch(path, {
          headers: { Authorization: authorization },
          signal: controller.signal,
        });
        if (!r.ok) {
          // ⚠️ 401 ⇒ 取一次错误码（区分「会话结束」与「二次认证失败」）
          const code = r.status === 401 ? await errorCodeOf(r) : undefined;
          // ⚠️ **卸载后不做副作用**（评审 M7）—— 迟到的 401 不该再清会话
          // ⇒ ⇒ 否则「用户刚离开这个页面」就被登出。
          if (cancelled) return;
          // ⚠️ 401 ⇒ **先**走会话结束的同一份真相源，再报失败
          if (r.status === 401) {
            handleSessionOver(r.status, code);
          }
          setError(`HTTP ${r.status}`);
          setLoading(false);
          return;
        }
        const j = (await r.json()) as T;
        if (cancelled) return;
        // ⚠️ 空响应体（`null`）⇒ **不许**静默停在「加载中…」⇒ 显式失败
        if (j === null || j === undefined) {
          setError('响应为空');
        } else {
          setData(j);
        }
        setLoading(false);
      } catch (err) {
        if (cancelled) return;
        // ⚠️ **区分两类失败**：超时 vs 网络异常（不吞）
        if (timedOut) {
          setError(`请求超时（${FETCH_TIMEOUT_MS / 1000}s）`);
        } else {
          setError('网络错误');
        }
        setLoading(false);
      } finally {
        clearTimeout(timer);
      }
    })();
    return () => {
      cancelled = true;
      controller.abort();
      clearTimeout(timer);
    };
  }, [path, enabled, reloadTick]);
  const reload = useCallback(() => setReloadTick((n) => n + 1), []);
  return { data, error, loading, reload };
}

// === 基础配置 ===
/** 后端 `ConfigCategory` → 审批面板展示类别（SPEC §7.10.7）。 */
const APPROVAL_CATEGORY: Record<ConfigCategory, PendingApproval['asset_category']> = {
  CATEGORY_1: 'project_template',
  CATEGORY_2: 'formula',
  CATEGORY_3: 'coefficient',
  CATEGORY_4: 'template',
  CATEGORY_5: 'pipe_class',
  CATEGORY_6: 'equipment_lib',
};

/** ISO 时间 → `YYYY-MM-DD HH:mm`（只用于展示）。 */
function formatApprovalTime(value?: string | null): string {
  if (!value) return '—';
  return value.replace('T', ' ').slice(0, 16);
}

function approvalContentOf(content?: Record<string, unknown> | null): string {
  return content ? JSON.stringify(content, null, 2) : '';
}

/** 资产详情 → 审批面板条目（当前版本 + 上一版本用于对比）。 */
function toPendingApproval(detail: ConfigAssetDetail): PendingApproval {
  const asset = detail.asset;
  const versions = detail.versions ?? [];
  const currentIdx = versions.findIndex((v) => v.version_code === asset.current_version);
  const current = currentIdx >= 0 ? versions[currentIdx] : versions[0];
  const previous = currentIdx >= 0 ? versions[currentIdx + 1] : versions[1];
  return {
    approval_id: asset.asset_id,
    asset_id: asset.asset_id,
    asset_name: asset.name,
    asset_category: APPROVAL_CATEGORY[asset.category],
    module: asset.asset_subtype ?? asset.category,
    submitted_by: current?.created_by ?? '—',
    submitted_at: formatApprovalTime(current?.created_at),
    current_version: asset.current_version ?? current?.version_code ?? '',
    current_content: approvalContentOf(current?.content_json),
    previous_version: previous?.version_code,
    previous_content: previous ? approvalContentOf(previous.content_json) : undefined,
    double_approval: asset.category === 'CATEGORY_2',
    approvals: (detail.approvals ?? [])
      .filter((a) => a.decision === 'APPROVED')
      .map((a) => ({
        approver: a.approver_id ?? a.approver_role,
        approved_at: formatApprovalTime(a.created_at),
      })),
  };
}

export function ApprovalPanelRoute(): JSX.Element {
  const {
    data: assets,
    error: listError,
    loading: listLoading,
    reload,
  } = useFetch<ConfigAsset[]>('/api/v1/config/assets', []);
  const [items, setItems] = useState<PendingApproval[]>([]);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [loadingDetails, setLoadingDetails] = useState(false);

  const pendingIds = useMemo(
    () => assets.filter((a) => a.status === 'PENDING').map((a) => a.asset_id),
    [assets],
  );

  useEffect(() => {
    let cancelled = false;
    if (pendingIds.length === 0) {
      setItems([]);
      setDetailError(null);
      setLoadingDetails(false);
      return;
    }
    setLoadingDetails(true);
    setDetailError(null);
    void (async () => {
      try {
        const details = await Promise.all(pendingIds.map((id) => configAssetsApi.detail(id)));
        if (cancelled) return;
        setItems(details.map(toPendingApproval));
      } catch (err) {
        if (cancelled) return;
        const env = extractPcsError(err);
        setDetailError(
          isPermissionError(err)
            ? (env?.message ?? '权限不足：无法查看审批详情')
            : (env?.message ?? '加载审批详情失败'),
        );
        setItems([]);
      } finally {
        if (!cancelled) setLoadingDetails(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [pendingIds]);

  async function decide(
    assetId: string,
    action: 'approve' | 'reject',
    comment?: string,
  ): Promise<void> {
    setActionError(null);
    try {
      if (action === 'approve') {
        await configAssetsApi.approve(assetId, comment);
      } else {
        await configAssetsApi.reject(assetId, comment);
      }
      reload();
    } catch (err) {
      const env = extractPcsError(err);
      setActionError(
        isPermissionError(err)
          ? (env?.message ?? '权限不足：该操作需要更高角色')
          : (env?.message ?? '审批操作失败'),
      );
    }
  }

  return (
    <div>
      {listError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          message={`加载配置资产失败：${listError}`}
        />
      )}
      {detailError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          message={detailError}
        />
      )}
      {actionError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="approval-action-error"
          message={actionError}
        />
      )}
      {(listLoading || loadingDetails) && (
        <Typography.Text type="secondary" data-testid="approval-loading">
          加载中…
        </Typography.Text>
      )}
      <ApprovalPanelPage
        items={items}
        onApprove={(id, comment) => void decide(id, 'approve', comment)}
        onReject={(id, comment) => void decide(id, 'reject', comment)}
      />
    </div>
  );
}
export function AssetListRoute(): JSX.Element {
  // 端点已补上（2026-10-19，TODO-040）：SPEC `…Web版 P2.md §3.1.2` 第一行
  // 就是这个 GET，此前**从未实现**（前端跑在前面）。
  // 支持 `?category=CATEGORY_N` 过滤 —— 但 Tabs 已经在前端按 category 过滤了，
  // 所以这里不带参数（少一次往返，且过滤逻辑只有一处）。
  const { data: assets } = useFetch<ConfigAsset[]>('/api/v1/config/assets', []);
  return <AssetListPage assets={assets} />;
}
/**
 * 项目模板**治理页**（裁决实施批 F · TODO-314）。
 *
 * ⚠️ **页面自己取数**（不走 `useFetch`）—— 治理页要「动作失败 ⇒ **重新拉列表**」
 * （状态可能已被别人改过）⇒ ⇒ ⇒ 而 `useFetch` **没有 refetch 能力**
 * ⇒ ⇒ ⇒ 数据归页面自己（`projectTemplatesApi.listAll()`）⇒ ⇒ ⇒ 列表与动作
 * 在**同一个状态源**里 ⇒ ⇒ ⇒ 重拉不会与页面状态打架。
 */
export function ProjectTemplateRoute(): JSX.Element {
  return <ProjectTemplatePage />;
}
export function CoefficientEditorRoute(): JSX.Element {
  const {
    data: assets,
    error: listError,
    reload: reloadAssets,
  } = useFetch<ConfigAsset[]>('/api/v1/config/assets?category=CATEGORY_3', []);
  const [selectedId, setSelectedId] = useState<string>('');
  const [creatingNew, setCreatingNew] = useState(false);
  const [newName, setNewName] = useState('');
  const [loadedState, setLoadedState] = useState<{ name: string; status: string } | null>(null);
  const [detailTick, setDetailTick] = useState(0);
  const [pageKey, setPageKey] = useState(0);
  const [rows, setRows] = useState<CoefficientRow[]>([]);
  const [prevRows, setPrevRows] = useState<CoefficientRow[] | undefined>(undefined);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedNote, setSavedNote] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // 列表到位后默认选中第一条系数表（用户点「新建系数表」时不自动选）。
  useEffect(() => {
    if (!creatingNew && !selectedId && assets.length > 0) {
      setSelectedId(assets[0].asset_id);
    }
  }, [assets, selectedId, creatingNew]);

  useEffect(() => {
    if (creatingNew || !selectedId) return;
    let cancelled = false;
    setLoadError(null);
    void (async () => {
      try {
        const detail = await configAssetsApi.detail(selectedId);
        if (cancelled) return;
        const currentIdx = detail.versions.findIndex(
          (v) => v.version_code === detail.asset.current_version,
        );
        const current = currentIdx >= 0 ? detail.versions[currentIdx] : detail.versions[0];
        const prev =
          currentIdx >= 0
            ? detail.versions[currentIdx + 1]
            : detail.versions[1];
        setRows(contentToRows(current?.content_json));
        setPrevRows(prev ? contentToRows(prev.content_json) : undefined);
        setLoadedState({ name: detail.asset.name, status: detail.asset.status });
        setPageKey((k) => k + 1);
      } catch (err) {
        if (cancelled) return;
        const env = extractPcsError(err);
        setLoadError(env?.message ?? '加载系数表失败');
        setRows([]);
        setPrevRows(undefined);
        setLoadedState(null);
        setPageKey((k) => k + 1);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [selectedId, creatingNew, detailTick]);

  async function save(next: CoefficientRow[]): Promise<void> {
    setSaveError(null);
    setSavedNote(null);
    let name = loadedState?.name ?? '';
    if (creatingNew || !selectedId) {
      name = newName.trim();
      if (!name) {
        setSaveError('请填写系数表名称');
        return;
      }
    }
    setSaving(true);
    try {
      const content = rowsToContent(next);
      if (creatingNew || !selectedId) {
        const created = await configAssetsApi.createAsset('CATEGORY_3', name, content);
        setCreatingNew(false);
        setNewName('');
        setSelectedId(created.asset_id);
        setSavedNote(`已创建系数表 ${name}（${created.current_version ?? 'v1'}）`);
      } else if (loadedState?.status === 'PUBLISHED') {
        const version = await configAssetsApi.forkVersion(selectedId, content);
        setSavedNote(`已分叉新版本 ${version.version_code}`);
        setDetailTick((t) => t + 1);
      } else {
        const version = await configAssetsApi.createVersion(selectedId, content);
        setSavedNote(`已保存为 ${version.version_code}`);
        setDetailTick((t) => t + 1);
      }
      reloadAssets();
    } catch (err) {
      const env = extractPcsError(err);
      setSaveError(
        isPermissionError(err)
          ? (env?.message ?? '权限不足：无法保存系数表')
          : (env?.message ?? '保存失败'),
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <Space style={{ marginBottom: 12 }} wrap>
        <Select
          data-testid="coefficient-asset-select"
          style={{ width: 280 }}
          placeholder="选择系数表"
          value={creatingNew ? undefined : selectedId || undefined}
          onChange={(id: string) => {
            setCreatingNew(false);
            setSelectedId(id);
            setRows([]);
            setPrevRows(undefined);
            setSaveError(null);
            setSavedNote(null);
          }}
          options={assets.map((a) => ({ value: a.asset_id, label: a.name }))}
        />
        <Button
          data-testid="coefficient-new-btn"
          onClick={() => {
            setCreatingNew(true);
            setSelectedId('');
            setNewName('');
            setRows([]);
            setPrevRows(undefined);
            setLoadedState(null);
            setLoadError(null);
            setSaveError(null);
            setSavedNote(null);
            setPageKey((k) => k + 1);
          }}
        >
          新建系数表
        </Button>
        {creatingNew && (
          <Input
            data-testid="coefficient-new-name-input"
            placeholder="系数表名称"
            style={{ width: 220 }}
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
        )}
        {!creatingNew && selectedId && loadedState && (
          <Typography.Text type="secondary" data-testid="coefficient-status">
            {loadedState.name} · 当前状态：{loadedState.status}
          </Typography.Text>
        )}
        {saving && <Typography.Text type="secondary">保存中…</Typography.Text>}
      </Space>
      {listError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          message={`加载系数表列表失败：${listError}`}
        />
      )}
      {loadError && (
        <Alert type="error" showIcon style={{ marginBottom: 12 }} message={loadError} />
      )}
      {saveError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="coefficient-save-error"
          message={saveError}
        />
      )}
      {savedNote && (
        <Alert
          type="success"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="coefficient-saved-note"
          message={savedNote}
        />
      )}
      <CoefficientTableEditorPage
        key={`${creatingNew ? 'new' : selectedId}:${pageKey}`}
        rows={rows}
        prevVersion={prevRows}
        onSave={(next) => void save(next)}
      />
    </div>
  );
}
const EMPTY_FORMULA: FormulaEditor = emptyFormula();

export function FormulaEditorRoute(): JSX.Element {
  const {
    data: assets,
    error: listError,
    reload: reloadAssets,
  } = useFetch<ConfigAsset[]>('/api/v1/config/assets?category=CATEGORY_2', []);
  const [selectedId, setSelectedId] = useState<string>('');
  const [creatingNew, setCreatingNew] = useState(false);
  const [loadedStatus, setLoadedStatus] = useState<string>('');
  const [detailTick, setDetailTick] = useState(0);
  const [pageKey, setPageKey] = useState(0);
  const [formula, setFormula] = useState<FormulaEditor>(EMPTY_FORMULA);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedNote, setSavedNote] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // 列表到位后默认选中第一条公式（用户点「新建公式」时不自动选）。
  useEffect(() => {
    if (!creatingNew && !selectedId && assets.length > 0) {
      setSelectedId(assets[0].asset_id);
    }
  }, [assets, selectedId, creatingNew]);

  useEffect(() => {
    if (creatingNew || !selectedId) return;
    let cancelled = false;
    setLoadError(null);
    void (async () => {
      try {
        const detail = await configAssetsApi.detail(selectedId);
        if (cancelled) return;
        const current =
          detail.versions.find((v) => v.version_code === detail.asset.current_version) ??
          detail.versions[0];
        setFormula(contentToFormula(selectedId, detail.asset.name, current?.content_json));
        setLoadedStatus(detail.asset.status);
        setPageKey((k) => k + 1);
      } catch (err) {
        if (cancelled) return;
        const env = extractPcsError(err);
        setLoadError(env?.message ?? '加载公式失败');
        setFormula(EMPTY_FORMULA);
        setLoadedStatus('');
        setPageKey((k) => k + 1);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [selectedId, creatingNew, detailTick]);

  async function save(next: FormulaEditor): Promise<void> {
    setSaveError(null);
    setSavedNote(null);
    const name = next.name.trim();
    if (!name) {
      setSaveError('请填写公式名称');
      return;
    }
    setSaving(true);
    try {
      const content = formulaToContent(next);
      if (creatingNew || !selectedId) {
        const created = await configAssetsApi.createAsset('CATEGORY_2', name, content);
        setCreatingNew(false);
        setSelectedId(created.asset_id);
        setLoadedStatus(created.status);
        setSavedNote(`已创建公式 ${name}（${created.current_version ?? 'v1'}）`);
      } else if (loadedStatus === 'PUBLISHED') {
        const version = await configAssetsApi.forkVersion(selectedId, content);
        setSavedNote(`已分叉新版本 ${version.version_code}`);
        setDetailTick((t) => t + 1);
      } else {
        const version = await configAssetsApi.createVersion(selectedId, content);
        setSavedNote(`已保存为 ${version.version_code}`);
        setDetailTick((t) => t + 1);
      }
      reloadAssets();
    } catch (err) {
      const env = extractPcsError(err);
      setSaveError(
        isPermissionError(err)
          ? (env?.message ?? '权限不足：无法保存公式')
          : (env?.message ?? '保存失败'),
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <Space style={{ marginBottom: 12 }} wrap>
        <Select
          data-testid="formula-asset-select"
          style={{ width: 280 }}
          placeholder="选择公式"
          value={creatingNew ? undefined : selectedId || undefined}
          onChange={(id: string) => {
            setCreatingNew(false);
            setSelectedId(id);
            setFormula(EMPTY_FORMULA);
            setSaveError(null);
            setSavedNote(null);
          }}
          options={assets.map((a) => ({ value: a.asset_id, label: a.name }))}
        />
        <Button
          data-testid="formula-new-btn"
          onClick={() => {
            setCreatingNew(true);
            setSelectedId('');
            setFormula(EMPTY_FORMULA);
            setLoadedStatus('');
            setLoadError(null);
            setSaveError(null);
            setSavedNote(null);
            setPageKey((k) => k + 1);
          }}
        >
          新建公式
        </Button>
        {!creatingNew && selectedId && loadedStatus && (
          <Typography.Text type="secondary" data-testid="formula-status">
            当前状态：{loadedStatus}
          </Typography.Text>
        )}
        {saving && <Typography.Text type="secondary">保存中…</Typography.Text>}
      </Space>
      {listError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          message={`加载公式列表失败：${listError}`}
        />
      )}
      {loadError && (
        <Alert type="error" showIcon style={{ marginBottom: 12 }} message={loadError} />
      )}
      {saveError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="formula-save-error"
          message={saveError}
        />
      )}
      {savedNote && (
        <Alert
          type="success"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="formula-saved-note"
          message={savedNote}
        />
      )}
      <FormulaEditorPage
        key={`${creatingNew ? 'new' : selectedId}:${pageKey}`}
        formula={formula}
        onSave={(f) => void save(f)}
      />
    </div>
  );
}
export function TemplateFileRoute(): JSX.Element {
  const {
    data: templates,
    error: loadError,
    reload,
  } = useFetch<ConfigTemplateItem[]>('/api/v1/config/templates', []);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadNote, setUploadNote] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  async function upload(file: File, ext: 'dotx' | 'xltx'): Promise<void> {
    setUploadError(null);
    setUploadNote(null);
    setUploading(true);
    try {
      const item = await configTemplatesApi.upload(file);
      setUploadNote(`已上传 ${item.name}（${ext.toUpperCase()} · ${item.versions[0]?.version ?? 'v1'}）`);
      reload();
    } catch (err) {
      const env = extractPcsError(err);
      setUploadError(
        isPermissionError(err)
          ? (env?.message ?? '权限不足：无法上传模板')
          : (env?.message ?? '模板上传失败'),
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <div>
      {loadError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="template-load-error"
          message={loadError}
        />
      )}
      {uploadError && (
        <Alert
          type="error"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="template-route-upload-error"
          message={uploadError}
        />
      )}
      {uploadNote && (
        <Alert
          type="success"
          showIcon
          style={{ marginBottom: 12 }}
          data-testid="template-upload-note"
          message={uploadNote}
        />
      )}
      <TemplateFilePage
        templates={templates}
        onUpload={(file, ext) => {
          if (!uploading) void upload(file, ext);
        }}
      />
    </div>
  );
}

/**
 * 「项目作用域」闸门（TODO-167）。
 *
 * ⚠️ **绝不用占位 project id 发请求** ⇒ ⇒ ⇒ 拿不到**真** id 就**不发请求**。
 * ⇒ ⇒ ⇒ 形状照 `PipeLineListRoute`（同一份真相源 = `useProjectScope`）。
 */
function ProjectScopeGate({
  testId,
  children,
}: {
  testId: string;
  children: (projectId: string) => JSX.Element;
}): JSX.Element {
  const { projectId, error: scopeError } = useProjectScope();
  if (scopeError) {
    return (
      <Alert
        type="warning"
        showIcon
        message="没有可用的项目作用域"
        description={scopeError}
        data-testid={`${testId}-scope-error`}
      />
    );
  }
  if (!projectId) {
    return (
      <Alert
        type="info"
        showIcon
        message="正在解析项目作用域"
        data-testid={`${testId}-scope-loading`}
      />
    );
  }
  return children(projectId);
}

// === 物流 ===
import { StreamManualWizardPage } from './sim/StreamManualWizardPage';
export function StreamManualWizardRoute(): JSX.Element {
  return (
    <ProjectScopeGate testId="stream-manual-wizard">
      {(projectId) => <StreamManualWizardPage projectId={projectId} />}
    </ProjectScopeGate>
  );
}
export function StreamListRoute(): JSX.Element {
  // ⚠️ 页面**自己取数**（T6 / SPEC §7.7.1）：筛选要带 query 参数**重新请求后端**
  // ⇒ 筛选状态与请求都在页面里（`useFetch` 拿不到「带参数重新取」的口径）。
  return (
    <ProjectScopeGate testId="stream-list">
      {(projectId) => <StreamListPage projectId={projectId} />}
    </ProjectScopeGate>
  );
}
export function StreamDetailRoute(): JSX.Element {
  // ⚠️ 直接取契约 `StreamResponse`（2026-10-19，bug-189）。
  // 此前取的是 `StreamDetailPayload` —— 一个**前端合成的**东西：
  // {stream, matrix, signatures, approvalSteps, conflicts, lineage,
  //  changeImpact, uiSchema}。而 `GET /api/v1/streams/{id}` 返的是
  // 单个扁平 `StreamResponse`，**没有 `.stream` 这一层** ⇒ 真后端下
  // `payload.stream` 是 undefined ⇒ 详情页生产上是坏的，
  // 一直是 mocks 的 `buildStreamDetail` 在替它遮着（bug-180 同一形态）。
  //
  // 可选块来源：matrix / approvalSteps 从 StreamResponse.approval_depth 推导；
  // signatures 从 review-log 当前送审轮次推导；conflicts 从 /properties 的
  // conflict_resolutions 推导；changeImpact 从 lineage graph 的 downstream
  // 与物流最近变更字段推导（无独立 GET /change-impact 列表端点）。
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const role = useAuth((s) => s.role);
  const readOnly =
    role !== null && !['DESIGNER', 'PROCESS_CONTROLLER', 'SYSTEM_ADMIN'].includes(role);
  const canReview =
    role !== null &&
    ['CHECKER', 'REVIEWER', 'APPROVER', 'SYSTEM_ADMIN', 'PROCESS_CONTROLLER'].includes(role);
  // ⚠️ 兜底 id 走**常量**（批 S2l）—— 物流 id 是 uuid ⇒ ⇒ ⇒ 字面量会违约。
  const streamId = id ?? STREAM_101;
  // initial 传 null（而不是一个空 Stream）—— 缺失的值要显式失败/显示加载态，
  // 不要塞个形状完整的空对象：那会让「还没加载」和「加载完是空」长得一样。
  const { data: stream, loading, error, reload } = useFetch<Stream | null>(
    `/api/v1/streams/${streamId}`,
    null,
  );
  // 表单 Schema（`GET /meta/ui-schema/stream`）是详情页可选块之一。
  const { data: uiSchemaRaw } = useFetch<UiSchemaResponse | null>(
    '/api/v1/meta/ui-schema/stream',
    null,
  );
  const uiSchema =
    uiSchemaRaw && Array.isArray(uiSchemaRaw.fields) ? uiSchemaRaw : undefined;
  const { data: properties } = useFetch<unknown>(
    `/api/v1/streams/${streamId}/properties`,
    null,
    Boolean(stream),
  );
  const { data: reviewLog } = useFetch<unknown[]>(
    `/api/v1/streams/${streamId}/review-log`,
    [],
    Boolean(stream),
  );
  const { data: lineageGraph, reload: reloadLineage } = useFetch<LineageGraph | null>(
    `/api/v1/lineage/streams/${streamId}/graph`,
    null,
    Boolean(stream),
  );
  const matrix = stream ? buildSignatureMatrix(stream) : undefined;
  const approvalSteps = stream ? buildApprovalSteps(stream) : undefined;
  const signatures = stream ? deriveSignatures(reviewLog, stream.approval_depth) : undefined;
  const conflicts = stream ? deriveConflicts(properties) : [];
  const changeImpact = stream ? deriveChangeImpact(stream, lineageGraph) : null;
  const currentApprovalStep =
    stream?.approval_step ?? (stream?.sign_status === 'IN_APPROVAL' ? 1 : 0);
  const [obsoleteOpen, setObsoleteOpen] = useState(false);
  const [obsoleteReason, setObsoleteReason] = useState('');
  const [obsoleting, setObsoleting] = useState(false);
  const [obsoleteError, setObsoleteError] = useState<string | null>(null);
  const [reviewAction, setReviewAction] = useState<'approve' | 'reject' | null>(null);
  const [reviewReason, setReviewReason] = useState('');
  const [reviewing, setReviewing] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [recalcError, setRecalcError] = useState<string | null>(null);

  async function confirmRecalc(recordIds: string[]): Promise<void> {
    if (!changeImpact || recordIds.length === 0) return;
    const targets = changeImpact.records.filter((r) => recordIds.includes(r.record_id));
    if (targets.length === 0) return;
    setRecalcError(null);
    try {
      for (const target of targets) {
        await changeImpactApi.confirmRecalc(target.record_type, target.record_id);
      }
      reloadLineage();
    } catch (err) {
      setRecalcError(describePcsError(err, '确认重算失败'));
    }
  }

  async function confirmSubmit(): Promise<void> {
    if (!stream || submitting || stream.sign_status !== 'DRAFT') return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      await streamApi.submitForReview(stream.stream_id);
      reload();
    } catch (err) {
      setSubmitError(describePcsError(err, '提交批准失败'));
    } finally {
      setSubmitting(false);
    }
  }

  async function confirmReview(): Promise<void> {
    if (!reviewAction || !stream) return;
    if (reviewAction === 'reject' && reviewReason.trim().length === 0) return;
    setReviewing(true);
    setReviewError(null);
    try {
      if (reviewAction === 'approve') {
        await streamApi.approve(stream.stream_id);
      } else {
        await streamApi.reject(stream.stream_id, reviewReason.trim());
      }
      setReviewAction(null);
      setReviewReason('');
      reload();
    } catch (err) {
      setReviewError(
        describePcsError(
          err,
          reviewAction === 'approve' ? '批准物流失败' : '拒绝物流失败',
        ),
      );
    } finally {
      setReviewing(false);
    }
  }

  async function confirmObsolete(): Promise<void> {
    const reason = obsoleteReason.trim();
    if (!reason || !stream) return;
    setObsoleting(true);
    setObsoleteError(null);
    try {
      await streamApi.obsolete(stream.stream_id, reason);
      setObsoleteOpen(false);
      setObsoleteReason('');
      reload();
    } catch (err) {
      setObsoleteError(describePcsError(err, '提交作废校审失败'));
    } finally {
      setObsoleting(false);
    }
  }

  if (loading) return <Typography.Text>加载中…</Typography.Text>;
  if (error) return <Alert type="error" message={`加载失败：${error}`} />;
  if (!stream) return <Alert type="warning" message="该物流不存在或返回为空" />;
  return (
    <>
      {submitError && (
        <Alert
          type="error"
          showIcon
          message={submitError}
          data-testid="stream-detail-submit-error"
          style={{ marginBottom: 12 }}
        />
      )}
      {recalcError && (
        <Alert
          type="error"
          showIcon
          message={recalcError}
          data-testid="stream-detail-change-impact-error"
          style={{ marginBottom: 12 }}
        />
      )}
      <StreamDetailPage
        stream={stream}
        readOnly={readOnly}
        uiSchema={uiSchema}
        matrix={matrix}
        signatures={signatures}
        approvalSteps={approvalSteps}
        currentApprovalStep={currentApprovalStep}
        conflicts={conflicts}
        changeImpact={changeImpact}
        onConfirmRecalc={(ids) => void confirmRecalc(ids)}
        onBack={() => navigate('/sim/streams')}
        onSubmit={() => void confirmSubmit()}
        onObsolete={() => {
          setObsoleteError(null);
          setObsoleteOpen(true);
        }}
        onApprove={
          canReview
            ? () => {
                setReviewError(null);
                setReviewAction('approve');
              }
            : undefined
        }
        onReject={
          canReview
            ? () => {
                setReviewError(null);
                setReviewReason('');
                setReviewAction('reject');
              }
            : undefined
        }
      />
      <Modal
        open={obsoleteOpen}
        destroyOnHidden
        title="提交作废校审"
        okText="提交校审"
        okButtonProps={{
          disabled: obsoleteReason.trim().length === 0,
          loading: obsoleting,
          'data-testid': 'stream-detail-obsolete-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'stream-detail-obsolete-cancel' }}
        onOk={() => void confirmObsolete()}
        onCancel={() => {
          setObsoleteOpen(false);
          setObsoleteReason('');
        }}
      >
        <Typography.Paragraph>
          确认提交作废物流「{stream.stream_name}」的校审？提交后进入审批中，
          审批通过后才会作废，请填写作废原因。
        </Typography.Paragraph>
        <Input.TextArea
          data-testid="stream-detail-obsolete-reason"
          value={obsoleteReason}
          onChange={(e) => setObsoleteReason(e.target.value)}
          placeholder="作废原因（必填）"
          maxLength={500}
          rows={3}
        />
        {obsoleteError && (
          <Alert
            type="error"
            showIcon
            message={obsoleteError}
            data-testid="stream-detail-obsolete-error"
            style={{ marginTop: 12 }}
          />
        )}
      </Modal>
      <Modal
        open={reviewAction !== null}
        destroyOnHidden
        title={reviewAction === 'approve' ? '批准物流' : '拒绝物流'}
        okText={reviewAction === 'approve' ? '确认批准' : '确认拒绝'}
        okButtonProps={{
          danger: reviewAction === 'reject',
          disabled: reviewAction === 'reject' && reviewReason.trim().length === 0,
          loading: reviewing,
          'data-testid': 'stream-detail-review-confirm',
        }}
        cancelButtonProps={{ 'data-testid': 'stream-detail-review-cancel' }}
        onOk={() => void confirmReview()}
        onCancel={() => {
          setReviewAction(null);
          setReviewReason('');
          setReviewError(null);
        }}
      >
        {reviewAction === 'approve' ? (
          <Typography.Paragraph>
            确认批准物流「{stream.stream_name}」？
            {stream.approval_step != null
              && stream.approval_step < stream.approval_depth
              ? '批准后将进入下一审批环节。'
              : stream.pending_obsolete_reason
                ? '批准后物流将作废。'
                : '批准后状态变为已审核。'}
          </Typography.Paragraph>
        ) : (
          <>
            <Typography.Paragraph>
              确认拒绝物流「{stream.stream_name}」？请填写拒绝原因。
            </Typography.Paragraph>
            <Input.TextArea
              data-testid="stream-detail-reject-reason"
              value={reviewReason}
              onChange={(e) => setReviewReason(e.target.value)}
              placeholder="拒绝原因（必填）"
              maxLength={500}
              rows={3}
            />
          </>
        )}
        {reviewError && (
          <Alert
            type="error"
            showIcon
            message={reviewError}
            data-testid="stream-detail-review-error"
            style={{ marginTop: 12 }}
          />
        )}
      </Modal>
    </>
  );
}
export function ImportWizardRoute(): JSX.Element {
  return <ImportWizardPage />;
}

// === 管道等级 ===
export function PipeClassListRoute(): JSX.Element {
  const { data: classes } = useFetch<PipeClass[]>('/api/v1/pipe-classes', []);
  return <PipeClassListPage classes={classes} />;
}
export function SymbolTableRoute(): JSX.Element {
  return (
    <ProjectScopeGate testId="symbol-table">
      {(projectId) => <SymbolTablePage projectId={projectId} />}
    </ProjectScopeGate>
  );
}
export function CodeFormatRoute(): JSX.Element {
  return (
    <ProjectScopeGate testId="code-format">
      {(projectId) => <CodeFormatDesignerPage projectId={projectId} />}
    </ProjectScopeGate>
  );
}
export function CompanyTemplateRoute(): JSX.Element {
  return <CodeFormatDesignerPage scope="company" />;
}
export function EquipmentCodeRoute(): JSX.Element {
  return (
    <ProjectScopeGate testId="equipment-code-format">
      {(projectId) => <EquipmentCodeDesignerPage projectId={projectId} />}
    </ProjectScopeGate>
  );
}
export function CompanyEquipmentTemplateRoute(): JSX.Element {
  return <EquipmentCodeDesignerPage scope="company" />;
}

// === 物性 / 许用应力 / 毒性爆炸 ===
//
// ⚠️ **P10-C · T1（TODO-160）**：这三页**不再由路由层发请求**。
// 契约里三个端点的必填参数是 `keyword` / `material`+`temp_c` / `cas`
// ⇒ ⇒ 此前路由层发**空查询** ⇒ 后端 **422** ⇒ 首屏错误态。
// ⇒ ⇒ 现在**页面自取**（查询驱动 ⇒ 首屏零请求 ⇒ 没有 422）。
export function PropertySearchRoute(): JSX.Element {
  return <PropertySearchPage />;
}
export function AllowableStressRoute(): JSX.Element {
  return <AllowableStressPage />;
}
export function ToxicityRoute(): JSX.Element {
  return <ToxicityExplosivityPage />;
}

// === 工艺计算 ===
export function FlashRoute(): JSX.Element {
  return <FlashComputePage />;
}
export function PipeRoute(): JSX.Element {
  const { data: classes } = useFetch<PipeClass[]>('/api/v1/pipe-classes', []);
  const pipeClasses = useMemo(
    () =>
      classes.map((c) => ({
        pipe_class_id: c.class_id,
        code: c.class_name || c.class_id,
        class_name: c.class_name,
        material: c.base_material || c.material_standard,
        material_standard: c.material_standard,
        base_material: c.base_material ?? null,
        sch_series_json: c.sch_series_json,
        dn_series_json: c.dn_series_json,
      })),
    [classes],
  );
  return <PipeComputePage pipeClasses={pipeClasses} />;
}
// === 设备台账（P10-C · T3 · TODO-157）===
//
// ⚠️ **与「设备一览」(`/config/asset-list`) 是两件事**：前者列 `ConfigAsset`
// （配置资产），本页列 `EquipmentList`（设备台账）。
export function EquipmentListRoute(): JSX.Element {
  return <EquipmentListPage />;
}

// === 设备表发布向导（批 3 · TODO-312 · ADR-0025）===
//
// ⚠️ **权限在页内自己判**（全局角色 **或** 项目内角色 · B3-1）⇒ ⇒ ⇒
// **不能**套 `RequireRole`（它只认全局角色 ⇒ 纯项目内 `PROJECT_LEAD` 被误判）。
export function EquipListPublishRoute(): JSX.Element {
  return <EquipListPublishPage />;
}

export function PipeLineListRoute(): JSX.Element {
  // ⚠️ **P10-C · T2（TODO-159）**：此前这里拿**占位** project id 去调
  // `GET /projects/{id}/pipe-line-list` ⇒ ⇒ **那个端点根本不存在** ⇒ ⇒ 404
  // （mock 通道有 MSW handler ⇒ 一路绿灯 ⇒ 只有真后端通道抓得到）。
  //
  // ⇒ ⇒ 现在：① **先解析真项目 id**（`useProjectScope` ⇒ 走 `GET /workspaces`）
  // ⇒ ⇒ ② 再按项目取一览表（端点是 P10-C 补的 `GET /projects/{id}/pipe-line-list`
  // ⇒ ⇒ 数据源 = `piping_results`）。
  const { projectId, error: scopeError } = useProjectScope();
  const { data: rows, error: rowsError } = useFetch<PipeLineListRow[]>(
    projectId ? `/api/v1/projects/${projectId}/pipe-line-list` : '',
    [],
    Boolean(projectId),
  );
  if (scopeError) {
    return (
      <Alert
        type="warning"
        showIcon
        message="没有可用的项目作用域"
        description={scopeError}
        data-testid="pipe-line-list-scope-error"
      />
    );
  }
  if (rowsError) {
    return (
      <Alert
        type="error"
        showIcon
        message="管道一览表加载失败"
        description={rowsError}
        data-testid="pipe-line-list-error"
      />
    );
  }
  return <PipeLineListPage rows={rows} />;
}
export function PipeNetRoute(): JSX.Element {
  // 后端暂无拓扑存储端点 ⇒ 先在本地恢复最近导入的拓扑，避免每次进页都是空图。
  const [graph, setGraph] = useState<PipeNetGraph>(() => readTopology());
  return (
    <PipeNetTopologyPage
      graph={graph}
      onImport={(next) => {
        setGraph(next);
        saveTopology(next);
      }}
    />
  );
}
export function PumpRoute(): JSX.Element {
  return <PumpComputePage />;
}

// === P5-1 VESSEL ===
export function VesselRoute(): JSX.Element {
  // OPEN-4-1：移除 streams={[]} 注入，让 Page 走 streamApi 自取（CHECKED 列表）
  return <VesselComputePage />;
}

// === P6-5 前端补课：3 计算页（heating-value / saturation-water-content / cv）===
export function HeatingValueRoute(): JSX.Element {
  return <HeatingValuePage />;
}
export function SaturationWaterContentRoute(): JSX.Element {
  return <SaturationWaterContentPage />;
}
export function CvRoute(): JSX.Element {
  // 同 VesselRoute：streamApi 自取物流列表
  return <CvComputePage />;
}

// === 批 R · TODO-270：冷却塔 Merkel 冷却数（独立新页面）===
export function MerkelRoute(): JSX.Element {
  return <MerkelPage />;
}

// === 计算模块补齐：火炬系统 / 过滤 / 明渠 / 成本估算 ===
export function FlareRoute(): JSX.Element {
  return <FlareComputePage />;
}

export function FiltrationRoute(): JSX.Element {
  return <FiltrationComputePage />;
}

export function OpenChannelRoute(): JSX.Element {
  return <OpenChannelComputePage />;
}

export function CostEstRoute(): JSX.Element {
  return <CostEstComputePage />;
}

export function AaceClass4Route(): JSX.Element {
  return <AaceClass4Page />;
}

// === P5-2 SEP_EQUIP ===
export function SepEquipRoute(): JSX.Element {
  // OPEN-4-2：移除 streams={[]} 注入，让 Page 走 streamApi 自取
  return <SepEquipComputePage />;
}

// === P5-3 PSV ===
export function PsvRoute(): JSX.Element {
  return <PsvComputePage projectStandard="API" />;
}

// === PSV 批 A：呼吸阀选型（4 Tab 合并页）+ AS 1210 ===
export function BreathingValveRoute(): JSX.Element {
  return <BreathingValveHubPage />;
}
export function As1210OverpressureRoute(): JSX.Element {
  return <As1210OverpressurePage />;
}

// === 批 C：浪涌 / 三相分离器 / AS 2360 / 限流装置 / 塔曲线 ===
export function SurgePressureRoute(): JSX.Element {
  return <SurgePressurePage />;
}
export function ThreePhaseSeparatorRoute(): JSX.Element {
  return <ThreePhaseSeparatorPage />;
}
export function As2360Route(): JSX.Element {
  return <As2360Page />;
}
export function RestrictionRoute(): JSX.Element {
  return <RestrictionPage />;
}
export function TowerCurveRoute(): JSX.Element {
  return <TowerCurvePage />;
}

// === P5-4 HEAT ===
import { HeatComputePage } from './heat/HeatComputePage';
export function HeatRoute(): JSX.Element {
  return <HeatComputePage />;
}

// === 石油馏分物性估算（PetroleumService）===
import { PetroleumComputePage } from './petroleum/PetroleumComputePage';
export function PetroleumRoute(): JSX.Element {
  return <PetroleumComputePage />;
}

// === P8 REPORT_BUILDER（b10–b12 / c6）===
//
// 直接挂页面，不套 fixture 包装：这四页自己用 `src/api/reportBuilder.ts`
// 取数（真 client），不像 P3/P4 那批组件要靠路由层喂 mock props。
import { ReportDefinitionListPage } from './report/ReportDefinitionListPage';
import { ReportDefinitionEditorPage } from './report/ReportDefinitionEditorPage';
import { ReportReviewQueuePage } from './report/ReportReviewQueuePage';
import StatusPage from './system/StatusPage';
import { ReportExecutePage } from './report/ReportExecutePage';
import { ReportStylePage } from './report/ReportStylePage';

export function ReportDefinitionListRoute(): JSX.Element {
  return <ReportDefinitionListPage />;
}

export function ReportDefinitionEditorRoute(): JSX.Element {
  return <ReportDefinitionEditorPage />;
}

/** P10-I · T1 · TODO-197：「待我审核」队列（审核者视角）。 */
export function ReportReviewQueueRoute(): JSX.Element {
  return <ReportReviewQueuePage />;
}

/** P10-C · T1b：系统状态页（**只读**）。 */
export function StatusRoute(): JSX.Element {
  return <StatusPage />;
}

export function ReportExecuteRoute(): JSX.Element {
  return <ReportExecutePage />;
}

export function ReportStyleRoute(): JSX.Element {
  return <ReportStylePage />;
}

// === P5-3 PSV 项目标准配置 ===
export function PsvStandardProfileRoute(): JSX.Element {
  return (
    <ProjectScopeGate testId="psv-standard-profile">
      {(projectId) => <PsvStandardProfilePage projectId={projectId} />}
    </ProjectScopeGate>
  );
}

// === P7-6B 冷却水子表 (R1 §7.2 9 类水) ===
import { CoolingWaterPage } from './util/CoolingWaterPage';
export function CoolingWaterRoute(): JSX.Element {
  return <CoolingWaterPage />;
}

// === P7-6B 综合能耗聚合 (R1 §7 分类聚合) ===
import { EnergySummaryAggregatePage } from './util/EnergySummaryAggregatePage';
export function EnergySummaryAggregateRoute(): JSX.Element {
  return <EnergySummaryAggregatePage />;
}

// === F-P2-009 Sprint 3 Audit Query (3 endpoints + 混合 RBAC) ===
import { AuditLogPage } from './audit/AuditLogPage';
export function AuditLogRoute(): JSX.Element {
  return <AuditLogPage />;
}

// === ADMIN 用户管理（P9B-2 · T7 · SPEC §7.20）===
import { UserAdminPage } from './admin/UserAdminPage';
export function UserAdminRoute(): JSX.Element {
  return <UserAdminPage />;
}

// === ADMIN 建项目（P9B-2 · Batch F）===
import { ProjectAdminPage } from './admin/ProjectAdminPage';
export function ProjectAdminRoute(): JSX.Element {
  return <ProjectAdminPage />;
}

// === ADMIN 系统参数（P9B-3 · T5 · SPEC §7.20.1）===
import { SystemSettingsPage } from './admin/SystemSettingsPage';
export function SystemSettingsRoute(): JSX.Element {
  return <SystemSettingsPage />;
}

// === 项目文档 / 向导 ===
//
// ⚠️ **P10-C · T2（TODO-159）**：PMS / BEDD 两页此前调**不存在**的端点
// （`GET /projects/{id}/pms` · `GET /projects/{id}/bedd`）⇒ ⇒ 真后端 404。
//
// ⇒ ⇒ 现在：**不发请求**，页面**明说数据源尚未接入**（占位页）。
// ⇒ ⇒ 理由（不是「懒得做」，是**后端确实没有那两个实体**）：
//   · **PMS**（管道材料规格）：后端**没有**对应表/端点；最接近的是
//     `pipe_classes`（管道等级）⇒ ⇒ 那是**另一个东西**，不能拿来冒充。
//   · **BEDD**：`projects.bedd_json` 这一列**存在**，但**没有任何写入路径**
//     （全仓只有建表迁移提到它）⇒ ⇒ 没有数据可读 ⇒ ⇒ 补一个端点也只能
//     永远返回空 ⇒ ⇒ **不补**（免得造一个「看起来有、其实永远空」的端点）。
// ⚠️ **PMS / BEDD 页面自己取数**（P10-H · T2 · TODO-195）⇒ ⇒
//   项目作用域来自顶栏的选择器（`useProjectScope`）⇒ ⇒ 换项目 ⇒ 页面跟着换。
export function PmsRoute(): JSX.Element {
  return <PmsPage />;
}
export function BeddRoute(): JSX.Element {
  return <BeddPage />;
}
export function WizardRoute(): JSX.Element {
  // ⚠️ **向导不再收 props**（P10-K · W-6）⇒ ⇒ ⇒ 4 步是页面自己的状态
  // ⇒ ⇒ ⇒（建项目 → 项目人员 → 选模板 → 确认）
  return <ProjectWizardPage />;
}

// 类型导出（防止被 tree-shake 误删其它用得上的 page 子集）
export type {
  AllowableStress,
  ComponentProperty,
  ConfigAsset,
  PipeClass,
  PipeClassLite,
  PipeInput,
  PipeLineListRow,
  PipeResult,
  Stream,
  StreamLite,
  ToxicityClass,
};

// === 计算类记录待审核队列 ===
import { PendingApprovalsPage } from './records/PendingApprovalsPage';
export function PendingApprovalsRoute(): JSX.Element {
  return <PendingApprovalsPage />;
}

// === P9B-1 结果记录（SPEC §6.21 · 通用页 + 6 个模块描述符） ===
import { ResultListPage } from './results/ResultListPage';
import { moduleByRecordType } from './results/resultModules';
import type { EditableRecordType } from '../api/records';

/**
 * 6 类结果记录共用**一个**页面 ⇒ 路由只传 `recordType`，
 * 其余（路径 / 主键 / 字段清单）由 `resultModules.ts` 的描述符决定。
 */
export function ResultListRoute({ module }: { module: EditableRecordType }): JSX.Element {
  // ⚠️ **`key` 必须带**：React Router 复用同类型的组件实例 ⇒ 从一个结果页
  // 切到另一个时，`records` state 会**留着上一页的行**，而新页面的
  // `module.pk`（主键名）不同 ⇒ 旧行的主键取不到 ⇒ **一排 undefined 主键**
  // ⇒ React 报「two children with the same key」⇒ 表格还短暂显示**别的模块的行**。
  // ⇒ `key` 让换模块 = 整页重建（state 干净）。
  return <ResultListPage key={module} module={moduleByRecordType(module)} />;
}

// === P9B-1 交付物进度（SPEC §6.24 · 观测面板的宿主）===
import { DeliverableProgressPage } from './deliverables/DeliverableProgressPage';
export function DeliverableProgressRoute(): JSX.Element {
  return <DeliverableProgressPage />;
}

// === TODO-079 签署矩阵管理面（P9A-DLV-011 T3 的前端）===
import { SignatureMatrixPage } from './deliverables/SignatureMatrixPage';
export function SignatureMatrixRoute(): JSX.Element {
  return <SignatureMatrixPage />;
}
