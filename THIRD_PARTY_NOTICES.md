# 第三方依赖声明

本文件按 Apache License 2.0 §4(d) 汇总 PCS 使用的第三方组件及其许可提示。本项目原创代码与文档的许可证见根目录 [`LICENSE`](./LICENSE)；Apache-2.0 NOTICE 见 [`NOTICE`](./NOTICE)。

> 生成/核对日期：2026-12-21。完整包版本与许可证清单见 [`docs/third-party-dependency-licenses.md`](./docs/third-party-dependency-licenses.md)（覆盖 `pcs-backend/uv.lock` 默认依赖与 `pcs-frontend/package-lock.json`）。
>
> 第三方组件按各自许可证分发，版权归各自作者所有。再分发源码、镜像或产物时，请随附本文件、`NOTICE`、`LICENSE`、完整许可清单，以及各依赖包自带的许可证/版权文件。

## 1. 直接依赖摘要

### 1.1 工艺计算核心（后端）

| 组件 | 版本 | 许可证 | 说明 |
|---|---|---|---|
| `chemicals` | 1.5.2 | MIT | ChEDL 化学品物性、CAS/标识符、临界性质、蒸气压、IAPWS、闪蒸等 |
| `fluids` | 1.3.1 | MIT | 分离器、颗粒沉降、安全阀等流体/设备关联式 |
| `thermo` | 0.6.1 | MIT | ChEDL 热力学依赖；包内 ChemSep 交互参数另见 Artistic-2.0（见 §2） |
| `CoolProp` | 6.6.0 | MIT | 湿空气物性 `HAPropsSI` 及后备 `PropsSI` |

### 1.2 后端其余直接依赖

| 组件 | 许可证 | 组件 | 许可证 |
|---|---|---|---|
| FastAPI | MIT | Uvicorn | BSD-3-Clause |
| SQLAlchemy | MIT | Alembic | MIT |
| Pydantic · pydantic-settings | MIT | asyncpg | Apache-2.0 |
| psycopg[binary] | **LGPL-3.0-only**（见 §2） | greenlet | MIT AND PSF-2.0 |
| arq · redis | MIT | ldap3 | **LGPL-3.0-or-later**（见 §2） |
| PyJWT | MIT | python-multipart | Apache-2.0 |
| Jinja2 | BSD-3-Clause | prometheus-client | Apache-2.0 AND BSD-2-Clause |
| openpyxl | MIT | xlrd | BSD-3-Clause |
| xlsxwriter | BSD-2-Clause | reportlab | BSD-3-Clause (ReportLab) |
| python-docx | MIT | | |

### 1.3 前端运行时直接依赖

`react`、`react-dom`、`react-router-dom`、`antd`、`reactflow`、`zustand`、`axios`、`dagre` 均为 **MIT**。开发/构建链另含 MIT、Apache-2.0、MPL-2.0、CC-BY-4.0 等组件，逐项见完整清单。

## 2. 特殊许可证与履约提示

### LGPL（弱 copyleft）

- **`psycopg` / `psycopg-binary` 3.3.4 — LGPL-3.0-only**  
  上游：<https://github.com/psycopg/psycopg>  
  本项目将其作为**独立、未修改的 Python 依赖包**使用，不复制或改写其源码。分发时保留许可证与版权声明，并提供对应库的源码获取方式或源码副本；如修改该库，须按 LGPL-3.0 履行源码提供义务。
- **`ldap3` 2.9.1 — LGPL-3.0-or-later**  
  上游：<https://github.com/cannatag/ldap3>  
  同样按独立、未修改的依赖包使用并保留其 `LICENSE.txt`、`COPYING`、`COPYING.LESSER` 文件。

### MPL-2.0（文件级 copyleft）

- 后端：`certifi`（传递依赖，运行时）；`hypothesis`、`pathspec`（开发依赖）。
- 前端：`lightningcss` 及其平台包（构建依赖）；`meteorjson` 出现在可选 AI 组（默认不安装）。
- MPL-2.0 的义务按**文件**触发：保留许可证与版权声明；若修改 MPL 文件，需公开被修改文件的源码。上游许可证文本随安装包分发。

### Artistic-2.0

- `thermo` 包内 `Interaction Parameters/ChemSep/Artistic_license_2_0.txt` 所覆盖的 ChemSep 交互参数数据采用 **Artistic License 2.0**。分发包含 `thermo` 的安装目录/镜像时保留该许可文件及版权声明。

### CC-BY-4.0

- 前端构建依赖 `caniuse-lite` 的浏览器支持数据采用 **CC-BY-4.0**；再分发其数据时保留署名与许可证信息。

### SIL OFL 1.1 与报表字体

- PDF 报表使用的中文字体由 `scripts/build_report_font.py` 从 **SIL OFL 1.1** 授权的 Noto Sans SC / Source Han Sans（同源字形）派生，产物不入 Git、部署时生成；若随交付物分发该字体文件，保留 OFL 1.1 许可与上游署名。
- `reportlab` 包内自带字体（如 Vera、DarkGarden 等）按其各自许可证保留声明。

### 其他许可证标识

- `numpy`：`BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`
- `greenlet`：`MIT AND PSF-2.0`；`typing_extensions`：`PSF-2.0`
- `pillow`：`MIT-CMU`
- 前端传递依赖另含 `ISC`、`BlueOak-1.0.0`、`MIT-0`、`Python-2.0`、`(MIT OR CC0-1.0)` 等；均按包内许可证文本执行。

## 3. 当前许可结论与范围说明

- 后端默认安装依赖与前端运行时依赖中**未发现 GPL/AGPL** 组件；存在上述 LGPL-3.0 与 MPL-2.0 组件，按独立依赖包使用并履行声明义务即可。
- 核心科学计算依赖 `chemicals` / `fluids` / `thermo` / `CoolProp` 当前锁定版本均为 MIT。
- 后端可选 AI 组（`langchain`、`ollama` 及传递依赖）**默认不安装**，当前不纳入本声明；启用前须单独核验许可证并更新本文件与完整清单。
- `sample/` 为 PRO/II 工程实例（不入 Git，不随项目分发）；根目录 `rdkit/`、`neqsim/` 为本地参考副本（`.gitignore` 忽略，不是运行依赖，不随项目分发）。这些内容不属于本项目原创代码，也不受 Apache-2.0 覆盖。

> 本文件为依赖合规记录，不构成法律意见。
