/**
 * api/errors —— 共享错误格式化器（评审 #7：errorText 统一到 api 层后需直测）。
 */
import { describe, it, expect } from 'vitest';

import {
  AI_PROJECT_ROLE_FORBIDDEN,
  PROJECT_ROLE_FORBIDDEN,
  describePcsError,
  errorText,
  isAiProjectRoleForbidden,
  isPermissionError,
} from '../../src/api/errors';

const envelopeErr = {
  response: { data: { code: 'SIGN_STEP_ROLE_MISMATCH', message: '第 1 步要求角色 CHECKER' } },
};
const bareErr = { response: { data: { message: '纯消息无码' } } };
const networkErr = new Error('boom');

describe('errorText（信封原文，前端不自造文案）', () => {
  it('有 code ⇒ `code：message`（全角冒号）', () => {
    expect(errorText(envelopeErr, '兜底')).toBe(
      'SIGN_STEP_ROLE_MISMATCH：第 1 步要求角色 CHECKER',
    );
  });
  it('无 code ⇒ 只回 message', () => {
    expect(errorText(bareErr, '兜底')).toBe('纯消息无码');
  });
  it('非信封错误（网络/未知）⇒ **纯 fallback**，不编造 HTTP_500 前缀', () => {
    // ⚠️ 这正是它与 describePcsError 的分工：兜底文案要给人读，不是给日志读
    expect(errorText(networkErr, '无法读取交付物')).toBe('无法读取交付物');
  });
  it('describePcsError 语义不变（非信封 ⇒ HTTP_500 前缀）—— 防两头漂移', () => {
    expect(describePcsError(networkErr, '兜底')).toBe('HTTP_500：兜底');
  });
});


describe('AI_PROJECT_ROLE_FORBIDDEN 与 PROJECT_ROLE_FORBIDDEN 按码分流（TODO-346）', () => {
  const aiErr = {
    response: {
      status: 403,
      data: { code: AI_PROJECT_ROLE_FORBIDDEN, message: 'AI 调用需要项目内角色 DESIGNER 或 PROJECT_LEAD' },
    },
  };
  const genericErr = {
    response: {
      status: 403,
      data: { code: PROJECT_ROLE_FORBIDDEN, message: '需要项目内角色 PROJECT_LEAD' },
    },
  };

  it('AI 码命中 isAiProjectRoleForbidden，通用码不命中', () => {
    expect(isAiProjectRoleForbidden(aiErr)).toBe(true);
    expect(isAiProjectRoleForbidden(genericErr)).toBe(false);
    expect(isAiProjectRoleForbidden(networkErr)).toBe(false);
  });

  it('两者都是权限错误（HTTP 403）但文案各用后端原文', () => {
    expect(isPermissionError(aiErr)).toBe(true);
    expect(isPermissionError(genericErr)).toBe(true);
    expect(errorText(aiErr, '兜底')).toBe(
      'AI_PROJECT_ROLE_FORBIDDEN：AI 调用需要项目内角色 DESIGNER 或 PROJECT_LEAD',
    );
    expect(errorText(genericErr, '兜底')).toBe('PROJECT_ROLE_FORBIDDEN：需要项目内角色 PROJECT_LEAD');
  });
});
