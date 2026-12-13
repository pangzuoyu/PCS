/**
 * ImportWizardPage 的**导入链路**（TODO-243）。
 *
 * ## 为什么要有这组用例
 *
 * `/sim/import` 此前是**纯骨架**（4 步 UI 占位 · **零网络调用**）
 * ⇒ ⇒ ⇒ 后端 Excel 模板里的「模板信息」sheet（`template_version`）
 * 与 `warnings`（含 TODO-244 的**多余列点名**）在前端**完全不可见**
 * ⇒ ⇒ ⇒ 用户不知道自己上传的是哪个版本的文件，也看不到丢了几列。
 *
 * ⇒ ⇒ ⇒ 这里钉住：上传 ⇒ 预览 ⇒ **模板版本可见** + **warnings 可见**
 * ⇒ ⇒ ⇒ 下载模板 / 确认导入**真的调后端**（不是占位按钮）。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

import { ImportWizardPage } from '../../../src/pages/sim/ImportWizardPage';
import { importApi } from '../../../src/api/imports';

vi.mock('../../../src/api/imports', () => ({
  importApi: {
    previewExcel: vi.fn(),
    commitExcel: vi.fn(),
    downloadTemplate: vi.fn(),
  },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: '00000000-0000-0000-0000-000000000001',
    workspaceId: null,
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

const mockedImportApi = vi.mocked(importApi);

/** 造一个 .xlsx 文件对象（rc-upload 的 `beforeUpload` 拿到它）。 */
function xlsxFile(name = 'streams.xlsx'): File {
  return new File(['xlsx-bytes'], name, {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  });
}

/** 在上传框里选一个文件（触发 antd `beforeUpload`）。 */
async function pickFile(container: HTMLElement, file: File): Promise<void> {
  const input = container.querySelector('input[type="file"]');
  expect(input).toBeTruthy();
  fireEvent.change(input as HTMLInputElement, { target: { files: [file] } });
  await waitFor(() => {
    expect(mockedImportApi.previewExcel).toHaveBeenCalled();
  });
}

const PREVIEW_WITH_VERSION = {
  import_id: 'imp-1',
  preview: {
    template_version: '1.0',
    warnings: ['Sheet 1 有未识别的列（已忽略）: 操作员备注'],
    preview_streams: [{ tag: 'FEED' }],
  },
};

describe('ImportWizardPage — 导入链路 (TODO-243)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockedImportApi.previewExcel.mockResolvedValue(PREVIEW_WITH_VERSION);
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 1,
      unreliable_count: 0,
      skipped_count: 0,
    });
    mockedImportApi.downloadTemplate.mockResolvedValue(new Blob(['xlsx']));
  });

  it('上传后**预览步骤**显示**模板版本**', async () => {
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-step-preview')).toBeTruthy();
    });
    expect(screen.getByTestId('import-wizard-template-version').textContent).toContain('1.0');
  });

  it('**未标注**模板版本 ⇒ 显示「未标注」（不许显示 undefined）', async () => {
    mockedImportApi.previewExcel.mockResolvedValue({
      import_id: 'imp-2',
      preview: { template_version: null, warnings: [], preview_streams: [] },
    });
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-template-version').textContent).toContain('未标注');
    });
    expect(screen.getByTestId('import-wizard-template-version').textContent).not.toContain(
      'undefined',
    );
  });

  it('**warnings 可见**（含多余列点名）', async () => {
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-warnings').textContent).toContain(
        'Sheet 1 有未识别的列（已忽略）: 操作员备注',
      );
    });
  });

  it('「下载模板」⇒ 真调后端模板端点', async () => {
    render(<ImportWizardPage />);
    fireEvent.click(screen.getByTestId('import-wizard-download-template'));
    await waitFor(() => {
      expect(mockedImportApi.downloadTemplate).toHaveBeenCalledWith(
        '00000000-0000-0000-0000-000000000001',
      );
    });
  });

  it('「确认导入」⇒ 用 preview 给的 `import_id` 调 commit', async () => {
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-step-preview')).toBeTruthy();
    });

    // 走到「确认」步
    fireEvent.click(screen.getByTestId('import-wizard-next'));
    fireEvent.click(screen.getByTestId('import-wizard-confirm'));

    await waitFor(() => {
      expect(mockedImportApi.commitExcel).toHaveBeenCalledWith(
        '00000000-0000-0000-0000-000000000001',
        'imp-1',
      );
    });
  });

  it('预览**失败** ⇒ 显示错误（不许静默）', async () => {
    mockedImportApi.previewExcel.mockRejectedValue(new Error('boom'));
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile()).catch(() => undefined);

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-error').textContent).toContain('boom');
    });
  });
});
