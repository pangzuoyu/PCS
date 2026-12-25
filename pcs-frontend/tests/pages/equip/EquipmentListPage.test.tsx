/**
 * EquipmentListPage 测试（P10-C · T3 · TODO-157）。
 *
 * ## 本文件钉的规则
 *
 * 1. **种子设备可见**（`P-101A/B` —— 与后端种子
 *    `seed_e2e_flows.py::FLOW_EQUIPMENT_TAG` 逐字一致）。
 * 2. **请求带 `project_id`**（设备台账是**项目作用域**的数据 ⇒ ⇒ 不带项目
 *    ⇒ 后端返回的是「全部项目」的设备 ⇒ ⇒ 跨项目读）。
 * 3. **类型过滤是前端的**（后端 `GET /equipment-list` **没有** type_code 过滤）
 *    ⇒ ⇒ 不编一个后端不支持的参数。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { EquipmentListPage } from '../../../src/pages/equip/EquipmentListPage';
import { equipListApi } from '../../../src/api/equipList';
import { beddApi } from '../../../src/api/pms';
import { useProjectScope } from '../../../src/hooks/useProjectScope';
import { seedEquipmentList } from '../../../src/mocks/seed/equipment';
import type { components } from '../../../src/types/api';

type EquipListResponse = components['schemas']['EquipListResponse'];

vi.mock('../../../src/api/equipList', () => ({
  equipListApi: { list: vi.fn(), get: vi.fn(), setPowerReference: vi.fn() },
}));

vi.mock('../../../src/api/pms', () => ({
  beddApi: { get: vi.fn() },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

const list = vi.mocked(equipListApi.list);
const setPowerReference = vi.mocked(equipListApi.setPowerReference);
const beddGet = vi.mocked(beddApi.get);
const scope = vi.mocked(useProjectScope);

beforeEach(() => {
  list.mockReset();
  setPowerReference.mockReset();
  beddGet.mockReset();
  scope.mockReset();
  scope.mockReturnValue({
    projectId: '00000000-0000-0000-0000-000000000001',
    projects: [],
    loading: false,
    error: null,
    workspaceId: 'w1',
    workspaces: [],
    selectWorkspace: vi.fn(),
    selectProject: vi.fn(),
  });
  list.mockResolvedValue({
    items: seedEquipmentList,
    total: seedEquipmentList.length,
    limit: 200,
    offset: 0,
  });
});

describe('EquipmentListPage — 渲染 (P10-C · T3)', () => {
  it('渲染表格 + **种子设备 P-101A/B 可见**', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(3);
    });
    expect(screen.getByText('P-101A/B')).toBeTruthy();
    expect(screen.getByText('E2E 种子泵')).toBeTruthy();
  });

  it('⚠️ **请求带 project_id**（设备台账是项目作用域的数据）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => expect(list).toHaveBeenCalled());
    expect(list).toHaveBeenCalledWith(
      expect.objectContaining({ project_id: '00000000-0000-0000-0000-000000000001' }),
    );
  });

  it('计数 Tag 显示「过滤后 / 总数」', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(screen.getByTestId('equipment-count').textContent).toBe('3 / 3');
    });
  });
});

describe('EquipmentListPage — 筛选', () => {
  it('按类型过滤（前端过滤）→ 只剩 PUMP 一行', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(3);
    });
    fireEvent.change(screen.getByTestId('equipment-filter-type'), {
      target: { value: 'PUMP' },
    });
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(1);
    });
    expect(screen.getByText('P-101A/B')).toBeTruthy();
  });

  it('按来源筛选（**后端**过滤）⇒ 请求带 source_module', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => expect(list).toHaveBeenCalled());
    // ⚠️ antd Select 的弹层走 portal ⇒ 在 `.ant-select-dropdown` 里找选项
    const box = screen.getByTestId('equipment-filter-source');
    const selector = box.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => expect(document.querySelector('.ant-select-dropdown')).toBeTruthy());
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown).getByText('HEAT').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    await waitFor(() => {
      expect(list).toHaveBeenLastCalledWith(expect.objectContaining({ source_module: 'HEAT' }));
    });
  });

  it('来源下拉 = 后端 8 个模块（含 COOL_TOWER / PSYCHRO / OPEN_CHANNEL，无 MANUAL）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => expect(list).toHaveBeenCalled());
    const box = screen.getByTestId('equipment-filter-source');
    const selector = box.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => expect(document.querySelector('.ant-select-dropdown')).toBeTruthy());
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const labels = Array.from(dropdown.querySelectorAll('.ant-select-item')).map(
      (el) => el.textContent,
    );
    expect(labels).toEqual([
      '全部来源',
      'PUMP',
      'VESSEL',
      'HEAT',
      'PSV',
      'CV',
      'COOL_TOWER',
      'PSYCHRO',
      'OPEN_CHANNEL',
    ]);
    expect(labels).not.toContain('MANUAL');
  });
});

describe('EquipmentListPage — 设备状态词表（TODO-239）', () => {
  /**
   * 状态筛选下拉的选项。
   *
   * ⚠️ antd Select 的弹层走 portal ⇒ 在 `.ant-select-dropdown` 里找选项。
   */
  async function openStatusDropdown(): Promise<HTMLElement> {
    const box = screen.getByTestId('equipment-filter-status');
    const selector = box.querySelector('.ant-select-selector') as HTMLElement;
    fireEvent.mouseDown(selector);
    await waitFor(() => expect(document.querySelector('.ant-select-dropdown')).toBeTruthy());
    return document.querySelector('.ant-select-dropdown') as HTMLElement;
  }

  it('⚠️ 下拉是 **5 个中文标签 + 「全部状态」**（不是 A/B/C/D 短码）', async () => {
    render(<EquipmentListPage />);
    const dropdown = await openStatusDropdown();
    const labels = Array.from(dropdown.querySelectorAll('.ant-select-item')).map(
      (el) => el.textContent,
    );
    expect(labels).toEqual(['全部状态', '新建', '已有', '删除', '修改', '预留']);
  });

  it('表格「设备状态」列显示**中文标签**（不是短码）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(3);
    });
    const row = document.querySelector('[data-tag-number="P-101A/B"]');
    // ⚠️ 只看**状态那一格**（第 10 列，index 9）—— 整行文本里有的是
    //    位号/型号等短码 ⇒ 拿整行断言「不含 N」会误伤。
    const statusCell = row?.querySelectorAll('td')[9];
    expect(statusCell?.textContent).toBe('新建');
  });

  it('按状态筛选 ⇒ 请求带 `equipment_status`（后端过滤）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => expect(list).toHaveBeenCalled());
    const dropdown = await openStatusDropdown();
    const option = within(dropdown).getByText('已有').closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    await waitFor(() => {
      expect(list).toHaveBeenLastCalledWith(
        expect.objectContaining({ equipment_status: 'E' }),
      );
    });
  });
});

describe('EquipmentListPage — 「同步」列（ADR-0025 · TODO-014）', () => {
  /**
   * 找某一行的「同步」单元格内容。
   *
   * ⚠️ 行定位用 `data-tag-number`（页面上有）⇒ ⇒ ⇒ 不靠行序（会随 seed 变动）。
   */
  function syncCellOf(tagNumber: string): HTMLElement | null {
    const row = document.querySelector(`[data-tag-number="${tagNumber}"]`);
    if (!row) return null;
    const cell = row.querySelector('td.equipment-sync-cell');
    if (cell) return cell as HTMLElement;
    // 兼容未标记 data-testid 的旧渲染：取同步列（倒数第 3 列）
    const cells = row.querySelectorAll('td');
    return (cells[cells.length - 3] as HTMLElement) ?? null;
  }

  it('`actual_data_status == NEED_RECALC` ⇒ 「需重算」（**优先于**「同步中」）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(3);
    });
    // ⚠️ seed 的 E-201 同时是 STALE 源 + CHECKED 设备 ⇒ 若不做优先级
    //    ⇒ ⇒ 「同步中」与「需重算」会同时出现 ⇒ ⇒ ⇒ 语义不清。
    const cell = syncCellOf('E-201');
    expect(cell?.querySelector('[data-testid="equipment-sync-needs-recalc"]')).toBeTruthy();
    expect(cell?.querySelector('[data-testid="equipment-sync-in-progress"]')).toBeFalsy();
  });

  it('来源已变（STALE）而设备仍 CHECKED ⇒ 「同步中」', async () => {
    const row: EquipListResponse = {
      ...seedEquipmentList[0],
      tag_number: 'X-SYNC-1',
      sign_status: 'CHECKED',
      actual_data_status: 'CONFIRMED',
      source_sign_status: 'STALE',
    };
    list.mockResolvedValue({
      items: [row],
      total: 1,
      limit: 200,
      offset: 0,
    });
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(
        document.querySelector('[data-testid="equipment-sync-in-progress"]'),
      ).toBeTruthy();
    });
  });

  it('⚠️ **两个事实缺一不可**：来源 STALE 但设备已 IN_APPROVAL ⇒ 不是「同步中」', async () => {
    // ADR-0025 的中间态 = 「来源已变」**且**「设备仍 CHECKED」
    // ⇒ ⇒ ⇒ 只看来源 ⇒ 会把「设备自己也在流转」的行误标成同步中。
    const row: EquipListResponse = {
      ...seedEquipmentList[0],
      tag_number: 'X-SYNC-2',
      sign_status: 'IN_APPROVAL',
      actual_data_status: 'CONFIRMED',
      source_sign_status: 'STALE',
    };
    list.mockResolvedValue({ items: [row], total: 1, limit: 200, offset: 0 });
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(1);
    });
    expect(document.querySelector('[data-testid="equipment-sync-in-progress"]')).toBeFalsy();
  });

  it('来源行不存在（null）⇒ 不显示任何标记（「不知道」≠「同步中」）', async () => {
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-row"]').length).toBe(3);
    });
    const cell = syncCellOf('P-101A/B');
    expect(cell?.textContent).toContain('—');
    expect(cell?.querySelector('[data-testid="equipment-sync-in-progress"]')).toBeFalsy();
    expect(cell?.querySelector('[data-testid="equipment-sync-needs-recalc"]')).toBeFalsy();
  });
});

describe('EquipmentListPage — 动力配置引用 BEDD 电力规格', () => {
  const spec = {
    key: 'elec_1',
    name: '低压电机 380V',
    load_type: 'MOTOR',
    min_power_kw: 1,
    max_power_kw: 160,
    voltage_v: 380,
    secondary_voltage_v: null,
    phases: 3,
    wires: 3,
    frequency_hz: 50,
    earthing: 'TN-S',
    notes: null,
  };

  it('表格显示已引用的电力规格 key 与电压/频率/相数', async () => {
    const row: EquipListResponse = {
      ...seedEquipmentList[0],
      power_reference: {
        electrical_spec_key: 'elec_1',
        load_type: 'MOTOR',
        voltage_v: 380,
        secondary_voltage_v: null,
        phases: 3,
        wires: 3,
        frequency_hz: 50,
        earthing: 'TN-S',
        notes: null,
      },
    };
    list.mockResolvedValue({ items: [row], total: 1, limit: 200, offset: 0 });
    render(<EquipmentListPage />);
    await waitFor(() => expect(screen.getByTestId('equipment-power-reference')).toBeTruthy());
    expect(screen.getByTestId('equipment-power-reference').textContent).toContain('elec_1');
    expect(screen.getByTestId('equipment-power-reference').textContent).toContain('380V');
    expect(screen.getByTestId('equipment-power-reference').textContent).toContain('50Hz');
  });

  it('打开动力配置弹窗 → 选择 BEDD 电力规格 → PATCH 引用并更新行', async () => {
    beddGet.mockResolvedValue({
      project_id: '00000000-0000-0000-0000-000000000001',
      document: { utilities: { electrical_specs: [spec] } },
      updated_at: null,
      active_version_no: 1,
      active_applied_at: null,
      pending_revision: null,
    } as unknown as Awaited<ReturnType<typeof beddApi.get>>);
    const updated: EquipListResponse = {
      ...seedEquipmentList[0],
      power_reference: {
        electrical_spec_key: 'elec_1',
        load_type: 'MOTOR',
        voltage_v: 380,
        secondary_voltage_v: null,
        phases: 3,
        wires: 3,
        frequency_hz: 50,
        earthing: 'TN-S',
        notes: null,
      },
    };
    setPowerReference.mockResolvedValue(updated);

    render(<EquipmentListPage />);
    await waitFor(() => expect(screen.getAllByTestId('equipment-power-config').length).toBe(3));
    fireEvent.click(screen.getAllByTestId('equipment-power-config')[0]);
    await waitFor(() =>
      expect(document.querySelector('[data-testid="equipment-power-spec-select"]')).toBeTruthy(),
    );
    const select = document.querySelector('[data-testid="equipment-power-spec-select"]') as HTMLElement;
    fireEvent.mouseDown(select.querySelector('.ant-select-selector') as HTMLElement);
    await waitFor(() => expect(document.querySelector('.ant-select-dropdown')).toBeTruthy());
    const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
    const option = within(dropdown)
      .getByText(/低压电机 380V/)
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    const preview = await screen.findByTestId('equipment-power-preview');
    expect(preview.textContent).toContain('380 V');
    fireEvent.click(screen.getByText(/保\s*存/));
    await waitFor(() =>
      expect(setPowerReference).toHaveBeenCalledWith(seedEquipmentList[0].equipment_id, {
        electrical_spec_key: 'elec_1',
      }),
    );
  });

  it('当前 BEDD 无电力规格 ⇒ 显示空状态提示', async () => {
    beddGet.mockResolvedValue({
      project_id: '00000000-0000-0000-0000-000000000001',
      document: { utilities: {} },
      updated_at: null,
      active_version_no: null,
      active_applied_at: null,
      pending_revision: null,
    } as unknown as Awaited<ReturnType<typeof beddApi.get>>);
    render(<EquipmentListPage />);
    await waitFor(() => expect(screen.getAllByTestId('equipment-power-config').length).toBe(3));
    fireEvent.click(screen.getAllByTestId('equipment-power-config')[0]);
    await waitFor(() => expect(screen.getByTestId('equipment-power-empty')).toBeTruthy());
  });
});

describe('EquipmentListPage — 失败与作用域', () => {
  it('加载失败 ⇒ 显示错误', async () => {
    list.mockRejectedValue({ response: { status: 404, data: { code: 'HTTP_404', message: 'not found' } } });
    render(<EquipmentListPage />);
    await waitFor(() => {
      expect(screen.getByTestId('equipment-list-error')).toBeTruthy();
    });
  });

  it('没有项目作用域 ⇒ 显示说明，**且不发请求**', async () => {
    scope.mockReturnValue({
      projectId: null,
      projects: [],
      loading: false,
      error: '当前身份没有可用的项目作用域',
      workspaceId: 'w1',
      workspaces: [],
      selectWorkspace: vi.fn(),
      selectProject: vi.fn(),
    });
    render(<EquipmentListPage />);
    expect(screen.getByTestId('equipment-list-scope-error')).toBeTruthy();
    expect(list).not.toHaveBeenCalled();
  });
});
