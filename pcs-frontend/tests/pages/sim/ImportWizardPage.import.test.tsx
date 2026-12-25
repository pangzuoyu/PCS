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
    previewProii: vi.fn(),
    commitProii: vi.fn(),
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

/** 上传后先进入字段映射步；点「下一步」进入预览步。 */
async function goToPreview(): Promise<void> {
  await waitFor(() => {
    expect(screen.getByTestId('import-wizard-step-mapping')).toBeTruthy();
  });
  fireEvent.click(screen.getByTestId('import-wizard-next'));
}

const PREVIEW_WITH_VERSION = {
  import_id: 'imp-1',
  preview: {
    template_version: '1.0',
    warnings: ['Sheet 1 有未识别的列（已忽略）: 操作员备注'],
    preview_streams: [{ stream_name: 'FEED', phase: 'LIQUID', temp: 25 }],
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
    mockedImportApi.previewProii.mockResolvedValue({
      import_id: 'proii-imp-1',
      preview: {
        convergence_status: 'CONVERGED',
        warnings: ['物流 S2 缺组成'],
        preview_streams: [{ stream_name: 'S1', phase: 'VAPOR' }, { stream_name: 'S2' }],
      },
    });
    mockedImportApi.commitProii.mockResolvedValue({
      committed_count: 2,
      unreliable_count: 0,
      skipped_count: 0,
    });
  });

  it('上传后进入**字段映射**步，展示自动映射字段；前进到预览步显示**模板版本**', async () => {
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-step-mapping')).toBeTruthy();
    });
    const mapping = screen.getByTestId('import-wizard-mapping-table');
    expect(mapping.textContent).toContain('物流名称');
    expect(mapping.textContent).toContain('FEED');
    expect(mapping.textContent).toContain('LIQUID');

    await goToPreview();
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
    await goToPreview();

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
    await goToPreview();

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
    await goToPreview();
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
      // ⚠️ **兜底文案**（不是 `boom`）：统一走 `src/api/errors.ts` 的
      // `errorText(err, fallback)` ⇒ ⇒ ⇒ **没有错误信封**（裸 `Error` /
      // 网络错误）⇒ 显示调用点的兜底 ⇒ ⇒ ⇒ 全仓同一口径。
      expect(screen.getByTestId('import-wizard-error').textContent).toContain('上传失败');
    });
  });

  it('后端错误信封 ⇒ 显示**后端原文**（不许退化成 axios 的 "Request failed with status code 422"）', async () => {
    // ⚠️ 评审 MINOR（2026-12-14）：此前本页**自己抄了一份** `errorText(e)`
    // （只取 `e.message`）⇒ ⇒ ⇒ axios 的 message 是机器串 ⇒ ⇒ ⇒
    // 后端的中文原文被顶掉 ⇒ 用户看不懂哪里错了。
    mockedImportApi.previewExcel.mockRejectedValue({
      isAxiosError: true,
      message: 'Request failed with status code 422',
      response: {
        status: 422,
        data: {
          code: 'IMPORT_TEMPLATE_VERSION_UNSUPPORTED',
          message: '模板版本 2.0 不受支持',
        },
      },
    });
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile()).catch(() => undefined);

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-error').textContent).toContain(
        '模板版本 2.0 不受支持',
      );
    });
    expect(screen.getByTestId('import-wizard-error').textContent).not.toContain(
      'Request failed with status code 422',
    );
  });

  it('PRO/II 模式：仅上传 .out ⇒ 调 previewProii ⇒ 显示收敛状态与告警', async () => {
    const { container } = render(<ImportWizardPage />);
    fireEvent.click(screen.getByLabelText(/PRO\/II 输出文件/));
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-proii-upload')).toBeTruthy();
    });
    const inputs = container.querySelectorAll('input[type="file"]');
    expect(inputs.length).toBe(2);
    fireEvent.change(inputs[0], {
      target: { files: [new File(['out'], 'run.out', { type: 'text/plain' })] },
    });
    fireEvent.click(screen.getByTestId('import-wizard-proii-preview'));

    await waitFor(() => {
      expect(mockedImportApi.previewProii).toHaveBeenCalledTimes(1);
    });
    const [projectId, outFile, inpFile] = mockedImportApi.previewProii.mock.calls[0];
    expect(projectId).toBe('00000000-0000-0000-0000-000000000001');
    expect((outFile as File).name).toBe('run.out');
    expect(inpFile).toBeNull();
    await goToPreview();
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-convergence').textContent).toContain('CONVERGED');
    });
    expect(screen.getByTestId('import-wizard-stream-count').textContent).toContain('2');
    expect(screen.getByTestId('import-wizard-warnings').textContent).toContain('物流 S2 缺组成');
  });

  it('PRO/II 模式：可选 .inp 一并提交，commit 走 commitProii', async () => {
    const { container } = render(<ImportWizardPage />);
    fireEvent.click(screen.getByLabelText(/PRO\/II 输出文件/));
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-proii-upload')).toBeTruthy();
    });
    const inputs = container.querySelectorAll('input[type="file"]');
    fireEvent.change(inputs[0], {
      target: { files: [new File(['out'], 'run.out', { type: 'text/plain' })] },
    });
    fireEvent.change(inputs[1], {
      target: { files: [new File(['inp'], 'run.inp', { type: 'text/plain' })] },
    });
    fireEvent.click(screen.getByTestId('import-wizard-proii-preview'));
    await waitFor(() => {
      expect(mockedImportApi.previewProii).toHaveBeenCalledTimes(1);
    });
    const [, , inpFile] = mockedImportApi.previewProii.mock.calls[0];
    expect((inpFile as File).name).toBe('run.inp');

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-step-mapping')).toBeTruthy();
    });
    await goToPreview();
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-step-preview')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('import-wizard-next'));
    fireEvent.click(screen.getByTestId('import-wizard-confirm'));
    await waitFor(() => {
      expect(mockedImportApi.commitProii).toHaveBeenCalledWith(
        '00000000-0000-0000-0000-000000000001',
        'proii-imp-1',
      );
    });
  });

  it('冲突预览：展示 BLOCK/WARN 冲突行，BLOCK 时禁用确认并提示修正源文件', async () => {
    mockedImportApi.previewExcel.mockResolvedValue({
      import_id: 'imp-conflict',
      preview: {
        template_version: '1.0',
        warnings: [],
        preview_streams: [{ stream_name: 'FEED', phase: 'LIQUID' }],
        conflict_report: {
          blocks: [
            {
              level: 'BLOCK',
              code: 'DUP_STREAM_NAME',
              message: '物流名称重复',
              stream_name: 'FEED',
              field: 'stream_name',
            },
          ],
          warnings: [
            {
              level: 'WARN',
              code: 'UNIT_SUSPECT',
              message: '压力单位可疑',
              stream_name: 'FEED',
              field: 'pressure',
            },
          ],
          infos: [],
        },
      },
    });
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());
    await goToPreview();

    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-conflicts').textContent).toContain('物流名称重复');
    });
    expect(screen.getByTestId('import-wizard-conflicts').textContent).toContain('DUP_STREAM_NAME');
    expect(screen.getByTestId('import-wizard-conflicts').textContent).toContain('压力单位可疑');
    expect(screen.getByTestId('import-wizard-blocks').textContent).toContain('存在阻止导入的冲突');

    fireEvent.click(screen.getByTestId('import-wizard-next'));
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-confirm-hint').textContent).toContain(
        '存在阻止导入的冲突',
      );
    });
    expect((screen.getByTestId('import-wizard-confirm') as HTMLButtonElement).disabled).toBe(true);
  });

  it('冲突预览：仅 WARN 时不禁用确认，提示逐项计数', async () => {
    mockedImportApi.previewExcel.mockResolvedValue({
      import_id: 'imp-warn',
      preview: {
        template_version: '1.0',
        warnings: [],
        preview_streams: [{ stream_name: 'FEED', phase: 'LIQUID' }],
        conflict_report: {
          blocks: [],
          warnings: [
            {
              level: 'WARN',
              code: 'UNIT_SUSPECT',
              message: '压力单位可疑',
              stream_name: 'FEED',
              field: 'pressure',
            },
          ],
          infos: [],
        },
      },
    });
    const { container } = render(<ImportWizardPage />);
    await pickFile(container, xlsxFile());
    await goToPreview();
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-conflicts').textContent).toContain('压力单位可疑');
    });
    expect(screen.queryByTestId('import-wizard-blocks')).toBeNull();

    fireEvent.click(screen.getByTestId('import-wizard-next'));
    await waitFor(() => {
      expect(screen.getByTestId('import-wizard-confirm-hint').textContent).toContain(
        '结果中逐项计数',
      );
    });
    expect((screen.getByTestId('import-wizard-confirm') as HTMLButtonElement).disabled).toBe(false);
  });
});
