/**
 * AssetListPage — CONFIG 资产列表 + 详情（P45-2-3 / Task 21）。
 *
 * ⚠️ **这段以「代码实际行为」为准**（bug-190 · 2026-12-02 校准）——
 * 此前这里写的是**旧世界**（「更新人 / 更新时间」两列 · 4 态 · `IN_APPROVAL` ·
 * 详情含 hash + tags）⇒ ⇒ ⇒ 与实现脱节 ⇒ ⇒ ⇒ 读注释的人会被误导。
 *
 * - 6 类分组的 Tabs：**CATEGORY_1~6**（标签取自 `CONFIG_CATEGORY_LABEL`
 *   ⇒ ⚠️ **不是** SPEC §7.10.1 的展示顺序，且「标准数据库」在那 6 类里**没有**对应项）
 * - 表格列：名称 / 当前版本 / 状态 / 操作
 *   （⚠️ **没有**「更新人 / 更新时间」两列 —— `config_assets` 表**没有**这两列）
 * - 状态：契约的 **5 态**（草稿 / 待审批 / 已批准 / 已发布 / 已作废）
 * - 操作：查看 / 编辑（仅 DRAFT 启用）/ 审批（仅 **PENDING** 启用）/ 版本（始终启用）
 * - 行点击 → 详情 Drawer（只显示**契约里真实存在**的字段：名称 / 类别 / 当前版本 / 状态）
 *
 * Props（SPEC 锁定）：
 *   assets: ConfigAsset[]
 *   onEdit?: (asset) => void
 *   onApprove?: (asset) => void
 *   onVersion?: (asset) => void
 */
import { useMemo, useState } from 'react';
import {
  Button,
  Descriptions,
  Drawer,
  Empty,
  Space,
  Table,
  Tabs,
  Tag,
  Typography,
} from 'antd';

import { RevTimeline, type RevVersion } from '../../components/common/RevTimeline';
import {
  CONFIG_CATEGORY_LABEL,
  CONFIG_CATEGORY_ORDER,
  CONFIG_STATUS_LABEL,
  CONFIG_STATUS_TAG_COLOR,
  type ConfigAsset,
  type ConfigCategory,
} from '../../types/configAsset';
import { DEV_BEARER } from '../../constants/env';
import { useAuth } from '../../store/auth';
import type { StrictColumns } from '../../types/strictColumns';

interface Props {
  assets: ConfigAsset[];
  onEdit?: (asset: ConfigAsset) => void;
  onApprove?: (asset: ConfigAsset) => void;
  onVersion?: (asset: ConfigAsset) => void;
}

type CategoryFilter = 'ALL' | ConfigCategory;

export function AssetListPage({ assets, onEdit, onApprove, onVersion }: Props): JSX.Element {
  const [activeCategory, setActiveCategory] = useState<CategoryFilter>('ALL');
  const [detailAsset, setDetailAsset] = useState<ConfigAsset | null>(null);
  const [revAssetId, setRevAssetId] = useState<string | null>(null);
  const [revisions, setRevisions] = useState<RevVersion[]>([]);
  const [revisionsLoading, setRevisionsLoading] = useState(false);

  const filtered = useMemo(() => {
    if (activeCategory === 'ALL') return assets;
    return assets.filter((a) => a.category === activeCategory);
  }, [assets, activeCategory]);

  const columns: StrictColumns<ConfigAsset> = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (_: unknown, row: ConfigAsset) => (
        <Typography.Text data-testid="asset-name">{row.name}</Typography.Text>
      ),
    },
    {
      title: '当前版本',
      dataIndex: 'current_version',
      key: 'current_version',
      width: 100,
      render: (v: string) => (
        <Tag data-testid="asset-version" style={{ fontFamily: 'var(--font-mono, monospace)' }}>
          {v}
        </Tag>
      ),
    },
    {
      // ⚠️ **子类**（TODO-317 · 裁决实施批 F）：模板资产（`PROJECT_TEMPLATE`）
      // 此前与普通资产**逐字同形** ⇒ ⇒ ⇒ 用户分不出「这一行是项目模板」。
      title: '子类',
      dataIndex: 'asset_subtype',
      key: 'asset_subtype',
      width: 140,
      render: (v: string | null | undefined) => (
        <Tag data-testid="asset-subtype">{v ?? '—'}</Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (s: ConfigAsset['status']) => (
        <Tag color={CONFIG_STATUS_TAG_COLOR[s]} data-testid="asset-status" data-status={s}>
          {CONFIG_STATUS_LABEL[s]}
        </Tag>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 240,
      render: (_: unknown, row: ConfigAsset) => (
        <Space>
          <Button
            type="link"
            size="small"
            data-testid="asset-action-view"
            onClick={(e) => {
              e.stopPropagation();
              setDetailAsset(row);
            }}
          >
            查看
          </Button>
          <Button
            type="link"
            size="small"
            data-testid="asset-action-edit"
            disabled={row.status !== 'DRAFT'}
            onClick={(e) => {
              e.stopPropagation();
              onEdit?.(row);
            }}
          >
            编辑
          </Button>
          <Button
            type="link"
            size="small"
            data-testid="asset-action-approve"
            disabled={row.status !== 'PENDING'}
            onClick={(e) => {
              e.stopPropagation();
              onApprove?.(row);
            }}
          >
            审批
          </Button>
          <Button
            type="link"
            size="small"
            data-testid="asset-action-version"
            onClick={(e) => {
              e.stopPropagation();
              onVersion?.(row);
              // 拉取 RevTimeline 数据
              setRevAssetId(row.asset_id);
              setRevisionsLoading(true);
              // ⚠️ **用会话里的真 token**（P10-F · 评审 #9）——
              // `DEV_BEARER` 是**写死的假 token**（`Bearer mock-jwt-token`）
              // ⇒ 真后端通道下必然 401。
              // ⚠️ 没会话时（未登录）才回退 `DEV_BEARER`（保持既有开发流程不变）。
              const token = useAuth.getState().accessToken;
              const authorization = token ? `Bearer ${token}` : DEV_BEARER;
              void fetch(`/api/v1/config/assets/${row.asset_id}/revisions`, {
                headers: { Authorization: authorization },
              })
                .then((r) => (r.ok ? r.json() : []))
                .then((j: RevVersion[]) => setRevisions(j))
                .catch(() => {/* network unavailable (jsdom / offline) */})
                .finally(() => setRevisionsLoading(false));
            }}
          >
            版本
          </Button>
        </Space>
      ),
    },
  ];

  const tabItems = [
    {
      key: 'ALL',
      label: '全部',
    },
    ...CONFIG_CATEGORY_ORDER.map((c) => ({
      key: c,
      label: CONFIG_CATEGORY_LABEL[c],
    })),
  ];

  return (
    <div data-testid="config-asset-page">
      <Typography.Title level={3} data-testid="config-asset-title">
        CONFIG 资产
      </Typography.Title>

      <Tabs
        data-testid="config-asset-tabs"
        activeKey={activeCategory}
        onChange={(k) => setActiveCategory(k as CategoryFilter)}
        items={tabItems}
      />

      {filtered.length === 0 ? (
        <Empty description="无资产" data-testid="asset-empty" />
      ) : (
        <Table<ConfigAsset>
          rowKey="asset_id"
          columns={columns}
          dataSource={filtered}
          pagination={false}
          onRow={(record) => ({
            'data-testid': 'asset-row',
            'data-asset-id': record.asset_id,
            'data-category': record.category,
            'data-status': record.status,
            onClick: () => setDetailAsset(record),
          })}
        />
      )}

      <Drawer
        title={detailAsset ? `资产详情：${detailAsset.name}` : '资产详情'}
        placement="right"
        width={520}
        open={!!detailAsset}
        onClose={() => setDetailAsset(null)}
      >
        <Button
          data-testid="asset-detail-open-rev"
          onClick={() => detailAsset && setRevAssetId(detailAsset.asset_id)}
          style={{ marginBottom: 16 }}
        >
          查看版本历史
        </Button>
        {detailAsset && (
          <Descriptions column={1} bordered size="small" data-testid="asset-detail">
            <Descriptions.Item label="名称">{detailAsset.name}</Descriptions.Item>
            <Descriptions.Item label="类别">
              <Tag>{CONFIG_CATEGORY_LABEL[detailAsset.category]}</Tag>
              <Typography.Text type="secondary" style={{ marginLeft: 8 }}>
                {detailAsset.category}
              </Typography.Text>
            </Descriptions.Item>
            <Descriptions.Item label="当前版本">{detailAsset.current_version}</Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={CONFIG_STATUS_TAG_COLOR[detailAsset.status]}>
                {CONFIG_STATUS_LABEL[detailAsset.status]}
              </Tag>
            </Descriptions.Item>
          </Descriptions>
        )}
      </Drawer>

      {/* 版本历史 RevTimeline（P2 8 组件实例化）*/}
      <Drawer
        title="版本历史"
        placement="right"
        width={520}
        open={!!revAssetId}
        onClose={() => setRevAssetId(null)}
        data-testid="asset-rev-drawer"
      >
        {revisionsLoading ? (
          <Typography.Text type="secondary">加载中…</Typography.Text>
        ) : revisions.length === 0 ? (
          <Empty description="无版本记录" />
        ) : (
          <RevTimeline versions={revisions} />
        )}
      </Drawer>
    </div>
  );
}

export default AssetListPage;

// ⚠️ 原先导出的 STATUS_TO_BADGE（ConfigAsset 4 态 → StateBadge 9 态）已删
// （bug-188）：它把 `IN_APPROVAL` 当成资产状态，而后端产的是 `PENDING`；
// 而这张表**零消费者**（`InputChecklistPanel` 有自己的同名局部常量）。
// 为没人读的映射编一套语义等价 = 把猜测固化成代码。要复用的话，
// 该页面直接用自己的 module + 词表渲染 StateBadge（判别联合要求成对加）。