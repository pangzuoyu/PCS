import { ReactNode } from 'react';
import { Result } from 'antd';

import { useAuth } from '../store/auth';

/**
 * 角色闸：**直接敲 URL** 进治理面时的兜底（裁决实施批 I · T4）。
 *
 * ## 为什么需要
 *
 * 仓内既有约定是「**前端隐藏菜单 + 后端鉴权**」（`src/mocks/auth.ts` 的
 * 注释里也这么写）⇒ ⇒ ⇒ 菜单按角色隐藏了，但**直接敲 URL** 仍能进
 * ⇒ ⇒ ⇒ 进的是**空白页 / 接口报错页** ⇒ ⇒ ⇒ 用户不知道自己「没权限」。
 *
 * ⇒ ⇒ ⇒ 这里给一条**明确**的 403 文案 ⇒ ⇒ ⇒ 文案**逐字照后端**
 * （`需要角色 SYSTEM_ADMIN（当前 DESIGNER）`）⇒ ⇒ ⇒
 * 前端 / mock / 真后端**三处同形**。
 *
 * ⚠️ **这不是安全边界** —— 后端鉴权才是（前端守卫只防「误入」）。
 */
export default function RequireRole({
  roles,
  children,
}: {
  roles: readonly string[];
  children: ReactNode;
}) {
  const role = useAuth((s) => s.role);
  if (!role || !roles.includes(role)) {
    return (
      <Result
        status="403"
        title="403"
        subTitle={`需要角色 ${roles.join(' / ')}（当前 ${role ?? '未知'}）`}
      />
    );
  }
  return <>{children}</>;
}
