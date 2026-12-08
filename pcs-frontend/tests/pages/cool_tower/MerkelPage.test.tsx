/**
 * MerkelPage 测试（批 R · TODO-270）。
 *
 * 覆盖 SPEC §7.12（设备计算统一页面模式）：
 * - PageHeader + t1/t2/ia/L-G 输入
 * - 计算成功（KaV/L + 生效基准 kPa + 基准来源 + 公式溯源）
 * - **项目必填**（守卫 + 基准都靠项目 ⇒ 没选项目 ⇒ 不发请求）
 * - PcsError envelope ⇒ 显示 `code：message`
 */
import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';

import { MerkelPage } from '../../../src/pages/cool_tower/MerkelPage';
import type {
  MerkelRequest,
  MerkelResponse,
} from '../../../src/types/cool_tower';

const okResponse: MerkelResponse = {
  kav_l: 0.9811,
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
    expect(screen.getByTestId('merkel-ia')).toBeTruthy();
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

  it('请求体 = 项目 + t1/t2/ia/L-G（且**不带**气压）', () => {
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
    expect(captured!.ia_kj_kg).toBe(80);
    expect(captured!.l_g_ratio).toBe(1.0);
    // ⚠️ 基准大气压由**服务端**解析 ⇒ 客户端**不传**气压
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
