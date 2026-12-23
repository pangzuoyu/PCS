/**
 * `PmsPage` 测试（P10-H · T2 · TODO-195）。
 *
 * ## 本文件钉的规则
 *
 * 1. **真端点**：列表走 `GET /projects/{id}/pms` ⇒ ⇒ 页面自己取数
 *    （项目作用域来自顶栏的选择器）。
 * 2. **没有项目作用域 ⇒ 不发请求**（不发 ⇒ ⇒ 不会 404）。
 * 3. **送审走通用记录工作流**（`/records/PmsItem/{id}/submit-approval`）
 *    ⇒ ⇒ 只有 **DRAFT** 行给按钮。
 * 4. **新建走 `POST`**（后端建出来是 DRAFT）。
 * 5. **列表索引列来自后端实时推导的 `index_row`**。
 * 6. **完整导入**：上传 Word 模板 ⇒ `POST .../pms/import` ⇒ 展示导入/跳过结果并刷新。
 * 7. **等级明细 Drawer**：查看 + DRAFT 可编辑保存并刷新；DRAFT 可删除。
 */
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';

vi.mock('../../../src/api/client', () => ({
  api: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  handleSessionOver: vi.fn(),
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

import { PmsPage } from '../../../src/pages/pms/PmsPage';
import { useProjectScope } from '../../../src/hooks/useProjectScope';
import { api } from '../../../src/api/client';

const get = vi.mocked(api.get);
const post = vi.mocked(api.post);
const patch = vi.mocked(api.patch);
const del = vi.mocked(api.delete);
const scope = vi.mocked(useProjectScope);

const ITEMS = [
  {
    item_id: 'i1',
    project_id: 'p1',
    pms_no: 'PMS-001',
    description: '碳钢 A106',
    pms_class: 'CL1',
    hazard_level: 'HIGH',
    sign_status: 'CHECKED',
    record_hash: 'h1',
    created_by: null,
    created_at: null,
    updated_at: null,
    index_row: {
      piping_class: 'PMS-001',
      service: '工艺蒸汽',
      fluid: ['Steam', 'Condensate'],
      design_pressure: '1.21',
      design_temperature: '250',
      flange_rating: '150LB RF',
      corrosion_allowance: '1.6',
      basic_material: 'A106 Gr.B',
      nps: '1/2 – 12',
    },
  },
  {
    item_id: 'i2',
    project_id: 'p1',
    pms_no: 'PMS-002',
    description: '不锈钢 304',
    pms_class: 'CL2',
    hazard_level: 'LOW',
    sign_status: 'DRAFT',
    record_hash: 'h2',
    created_by: null,
    created_at: null,
    updated_at: null,
    index_row: {
      piping_class: 'PMS-002',
      service: '含酸废水',
      fluid: ['含酸废水'],
      design_pressure: '1.58',
      design_temperature: '150',
      flange_rating: '150LB RF',
      corrosion_allowance: '0',
      basic_material: 'A312 TP304',
      nps: '1/2 – 6',
    },
  },
];

const DETAIL_I2 = {
  ...ITEMS[1],
  spec_json: {
    source_file: 'PMS-SS-002.doc',
    class_no: 'PMS-002',
    service: '含酸废水',
    corrosion_allowance: '0',
    pwht: 'No',
    branch_table: '2',
    pt_rating: [
      { temp: '38', pressure: '1.96' },
      { temp: '150', pressure: '1.58' },
    ],
    components: [
      {
        group: 'PIPE',
        item: '管子 PIPE',
        nom_size: '1/2 – 6',
        material: 'A312 TP304',
        grade: '',
        end_type: 'BW',
        type_or_thk: 'SCH40',
        face: '',
        body_trim: '',
        valve_no: '',
        produce: 'SMLS',
        standard: 'ASME B36.10',
        note: '',
      },
    ],
    notes: [],
  },
};

const LIST_RESPONSE = { items: ITEMS, total: 2, limit: 100, offset: 0 };

beforeEach(() => {
  get.mockReset();
  post.mockReset();
  patch.mockReset();
  del.mockReset();
  scope.mockReset();
  scope.mockReturnValue({
    projectId: 'p1',
    projects: [],
    loading: false,
    error: null,
    workspaceId: 'w1',
    workspaces: [],
    selectWorkspace: vi.fn(),
    selectProject: vi.fn(),
  });
  get.mockImplementation((url: string) =>
    Promise.resolve({
      data: url === '/projects/p1/pms/i2' ? DETAIL_I2 : LIST_RESPONSE,
    } as never),
  );
  post.mockResolvedValue({ data: ITEMS[1] } as never);
  patch.mockResolvedValue({ data: ITEMS[1] } as never);
  del.mockResolvedValue({ data: undefined } as never);
});

describe('PmsPage — 取数与渲染', () => {
  it('列表走 **真端点** `/projects/{id}/pms` ⇒ ⇒ 渲染两行', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByRole('row').length).toBeGreaterThan(2));
    expect(get).toHaveBeenCalledWith('/projects/p1/pms');
    expect(screen.getByText('PMS-001')).toBeTruthy();
    expect(screen.getByText('PMS-002')).toBeTruthy();
  });

  it('渲染后端实时生成的索引列（SERVICE / FLUID / 设计温度压力 / 材质）', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getByText('Steam 或 Condensate')).toBeTruthy());
    expect(screen.getByText('工艺蒸汽')).toBeTruthy();
    expect(screen.getByText('1.21')).toBeTruthy();
    expect(screen.getByText('250')).toBeTruthy();
    expect(screen.getByText('A106 Gr.B')).toBeTruthy();
    expect(screen.getByText('1.6')).toBeTruthy();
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
    render(<PmsPage />);
    await waitFor(() => expect(screen.getByTestId('pms-scope-error')).toBeTruthy());
    expect(get).not.toHaveBeenCalled();
  });

  it('危险等级渲染成 Tag', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-hazard').length).toBe(2));
    expect(screen.getAllByTestId('pms-hazard')[0].textContent).toContain('HIGH');
  });
});

describe('PmsPage — 签署', () => {
  it('⚠️ **只有 DRAFT 行**给「提交审核」⇒ ⇒ 点它走通用工作流', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-submit').length).toBe(1));
    fireEvent.click(screen.getByTestId('pms-submit'));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/records/PmsItem/i2/submit-approval',
        { reason: '提交审核' },
      ),
    );
  });
});

describe('PmsPage — 编辑', () => {
  it('编辑一行 ⇒ ⇒ `PATCH /projects/{id}/pms/{item_id}`（带**该行**的值）', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-edit').length).toBe(1));
    fireEvent.click(screen.getAllByTestId('pms-edit')[0]);
    // ⚠️ **表单必须带出该行的值**（`setFieldsValue` 在 Modal 首次挂载**之前**调用
    // ⇒ ⇒ 忘了同步就提交一份**空表单**）
    await waitFor(() => expect(screen.getByTestId('pms-form-no')).toBeTruthy());
    expect((screen.getByTestId('pms-form-no') as HTMLInputElement).value).toBe('PMS-002');
    fireEvent.change(screen.getByTestId('pms-form-desc'), { target: { value: '改过的描述' } });
    fireEvent.click(screen.getByRole('button', { name: /^(OK|确 定)$/ }));
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith(
        '/projects/p1/pms/i2',
        expect.objectContaining({ pms_no: 'PMS-002', description: '改过的描述' }),
      ),
    );
  });
});

describe('PmsPage — 新建', () => {
  it('新建 ⇒ ⇒ `POST /projects/{id}/pms`', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getByTestId('pms-create')).toBeTruthy());
    fireEvent.click(screen.getByTestId('pms-create'));
    await waitFor(() => expect(screen.getByTestId('pms-form-no')).toBeTruthy());
    fireEvent.change(screen.getByTestId('pms-form-no'), { target: { value: 'PMS-NEW-001' } });
    fireEvent.click(screen.getByRole('button', { name: /^(OK|确 定)$/ }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/projects/p1/pms',
        expect.objectContaining({ pms_no: 'PMS-NEW-001' }),
      ),
    );
  });
});

describe('PmsPage — 导入', () => {
  it('上传 Word 模板 ⇒ `POST /projects/p1/pms/import`（multipart）⇒ 展示结果并刷新列表', async () => {
    post.mockResolvedValue({
      data: {
        imported: [ITEMS[0]],
        imported_count: 1,
        skipped: [{ pms_no: 'U7', reason: 'PMS 编号已存在' }],
        skipped_count: 1,
      },
    } as never);
    render(<PmsPage />);
    await waitFor(() => expect(screen.getByTestId('pms-import')).toBeTruthy());
    fireEvent.click(screen.getByTestId('pms-import'));
    await waitFor(() => expect(screen.getByText('选择文件')).toBeTruthy());
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    const file = new File(['dummy'], 'PMS.doc', { type: 'application/msword' });
    fireEvent.change(input, { target: { files: [file] } });
    await waitFor(() => expect(screen.getByText('PMS.doc')).toBeTruthy());
    fireEvent.click(screen.getByRole('button', { name: '开始导入' }));
    await waitFor(() => expect(post).toHaveBeenCalled());
    const [url, body] = post.mock.calls[0];
    expect(url).toBe('/projects/p1/pms/import');
    expect(body).toBeInstanceOf(FormData);
    await waitFor(() => expect(screen.getByTestId('pms-import-result')).toBeTruthy());
    expect(screen.getByTestId('pms-import-result').textContent).toContain('导入 1 条，跳过 1 条');
    expect(screen.getByTestId('pms-import-skipped').textContent).toContain('U7');
    // 列表被重新拉取（首屏一次 + 导入后一次）
    expect(get.mock.calls.filter(([u]) => u === '/projects/p1/pms').length).toBeGreaterThanOrEqual(2);
  });

  it('非 Word 文件 ⇒ 本地拒绝，不发请求', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getByTestId('pms-import')).toBeTruthy());
    fireEvent.click(screen.getByTestId('pms-import'));
    await waitFor(() => expect(document.querySelector('input[type="file"]')).toBeTruthy());
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    const file = new File(['x'], 'notes.txt', { type: 'text/plain' });
    fireEvent.change(input, { target: { files: [file] } });
    await waitFor(() => expect(screen.queryByText('notes.txt')).toBeNull());
    fireEvent.click(screen.getByRole('button', { name: '开始导入' }));
    expect(post).not.toHaveBeenCalled();
  });
});

describe('PmsPage — 等级明细', () => {
  it('点明细 ⇒ `GET /projects/p1/pms/i2` ⇒ Drawer 展示等级头 / P-T / 组件', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-detail').length).toBe(2));
    fireEvent.click(screen.getAllByTestId('pms-detail')[1]);
    await waitFor(() => expect(screen.getByTestId('pms-detail-drawer')).toBeTruthy());
    await waitFor(() => expect(screen.getByTestId('pms-spec-service')).toBeTruthy());
    expect((screen.getByTestId('pms-spec-service') as HTMLInputElement).value).toBe('含酸废水');
    expect(screen.getByDisplayValue('150')).toBeTruthy();
    expect(screen.getByDisplayValue('1.58')).toBeTruthy();
    expect(screen.getByDisplayValue('A312 TP304')).toBeTruthy();
  });

  it('DRAFT 明细可编辑保存 ⇒ `PATCH` 带 spec ⇒ 关闭 Drawer 并刷新列表', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-detail').length).toBe(2));
    fireEvent.click(screen.getAllByTestId('pms-detail')[1]);
    await waitFor(() => expect(screen.getByTestId('pms-spec-service')).toBeTruthy());
    fireEvent.change(screen.getByTestId('pms-spec-service'), {
      target: { value: '新的流体' },
    });
    fireEvent.click(screen.getByTestId('pms-detail-save'));
    await waitFor(() => expect(patch).toHaveBeenCalled());
    const [url, body] = patch.mock.calls[0];
    expect(url).toBe('/projects/p1/pms/i2');
    expect(body).toEqual(
      expect.objectContaining({
        pms_no: 'PMS-002',
        spec: expect.objectContaining({ service: '新的流体' }),
      }),
    );
    expect(get.mock.calls.filter(([u]) => u === '/projects/p1/pms').length).toBeGreaterThanOrEqual(2);
  });

  it('非 DRAFT 明细只读（没有保存按钮）', async () => {
    get.mockImplementation((url: string) =>
      Promise.resolve({
        data:
          url === '/projects/p1/pms/i1'
            ? { ...ITEMS[0], spec_json: DETAIL_I2.spec_json }
            : LIST_RESPONSE,
      } as never),
    );
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-detail').length).toBe(2));
    fireEvent.click(screen.getAllByTestId('pms-detail')[0]);
    await waitFor(() => expect(screen.getByTestId('pms-detail-drawer')).toBeTruthy());
    await waitFor(() => expect(screen.getByText(/只有 DRAFT 等级可以编辑明细/)).toBeTruthy());
    expect(screen.queryByTestId('pms-detail-save')).toBeNull();
  });
});

describe('PmsPage — 删除', () => {
  it('DRAFT 行删除 ⇒ Popconfirm 确认 ⇒ `DELETE /projects/p1/pms/i2` ⇒ 刷新列表', async () => {
    render(<PmsPage />);
    await waitFor(() => expect(screen.getAllByTestId('pms-delete').length).toBe(1));
    fireEvent.click(screen.getByTestId('pms-delete'));
    await waitFor(() => expect(screen.getByRole('button', { name: '确认删除' })).toBeTruthy());
    fireEvent.click(screen.getByRole('button', { name: '确认删除' }));
    await waitFor(() =>
      expect(del).toHaveBeenCalledWith('/projects/p1/pms/i2'),
    );
    expect(get.mock.calls.filter(([u]) => u === '/projects/p1/pms').length).toBeGreaterThanOrEqual(2);
  });
});
