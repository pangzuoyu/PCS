/**
 * MerkelPage 测试（批 R · TODO-270）。
 *
 * 覆盖 SPEC §7.12（设备计算统一页面模式）：
 * - PageHeader + t1/t2/ia/L-G 输入
 * - 计算成功（KaV/L + 生效基准 kPa + 基准来源 + 公式溯源）
 * - **项目必填**（守卫 + 基准都靠项目 ⇒ 没选项目 ⇒ 不发请求）
 * - PcsError envelope ⇒ 显示 `code：message`
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';

import { MerkelPage } from '../../../src/pages/cool_tower/MerkelPage';
import { projectsApi } from '../../../src/api/projects';
import type {
  CoolTowerResultCreateRequest,
  CoolTowerResultResponse,
  MerkelRequest,
  MerkelResponse,
} from '../../../src/types/cool_tower';

const submitApprovalMock = vi.fn().mockResolvedValue(undefined);
vi.mock('../../../src/api/recordActions', () => ({
  recordActionsApi: {
    submitApproval: (...args: unknown[]) => submitApprovalMock(...args),
  },
}));

const okResponse: MerkelResponse = {
  kav_l: 0.9811,
  ia_kj_kg: 80,
  air_temperature_c: 30,
  air_humidity_pct: 60,
  air_source: 'PROJECT_BEDD',
  atmosphere_pa: 101325,
  atmosphere_source: 'STANDARD',
  formula_ref: 'API_CTI_ATC-105_§3.2.4.1',
};

describe('MerkelPage — 渲染（批 R · TODO-270）', () => {
  it('PageHeader + t1/t2/ia/L-G 输入 + 计算按钮', () => {
    render(<MerkelPage />);
    expect(screen.getByTestId('merkel-page')).toBeTruthy();
    expect(screen.getByTestId('merkel-t1')).toBeTruthy();
    expect(screen.getByTestId('merkel-t2')).toBeTruthy();
    expect(screen.getByTestId('merkel-air-bed')).toBeTruthy();
    expect(screen.getByTestId('merkel-lg')).toBeTruthy();
    expect(screen.getByTestId('merkel-calculate')).toBeTruthy();
  });
});

describe('MerkelPage — 计算路径', () => {
  it('onCalculate 注入成功 → KaV/L + 基准 kPa + 来源 + 公式溯源', () => {
    render(<MerkelPage projectId="proj-1" onCalculate={() => okResponse} />);
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(screen.getByTestId('merkel-result-card')).toBeTruthy();
    expect(screen.getByTestId('merkel-kav').textContent).toContain('0.9811');
    // ⚠️ 响应是 Pa ⇒ 页面换算成 kPa（101.325）
    expect(screen.getByTestId('merkel-basis').textContent).toContain('101.325');
    expect(screen.getByTestId('merkel-basis-source').textContent).toContain(
      '标准大气压',
    );
    expect(screen.getByTestId('merkel-formula-ref').textContent).toContain(
      'API_CTI_ATC-105_§3.2.4.1',
    );
    expect(screen.getByTestId('merkel-ia-value').textContent).toContain('80.000');
    expect(screen.getByTestId('merkel-air-temp').textContent).toContain('30.00');
    expect(screen.getByTestId('merkel-air-humidity').textContent).toContain('60.0');
    expect(screen.getByTestId('merkel-air-source').textContent).toContain(
      '项目 BEDD 气象·温度/湿度',
    );
  });

  it('atmosphere_source=PROJECT_BEDD ⇒ 标签显示「项目 BEDD 气象·气压」', () => {
    const bedd: MerkelResponse = {
      ...okResponse,
      atmosphere_pa: 95000,
      atmosphere_source: 'PROJECT_BEDD',
    };
    render(<MerkelPage projectId="proj-1" onCalculate={() => bedd} />);
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(screen.getByTestId('merkel-basis-source').textContent).toContain(
      '项目 BEDD 气象·气压',
    );
    // ⚠️ 项目气压 95 kPa ⇒ 页面显示 95.000
    expect(screen.getByTestId('merkel-basis').textContent).toContain('95.000');
  });

  it('请求体 = 项目 + t1/t2/L-G（空气状态与气压由服务端从 BEDD 取）', () => {
    let captured: MerkelRequest | null = null;
    render(
      <MerkelPage
        projectId="proj-1"
        onCalculate={(req) => {
          captured = req;
          return okResponse;
        }}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(captured).not.toBeNull();
    expect(captured!.project_id).toBe('proj-1');
    expect(captured!.t1_c).toBe(40);
    expect(captured!.t2_c).toBe(30);
    expect(captured!.l_g_ratio).toBe(1.0);
    // ⚠️ 空气状态与基准大气压由**服务端**从 BEDD 解析 ⇒ 客户端不传
    expect(Object.keys(captured!)).not.toContain('ia_kj_kg');
    expect(Object.keys(captured!)).not.toContain('atmosphere_pa');
  });

  it('PcsError envelope（422 MERKEL_INPUT_ERROR）→ 显示 code：message', () => {
    const err = {
      response: {
        data: {
          code: 'MERKEL_INPUT_ERROR',
          message: '进水温度 t1_c 必须大于出水温度 t2_c',
        },
      },
    };
    render(
      <MerkelPage
        projectId="proj-1"
        onCalculate={() => {
          throw err;
        }}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    const text = screen.getByTestId('merkel-error').textContent ?? '';
    expect(text).toContain('MERKEL_INPUT_ERROR');
    expect(text).toContain('进水温度');
  });

  it('返回空 ⇒ 提示「计算失败：返回空」', () => {
    render(<MerkelPage projectId="proj-1" onCalculate={() => undefined} />);
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(screen.getByTestId('merkel-error').textContent).toContain('计算失败');
  });
});

/**
 * ⚠️ **项目必填**（批 R · TODO-270）：`MerkelRequest.project_id` 在契约里
 * **required** ⇒ 它既做**访问守卫**又是**基准大气压的来源**
 * ⇒ ⇒ ⇒ 没选项目 ⇒ 页面**不发请求**。
 */
describe('MerkelPage — 项目作用域（批 R · TODO-270）', () => {
  it('没选项目 ⇒ 报错且**不发请求**', () => {
    let called = 0;
    render(
      <MerkelPage
        onCalculate={() => {
          called += 1;
          return okResponse;
        }}
      />,
    );
    expect(screen.getByTestId('merkel-project').textContent).toContain('未选择');
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(called).toBe(0);
    expect(screen.getByTestId('merkel-error').textContent).toContain('请先在顶栏选择项目');
  });

  it('选了项目 ⇒ 请求带该 project_id', () => {
    let captured: MerkelRequest | null = null;
    render(
      <MerkelPage
        projectId="proj-42"
        onCalculate={(req) => {
          captured = req;
          return okResponse;
        }}
      />,
    );
    expect(screen.getByTestId('merkel-project').textContent).toContain('proj-42');
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    expect(captured).not.toBeNull();
    expect(captured!.project_id).toBe('proj-42');
  });
});

// ---------------------------------------------------------------------------
// 批 S2k：「存为结果」流程
// ---------------------------------------------------------------------------

/**造一个成功落库的响应（形状取契约）。*/
const savedResponse: CoolTowerResultResponse = {
  id: '33333333-3333-3333-3333-333333333333',
  project_id: 'proj-1',
  workspace_id: 'ws-1',
  tag_number: 'CT-MERKEL-01',
  standard_profile_code: 'CTI_ATC_105',
  calc_type: 'MERKEL',
  sign_status: 'DRAFT',
  record_hash: 'c0ffee00c0ffee00',
  atmosphere_pa: 101325,
  atmosphere_source: 'STANDARD',
  tower_type: 'COUNTERFLOW_MECH',
  merkel_integral: okResponse.kav_l,
  merkel_t1_c: 40,
  merkel_t2_c: 30,
  merkel_ia_kj_kg: 80,
  merkel_l_g_ratio: 1.0,
  created_at: '2026-12-10T00:00:00Z',
  updated_at: '2026-12-10T00:00:00Z',
};

/**在弹窗里选塔型（antd Select 交互 —— 仿 VesselComputePage 的写法）。*/
async function pickTowerType(label: string): Promise<void> {
  const wrapper = screen.getByTestId('merkel-save-tower');
  const selector = wrapper.querySelector('.ant-select-selector') as HTMLElement;
  fireEvent.mouseDown(selector);
  await waitFor(() => {
    expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
  });
  const dropdown = document.querySelector('.ant-select-dropdown') as HTMLElement;
  const option = within(dropdown).getByText(label).closest('.ant-select-item') as HTMLElement;
  fireEvent.click(option);
}

describe('MerkelPage — 「存为结果」（批 S2k）', () => {
  it('计算后出现「存为结果」按钮 ⇒ 弹窗里 merkel_integral **只读**', async () => {
    render(
      <MerkelPage
        projectId="proj-1"
        workspaceId="ws-1"
        onCalculate={() => okResponse}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    fireEvent.click(screen.getByTestId('merkel-save-open'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
    });
    // ⚠️ **只读**（服务端重算并比对 ⇒ 客户端改不了它）
    const integral = screen.getByTestId('merkel-save-integral') as HTMLInputElement;
    expect(integral.readOnly).toBe(true);
    expect(integral.value).toContain(String(okResponse.kav_l));
  });

  it('提交体 = 项目 + 工作区 + 手填位号 + 塔型 + 只读积分 + **4 个入参成组**', async () => {
    let captured: CoolTowerResultCreateRequest | null = null;
    render(
      <MerkelPage
        projectId="proj-1"
        workspaceId="ws-1"
        onCalculate={() => okResponse}
        onCreateResult={(req) => {
          captured = req;
          return savedResponse;
        }}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    fireEvent.click(screen.getByTestId('merkel-save-open'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
    });
    // 位号手填（裁决 D2 = A）
    const tag = screen.getByTestId('merkel-save-tag') as HTMLInputElement;
    expect(tag.value).toBe('CT-MERKEL-01');
    fireEvent.change(tag, { target: { value: 'CT-999' } });
    await pickTowerType('逆流机械抽风（COUNTERFLOW_MECH）');
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-submit').hasAttribute('disabled')).toBe(false);
    });
    fireEvent.click(screen.getByTestId('merkel-save-submit'));
    await waitFor(() => {
      expect(captured).not.toBeNull();
    });
    expect(captured!.project_id).toBe('proj-1');
    expect(captured!.workspace_id).toBe('ws-1');
    expect(captured!.tag_number).toBe('CT-999');
    expect(captured!.tower_type).toBe('COUNTERFLOW_MECH');
    expect(captured!.calc_type).toBe('MERKEL');
    expect(captured!.sign_status).toBe('DRAFT');
    // ⚠️ `merkel_integral` = **服务端算出来的值**（页面上只读）
    expect(captured!.merkel_integral).toBe(okResponse.kav_l);
    // ⚠️ 4 个入参**成组**（缺一 ⇒ 后端 422）
    expect(captured!.merkel_t1_c).toBe(40);
    expect(captured!.merkel_t2_c).toBe(30);
    expect(captured!.merkel_ia_kj_kg).toBe(80);
    expect(captured!.merkel_l_g_ratio).toBe(1.0);
    // 成功后 ⇒ 成功提示
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-success').textContent).toContain('CT-999');
    });
  });

  it('409（位号重复）⇒ 弹窗内显示 code：message', async () => {
    render(
      <MerkelPage
        projectId="proj-1"
        workspaceId="ws-1"
        onCalculate={() => okResponse}
        onCreateResult={() => {
          throw {
            response: {
              data: {
                code: 'COOL_TOWER_RESULT_TAG_DUPLICATE',
                message: '位号 CT-999 在本项目已存在（同一项目内位号唯一）',
              },
            },
          };
        }}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    fireEvent.click(screen.getByTestId('merkel-save-open'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
    });
    await pickTowerType('逆流机械抽风（COUNTERFLOW_MECH）');
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-submit').hasAttribute('disabled')).toBe(false);
    });
    fireEvent.click(screen.getByTestId('merkel-save-submit'));
    await waitFor(() => {
      const text = screen.getByTestId('merkel-save-error').textContent ?? '';
      expect(text).toContain('COOL_TOWER_RESULT_TAG_DUPLICATE');
      expect(text).toContain('位号');
    });
    // ⚠️ **弹窗不关**（保存失败 ⇒ 留在原地改）
    expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
  });

  it('422（入参不成组）⇒ 弹窗内显示 code：message', async () => {
    render(
      <MerkelPage
        projectId="proj-1"
        workspaceId="ws-1"
        onCalculate={() => okResponse}
        onCreateResult={() => {
          throw {
            response: {
              data: {
                code: 'COOL_TOWER_MERKEL_INPUTS_INCOMPLETE',
                message: 'Merkel 入参不成组',
              },
            },
          };
        }}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    fireEvent.click(screen.getByTestId('merkel-save-open'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
    });
    await pickTowerType('自然通风（NATURAL_DRAFT）');
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-submit').hasAttribute('disabled')).toBe(false);
    });
    fireEvent.click(screen.getByTestId('merkel-save-submit'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-error').textContent).toContain(
        'COOL_TOWER_MERKEL_INPUTS_INCOMPLETE',
      );
    });
  });

  it('工作区**解析不到** ⇒ 按钮禁用 + 提示（不静默）', async () => {
    const spy = vi.spyOn(projectsApi, 'listWorkspaces').mockResolvedValue([]);
    try {
      render(<MerkelPage projectId="proj-1" onCalculate={() => okResponse} />);
      fireEvent.click(screen.getByTestId('merkel-calculate'));
      await waitFor(() => {
        expect(screen.getByTestId('merkel-save-open').hasAttribute('disabled')).toBe(true);
      });
      expect(screen.getByTestId('merkel-save-workspace-hint').textContent).toContain(
        '未找到当前项目绑定的工作区',
      );
    } finally {
      spy.mockRestore();
    }
  });

  it('工作区**自动解析**（裁决 D1 = A）⇒ 取当前项目绑定的那条', async () => {
    const spy = vi.spyOn(projectsApi, 'listWorkspaces').mockResolvedValue([
      {
        workspace_id: 'ws-other',
        workspace_type: 'FORMAL',
        name: '别的项目',
        project_id: 'proj-other',
        created_at: '2026-12-10T00:00:00Z',
        status: 'ACTIVE',
      },
      {
        workspace_id: 'ws-auto',
        workspace_type: 'FORMAL',
        name: '本项目',
        project_id: 'proj-1',
        created_at: '2026-12-10T00:00:00Z',
        status: 'ACTIVE',
      },
    ]);
    let captured: CoolTowerResultCreateRequest | null = null;
    try {
      render(
        <MerkelPage
          projectId="proj-1"
          onCalculate={() => okResponse}
          onCreateResult={(req) => {
            captured = req;
            return savedResponse;
          }}
        />,
      );
      fireEvent.click(screen.getByTestId('merkel-calculate'));
      await waitFor(() => {
        expect(screen.getByTestId('merkel-save-open').hasAttribute('disabled')).toBe(false);
      });
      fireEvent.click(screen.getByTestId('merkel-save-open'));
      await waitFor(() => {
        expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
      });
      await pickTowerType('逆流机械抽风（COUNTERFLOW_MECH）');
      await waitFor(() => {
        expect(screen.getByTestId('merkel-save-submit').hasAttribute('disabled')).toBe(false);
      });
      fireEvent.click(screen.getByTestId('merkel-save-submit'));
      await waitFor(() => {
        expect(captured).not.toBeNull();
      });
      expect(captured!.workspace_id).toBe('ws-auto');
    } finally {
      spy.mockRestore();
    }
  });

  it('保存结果后提交校审（CoolingTowerResult）', async () => {
    submitApprovalMock.mockClear();
    render(
      <MerkelPage
        projectId="proj-1"
        workspaceId="ws-1"
        onCalculate={() => okResponse}
        onCreateResult={() => savedResponse}
      />,
    );
    fireEvent.click(screen.getByTestId('merkel-calculate'));
    fireEvent.click(screen.getByTestId('merkel-save-open'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-modal')).toBeTruthy();
    });
    await pickTowerType('逆流机械抽风（COUNTERFLOW_MECH）');
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-submit').hasAttribute('disabled')).toBe(false);
    });
    fireEvent.click(screen.getByTestId('merkel-save-submit'));
    await waitFor(() => {
      expect(screen.getByTestId('merkel-save-status').textContent).toContain('已保存');
    });

    fireEvent.click(screen.getByTestId('merkel-submit-review'));
    await waitFor(() => {
      expect(submitApprovalMock).toHaveBeenCalledWith(
        'CoolingTowerResult',
        savedResponse.id,
      );
      expect(screen.getByTestId('merkel-save-status').textContent).toContain('已提交校审');
    });
  });
});
