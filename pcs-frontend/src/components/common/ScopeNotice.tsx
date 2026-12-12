/**
 * `ScopeNotice` —— 「**没有项目作用域**」的提示（批 A3 · T1-c · TODO-167）。
 *
 * ## 为什么单独一个组件
 *
 * 9 个页面都要「拿不到作用域就不发请求」⇒ ⇒ ⇒ 每页各写一遍 Alert ⇒ ⇒ ⇒
 * 9 份几乎一样的 JSX ⇒ ⇒ ⇒ **文案会漂** ⇒ ⇒ ⇒ 抽一个。
 *
 * ## 口径
 *
 * - `error` 非空 ⇒ ⇒ ⇒ **没有可用的项目作用域**（warning）
 * - 否则 ⇒ ⇒ ⇒ **正在解析项目作用域**（info）
 *
 * ⚠️ **绝不用占位 id 顶上** ⇒ ⇒ ⇒ 这两种状态下页面**一个请求都不发**。
 */
import { Alert } from 'antd';
import type { JSX } from 'react';

export function ScopeNotice({ error }: { error: string | null }): JSX.Element {
  if (error) {
    return (
      <Alert
        type="warning"
        showIcon
        message="没有可用的项目作用域"
        description={error}
        data-testid="scope-error"
      />
    );
  }
  return (
    <Alert type="info" showIcon message="正在解析项目作用域" data-testid="scope-loading" />
  );
}

export default ScopeNotice;
