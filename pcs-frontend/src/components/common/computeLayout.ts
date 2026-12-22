import type { CSSProperties } from 'react';

/**
 * 计算模块两栏布局共用样式：
 * - 页面占满内容区可视高度，顶部 PageHeader 固定；
 * - 左右两栏各自独立纵向滚动。
 */
export const COMPUTE_PAGE_STYLE: CSSProperties = {
  height: 'calc(100vh - 120px)',
  display: 'flex',
  flexDirection: 'column',
  overflow: 'hidden',
};

export const COMPUTE_HEADER_STYLE: CSSProperties = { flexShrink: 0 };

export const COMPUTE_SPLIT_ROW_STYLE: CSSProperties = {
  flex: 1,
  minHeight: 0,
};

export const COMPUTE_PANE_STYLE: CSSProperties = {
  height: '100%',
  minHeight: 0,
  overflowY: 'auto',
};
