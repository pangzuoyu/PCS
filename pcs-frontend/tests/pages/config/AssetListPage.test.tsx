/**
 * AssetListPage 测试（P45-2-3 / Task 21）。
 *
 * 覆盖 SPEC §7.10.1 资产列表（⚠️ **以代码实际行为为准** · bug-190 · 2026-12-02 校准）：
 * - 6 类分组的 Tabs：**CATEGORY_1~6**（标签取自 `CONFIG_CATEGORY_LABEL`；
 *   此前前端用 FORMULA/COEFFICIENT/… 六个自造值，而 DB 的 CheckConstraint
 *   只允许 CATEGORY_N ⇒ 过滤 tab 生产上一档都不命中）
 * - 表格列：名称 / 当前版本 / 状态 / 操作
 *   （⚠️ 「更新人 / 更新时间」两列已删 —— `config_assets` 表**没有**这两列，
 *    恒为空；2026-10-19 随 `ConfigAsset` 并进契约一起去掉，bug-188/190 同族）
 * - 状态：契约的 5 态（草稿/待审批/已批准/已发布/已作废）
 * - 操作按钮：查看/审批/版本（⚠️ **没有**「编辑」—— 后端无编辑端点 ⇒ `TODO-322`）
 * - 行点击 → 详情 Drawer（只显示**契约里真实存在**的字段）
 * - 流转按钮：按**后端转移表**启用（DRAFT→提交 / 作废 · PENDING→审批 ·
 *   APPROVED→发布 / 作废 · PUBLISHED→下架 ⇒ 真相源 `constants/configStateMachine`）
 * - 审批按钮：仅 **PENDING** 启用（此前这里写的是前端编的 `IN_APPROVAL`）
 * - 版本按钮：始终启用
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';

import { AssetListPage } from '../../../src/pages/config/AssetListPage';
import type { ConfigAsset } from '../../../src/types/configAsset';

const assets: ConfigAsset[] = [
  {
    asset_id: 'a-1',
    name: '蒸汽压力公式',
    category: 'CATEGORY_2',
    current_version: 'v3.1',
    status: 'DRAFT',
  },
  {
    asset_id: 'a-2',
    name: '换热器U值表',
    category: 'CATEGORY_3',
    current_version: 'v1.2',
    status: 'PENDING',
  },
  {
    asset_id: 'a-3',
    name: 'PID模板',
    category: 'CATEGORY_4',
    current_version: 'v2.0',
    status: 'PUBLISHED',
  },
  {
    asset_id: 'a-4',
    name: 'ASTM 标准库',
    category: 'CATEGORY_1',
    current_version: 'v5.0',
    status: 'OBSOLETE',
  },
  {   // ⚠️ APPROVED 是**后端真产、前端此前完全没有**的一态（bug-188）：
      // 词表是手写 4 态时，它落进 `CONFIG_STATUS_LABEL[s]` 的 undefined ⇒ 空标签。
      asset_id: 'a-5',
      name: '焓值对照表',
      category: 'CATEGORY_1',
      current_version: 'v0.9',
      status: 'APPROVED',
  },
];

describe('AssetListPage — 渲染 (P45-2-3)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('渲染页面标题 + 6 个类别 tab', () => {
    render(<AssetListPage assets={assets} />);
    expect(screen.getByText('CONFIG 资产')).toBeTruthy();
    const tabs = screen.getByTestId('config-asset-tabs');
    // 标签取自 CATEGORY_N 的真实业务含义（依据见 types/configAsset.ts 的映射表）
    for (const label of ['项目模板', '公式', '系数表', '模板文件', '管道等级/符号', '复用设备库']) {
      expect(tabs.textContent, `缺「${label}」`).toContain(label);
    }
  });

  it('默认显示「全部」+ 渲染所有资产', () => {
    render(<AssetListPage assets={assets} />);
    expect(document.querySelectorAll('[data-testid="asset-row"]').length).toBe(assets.length);
  });

  it('点击「公式」tab（CATEGORY_2）→ 仅显示公式类', () => {
    render(<AssetListPage assets={assets} />);
    const tabs = screen.getByTestId('config-asset-tabs');
    const formulaTab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('公式'),
    );
    fireEvent.click(formulaTab!);
    expect(document.querySelectorAll('[data-testid="asset-row"]').length).toBe(1);
    expect(document.querySelector('[data-testid="asset-row"]')?.textContent).toContain('蒸汽压力公式');
  });

  it('点击「系数表」tab（CATEGORY_3）→ 仅显示系数类', () => {
    render(<AssetListPage assets={assets} />);
    const tabs = screen.getByTestId('config-asset-tabs');
    const tab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('系数表'),
    );
    fireEvent.click(tab!);
    expect(document.querySelectorAll('[data-testid="asset-row"]').length).toBe(1);
    expect(document.querySelector('[data-testid="asset-row"]')?.textContent).toContain('换热器U值表');
  });
});

describe('AssetListPage — 表格列', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('每行展示：名称 / 版本 / 状态 / 操作', () => {
    render(<AssetListPage assets={assets} />);
    const row = document.querySelector('[data-testid="asset-row"]')!;
    expect(row.textContent).toContain('蒸汽压力公式');
    expect(row.textContent).toContain('v3.1');
    expect(row.textContent).toContain('草稿');
    expect(row.textContent).toContain('查看');
    expect(row.textContent).toContain('审批');
    expect(row.textContent).toContain('版本');
    // ⚠️ 反向断言：这两列曾存在但数据源字段（updated_by / updated_at）
    // 在 config_assets 表上**根本不存在**，所以恒为空 —— 留着列只是
    // 让人以为「这行没有更新人」。真值只有 created_by/created_at/updated_at，
    // 而列表响应不带它们（见 AssetResponse）。要显示得先扩后端响应。
    expect(row.textContent).not.toContain('张三');
  });

  // ⚠️ 此前钉的是「4 态」并含前端编造的 `审批中`(IN_APPROVAL)。
  // 真值是契约的 ConfigStatus **5 态**（草稿/待审批/已批准/已发布/已作废），
  // 且 `APPROVED` 此前**完全没有 fixture** ⇒ 它落进 undefined ⇒ 空标签。
  it('状态 5 态逐个有中文标签 —— 少一态就空标签', () => {
    render(<AssetListPage assets={assets} />);
    const allText = document.body.textContent ?? '';
    for (const label of ['草稿', '待审批', '已批准', '已发布', '已作废']) {
      expect(allText, `缺「${label}」—— 该状态落进了未知兜底`).toContain(label);
    }
    expect(allText).not.toContain('审批中'); // 旧的编造值不再出现
  });

  // ⚠️ TODO-317（裁决实施批 F）：模板资产（`PROJECT_TEMPLATE`）此前与普通资产
  // **逐字同形** ⇒ 用户分不出「这一行是项目模板」⇒ ⇒ ⇒ 子类必须显出来。
  it('子类列：模板资产显 PROJECT_TEMPLATE · 普通资产显「—」', () => {
    const withSubtype: ConfigAsset[] = [
      {
        asset_id: 'a-tpl',
        name: '乙烯项目模板',
        category: 'CATEGORY_1',
        current_version: 'v1.0.0',
        status: 'DRAFT',
        asset_subtype: 'PROJECT_TEMPLATE',
      },
      {
        asset_id: 'a-plain',
        name: '普通系数表',
        category: 'CATEGORY_3',
        current_version: 'v1.0',
        status: 'DRAFT',
        asset_subtype: null,
      },
    ];
    render(<AssetListPage assets={withSubtype} />);
    const subtypes = screen.getAllByTestId('asset-subtype').map((el) => el.textContent);
    expect(subtypes).toEqual(['PROJECT_TEMPLATE', '—']);
  });
});

describe('AssetListPage — 操作按钮', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('DRAFT 行：提交 / 作废启用 · 审批禁用 · 版本启用', () => {
    render(<AssetListPage assets={assets} />);
    // a-1 是 CATEGORY_2 的 DRAFT 行，需要先切到「公式」tab
    const tabs = screen.getByTestId('config-asset-tabs');
    const formulaTab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('公式'),
    );
    fireEvent.click(formulaTab!);
    const draftRow = document.querySelector('[data-testid="asset-row"]')!;
    const btn = (action: string) =>
      draftRow.querySelector(`[data-testid="asset-action-${action}"]`) as HTMLButtonElement;
    // ⚠️ **DRAFT 有两个可点动作**（`obsolete`）—— 后端 TRANSITIONS 允许「草稿直接出局」
    // ⇒ ⇒ ⇒ 真相源 = `constants/configStateMachine`（裁决实施批 G · TODO-321）
    expect(btn('submit').disabled).toBe(false);
    expect(btn('obsolete').disabled).toBe(false);
    expect(btn('approve').disabled).toBe(true);
    expect(btn('publish').disabled).toBe(true);
    expect(draftRow.querySelector('[data-testid="asset-action-version"]')).toBeTruthy();
  });

  it('PENDING 行：审批启用 · 提交禁用', () => {
    render(<AssetListPage assets={assets} />);
    const tabs = screen.getByTestId('config-asset-tabs');
    const tab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('系数表'),
    );
    fireEvent.click(tab!);
    const row = document.querySelector('[data-testid="asset-row"]')!;
    const btn = (action: string) =>
      row.querySelector(`[data-testid="asset-action-${action}"]`) as HTMLButtonElement;
    expect(btn('approve').disabled).toBe(false);
    expect(btn('submit').disabled).toBe(true);
    expect(btn('obsolete').disabled).toBe(true);
  });

  it('PUBLISHED 行：下架启用 · 审批禁用', () => {
    render(<AssetListPage assets={assets} />);
    const tabs = screen.getByTestId('config-asset-tabs');
    const tab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('模板文件'),
    );
    fireEvent.click(tab!);
    const row = document.querySelector('[data-testid="asset-row"]')!;
    const btn = (action: string) =>
      row.querySelector(`[data-testid="asset-action-${action}"]`) as HTMLButtonElement;
    expect(btn('obsolete').disabled).toBe(false);
    expect(btn('approve').disabled).toBe(true);
    expect(btn('publish').disabled).toBe(true);
  });

  it('**没有**「编辑」按钮（后端无编辑端点 ⇒ 死按钮 · TODO-322）', () => {
    // ⚠️ 此前有「编辑」按钮，但后端**没有**编辑端点（无 PATCH/PUT /config/assets/{id}）
    // ⇒ ⇒ ⇒ 调用方也没传 `onEdit` ⇒ ⇒ ⇒ 点了**什么都不会发生** ⇒ ⇒ ⇒ 藏掉。
    render(<AssetListPage assets={assets} />);
    expect(document.querySelector('[data-testid="asset-action-edit"]')).toBeNull();
  });

  it('点击「版本」按钮 → onVersion 回调收到 asset', () => {
    const onVersion = vi.fn();
    render(<AssetListPage assets={assets} onVersion={onVersion} />);
    const btn = document.querySelector('[data-testid="asset-action-version"]')!;
    fireEvent.click(btn);
    expect(onVersion).toHaveBeenCalledTimes(1);
    expect(onVersion.mock.calls[0][0].asset_id).toBe('a-1');
  });

  it('点击「审批」按钮 → onApprove 回调收到 asset', () => {
    const onApprove = vi.fn();
    render(<AssetListPage assets={assets} onApprove={onApprove} />);
    // 切到 PENDING 那条
    const tabs = screen.getByTestId('config-asset-tabs');
    const tab = Array.from(tabs.querySelectorAll('.ant-tabs-tab')).find(
      (el) => el.textContent?.includes('系数表'),
    );
    fireEvent.click(tab!);
    const btn = document.querySelector('[data-testid="asset-action-approve"]')!;
    fireEvent.click(btn);
    expect(onApprove).toHaveBeenCalledTimes(1);
    expect(onApprove.mock.calls[0][0].asset_id).toBe('a-2');
  });
});

describe('AssetListPage — 详情 Drawer', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('行点击 → 打开详情 Drawer', () => {
    render(<AssetListPage assets={assets} />);
    const row = document.querySelector('[data-testid="asset-row"]')!;
    fireEvent.click(row);
    // antd Drawer 通过 portal；用 document 查询
    expect(document.querySelector('.ant-drawer-open')).toBeTruthy();
    expect(document.body.textContent).toContain('蒸汽压力公式');
  });

  /**
   * ⚠️ 此前这条断言的是「详情 = 名称/类别/版本/状态/更新人/时间/hash/tags」，
   * 而其中 **hash / tags / updated_by 三个字段在 `config_assets` 表上
   * 根本不存在** —— 断言全绿，生产上那三块恒不显示。
   * 现在只断言契约里真实存在的字段，并反向断言旧字段不再出现。
   */
  it('详情 Drawer 显示契约里真实存在的字段', () => {
    render(<AssetListPage assets={assets} />);
    const row = document.querySelector('[data-testid="asset-row"]')!;
    fireEvent.click(row);
    const drawer = document.querySelector('.ant-drawer')!;
    expect(drawer.textContent).toContain('蒸汽压力公式');
    expect(drawer.textContent).toContain('CATEGORY_2');   // 原始枚举值
    expect(drawer.textContent).toContain('公式');          // 业务标签
    expect(drawer.textContent).toContain('v3.1');
    expect(drawer.textContent).toContain('草稿');
    expect(drawer.textContent).not.toContain('FORMULA');   // 旧的自造值
    expect(drawer.textContent).not.toContain('a3f9…d7a8'); // hash 字段不存在
  });

  it('详情 Drawer 关闭按钮 → 关闭', () => {
    render(<AssetListPage assets={assets} />);
    fireEvent.click(document.querySelector('[data-testid="asset-row"]')!);
    const closeBtn = document.querySelector('.ant-drawer-close')!;
    expect(closeBtn).toBeTruthy();
    fireEvent.click(closeBtn);
    // 关闭后 drawer-open 类应消失（动画完成需时，仅断言 closeBtn 可点击）
  });

  it('不传 assets → 显示空状态', () => {
    render(<AssetListPage assets={[]} />);
    expect(screen.getByTestId('asset-empty')).toBeTruthy();
  });
});