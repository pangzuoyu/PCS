/**
 * 项目作用域 store（P10-H · T1 · TODO-194）。
 *
 * ## 为什么要有它
 *
 * P10-C 的 `useProjectScope` 从 `GET /workspaces` 里取**第一个**有项目的工作区
 * ⇒ ⇒ 一个身份有多个项目时是**猜一个**（真后端通道的种子库里就有两个）
 * ⇒ ⇒ 页面查的是「别的项目」⇒ ⇒ 看着有数据实则不是它。
 *
 * ⇒ ⇒ 真解法：**我能选**。
 *
 * ## 候选项目从哪来（两个来源取并集）
 *
 * | 来源 | 覆盖 | 端点 |
 * |---|---|---|
 * | **我的授权** | 别人建的、我被授权的项目 | `GET /user-projects/me` |
 * | **工作区挂的项目** | 我自己建的（授权行可能是后加的）· **admin** 则是**全部** | `GET /workspaces`（admin 全量）/ `?owner_id={我}`（普通用户） |
 *
 * ⚠️ **为什么 admin 要额外走工作区**：`/user-projects/me` 只返**授权行**
 * ⇒ ⇒ admin 若没有授权行 ⇒ 选择器是空的 ⇒ ⇒ admin 连自己的项目都选不了
 * ⇒ ⇒ 那是**功能回退**（P10-C 的旧口径就是「admin 走工作区全量」）。
 *
 * ## 为什么名字要单独拉
 *
 * `/user-projects/me` 只给 `project_id`（**没有名字**）⇒ ⇒ 名字在
 * `GET /projects/{id}` 的 `ProjectOut.project_name` ⇒ ⇒ 并行拉一次。
 * ⚠️ 拉不到名字**不致命** ⇒ ⇒ 退回 id 前 8 位 ⇒ ⇒ 选择器照常可用。
 *
 * ## 并发
 *
 * `ensureLoaded` **幂等** ⇒ ⇒ 多个组件同时挂载（顶栏 + 页面）只发**一轮**请求。
 */
import { create } from 'zustand';

import { api } from '../api/client';
import { errorText } from '../api/errors';
import { useAuth } from './auth';
import type { components } from '../types/api';

type UserProjectResponse = components['schemas']['UserProjectResponse'];
type ProjectOut = components['schemas']['ProjectOut'];
type WorkspaceOut = components['schemas']['WorkspaceOut'];

/** 选择器里的一项（`project_id` + 显示名 + 我在项目里的角色）。 */
export interface ProjectOption {
  projectId: string;
  name: string;
  roleInProject: string | null;
  /** 项目单位制（`SI` / `US`），来源 `GET /projects/{id}`。 */
  unitSystem?: string;
}

/**
 * 工作区选择器里的一项（批 A3 · T1-a）。
 *
 * ⚠️ **候选是怎么来的**（**两个来源的并集**）：
 *
 * | 来源 | 覆盖 | 端点 |
 * |---|---|---|
 * | **项目自带的正式工作区** | 任何被授权的用户 | `GET /projects/{id}` ⇒ `ProjectOut.workspace_id` |
 * | **我自己拥有**且挂该项目下的 | 我的 PERSONAL / TEMPORARY | `GET /workspaces` |
 *
 * ⚠️ **为什么必须有来源 ①**：`GET /workspaces` 对**非 admin 只列自己拥有的**
 * ⇒ ⇒ ⇒ 别人建的项目 ⇒ 前端**拿不到**它的工作区 ⇒ ⇒ ⇒ 只能发**占位 id**
 * ⇒ ⇒ ⇒ `projects.workspace_id` 是**非 admin 拿到项目工作区的唯一入口**。
 *
 * ⚠️ **为什么不列「别人的 PERSONAL / TEMPORARY」**：那是别人的个人暂存区
 * ⇒ ⇒ ⇒ 刻意不给（**口径**，不是缺陷）。
 */
export interface WorkspaceOption {
  workspaceId: string;
  name: string;
  /** `FORMAL` / `PERSONAL` / `TEMPORARY`。 */
  workspaceType: string;
  projectId: string | null;
}

interface ProjectScopeState {
  projects: ProjectOption[];
  currentProjectId: string | null;
  /** 当前项目下的**工作区候选**（选择器渲染用）。 */
  workspaces: WorkspaceOption[];
  /** 当前选中的工作区 id（`null` ⇒ 没有可用工作区 ⇒ 消费方**别发**要 workspace 的请求）。 */
  currentWorkspaceId: string | null;
  loading: boolean;
  error: string | null;
  /** 拉一次（幂等 ⇒ 并发调用只发一轮请求）。 */
  ensureLoaded: () => Promise<void>;
  /** 换项目（用户操作）⇒ ⇒ ⇒ 工作区候选跟着重算。 */
  selectProject: (projectId: string) => void;
  /** 换工作区（用户操作）。 */
  selectWorkspace: (workspaceId: string) => void;
  /**
   * **强制重拉**候选列表（P10-K · W-16）。
   *
   * ⚠️ **为什么需要**：`ensureLoaded` 是**每会话一次** ⇒ ⇒ ⇒ 刚建的项目
   * **不会**出现在候选里 ⇒ ⇒ ⇒ 「去项目录 BEDD」就没有明确目标 ⇒ ⇒ ⇒
   * ⇒ ⇒ 刷一次 ⇒ ⇒ ⇒ 候选里才有它。
   */
  refresh: () => Promise<void>;
  /** 登出 / 换身份 ⇒ 清干净。 */
  reset: () => void;
}

/** 正在飞的那一轮请求 ⇒ ⇒ 幂等的实现抓手。 */
let inflight: Promise<void> | null = null;

/**
 * **世代号**（登出 / 换身份 ⇒ ⇒ 加一）。
 *
 * ⚠️ **为什么需要它**：登出时 `reset()` 把 store 清干净了 ⇒ ⇒ 但**在飞的那一轮
 * 请求**还活着 ⇒ ⇒ 它回来时会把**上一个身份**的项目清单**写回** store
 * ⇒ ⇒ 下一个身份登录后 ⇒ ⇒ 顶栏会**闪一下上一个身份的项目名**。
 *
 * ⇒ ⇒ 在飞的那轮**写盘前**比一下世代号 ⇒ ⇒ 不是自己那一代的响应 ⇒ ⇒ **丢弃**。
 */
let epoch = 0;

/**
 * **我自己拥有的**工作区（`GET /workspaces` 的结果 · 只留 ACTIVE）。
 *
 * ⚠️ **为什么是模块级而不是 state**：它只是**算候选的原料** ⇒ ⇒ ⇒
 * 真正给 UI 的是 `workspaces`（当前项目的候选）⇒ ⇒ ⇒ 原料不必进 state
 * ⇒ ⇒ ⇒ 但 `reset()` 必须清掉（换身份 ⇒ 上一身份的工作区不能留）。
 */
let ownWorkspaces: WorkspaceOption[] = [];

/** 项目 id ⇒ 它自带的正式工作区 id（`GET /projects/{id}` 的 `workspace_id`）。 */
const projectWorkspaceIds = new Map<string, string>();

/** 项目 id ⇒ 项目单位制（`GET /projects/{id}` 的 `unit_system`）。 */
const projectUnitSystems = new Map<string, string>();

/**
 * 工作区候选的**序号**（换项目 ⇒ 重算 ⇒ 只认最后一次）。
 *
 * ⚠️ **为什么需要**：连点两个项目 ⇒ 两个 `buildWorkspaces` **并发** ⇒ ⇒ ⇒
 * 先发的可能后到 ⇒ ⇒ ⇒ 慢的那次会把**旧项目**的工作区写回来
 * ⇒ ⇒ ⇒ 序号大者胜。
 */
let wsSeq = 0;

function httpStatus(err: unknown): number | undefined {
  return (err as { response?: { status?: number } })?.response?.status;
}

/** 候选项目 id（授权 ∪ 工作区挂的项目），带我在项目里的角色。 */
async function fetchCandidateIds(): Promise<Map<string, string | null>> {
  const { userId, role } = useAuth.getState();
  const out = new Map<string, string | null>();

  // ① 我的授权
  try {
    const { data } = await api.get<UserProjectResponse[]>('/user-projects/me');
    for (const row of data ?? []) {
      if (!out.has(row.project_id)) out.set(row.project_id, row.role_in_project ?? null);
    }
  } catch (err) {
    // ⚠️ **403 不吞成「空」**：那是「这个身份读不了授权列表」
    //    （角色闸只放 DESIGNER+）⇒ ⇒ 后面没有候选时才报出来。
    if (httpStatus(err) !== 403) throw err;
  }

  // ② 工作区挂的项目（admin 全量 / 普通用户只看自己的）
  try {
    const { data } = await api.get<WorkspaceOut[]>('/workspaces', {
      params: role === 'SYSTEM_ADMIN' || !userId ? undefined : { owner_id: userId },
    });
    for (const row of data ?? []) {
      // ⚠️ **顺手把「我自己的工作区」记下来** ⇒ ⇒ ⇒ 工作区选择器的候选之一
      //    （只留 ACTIVE ⇒ 归档的工作区不给选）
      if (row.status === 'ACTIVE') {
        ownWorkspaces.push({
          workspaceId: row.workspace_id,
          name: row.name,
          workspaceType: row.workspace_type,
          projectId: row.project_id ?? null,
        });
      }
      if (row.project_id && !out.has(row.project_id)) out.set(row.project_id, null);
    }
  } catch (err) {
    // ⚠️ **只有 403 才退**（= 「不传 owner_id 需要 SYSTEM_ADMIN」）
    // ⇒ ⇒ 其它错误（401 / 网络 / 500）**原样抛** ⇒ ⇒ 不被误吞。
    if (httpStatus(err) !== 403) throw err;
  }

  return out;
}

/** 并行拉项目名 + **项目自带的正式工作区 id**（拉不到 ⇒ 退回 id 前 8 位，不致命）。 */
async function fetchNames(ids: string[]): Promise<Map<string, string>> {
  const names = new Map<string, string>();
  await Promise.all(
    ids.map(async (id) => {
      try {
        const { data } = await api.get<ProjectOut>(`/projects/${id}`);
        names.set(id, data.project_name || id.slice(0, 8));
        if (typeof data.unit_system === 'string') {
          projectUnitSystems.set(id, data.unit_system);
        }
        // ⚠️ **项目自带的正式工作区**（批 A3 · T1-a）⇒ ⇒ ⇒ 非 admin 也能拿到
        //    （`GET /workspaces` 对非 admin 只列自己拥有的 ⇒ ⇒ ⇒ 拿不到它）
        if (typeof data.workspace_id === 'string') {
          projectWorkspaceIds.set(id, data.workspace_id);
        }
      } catch {
        names.set(id, id.slice(0, 8));
      }
    }),
  );
  return names;
}

/**
 * 拉**单个**工作区的详情（`GET /workspaces/{id}`）。
 *
 * ⚠️ **为什么需要单独拉**：项目自带的正式工作区**未必在** `GET /workspaces` 的
 * 结果里（它属于项目，不属于我）⇒ ⇒ ⇒ 要它的**名字 / 类型**只能按 id 取。
 * ⇒ ⇒ ⇒ 授权面：`require_workspace_access_or_404` ⇒ **对项目有授权行的人可读**
 * ⇒ ⇒ ⇒ 非 admin 拿得到（这是本设计成立的前提）。
 *
 * ⚠️ **拉不到不致命** ⇒ ⇒ ⇒ 退回「项目正式工作区」这个兜底标签。
 */
async function fetchWorkspaceDetail(workspaceId: string): Promise<WorkspaceOption | null> {
  try {
    const { data } = await api.get<WorkspaceOut>(`/workspaces/${workspaceId}`);
    return {
      workspaceId: data.workspace_id,
      name: data.name,
      workspaceType: data.workspace_type,
      projectId: data.project_id ?? null,
    };
  } catch {
    return null;
  }
}

/** 算出「当前项目下的工作区候选」+ 默认选中的那个。 */
async function buildWorkspaces(projectId: string): Promise<{
  workspaces: WorkspaceOption[];
  current: string | null;
}> {
  const list: WorkspaceOption[] = [];
  const projectWsId = projectWorkspaceIds.get(projectId);

  // ① 项目自带的正式工作区（**别的用户建的项目也有** ⇒ 非 admin 的唯一入口）
  if (projectWsId) {
    const detail = await fetchWorkspaceDetail(projectWsId);
    list.push(
      detail ?? {
        workspaceId: projectWsId,
        name: '项目正式工作区',
        workspaceType: 'FORMAL',
        projectId,
      },
    );
  }

  // ② 我自己拥有且挂该项目下的（PERSONAL / TEMPORARY 之类）
  for (const w of ownWorkspaces) {
    if (w.projectId !== projectId) continue;
    if (list.some((x) => x.workspaceId === w.workspaceId)) continue;
    list.push(w);
  }

  // ⚠️ 默认选中 = **项目自带的那个**（FORMAL）⇒ ⇒ ⇒ 其余按接口序
  const current =
    (projectWsId && list.some((x) => x.workspaceId === projectWsId)
      ? projectWsId
      : null) ?? list[0]?.workspaceId ?? null;
  return { workspaces: list, current };
}


export const useProjectScopeStore = create<ProjectScopeState>((set, get) => ({
  projects: [],
  currentProjectId: null,
  workspaces: [],
  currentWorkspaceId: null,
  loading: false,
  error: null,

  ensureLoaded: async () => {
    if (inflight) return inflight;
    const myEpoch = epoch;
    /** 不是自己那一代的响应 ⇒ ⇒ 丢弃（登出 / 换身份了）。 */
    const stale = (): boolean => epoch !== myEpoch;
    const run = async (): Promise<void> => {
      set({ loading: true, error: null });
      // ⚠️ **每轮重算 ⇒ 先清原料**（否则上一轮的「我自己的工作区」会累积）
      ownWorkspaces = [];
      projectWorkspaceIds.clear();
      projectUnitSystems.clear();
      try {
        const candidates = await fetchCandidateIds();
        if (stale()) return;
        const ids = [...candidates.keys()];
        if (ids.length === 0) {
          set({
            projects: [],
            currentProjectId: null,
            workspaces: [],
            currentWorkspaceId: null,
            loading: false,
            error: '当前身份没有可用的项目作用域',
          });
          return;
        }
        const names = await fetchNames(ids);
        if (stale()) return;
        const projects: ProjectOption[] = ids.map((id) => ({
          projectId: id,
          name: names.get(id) ?? id.slice(0, 8),
          roleInProject: candidates.get(id) ?? null,
          unitSystem: projectUnitSystems.get(id) ?? 'SI',
        }));

        // ⚠️ **选中项的优先级**：已选（还在列表里）> env hint > 第一个
        const hint = import.meta.env.VITE_PROJECT_ID;
        const current = get().currentProjectId;
        const next =
          (current && projects.some((p) => p.projectId === current) ? current : null) ??
          (hint && projects.some((p) => p.projectId === hint) ? hint : null) ??
          projects[0].projectId;

        const seq = (wsSeq += 1);
        const ws = await buildWorkspaces(next);
        if (stale()) return;
        // ⚠️ **只认最后一次重算**（连点两个项目 ⇒ 慢的那次不能覆盖）
        if (seq !== wsSeq) return;
        set({
          projects,
          currentProjectId: next,
          workspaces: ws.workspaces,
          currentWorkspaceId: ws.current,
          loading: false,
          error: null,
        });
      } catch (err) {
        if (stale()) return;
        set({
          projects: [],
          currentProjectId: null,
          workspaces: [],
          currentWorkspaceId: null,
          loading: false,
          error: errorText(err, '解析项目作用域失败'),
        });
      }
    };
    inflight = run().finally(() => {
      inflight = null;
    });
    return inflight;
  },

  selectProject: (projectId: string) => {
    set({ currentProjectId: projectId });
    // ⚠️ **工作区候选跟着项目走** ⇒ ⇒ ⇒ 换项目 ⇒ 重算候选 + 重选默认那个
    const seq = (wsSeq += 1);
    void buildWorkspaces(projectId).then((ws) => {
      if (seq !== wsSeq) return;
      set({ workspaces: ws.workspaces, currentWorkspaceId: ws.current });
    });
  },

  selectWorkspace: (workspaceId: string) => {
    set({ currentWorkspaceId: workspaceId });
  },

  refresh: async () => {
    // ⚠️ **先等在飞的那一轮** ⇒ ⇒ ⇒ 再重跑 ⇒ ⇒ ⇒ 否则两轮并发 ⇒ ⇒ ⇒
    //   旧的那轮可能**后到** ⇒ ⇒ ⇒ ⇒ 把旧清单写回 store。
    if (inflight) {
      try {
        await inflight;
      } catch {
        /* 上一轮失败不影响刷新 */
      }
    }
    inflight = null;
    return get().ensureLoaded();
  },

  reset: () => {
    // ⚠️ **世代号 + 1** ⇒ ⇒ 在飞的那一轮回来时**丢弃**（否则会把上一个身份的
    // 项目清单写回 store ⇒ ⇒ 下一个身份登录后顶栏闪一下别人的项目名）。
    epoch += 1;
    inflight = null;
    wsSeq += 1;
    ownWorkspaces = [];
    projectWorkspaceIds.clear();
    projectUnitSystems.clear();
    set({
      projects: [],
      currentProjectId: null,
      workspaces: [],
      currentWorkspaceId: null,
      loading: false,
      error: null,
    });
  },
}));
