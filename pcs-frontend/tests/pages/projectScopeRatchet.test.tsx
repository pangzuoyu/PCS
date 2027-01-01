/**
 * **项目 / 工作区作用域**的棘轮（批 A3 · T1-d · TODO-167）。
 *
 * ## 本文件钉的规则
 *
 * 1. **静态**：`src/pages/**` 里**裸** `PROJECT_ID` 出现次数 = **0**
 *    （口径：排除 `PLACEHOLDER_` / `MOCK_` / `VITE_` 前缀 ⇒ ⇒ mock 自己的
 *    `src/mocks/seed/ids.ts` 常量**不算**）。
 * 2. **动态（热页 · HEAT）**：
 *    - 没有作用域 ⇒ ⇒ **零请求** + 显示作用域说明（不是发占位 id）；
 *    - 有作用域 ⇒ ⇒ 提交体的 `project_id` / `workspace_id` 是**真值**；
 *    - **切换工作区** ⇒ ⇒ 下一次提交体的 `workspace_id` **跟着变**
 *      （⚠️ 「mount 时定格」的债就在这里）。
 * 3. **动态（冷页 · 冷却水子表）**：同样「没有作用域 ⇒ 零请求」。
 *
 * ## 为什么静态 + 动态两条都要
 *
 * 静态那条抓「**新写**的页面又用了占位 id」（数量级：一眼看全仓）；
 * 动态那条抓「作用域在某个时机**没到位**（解析中 / 失败）⇒ 页面仍然发了请求」
 * —— ⚠️ 这正是占位 id 的**真实成因**（不是「忘了换常量」）。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

// ---------------------------------------------------------------------------
// ① 静态棘轮：`src/pages/**` 里没有裸 `PROJECT_ID`
// ---------------------------------------------------------------------------

const SRC_PAGES = resolve(__dirname, '../../src/pages');

function walk(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) out.push(...walk(full));
    else if (full.endsWith('.tsx') || full.endsWith('.ts')) out.push(full);
  }
  return out;
}

/** 去掉注释行（口径：注释里提到历史常量**不算**违规）。 */
function codeLines(text: string): string[] {
  return text
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l.length > 0 && !l.startsWith('*') && !l.startsWith('//') && !l.startsWith('/*'));
}

describe('棘轮 · src/pages/** 不许再出现裸 PROJECT_ID', () => {
  it('裸 `PROJECT_ID` 出现次数 = 0', () => {
    const offenders: string[] = [];
    for (const file of walk(SRC_PAGES)) {
      const hits = codeLines(readFileSync(file, 'utf8')).filter(
        (l) =>
          /(?<!PLACEHOLDER_)(?<!MOCK_)(?<!VITE_)\bPROJECT_ID\b/.test(l) &&
          !l.includes('PLACEHOLDER_PROJECT_ID') &&
          !l.includes('MOCK_PROJECT_ID'),
      );
      if (hits.length) offenders.push(`${file.replace(SRC_PAGES, 'src/pages')}: ${hits.join(' | ')}`);
    }
    expect(offenders).toEqual([]);
  });
});

// ---------------------------------------------------------------------------
// ② 动态：HEAT（热页 · 要发 workspace_id）
// ---------------------------------------------------------------------------

const scopeState = {
  projectId: 'proj-real' as string | null,
  workspaceId: 'ws-real' as string | null,
  error: null as string | null,
};

vi.mock('../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: scopeState.projectId,
    workspaceId: scopeState.workspaceId,
    projects: [],
    workspaces: [],
    loading: false,
    error: scopeState.error,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

const list = vi.fn().mockResolvedValue([]);
const importHtri = vi.fn().mockResolvedValue({
  calc_id: 'h1',
  calc_type: 'HEAT',
  project_id: 'proj-real',
  tag_number: 'E-201',
  equipment_no: 'E-201',
  equipment_name: '换热器',
  exchanger_category: 'SHELL_TUBE',
  duty_w: 1000,
  record_hash: 'h1hash',
  output_json: {},
});

vi.mock('../../src/api/stream', () => ({
  streamApi: { list: (...args: unknown[]) => list(...args) },
}));
vi.mock('../../src/api/heat', () => ({
  heatApi: {
    importHtri: (...args: unknown[]) => importHtri(...args),
    get: vi.fn(),
    estimateWeight: vi.fn(),
  },
}));

import { HeatComputePage } from '../../src/pages/heat/HeatComputePage';
import { CoolingWaterPage } from '../../src/pages/util/CoolingWaterPage';

const listHeatExchange = vi.fn().mockResolvedValue([]);
const createHeatExchange = vi.fn().mockResolvedValue({});
vi.mock('../../src/api/util', async (orig) => {
  const actual = (await orig()) as Record<string, unknown>;
  return {
    ...actual,
    utilApi: {
      ...(actual.utilApi as object),
      listHeatExchange: (...args: unknown[]) => listHeatExchange(...args),
      createHeatExchange: (...args: unknown[]) => createHeatExchange(...args),
    },
  };
});

beforeEach(() => {
  scopeState.projectId = 'proj-real';
  scopeState.workspaceId = 'ws-real';
  scopeState.error = null;
  list.mockClear();
  importHtri.mockClear();
  listHeatExchange.mockClear();
  createHeatExchange.mockClear();
});


/** 填必填项（设备位号 / 业务 tag / 换热器类型）。 */
function fillRequiredFields(): void {
  const inputs = screen.getAllByPlaceholderText('E-201');
  fireEvent.change(inputs[0], { target: { value: 'E-201' } });
  fireEvent.change(inputs[1], { target: { value: 'E-201' } });
  fireEvent.click(screen.getByText('SHELL_TUBE（管壳式）'));
}

describe('HEAT 页 — 作用域闸门', () => {
  it('没有作用域 ⇒ **零请求** + 显示作用域说明（不是发占位 id）', async () => {
    scopeState.projectId = null;
    scopeState.workspaceId = null;
    scopeState.error = '当前身份没有可用的项目作用域';
    render(<HeatComputePage />);
    expect(screen.getByTestId('scope-error')).toBeTruthy();
    await waitFor(() => expect(list).not.toHaveBeenCalled());
  });

  it('有作用域 ⇒ 物流列表按**真 project id** 取', async () => {
    render(<HeatComputePage />);
    await waitFor(() => expect(list).toHaveBeenCalledWith('proj-real'));
  });

  it('导入 ⇒ 提交体的 `project_id` / `workspace_id` 是**真值**', async () => {
    render(<HeatComputePage />);
    // 上传区在「HTRI 导入与重量估算」标签页里（默认展示工艺计算页）
    fireEvent.click(screen.getByText('HTRI 导入与重量估算'));
    const file = new File(['x'], 'a.txt', { type: 'text/plain' });
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });
    await waitFor(() => expect(screen.getByText(/已选择：a\.txt/)).toBeTruthy());
    // 填必填项
    fillRequiredFields();
    fireEvent.click(screen.getByText('导入 HTRI'));
    await waitFor(() => expect(importHtri).toHaveBeenCalled());
    const body = importHtri.mock.calls[0][0] as Record<string, unknown>;
    expect(body.project_id).toBe('proj-real');
    expect(body.workspace_id).toBe('ws-real');
  });

  it('**切换工作区** ⇒ 下一次提交体的 `workspace_id` 跟着变（不是 mount 时定格）', async () => {
    const { rerender } = render(<HeatComputePage />);
    scopeState.workspaceId = 'ws-other';
    rerender(<HeatComputePage />);
    fireEvent.click(screen.getByText('HTRI 导入与重量估算'));
    const file = new File(['x'], 'a.txt', { type: 'text/plain' });
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });
    await waitFor(() => expect(screen.getByText(/已选择：a\.txt/)).toBeTruthy());
    fillRequiredFields();
    fireEvent.click(screen.getByText('导入 HTRI'));
    await waitFor(() => expect(importHtri).toHaveBeenCalled());
    const body = importHtri.mock.calls[0][0] as Record<string, unknown>;
    expect(body.workspace_id).toBe('ws-other');
  });
});

describe('冷却水子表（冷页） — 作用域闸门', () => {
  it('没有作用域 ⇒ **零请求**（列表不取、创建也拒）', async () => {
    scopeState.projectId = null;
    scopeState.workspaceId = null;
    scopeState.error = '当前身份没有可用的项目作用域';
    render(<CoolingWaterPage />);
    await waitFor(() => expect(listHeatExchange).not.toHaveBeenCalled());
    expect(createHeatExchange).not.toHaveBeenCalled();
  });

  it('有作用域 ⇒ 列表按**真 project_id / workspace_id** 取', async () => {
    render(<CoolingWaterPage />);
    await waitFor(() =>
      expect(listHeatExchange).toHaveBeenCalledWith({
        project_id: 'proj-real',
        workspace_id: 'ws-real',
      }),
    );
  });
});
