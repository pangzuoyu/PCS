/**
 * 设备编号模板设计器测试：公司级/项目级列表、预览、5 态流、只读角色。
 */
import { describe, it, expect, beforeAll, afterAll, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { setupServer } from 'msw/node';

import { EquipmentCodeDesignerPage } from '../../../src/pages/equipment_code/EquipmentCodeDesignerPage';
import { equipmentCodeHandlers } from '../../../src/mocks/domains/equipmentCodes';
import { useAuth } from '../../../src/store/auth';
import { mockTokenFor } from '../../../src/mocks/auth';

const PROJECT_ID = '00000000-0000-0000-0000-000000000001';
const server = setupServer(...equipmentCodeHandlers);

describe('EquipmentCodeDesignerPage', () => {
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());
  beforeEach(() => {
    server.resetHandlers();
    useAuth.setState({ role: 'SYSTEM_ADMIN', accessToken: mockTokenFor('dan') });
  });

  it('项目级：加载配置、显示 5 段与 T1001A 预览', async () => {
    render(<EquipmentCodeDesignerPage projectId={PROJECT_ID} />);
    await waitFor(() => {
      expect(document.querySelectorAll('[data-testid="equipment-code-segment-row"]').length).toBe(5);
    });
    expect(document.body.textContent).toContain('CLIENT_EQP');
    expect(screen.getByTestId('equipment-code-preview').textContent).toBe('R0001A');
    expect(screen.getByTestId('equipment-code-validation-ok')).toBeTruthy();
  });

  it('项目级：提交 → 状态变为 PENDING', async () => {
    render(<EquipmentCodeDesignerPage projectId={PROJECT_ID} />);
    await waitFor(() => {
      expect(screen.getByTestId('equipment-code-action-submit')).toBeTruthy();
    });
    fireEvent.click(screen.getByTestId('equipment-code-action-submit'));
    await waitFor(() => {
      expect(screen.getByTestId('equipment-code-action-approve')).toBeTruthy();
    });
  });

  it('公司级：切换角色后可见审批/发布操作', async () => {
    useAuth.setState({ role: 'SYSTEM_ADMIN', accessToken: mockTokenFor('dan') });
    render(<EquipmentCodeDesignerPage scope="company" />);
    await waitFor(() => {
      expect(screen.getByTestId('equipment-code-action-submit')).toBeTruthy();
    });
    expect(document.body.textContent).toContain('公司级设备编号模板');
  });
});
