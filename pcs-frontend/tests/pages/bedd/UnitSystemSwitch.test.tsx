/**
 * `UnitSystemSwitch` 的**词表来源**测试（TODO-213 · P10-K 验收唯一未达成项）。
 *
 * ## 本文件钉的规则
 *
 * 1. **下拉选项来自 `GET /meta/enums` 的 `UnitSystem` 组**
 *    ⇒ ⇒ ⇒ 后端加一套单位制 ⇒ ⇒ ⇒ 前端**自动跟上**（断言里放一个「第三套」）。
 * 2. **拉不到 ⇒ ⇒ ⇒ 退回兜底词表** ⇒ ⇒ ⇒ 页面**照能用**
 *    ⇒ ⇒ ⇒ （老后端 / 滚动发布 / 网络抖动 ⇒ ⇒ ⇒ 不能白屏）。
 *
 * ## 为什么这两条都要断
 *
 * 只断 ① ⇒ ⇒ ⇒ 「永远用兜底」也能过 ⇒ ⇒ ⇒ ⇒ 那就等于没接后端；
 * 只断 ② ⇒ ⇒ ⇒ 「拉不到就白屏」也能过 ⇒ ⇒ ⇒ ⇒ 那滚动发布时 BEDD 页面直接死。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';

vi.mock('../../../src/api/client', () => ({
  api: { get: vi.fn() },
  handleSessionOver: vi.fn(),
}));

import { UnitSystemSwitch } from '../../../src/pages/bedd/UnitSystemSwitch';
import { api } from '../../../src/api/client';
import type { UnitSystem } from '../../../src/utils/units';

const get = vi.mocked(api.get);

/** 打开 antd Select 的下拉（options 只在下拉里渲染）。 */
async function openDropdown(): Promise<HTMLElement> {
  const selector = document.querySelector('.ant-select-selector');
  if (selector) {
    fireEvent.mouseDown(selector);
  }
  await waitFor(() => {
    expect(document.querySelector('.ant-select-dropdown')).toBeTruthy();
  });
  return document.querySelector('.ant-select-dropdown') as HTMLElement;
}

beforeEach(() => {
  get.mockReset();
});

describe('UnitSystemSwitch — 词表从后端取（TODO-213）', () => {
  it('下拉选项来自 `/meta/enums` 的 `UnitSystem` 组（后端加一套 ⇒ 前端跟着显示）', async () => {
    get.mockResolvedValue({
      data: {
        UnitSystem: [
          { value: 'SI', label: 'SI（后端下发）', order: 1 },
          { value: 'US', label: 'US（后端下发）', order: 2 },
          // ⚠️ **第三套**（后端新增）⇒ ⇒ ⇒ 前端**必须**显示 ⇒ ⇒ ⇒
          // ⇒ ⇒ ⇒ 否则「后端加一套、前端不会变」这个缺口只是换了个地方复发。
          { value: 'XX', label: '第三套（后端新增）', order: 3 },
        ],
      },
    } as never);

    render(<UnitSystemSwitch value="SI" onChange={() => {}} />);
    const dropdown = await openDropdown();

    expect(get).toHaveBeenCalledWith('/meta/enums');
    expect(within(dropdown).getByText('第三套（后端新增）')).toBeTruthy();
    expect(within(dropdown).getByText('SI（后端下发）')).toBeTruthy();
    // ⚠️ **兜底 label 不该出现** ⇒ ⇒ ⇒ 它只在「拉不到」时用 ⇒ ⇒ ⇒
    // ⇒ ⇒ ⇒ 出现 ⇒ ⇒ ⇒ 说明组件压根没接后端（那本测试就白写了）。
    expect(within(dropdown).queryByText('SI（kPa · ℃ · m）')).toBeNull();
  });

  it('拉不到 `/meta/enums` ⇒ ⇒ 退回兜底词表（老后端兼容 ⇒ 页面照能用）', async () => {
    get.mockRejectedValue(new Error('老后端没有这一组'));

    render(<UnitSystemSwitch value="SI" onChange={() => {}} />);
    const dropdown = await openDropdown();

    expect(within(dropdown).getByText('SI（kPa · ℃ · m）')).toBeTruthy();
    expect(within(dropdown).getByText('US（psi · ℉ · ft）')).toBeTruthy();
  });

  it('当前单位制**不在契约内** ⇒ ⇒ ⇒ 显示「没有换算因子」的提示（评审 H2）', async () => {
    // ⚠️ **为什么**：后端加第三套 ⇒ ⇒ ⇒ 换算侧**只认 `US`** ⇒ ⇒ ⇒
    // ⇒ ⇒ ⇒ 第三套**不会被换算** ⇒ ⇒ ⇒ ⇒ ⇒ 那用户必须**看得见**这件事
    // ⚠️ **契约外的值** ⇒ ⇒ ⇒ 用 `as` 强转（运行时确实可能是它）
    get.mockResolvedValue({
      data: { UnitSystem: [{ value: 'XX', label: '第三套（后端新增）', order: 1 }] },
    } as never);
    render(<UnitSystemSwitch value={'XX' as UnitSystem} onChange={() => {}} />);
    await waitFor(() =>
      expect(screen.getByTestId('unit-system-unknown-tag')).toBeTruthy(),
    );
  });

  it('`/meta/enums` 回来了但**没有** `UnitSystem` 组 ⇒ ⇒ ⇒ 也退回兜底', async () => {
    // ⚠️ **「200 但少一组」**是最阴的一种 ⇒ ⇒ ⇒ 若不退回 ⇒ ⇒ ⇒ 下拉**空着**
    // ⇒ ⇒ ⇒ ⇒ 用户看到「单位制」下拉里什么都没有 ⇒ ⇒ ⇒ ⇒ 而页面**不报错**
    get.mockResolvedValue({ data: { RecordSignStatus: [] } } as never);

    render(<UnitSystemSwitch value="SI" onChange={() => {}} />);
    const dropdown = await openDropdown();

    expect(within(dropdown).getByText('SI（kPa · ℃ · m）')).toBeTruthy();
  });
});
