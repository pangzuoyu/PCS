/**
 * 换热器计算页：导入 HTRI 时按生效的设备编号模板校验 equipment_no。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { HeatComputePage } from '../../../src/pages/heat/HeatComputePage';

const importHtriMock = vi.fn();
vi.mock('../../../src/api/heat', () => ({
  heatApi: {
    importHtri: (...args: unknown[]) => importHtriMock(...args),
    get: vi.fn(),
    estimateWeight: vi.fn(),
    calculate: vi.fn(),
  },
}));
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: { submitApproval: vi.fn() },
}));
vi.mock('../../../src/api/stream', () => ({
  streamApi: { list: vi.fn().mockResolvedValue([]) },
}));
vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: '00000000-0000-0000-0000-000000000001',
    workspaceId: '00000000-0000-0000-0000-000000000002',
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));
vi.mock('../../../src/api/equipmentCodes', async () => {
  const actual = await vi.importActual<typeof import('../../../src/api/equipmentCodes')>(
    '../../../src/api/equipmentCodes',
  );
  const fmt = {
    separator: '',
    segments: [
      { key: 'equipment_class', type: 'enum', position: 1, length: 1, values: ['T', 'R'], required: true },
      { key: 'unit_class', type: 'enum', position: 2, length: 1, values: ['1'], required: true },
      { key: 'unit_serial', type: 'free_text', position: 3, length: 1, regex: '[0-9]', required: true },
      { key: 'serial_no', type: 'free_text', position: 4, length: 2, regex: '(?:0[1-9]|[1-9][0-9])', required: true },
      { key: 'same_equipment_no', type: 'enum', position: 5, length: 1, values: ['A'], required: false },
    ],
  };
  return {
    ...actual,
    equipmentCodesApi: {
      listProject: vi.fn().mockResolvedValue([
        {
          config_id: 'c-1',
          project_id: '00000000-0000-0000-0000-000000000001',
          source_template_id: null,
          config_name: 'DEFAULT',
          format_definition_json: fmt,
          snapshot_json: null,
          status: 'PUBLISHED',
        },
      ]),
      listTemplates: vi.fn().mockResolvedValue([]),
    },
  };
});

beforeEach(() => {
  importHtriMock.mockReset();
  importHtriMock.mockResolvedValue({
    calc_id: '00000000-0000-0000-0000-000000000101',
    calc_type: 'HEAT',
    record_hash: '0123456789abcdef',
    project_id: '00000000-0000-0000-0000-000000000001',
    equipment_no: 'T1001A',
    equipment_name: '换热器',
    tag_number: 'T1001A',
    exchanger_category: 'SHELL_TUBE',
    duty_w: 120000,
    output_json: {},
    sign_status: 'DRAFT',
  });
});

describe('HeatComputePage — 设备编号模板校验', () => {
  it('不合模板的设备编号被拦截，合规模板编号可导入', async () => {
    const user = userEvent.setup();
    const { container } = render(<HeatComputePage />);
    await user.click(screen.getByRole('tab', { name: 'HTRI 导入与重量估算' }));
    const equipmentInput = await screen.findByPlaceholderText('T1001A');

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(
      fileInput,
      new File(['duty=120000'], 'htri.txt', { type: 'text/plain' }),
    );
    fireEvent.change(equipmentInput, { target: { value: 'Z9999A' } });
    const tagInput = screen.getByPlaceholderText('E-201');
    fireEvent.change(tagInput, { target: { value: 'T1001A' } });
    fireEvent.click(screen.getByText('SHELL_TUBE（管壳式）'));
    fireEvent.click(screen.getByRole('button', { name: '导入 HTRI' }));

    await waitFor(() => {
      expect(screen.getByText(/设备编号不符合模板/)).toBeTruthy();
    });
    expect(importHtriMock).not.toHaveBeenCalled();

    fireEvent.change(equipmentInput, { target: { value: 'T1001A' } });
    fireEvent.click(screen.getByRole('button', { name: '导入 HTRI' }));
    await waitFor(() => {
      expect(importHtriMock).toHaveBeenCalledTimes(1);
    });
  });
});
