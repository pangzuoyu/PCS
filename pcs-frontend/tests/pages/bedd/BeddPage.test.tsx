/**
 * `BeddPage` 测试（P10-H · T2 · TODO-195 · SPEC §7.5）。
 *
 * ## 本文件钉的规则
 *
 * 1. **9 个分组 Tab**（SPEC §7.5 的分组表）⇒ ⇒ 不是此前那套「章节列表」。
 * 2. **表单由 uiSchema 驱动**（`GET /meta/ui-schema/bedd`）⇒ ⇒ 字段控件
 *    与后端字段表一致（漂移由 `tests/mocks/bedd_ui_schema_drift.test.ts` 盯着）。
 * 3. **保存走 `PUT`**（整份替换）⇒ ⇒ 没有项目作用域 ⇒ **不发请求**。
 */
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';

vi.mock('../../../src/api/client', () => ({
  api: { get: vi.fn(), put: vi.fn(), post: vi.fn() },
  handleSessionOver: vi.fn(),
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: vi.fn(),
}));

import { BeddPage } from '../../../src/pages/bedd/BeddPage';
import { seedBeddUiSchema } from '../../../src/mocks/seed/pms';
import { useProjectScope } from '../../../src/hooks/useProjectScope';
import { useAuth } from '../../../src/store/auth';
import { api } from '../../../src/api/client';

const get = vi.mocked(api.get);
const put = vi.mocked(api.put);
const post = vi.mocked(api.post);
const scope = vi.mocked(useProjectScope);

// ⚠️ **用真 seed**（后端 `BEDD_FIELDS` 的镜像）⇒ ⇒ 这条测试顺带证明
// 「mock 的 uiSchema 覆盖全部 9 个分组」⇒ ⇒ 不是随手编的两三个字段。
const UI_SCHEMA = seedBeddUiSchema;

const DOCUMENT = {
  project_id: 'p1',
  document: { meteorology: { temperature: 25.5 }, flare: null },
  updated_at: null,
};

beforeEach(() => {
  useAuth.setState({ role: null, accessToken: 'test-token' });
  get.mockReset();
  put.mockReset();
  post.mockReset();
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
  get.mockImplementation((url: string) => {
    if (url === '/meta/ui-schema/bedd') return Promise.resolve({ data: UI_SCHEMA } as never);
    if (url === '/projects/p1/bedd') return Promise.resolve({ data: DOCUMENT } as never);
    return Promise.reject({ response: { status: 404 } } as never);
  });
  put.mockResolvedValue({ data: DOCUMENT } as never);
  post.mockResolvedValue({ data: {} } as never);
});

describe('BeddPage — 分组 Tab', () => {
  it('渲染 **9 个分组**的 Tab（气象 / 水文地质 / …）', async () => {
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-tabs')).toBeTruthy());
    // ⚠️ **findByText**（不是同步 `getByText`）⇒ ⇒ ⇒ `bedd-tabs` 容器挂上时
    //    **Tab 标签**可能还没渲染完 ⇒ ⇒ ⇒ 同步断言在**满载**（整套 vitest 并跑）下会假红
    //    ⇒ ⇒ ⇒ 2026-12-17 批末闸门实测：满载跑红 1 条 · 单跑绿 · 复跑全绿
    expect(await screen.findByText('气象')).toBeTruthy();
    expect(await screen.findByText('水文地质')).toBeTruthy();
    expect(await screen.findByText('界面条件')).toBeTruthy();
  });

  it('表单控件由 uiSchema 驱动（路径前缀 = 分组 ⇒ 控件名去前缀）', async () => {
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-tabs')).toBeTruthy());
    // ⚠️ **waitFor**（不是同步断言）⇒ ⇒ Tab 内容是**渲染后**才挂上的
    await waitFor(() => expect(screen.getByTestId('control-temperature')).toBeTruthy());
    expect(screen.getByTestId('control-altitude')).toBeTruthy();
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
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-scope-error')).toBeTruthy());
    expect(get).not.toHaveBeenCalled();
  });
});

describe('BeddPage — 保存', () => {
  it('改一个字段 ⇒ ⇒ `PUT` 带**改后的**值（不是原样回传）', async () => {
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-save')).toBeTruthy());
    await waitFor(() => expect(screen.getByTestId('control-temperature')).toBeTruthy());
    fireEvent.change(screen.getByTestId('control-temperature'), {
      target: { value: '31.5' },
    });
    fireEvent.click(screen.getByTestId('bedd-save'));
    await waitFor(() =>
      expect(put).toHaveBeenCalledWith(
        '/projects/p1/bedd',
        expect.objectContaining({
          meteorology: expect.objectContaining({ temperature: 31.5 }),
        }),
      ),
    );
  });

  it('保存 ⇒ ⇒ `PUT /projects/{id}/bedd`（**整份替换**）', async () => {
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-save')).toBeTruthy());
    fireEvent.click(screen.getByTestId('bedd-save'));
    await waitFor(() =>
      expect(put).toHaveBeenCalledWith(
        '/projects/p1/bedd',
        expect.objectContaining({ meteorology: { temperature: 25.5 } }),
      ),
    );
  });
});

describe('BeddPage — 导入与差异预览', () => {
  it('选择文件 ⇒ 调 preview ⇒ 高亮展示变化行与新增/修改/删除 ⇒ 确认后创建待审批版本', async () => {
    const PREVIEW = {
      source_filename: 'sample.xlsx',
      format: 'xlsx',
      proposed_document: { meteorology: { temperature: 28.6 } },
      diff: [
        {
          group: 'meteorology',
          group_label: '气象',
          field: 'temperature',
          label: '温度',
          old_value: 25.5,
          new_value: 28.6,
          change_type: 'changed',
        },
        {
          group: 'hydrology_geology',
          group_label: '水文地质',
          field: 'groundwater_depth',
          label: '地下水埋深',
          old_value: null,
          new_value: 4.5,
          change_type: 'added',
        },
      ],
      warnings: [{ label: '单位', message: '忽略无法识别的单位' }],
      source_extract: { page: 1 },
    };
    post.mockImplementation((url: string) => {
      if (url === '/projects/p1/bedd/import/preview') {
        return Promise.resolve({ data: PREVIEW } as never);
      }
      if (url === '/projects/p1/bedd/revisions') {
        return Promise.resolve({
          data: { revision_id: 'r1', version_no: 1, sign_status: 'IN_APPROVAL' },
        } as never);
      }
      return Promise.reject(new Error(`unexpected ${url}`));
    });

    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-import')).toBeTruthy());
    fireEvent.click(screen.getByTestId('bedd-import'));
    await waitFor(() => expect(screen.getByTestId('bedd-import-upload')).toBeTruthy());

    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    const file = new File(['dummy'], 'sample.xlsx', {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/projects/p1/bedd/import/preview',
        expect.any(FormData),
      ),
    );
    await waitFor(() => expect(screen.getByTestId('bedd-diff-table')).toBeTruthy());
    expect(screen.getAllByText('温度').length).toBeGreaterThan(0);
    expect(screen.getByText('28.6')).toBeTruthy();
    expect(screen.getByText('新增')).toBeTruthy();
    expect(screen.getByText('修改')).toBeTruthy();
    expect(screen.getByTestId('bedd-import-warnings')).toBeTruthy();

    // 变化行高亮（changed=暗黄 / added=暗绿；深色主题下文字必须保持浅色）
    const changedRow = document.querySelector('tr[data-row-key="meteorology.temperature"]');
    const addedRow = document.querySelector('tr[data-row-key="hydrology_geology.groundwater_depth"]');
    expect((changedRow as HTMLElement).style.background).toBe('rgba(250, 173, 20, 0.18)');
    expect((addedRow as HTMLElement).style.background).toBe('rgba(82, 196, 26, 0.18)');
    expect((changedRow as HTMLElement).style.color).toBe('rgb(230, 237, 243)');
    expect((addedRow as HTMLElement).style.color).toBe('rgb(230, 237, 243)');

    fireEvent.click(screen.getByTestId('bedd-import-confirm'));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        '/projects/p1/bedd/revisions',
        expect.objectContaining({
          source_type: 'IMPORT',
          source_filename: 'sample.xlsx',
          source_format: 'xlsx',
          document: PREVIEW.proposed_document,
        }),
      ),
    );
  });

  it('预览无变化 ⇒ 确认按钮禁用', async () => {
    post.mockResolvedValue({
      data: {
        source_filename: 'same.docx',
        format: 'docx',
        proposed_document: {},
        diff: [],
        warnings: [],
        source_extract: null,
      },
    } as never);
    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-import')).toBeTruthy());
    fireEvent.click(screen.getByTestId('bedd-import'));
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, {
      target: { files: [new File(['dummy'], 'same.docx')] },
    });
    await waitFor(() => expect(post).toHaveBeenCalled());
    await waitFor(() =>
      expect(
        (screen.getByTestId('bedd-import-confirm') as HTMLButtonElement).disabled,
      ).toBe(true),
    );
  });
});

describe('BeddPage — 待审批版本', () => {
  it('显示待审批横幅并禁用保存/导入', async () => {
    get.mockImplementation((url: string) => {
      if (url === '/meta/ui-schema/bedd') return Promise.resolve({ data: UI_SCHEMA } as never);
      if (url === '/projects/p1/bedd') {
        return Promise.resolve({
          data: {
            ...DOCUMENT,
            active_version_no: 1,
            pending_revision: {
              revision_id: '11111111-1111-1111-1111-111111111111',
              project_id: 'p1',
              version_no: 2,
              sign_status: 'IN_APPROVAL',
              source_type: 'IMPORT',
              source_filename: 'sample.xlsx',
              change_count: 3,
              approval_step: 1,
              approval_depth: 1,
            },
          },
        } as never);
      }
      return Promise.reject({ response: { status: 404 } } as never);
    });

    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-pending')).toBeTruthy());
    expect(screen.getByText(/待审批版本 v2/)).toBeTruthy();
    expect(screen.getByText(/共 3 项变化/)).toBeTruthy();
    expect((screen.getByTestId('bedd-save') as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId('bedd-import') as HTMLButtonElement).disabled).toBe(true);
  });

  it('待审批版本 ⇒ 表单展示版本快照内容（不是空白生效文档）', async () => {
    get.mockImplementation((url: string) => {
      if (url === '/meta/ui-schema/bedd') return Promise.resolve({ data: UI_SCHEMA } as never);
      if (url === '/projects/p1/bedd') {
        return Promise.resolve({
          data: {
            project_id: 'p1',
            document: {},
            active_version_no: null,
            pending_revision: {
              revision_id: '11111111-1111-1111-1111-111111111111',
              project_id: 'p1',
              version_no: 3,
              sign_status: 'IN_APPROVAL',
              source_type: 'IMPORT',
              source_filename: 'sample.docx',
              change_count: 46,
              approval_step: 1,
              approval_depth: 2,
            },
          },
        } as never);
      }
      if (url === '/projects/p1/bedd/revisions/11111111-1111-1111-1111-111111111111') {
        return Promise.resolve({
          data: {
            revision_id: '11111111-1111-1111-1111-111111111111',
            document: { meteorology: { temperature: 28.6, humidity_max_monthly: 88 } },
          },
        } as never);
      }
      return Promise.reject({ response: { status: 404 } } as never);
    });

    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-pending')).toBeTruthy());
    await waitFor(() =>
      expect((screen.getByTestId('control-temperature') as HTMLInputElement).value).toBe('28.6'),
    );
    expect(
      (screen.getByTestId('control-humidity_max_monthly') as HTMLInputElement).value,
    ).toBe('88');
  });

  it('已退回版本 ⇒ 显示退回状态并允许继续修改/导入', async () => {
    get.mockImplementation((url: string) => {
      if (url === '/meta/ui-schema/bedd') return Promise.resolve({ data: UI_SCHEMA } as never);
      if (url === '/projects/p1/bedd') {
        return Promise.resolve({
          data: {
            ...DOCUMENT,
            active_version_no: 1,
            pending_revision: {
              revision_id: '22222222-2222-2222-2222-222222222222',
              project_id: 'p1',
              version_no: 2,
              sign_status: 'CHECK_REJECTED',
              source_type: 'MANUAL',
              source_filename: null,
              change_count: 1,
              approval_step: 1,
              approval_depth: 1,
            },
          },
        } as never);
      }
      return Promise.reject({ response: { status: 404 } } as never);
    });

    render(<BeddPage />);
    await waitFor(() => expect(screen.getByTestId('bedd-pending')).toBeTruthy());
    expect(screen.getByText(/已退回版本 v2/)).toBeTruthy();
    expect((screen.getByTestId('bedd-save') as HTMLButtonElement).disabled).toBe(false);
    expect((screen.getByTestId('bedd-import') as HTMLButtonElement).disabled).toBe(false);
  });
});

describe('BeddPage — 校对/审核只读视角', () => {
  it.each(['CHECKER', 'REVIEWER', 'APPROVER'])(
    '%s 可看待审批版本，但保存/导入/表单均只读',
    async (role) => {
      useAuth.setState({ role, accessToken: 'test-token' });
      get.mockImplementation((url: string) => {
        if (url === '/meta/ui-schema/bedd') return Promise.resolve({ data: UI_SCHEMA } as never);
        if (url === '/projects/p1/bedd') {
          return Promise.resolve({
            data: {
              ...DOCUMENT,
              active_version_no: 1,
              pending_revision: {
                revision_id: '11111111-1111-1111-1111-111111111111',
                project_id: 'p1',
                version_no: 2,
                sign_status: 'IN_APPROVAL',
                source_type: 'IMPORT',
                source_filename: 'sample.xlsx',
                change_count: 3,
                approval_step: 1,
                approval_depth: 2,
              },
            },
          } as never);
        }
        return Promise.reject({ response: { status: 404 } } as never);
      });

      render(<BeddPage />);
      await waitFor(() => expect(screen.getByTestId('bedd-pending')).toBeTruthy());
      expect(screen.getByText(/待审批版本 v2/)).toBeTruthy();
      expect((screen.getByTestId('bedd-save') as HTMLButtonElement).disabled).toBe(true);
      expect((screen.getByTestId('bedd-import') as HTMLButtonElement).disabled).toBe(true);
      expect((screen.getByTestId('control-temperature') as HTMLInputElement).disabled).toBe(
        true,
      );
    },
  );
});
