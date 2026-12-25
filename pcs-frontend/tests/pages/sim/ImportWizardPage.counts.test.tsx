/**
 * ImportWizardPage 的**导入结果三个计数**（`TODO-296`）。
 *
 * ## 为什么要有这组用例
 *
 * 后端 `StreamImportResult` 有**三个**计数：`committed_count`（成功落库）·
 * `unreliable_count`（落库但不可靠）· `skipped_count`（跳过）。
 * ⇒ ⇒ ⇒ 契约里**一直都有**，但页面此前**只显示** `committed_count`
 * ⇒ ⇒ ⇒ 「有 3 条不可靠」这件事**用户看不到** ⇒ ⇒ ⇒ 只能自己去查库。
 *
 * ⇒ 裁决（人 · 2026-12-14 §6）：**三个计数全显示**（**零值也显示**）
 * ⇒ ⇒ ⇒ 非零项**高亮** ⇒ ⇒ ⇒ 「这次导入到底出了什么事」一眼可见。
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

function xlsxFile(name = 'streams.xlsx'): File {
  return new File(['xlsx-bytes'], name, {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  });
}

async function pickFile(container: HTMLElement, file: File): Promise<void> {
  const input = container.querySelector('input[type="file"]');
  expect(input).toBeTruthy();
  fireEvent.change(input as HTMLInputElement, { target: { files: [file] } });
  await waitFor(() => {
    expect(mockedImportApi.previewExcel).toHaveBeenCalled();
  });
}

/** 走完 上传 ⇒ 预览 ⇒ 确认 ⇒ 等结果区。 */
async function importAndWait(): Promise<void> {
  const { container } = render(<ImportWizardPage />);
  await pickFile(container, xlsxFile());
  await waitFor(() => {
    expect(screen.getByTestId('import-wizard-step-mapping')).toBeTruthy();
  });
  fireEvent.click(screen.getByTestId('import-wizard-next'));
  await waitFor(() => {
    expect(screen.getByTestId('import-wizard-step-preview')).toBeTruthy();
  });
  fireEvent.click(screen.getByTestId('import-wizard-next'));
  fireEvent.click(screen.getByTestId('import-wizard-confirm'));
  await waitFor(() => {
    expect(screen.getByTestId('import-result-counts')).toBeTruthy();
  });
}

describe('ImportWizardPage — 导入结果三个计数 (TODO-296)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockedImportApi.previewExcel.mockResolvedValue({
      import_id: 'imp-1',
      preview: { template_version: '1.0', warnings: [], preview_streams: [] },
    });
    mockedImportApi.downloadTemplate.mockResolvedValue(new Blob(['xlsx']));
  });

  it('三个计数**都显示**（含 0 值）', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 12,
      unreliable_count: 3,
      skipped_count: 0,
    });

    await importAndWait();

    expect(screen.getByTestId('import-result-committed').textContent).toContain('12');
    expect(screen.getByTestId('import-result-unreliable').textContent).toContain('3');
    // ⚠️ **零值也显示** —— 隐藏「跳过 0 条」= 用户不知道「跳过」这一档存在
    expect(screen.getByTestId('import-result-skipped').textContent).toContain('0');
  });

  it('**全零** ⇒ 三个计数仍然都显示', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 0,
      unreliable_count: 0,
      skipped_count: 0,
    });

    await importAndWait();

    expect(screen.getByTestId('import-result-committed').textContent).toContain('0');
    expect(screen.getByTestId('import-result-unreliable').textContent).toContain('0');
    expect(screen.getByTestId('import-result-skipped').textContent).toContain('0');
  });

  it('**非零**项高亮、零值项不高亮', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 12,
      unreliable_count: 3,
      skipped_count: 0,
    });

    await importAndWait();

    expect(screen.getByTestId('import-result-committed').getAttribute('data-nonzero')).toBe(
      'true',
    );
    expect(screen.getByTestId('import-result-unreliable').getAttribute('data-nonzero')).toBe(
      'true',
    );
    expect(screen.getByTestId('import-result-skipped').getAttribute('data-nonzero')).toBe(
      'false',
    );
  });
});
