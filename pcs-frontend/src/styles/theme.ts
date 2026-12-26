import { theme } from 'antd';

/**
 * PCS AntD 5 主题映射 — 完整 15+ token + components 段
 * UI Spec: docs/PCS-UI-SPEC.md §2 + UI-UX-Pro-Max D-1 Gap 3
 *
 * ⚠️ AntD 的 color 算法需要**真实色值**（hex / rgba），不接受 `var(--...)`：
 * darkAlgorithm 解析 CSS 变量失败会降级成近黑色（rgb(3,3,3)），选中态按钮/
 * 下拉框/输入框边框文字因此变成黑字。故此处色值与 tokens.css 保持一致，
 * 由 tests/styles/theme.test.ts 守护两处不漂移。
 */
export const antdTheme = {
  algorithm: theme.darkAlgorithm,
  token: {
    /* 背景 */
    colorBgBase: '#0B0F14',
    colorBgContainer: '#111820',
    colorBgElevated: '#18222C',
    colorBgLayout: '#0B0F14',
    /* 边框 */
    colorBorder: '#243040',
    colorBorderSecondary: '#1A232D',
    /* 主色 */
    colorPrimary: '#00B4D8',
    colorPrimaryHover: '#22C7E8',
    colorPrimaryActive: '#0093B0',
    /* 语义 */
    colorSuccess: '#2EA043',
    colorWarning: '#D29922',
    colorError: '#F85149',
    colorInfo: '#2F81F7',
    /* 文字 */
    colorText: '#E6EDF3',
    colorTextSecondary: '#8B98A5',
    colorTextTertiary: '#5A6773',
    colorTextDescription: '#8B98A5',
    colorTextDisabled: '#5A6773',
    /* 字体 */
    fontFamily: 'var(--font-ui)',
    fontFamilyCode: 'var(--font-mono)',
    fontSize: 13,
    /* 形状 */
    borderRadius: 2,
    borderRadiusLG: 4,
    borderRadiusSM: 2,
    /* 控件 */
    controlHeight: 32,
    lineHeight: 1.5,
    /* 禁用态 */
    opacityLoading: 0.7,
    /* 运动 */
    motionDurationFast: '120ms',
    motionDurationMid: '200ms',
    motionDurationSlow: '400ms',
  },
  components: {
    Button: {
      controlHeight: 32,
      borderRadius: 2,
      fontWeight: 500,
    },
    Input: {
      controlHeight: 32,
      paddingBlock: 6,
      colorBgContainer: '#0D1319',
    },
    InputNumber: {
      controlHeight: 32,
    },
    Select: {
      controlHeight: 32,
      optionSelectedBg: 'rgba(0, 180, 216, 0.12)',
    },
    DatePicker: { controlHeight: 32 },
    Table: {
      headerBg: '#18222C',
      rowHoverBg: '#1C2833',
      borderColor: '#1A232D',
      cellPaddingBlock: 6,
      cellPaddingInline: 12,
    },
    Modal: {
      contentBg: '#111820',
      headerBg: '#111820',
    },
    Drawer: {
      colorBgElevated: '#18222C',
    },
    Menu: {
      itemBg: 'transparent',
      itemSelectedBg: 'rgba(0, 180, 216, 0.12)',
      itemSelectedColor: '#00B4D8',
    },
    Layout: {
      headerBg: '#111820',
      bodyBg: '#0B0F14',
      siderBg: '#111820',
    },
    Tabs: {
      itemSelectedColor: '#00B4D8',
      inkBarColor: '#00B4D8',
    },
  },
};
