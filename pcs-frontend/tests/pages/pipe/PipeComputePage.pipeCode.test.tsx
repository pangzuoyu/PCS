/**
 * PipeComputePage — 管道编号自动生成 / 管径只读 / 材料与等级来自等级表。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

const scopeMock = vi.hoisted(() => ({
  projectId: 'proj-1' as string | null,
  workspaceId: 'ws-1' as string | null,
  unitSystem: 'SI',
}));

vi.mock('../../../src/api/client', () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
}));

vi.mock('../../../src/hooks/useProjectScope', () => ({
  useProjectScope: () => ({
    projectId: scopeMock.projectId,
    workspaceId: scopeMock.workspaceId,
    unitSystem: scopeMock.unitSystem,
    projects: [],
    workspaces: [],
    loading: false,
    error: null,
    selectProject: vi.fn(),
    selectWorkspace: vi.fn(),
  }),
}));

import { PipeComputePage } from '../../../src/pages/pipe/PipeComputePage';
import type { PipeResult } from '../../../src/types/pipe';

const pipeClasses = [
  {
    pipe_class_id: 'pc-001',
    code: 'ASME B31.3',
    class_name: 'ASME B31.3',
    material_standard: 'A106-B',
    base_material: 'A106-B',
  },
  {
    pipe_class_id: 'pc-002',
    code: 'GB/T 20801',
    class_name: 'GB/T 20801',
    material_standard: 'A312-TP304',
    base_material: 'A312-TP304',
  },
];

const streams = [
  {
    stream_id: 's-1',
    stream_name: '新鲜进料',
    sign_status: 'CHECKED',
    phase: 'LIQUID' as const,
  },
];

const publishedFormat = {
  separator: '-',
  segments: [
    { key: 'size', type: 'free_text', position: 1, length: 2 },
    { key: 'P', type: 'stream_symbol', position: 2, length: 5 },
    { key: 'material', type: 'free_text', position: 3, length: 3 },
    {
      key: 'unit_class',
      type: 'enum',
      position: 4,
      length: 1,
      values: ['0', '1'],
      required: true,
    },
    { key: 'seq', type: 'auto_increment', position: 5, length: 3 },
  ],
};

function sizingResponse(recommendedDn = 150) {
  return {
    data: {
      method: 'velocity',
      required_diameter_mm: 120,
      target_velocity_m_s: 2,
      allowable_dp_per_100m_kpa: null,
      recommended_dn: recommendedDn,
      allowed_dns: [50, 100, 150],
      candidate: {
        dn: recommendedDn,
        inner_diameter_mm: 154.08,
        wall_thickness_mm: 7.11,
        schedule_label: 'STD',
        velocity_m_s: 1.22,
        dp_per_100m_kpa: 9.87,
        reynolds: 124500,
        friction_factor: 0.0185,
      },
    },
  };
}

const localResult = (): PipeResult => ({
  diameter_mm: 150,
  wall_thickness_mm: 7.11,
  dp_kpa: 12,
  velocity_m_s: 1.2,
  flow_pattern: 'NONE',
  dp_per_100m_kpa: 12,
});

function selectStreamFirst() {
  const root = screen.getByTestId('pipe-stream-select');
  const selector = (root.querySelector('.ant-select-selector') ?? root) as HTMLElement;
  fireEvent.mouseDown(selector);
  return waitFor(() => {
    const dropdowns = document.querySelectorAll('.ant-select-dropdown');
    const dropdown = dropdowns[dropdowns.length - 1] as HTMLElement;
    const option = within(dropdown)
      .getByText(/新鲜进料/)
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
  });
}

function openDnDropdown(): HTMLElement {
  const root = screen.getByTestId('pipe-selected-dn');
  const selector = (root.querySelector('.ant-select-selector') ?? root) as HTMLElement;
  fireEvent.mouseDown(selector);
  return document.querySelector('.ant-select-dropdown:not(.ant-select-dropdown-hidden)') as HTMLElement;
}

let seqCounter = 0;

beforeEach(() => {
  seqCounter = 0;
  scopeMock.projectId = 'proj-1';
  scopeMock.workspaceId = 'ws-1';
  scopeMock.unitSystem = 'SI';
  apiMocks.get.mockReset();
  apiMocks.post.mockReset();
  apiMocks.get.mockImplementation(async (url: string) => {
    if (url === '/projects/proj-1/pipe-code-configs') {
      return {
        data: [
          {
            config_id: 'cfg-1',
            project_id: 'proj-1',
            source_template_id: null,
            config_name: 'LINE_NUMBERING',
            format_definition_json: publishedFormat,
            snapshot_json: null,
            status: 'PUBLISHED',
            created_at: '2026-12-31T00:00:00Z',
          },
        ],
      };
    }
    if (url === '/projects/proj-1/stream-symbols') {
      return {
        data: [
          { symbol: 'P', name: '工艺物流', is_active: true },
          { symbol: 'WW', name: '废水', is_active: true },
        ],
      };
    }
    throw new Error(`unexpected GET ${url}`);
  });
  apiMocks.post.mockImplementation(async (url: string, body: Record<string, unknown>) => {
    if (url === '/pipe/sizing') return sizingResponse(150);
    if (url === '/pipe-codes/generate') {
      seqCounter += 1;
      const seg = (body.input_segments ?? {}) as Record<string, string>;
      return {
        data: {
          code: `${seg.size}-${seg.P}-${seg.material}-${seg.unit_class}-${String(seqCounter).padStart(3, '0')}`,
        },
      };
    }
    throw new Error(`unexpected POST ${url}`);
  });
});

describe('PipeComputePage — 自动管道编号', () => {
  it('使用已发布格式：管径来自计算结果、材料/等级仅从等级表选择、流水号自动生成', async () => {
    const onCalculate = vi.fn(() => localResult());
    render(
      <PipeComputePage
        pipeClasses={pipeClasses}
        streams={streams}
        onCalculate={onCalculate}
      />,
    );
    await waitFor(() => expect(screen.getByTestId('pipe-code-builder')).toBeTruthy());
    await selectStreamFirst();

    const sizePreview = screen.getByTestId('pipe-size-preview') as HTMLInputElement;
    expect(sizePreview.readOnly).toBe(true);

    // 材料/等级是 Select（并非自由文本输入）
    for (const id of ['pipe-code-seg-material', 'pipe-code-seg-unit_class', 'pipe-code-seg-P']) {
      const root = screen.getByTestId(id);
      expect(root.querySelector('.ant-select-selector')).toBeTruthy();
    }
    expect(screen.getByTestId('pipe-code-seg-material').textContent).toContain('A106-B');
    expect(screen.getByTestId('pipe-code-seg-unit_class').textContent).toContain('pc-001');

    // 管径的是否为自由文本：size 段没有人工输入框
    expect(screen.queryByTestId('pipe-code-seg-size')).toBeNull();

    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).value).toBe(
        'DN150-P-A106-B-pc-001-001',
      );
    });
    expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).readOnly).toBe(true);
    expect((screen.getByTestId('pipe-size-preview') as HTMLInputElement).value).toBe('DN150');

    const generateCall = apiMocks.post.mock.calls.find((c) => c[0] === '/pipe-codes/generate');
    expect(generateCall?.[1]).toMatchObject({
      project_id: 'proj-1',
      input_segments: {
        pipe_size_mm: '150',
        selected_dn: '150',
        size: 'DN150',
        P: 'P',
        stream_symbol: 'P',
        material: 'A106-B',
        unit_class: 'pc-001',
        pipe_class_id: 'pc-001',
      },
    });

    // 采用推荐管径时复用已生成编号（不额外消耗流水号）
    fireEvent.click(screen.getByTestId('pipe-apply-dn'));
    await waitFor(() => expect(onCalculate).toHaveBeenCalledTimes(1));
    expect(
      apiMocks.post.mock.calls.filter((c) => c[0] === '/pipe-codes/generate'),
    ).toHaveLength(1);
    expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).value).toBe(
      'DN150-P-A106-B-pc-001-001',
    );

    // 改选管径后重新生成下一个流水号
    const dropdown = openDnDropdown();
    const option = within(dropdown)
      .getByText('DN100')
      .closest('.ant-select-item') as HTMLElement;
    fireEvent.click(option);
    await waitFor(() => expect((screen.getByTestId('pipe-size-preview') as HTMLInputElement).value).toBe('DN100'));
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).value).toBe(
        'DN100-P-A106-B-pc-001-002',
      );
    });
    const generateCalls = apiMocks.post.mock.calls.filter((c) => c[0] === '/pipe-codes/generate');
    expect(generateCalls).toHaveLength(2);
    expect((generateCalls[1][1] as { input_segments: Record<string, string> }).input_segments.pipe_size_mm).toBe('100');
  });

  it('项目单位制为 US 时管径段使用英制 NPS', async () => {
    scopeMock.unitSystem = 'US';
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    await waitFor(() => expect(screen.getByTestId('pipe-code-builder')).toBeTruthy());
    await selectStreamFirst();
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).value).toBe(
        '6"-P-A106-B-pc-001-001',
      );
    });
    expect((screen.getByTestId('pipe-size-preview') as HTMLInputElement).value).toBe('6"');
    const generateCall = apiMocks.post.mock.calls.find((c) => c[0] === '/pipe-codes/generate');
    expect((generateCall?.[1] as { input_segments: Record<string, string> }).input_segments.size).toBe('6"');
  });

  it('项目无已发布配置时回退使用公司级已发布模板', async () => {
    apiMocks.get.mockImplementation(async (url: string) => {
      if (url === '/projects/proj-1/pipe-code-configs') {
        return { data: [] };
      }
      if (url === '/projects/proj-1/stream-symbols') {
        return {
          data: [
            { symbol: 'P', name: '工艺物流', is_active: true },
            { symbol: 'WW', name: '废水', is_active: true },
          ],
        };
      }
      if (url === '/pipe-code-templates') {
        return {
          data: [
            {
              template_id: 'tpl-old',
              template_name: 'OLD',
              format_definition_json: {
                separator: '-',
                segments: [
                  { key: 'P', type: 'stream_symbol', position: 1, length: 3 },
                  { key: 'seq', type: 'auto_increment', position: 2, length: 3 },
                ],
              },
              status: 'PUBLISHED',
              created_at: '2026-01-01T00:00:00Z',
            },
            {
              template_id: 'tpl-new',
              template_name: 'DEFAULT',
              format_definition_json: publishedFormat,
              status: 'PUBLISHED',
              created_at: '2026-12-31T00:00:00Z',
            },
          ],
        };
      }
      throw new Error(`unexpected GET ${url}`);
    });

    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    await waitFor(() => expect(screen.getByTestId('pipe-code-builder')).toBeTruthy());
    await selectStreamFirst();
    fireEvent.click(screen.getByTestId('pipe-calculate'));
    await waitFor(() => {
      expect((screen.getByTestId('pipe-no-input') as HTMLInputElement).value).toBe(
        'DN150-P-A106-B-pc-001-001',
      );
    });
    expect(apiMocks.get.mock.calls.some((c) => c[0] === '/pipe-code-templates')).toBe(true);
  });

  it('设计条件中的等级与材料只读展示，来自管道等级表', async () => {
    render(<PipeComputePage pipeClasses={pipeClasses} streams={streams} />);
    await waitFor(() => expect(screen.getByTestId('pipe-code-builder')).toBeTruthy());
    fireEvent.click(screen.getByTestId('pipe-input-tab-design'));
    await waitFor(() => expect(screen.getByTestId('pipe-grade-display')).toBeTruthy());
    const grade = screen.getByTestId('pipe-grade-display') as HTMLInputElement;
    const material = screen.getByTestId('pipe-material-display') as HTMLInputElement;
    expect(grade.readOnly).toBe(true);
    expect(material.readOnly).toBe(true);
    expect(grade.value).toBe('ASME B31.3');
    expect(material.value).toBe('A106-B');
  });
});
