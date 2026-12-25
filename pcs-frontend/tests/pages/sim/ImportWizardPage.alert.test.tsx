/**
 * ImportWizardPage 的**导入结果 Alert 类型**（TODO-300 #8）。
 *
 * ## 为什么要有这组用例
 *
 * 此前结果 Alert **恒** `type="success"` ⇒ ⇒ ⇒ 「一条都没落库」也弹**绿色**
 * 「导入完成」⇒ ⇒ ⇒ 用户以为成功 ⇒ ⇒ ⇒ **静默丢数据**。
 *
 * ⇒ 裁决：类型由**三个计数**派生 ——
 * · 全 0 ⇒ `error` · 落库 0 ⇒ `error` · 有落库但有不可靠/跳过 ⇒ `warning`
 * · 全落库 ⇒ `success`
 *
 * ⚠️ 顺带钉住**跳过 Tag 不带颜色**（antd v5 **无 `grey` 预设** ⇒ 灰只能是
 * 无色默认；`gold` 语义留给「不可靠」侧）。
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

async function importAndWait(): Promise<void> {
  const { container } = render(<ImportWizardPage />);
  const input = container.querySelector('input[type="file"]');
  expect(input).toBeTruthy();
  fireEvent.change(input as HTMLInputElement, { target: { files: [xlsxFile()] } });
  await waitFor(() => {
    expect(mockedImportApi.previewExcel).toHaveBeenCalled();
  });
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

function alertType(): string | null {
  return screen.getByTestId('import-result-alert').getAttribute('data-alert-type');
}

describe('ImportWizardPage — 结果 Alert 类型 (TODO-300 #8)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockedImportApi.previewExcel.mockResolvedValue({
      import_id: 'imp-1',
      preview: { template_version: '1.0', warnings: [], preview_streams: [] },
    });
    mockedImportApi.downloadTemplate.mockResolvedValue(new Blob(['xlsx']));
  });

  it('**全成功** ⇒ success', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 12,
      unreliable_count: 0,
      skipped_count: 0,
    });
    await importAndWait();
    expect(alertType()).toBe('success');
  });

  it('**有成功但有不可靠/跳过** ⇒ warning', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 12,
      unreliable_count: 3,
      skipped_count: 0,
    });
    await importAndWait();
    expect(alertType()).toBe('warning');
  });

  it('**有成功但有跳过** ⇒ warning', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 5,
      unreliable_count: 0,
      skipped_count: 2,
    });
    await importAndWait();
    expect(alertType()).toBe('warning');
  });

  it('**三项全 0** ⇒ error（不是 success）', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 0,
      unreliable_count: 0,
      skipped_count: 0,
    });
    await importAndWait();
    expect(alertType()).toBe('error');
  });

  it('**落库 0 条**（只有不可靠）⇒ error', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 0,
      unreliable_count: 4,
      skipped_count: 0,
    });
    await importAndWait();
    expect(alertType()).toBe('error');
  });

  it('error 时文案**不说**「导入完成」', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 0,
      unreliable_count: 0,
      skipped_count: 0,
    });
    await importAndWait();
    expect(screen.getByTestId('import-result-alert').textContent).toContain('导入未完成');
  });

  it('**跳过 Tag 不带颜色**（antd v5 无 grey 预设 ⇒ gold 语义留给不可靠）', async () => {
    mockedImportApi.commitExcel.mockResolvedValue({
      committed_count: 5,
      unreliable_count: 0,
      skipped_count: 2,
    });
    await importAndWait();
    const skipped = screen.getByTestId('import-result-skipped');
    expect(skipped.getAttribute('data-nonzero')).toBe('true');
    // antd 的有色 Tag 会带 `ant-tag-<color>` 类 ⇒ 无色则没有
    expect(skipped.className).not.toContain('ant-tag-gold');
    expect(skipped.className).not.toContain('ant-tag-grey');
  });
});
