/**
 * BEDD 公用工程结构化编辑器测试（UtilityStreams / ElectricalSpecs）。
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

import {
  UtilityStreamsEditor,
  ElectricalSpecsEditor,
  type UtilityStreamSpec,
} from '../../../src/pages/bedd/UtilityEditors';

describe('UtilityStreamsEditor', () => {
  it('新增物流规格并回调结构化字段', async () => {
    const onChange = vi.fn();
    render(<UtilityStreamsEditor value={[]} onChange={onChange} />);

    fireEvent.click(screen.getByTestId('utility-stream-add'));
    fireEvent.change(await screen.findByPlaceholderText('steam'), { target: { value: 'lp_steam' } });
    fireEvent.change(screen.getByPlaceholderText('9 Barg Steam'), { target: { value: '低压蒸汽' } });
    fireEvent.click(screen.getByText(/保\s*存/));

    await waitFor(() => expect(onChange).toHaveBeenCalledTimes(1));
    const next = onChange.mock.calls[0][0] as UtilityStreamSpec[];
    expect(next).toHaveLength(1);
    expect(next[0]).toMatchObject({ key: 'lp_steam', name: '低压蒸汽', category: 'STEAM' });
  });

  it('拒绝非法 JSON 组成且不回调', async () => {
    const onChange = vi.fn();
    render(<UtilityStreamsEditor value={[]} onChange={onChange} />);

    fireEvent.click(screen.getByTestId('utility-stream-add'));
    fireEvent.change(await screen.findByPlaceholderText('steam'), { target: { value: 'air' } });
    fireEvent.change(screen.getByPlaceholderText('9 Barg Steam'), { target: { value: '仪表空气' } });
    const jsonArea = screen.getByPlaceholderText('{"H2O": 1.0}');
    fireEvent.change(jsonArea, { target: { value: '{bad json' } });
    fireEvent.click(screen.getByText(/保\s*存/));

    expect(await screen.findByText('组成 不是合法 JSON')).toBeTruthy();
    expect(onChange).not.toHaveBeenCalled();
  });

  it('删除已有规格', () => {
    const onChange = vi.fn();
    const rows: UtilityStreamSpec[] = [
      { key: 'steam', name: '蒸汽', category: 'STEAM', press: 0.9, temp: 175 },
    ];
    render(<UtilityStreamsEditor value={rows} onChange={onChange} />);

    fireEvent.click(screen.getByText('删除'));
    expect(onChange).toHaveBeenCalledWith([]);
  });
});

describe('ElectricalSpecsEditor', () => {
  it('新增电力规格并保留默认负荷类别/频率', async () => {
    const onChange = vi.fn();
    render(<ElectricalSpecsEditor value={[]} onChange={onChange} />);

    fireEvent.click(screen.getByTestId('electrical-spec-add'));
    fireEvent.change(await screen.findByPlaceholderText('elec_motor_hv'), {
      target: { value: 'elec_hv' },
    });
    fireEvent.change(screen.getByPlaceholderText('高压电机'), { target: { value: '高压电机' } });
    fireEvent.click(screen.getByText(/保\s*存/));

    await waitFor(() => expect(onChange).toHaveBeenCalledTimes(1));
    const next = onChange.mock.calls[0][0] as Array<Record<string, unknown>>;
    expect(next).toEqual([
      expect.objectContaining({ key: 'elec_hv', name: '高压电机', load_type: 'MOTOR', frequency_hz: 50 }),
    ]);
  });
});
