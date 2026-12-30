/**
 * PSV 呼吸阀选型（API 2000）合并页 —— 同一页面按工况分 4 个 Tab：
 *
 * - 呼吸阀选型（024 normal/thermal → API 2000 选型）
 * - API 2000 正常/热呼吸
 * - API 2000 润湿面积
 * - API 2000 紧急泄放
 *
 * 每个 Tab 复用各自面板（独立的计算 / 保存 / 记录列表 / 提交校审）。
 */
import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Tabs } from 'antd';

import { BreathingValvePage } from './BreathingValvePage';
import {
  NormalVentingPanel,
  WettedAreaPanel,
} from './Api2000NormalVentingPage';
import { Api2000EmergencyPage } from './Api2000EmergencyPage';

interface Props {
  projectId?: string | null;
  workspaceId?: string | null;
}

type HubTab = 'breathing-valve' | 'normal-venting' | 'wetted-area' | 'emergency';

const HUB_TABS: HubTab[] = [
  'breathing-valve',
  'normal-venting',
  'wetted-area',
  'emergency',
];

function tabFromParam(raw: string | null): HubTab {
  return raw && (HUB_TABS as string[]).includes(raw) ? (raw as HubTab) : 'breathing-valve';
}

export function BreathingValveHubPage({
  projectId,
  workspaceId,
}: Props): JSX.Element {
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState<HubTab>(() => tabFromParam(searchParams.get('tab')));
  return (
    <div data-testid="breathing-valve-hub-page">
      <Tabs
        activeKey={tab}
        destroyOnHidden
        onChange={(k) => {
          setTab(k as HubTab);
          const next = new URLSearchParams(searchParams);
          next.set('tab', k);
          setSearchParams(next, { replace: true });
        }}
        items={[
          {
            key: 'breathing-valve',
            label: '呼吸阀选型',
            children: (
              <BreathingValvePage
                projectId={projectId}
                workspaceId={workspaceId}
              />
            ),
          },
          {
            key: 'normal-venting',
            label: 'API2000 正常呼吸',
            children: (
              <NormalVentingPanel
                projectId={projectId}
                workspaceId={workspaceId}
              />
            ),
          },
          {
            key: 'wetted-area',
            label: '润湿面积',
            children: (
              <WettedAreaPanel
                projectId={projectId}
                workspaceId={workspaceId}
              />
            ),
          },
          {
            key: 'emergency',
            label: 'API2000 紧急泄放',
            children: (
              <Api2000EmergencyPage
                projectId={projectId}
                workspaceId={workspaceId}
              />
            ),
          },
        ]}
      />
    </div>
  );
}

export default BreathingValveHubPage;
