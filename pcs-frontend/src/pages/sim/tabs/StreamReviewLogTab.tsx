/**
 * 物流详情 —— 「校核记录」Tab（SPEC §7.7.2 · P9B-3 · T8 · TODO-112 改）。
 *
 * 数据源：`GET /streams/{id}/review-log`（**项目守卫**端点）
 * ⇒ 设计师能读到**自己物流**的校核经过。
 *
 * ⚠️ **过滤在后端** —— 端点只返回 `SUBMIT_FOR_CHECK` / `PASS_CHECK` /
 * `REJECT_CHECK` 三条（最小暴露原则）⇒ 前端**不得**再过滤一遍
 * （两处过滤 = 两个口径 = 迟早漂移）⇒ 本文件里**没有** `REVIEW_TRANSITIONS`。
 *
 * ⚠️ **为什么不再用 `GET /audit-logs`**：那个端点限 SYSTEM_ADMIN
 * （`audit_logs` 表**没有** `project_id` ⇒ 无法按项目守卫）⇒
 * 非管理员看到的是「无权查看」。
 */
import { useEffect, useState } from 'react';
import { Alert, Card, Table, Typography } from 'antd';

import { streamApi, type ReviewLogItem } from '../../../api/stream';
import { describePcsError } from '../../../api/errors';

/** 转移名 → 中文（其余原样显示，不猜）。 */
const TRANSITION_LABEL: Record<string, string> = {
  SUBMIT_FOR_CHECK: '提交校对',
  PASS_CHECK: '校对通过',
  REJECT_CHECK: '校对驳回',
};

/**
 * 一行 + **唯一 key**（TODO-142）。
 *
 * ⚠️ **为什么不能只用 `${transition}-${occurred_at}`**：后端 `AuditLog.occurred_at`
 * 是 `server_default=func.now()` ⇒ PostgreSQL 的 `now()` = **事务时间戳**
 * ⇒ ⇒ ⇒ **同一事务里写的所有审计行时间戳逐字相同** ⇒ ⇒ ⇒ 同一事务里出现
 * **两条同 `transition`** 的记录时 ⇒ key **完全撞车** ⇒ React 复用错行。
 *
 * ⇒ ⇒ ⇒ 行号（`index`）是**服务端排序**后的确定位置（后端按
 * `occurred_at ASC, audit_id ASC` 排）⇒ ⇒ ⇒ 追加在末尾 ⇒ **既能破同值**，
 * 又不会让已渲染的行换 key（换 key = 整表重建）。
 */
interface ReviewLogRow extends ReviewLogItem {
  key: string;
}

export function StreamReviewLogTab({ streamId }: { streamId: string }): JSX.Element {
  const [rows, setRows] = useState<ReviewLogItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setErrorMsg(null);
    streamApi
      .fetchReviewLog(streamId)
      .then((res) => {
        if (!cancelled) setRows(res ?? []);
      })
      .catch((err: unknown) => {
        if (!cancelled) setErrorMsg(describePcsError(err, '加载校核记录失败'));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [streamId]);

  // ⚠️ **key 必须唯一**：后端 `occurred_at` 是**事务时间戳**（`func.now()`）
  //    ⇒ 同一事务里的两条同 `transition` 记录**时间戳逐字相同** ⇒
  //    `${transition}-${occurred_at}` 会撞车 ⇒ 追加**行号**兜底（TODO-142）。
  const keyedRows: ReviewLogRow[] = rows.map((row, index) => ({
    ...row,
    key: `${row.transition}-${row.occurred_at}-${index}`,
  }));

  return (
    <div data-testid="stream-tab-review-log">
      {errorMsg && (
        <Alert type="error" showIcon message={errorMsg} data-testid="stream-review-log-error" />
      )}
      <Card title="校核记录" size="small">
        {keyedRows.length === 0 ? (
          <Typography.Text type="secondary">
            {loading ? '加载中…' : '（无校核记录）'}
          </Typography.Text>
        ) : (
          <Table
            size="small"
            rowKey="key"
            loading={loading}
            dataSource={keyedRows}
            pagination={false}
            columns={[
              {
                title: '动作',
                dataIndex: 'transition',
                width: 120,
                render: (v: string) => TRANSITION_LABEL[v] ?? v,
              },
              {
                title: '操作人',
                dataIndex: 'operator',
                width: 200,
                render: (v: string | null) => v ?? '—',
              },
              { title: '时间', dataIndex: 'occurred_at', width: 190 },
              {
                title: '说明',
                dataIndex: 'detail',
                width: 200,
                render: (v: string | null) => v ?? '—',
              },
            ]}
          />
        )}
      </Card>
    </div>
  );
}

export default StreamReviewLogTab;
