# 第三方依赖许可清单

> 生成日期：2026-12-21。来源：`pcs-backend/uv.lock`（默认安装元数据）与 `pcs-frontend/package-lock.json`。
>
> 本清单是 [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) 的完整附表；许可证名称以各包元数据/上游声明为准。升级依赖后应重新核对并更新本文件。

## 统计摘要

- 后端运行时（`uv export --no-dev`）：56 个包
- 后端开发/测试/构建：27 个包
- 后端可选 AI 组（默认不安装）：30 个包
- 前端锁文件：495 个唯一包（runtime 156 · dev/build 339）

## 后端运行时依赖

许可证分布：MIT 29 · BSD-3-Clause 12 · Apache-2.0 3 · LGPL-3.0-only 2 · BSD-2-Clause 2 · MIT AND PSF-2.0 1 · LGPL-3.0-or-later 1 · BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 1 · MIT-CMU 1 · Apache-2.0 AND BSD-2-Clause 1 · Apache-2.0 OR BSD-3-Clause 1 · BSD-3-Clause (ReportLab) 1 · PSF-2.0 1

| 包 | 版本 | 许可证 |
|---|---|---|
| `alembic` | `1.19.1` | MIT |
| `annotated-doc` | `0.0.5` | MIT |
| `annotated-types` | `0.8.0` | MIT |
| `anyio` | `4.14.2` | MIT |
| `arq` | `0.28.0` | MIT |
| `asyncpg` | `0.31.0` | Apache-2.0 |
| `charset-normalizer` | `3.5.2` | MIT |
| `chemicals` | `1.5.2` | MIT |
| `click` | `8.5.0` | BSD-3-Clause |
| `coolprop` | `6.6.0` | MIT |
| `et-xmlfile` | `2.0.0` | MIT |
| `fastapi` | `0.141.1` | MIT |
| `fluids` | `1.3.1` | MIT |
| `greenlet` | `3.5.5` | MIT AND PSF-2.0 |
| `h11` | `0.16.0` | MIT |
| `hiredis` | `3.4.1` | MIT |
| `httptools` | `0.8.0` | MIT |
| `idna` | `3.19` | BSD-3-Clause |
| `jinja2` | `3.1.6` | BSD-3-Clause |
| `ldap3` | `2.9.1` | LGPL-3.0-or-later |
| `lxml` | `6.1.3` | BSD-3-Clause |
| `mako` | `1.4.3` | MIT |
| `markupsafe` | `3.0.3` | BSD-3-Clause |
| `numpy` | `2.5.2` | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| `openpyxl` | `3.1.5` | MIT |
| `pandas` | `3.0.5` | BSD-3-Clause |
| `pillow` | `13.0.0` | MIT-CMU |
| `prometheus-client` | `0.26.0` | Apache-2.0 AND BSD-2-Clause |
| `psycopg` | `3.3.4` | LGPL-3.0-only |
| `psycopg-binary` | `3.3.4` | LGPL-3.0-only |
| `pyasn1` | `0.6.5` | BSD-2-Clause |
| `pydantic` | `2.13.5` | MIT |
| `pydantic-core` | `2.46.5` | MIT |
| `pydantic-settings` | `2.15.0` | MIT |
| `pyjwt` | `2.15.1` | MIT |
| `python-dateutil` | `2.9.0.post0` | Apache-2.0 OR BSD-3-Clause |
| `python-docx` | `1.2.0` | MIT |
| `python-dotenv` | `1.2.3` | BSD-3-Clause |
| `python-multipart` | `0.0.32` | Apache-2.0 |
| `pyyaml` | `6.0.3` | MIT |
| `redis` | `5.3.1` | MIT |
| `reportlab` | `5.0.1` | BSD-3-Clause (ReportLab) |
| `scipy` | `1.18.1` | BSD-3-Clause |
| `six` | `1.17.0` | MIT |
| `sqlalchemy` | `2.0.52` | MIT |
| `starlette` | `1.6.0` | BSD-3-Clause |
| `thermo` | `0.6.1` | MIT |
| `typing-extensions` | `4.16.0` | PSF-2.0 |
| `typing-inspection` | `0.4.4` | MIT |
| `tzdata` | `2026.3` | Apache-2.0 |
| `uvicorn` | `0.52.4` | BSD-3-Clause |
| `uvloop` | `0.22.1` | MIT |
| `watchfiles` | `1.2.0` | MIT |
| `websockets` | `17.1` | BSD-3-Clause |
| `xlrd` | `2.0.2` | BSD-3-Clause |
| `xlsxwriter` | `3.2.9` | BSD-2-Clause |

## 后端开发 / 测试依赖

许可证分布：MIT 15 · BSD-3-Clause 4 · MPL-2.0 3 · Apache-2.0 3 · Apache-2.0 OR BSD-2-Clause 1 · BSD-2-Clause 1

| 包 | 版本 | 许可证 |
|---|---|---|
| `aiosqlite` | `0.22.1` | MIT |
| `ast-serialize` | `0.8.0` | MIT |
| `attrs` | `26.1.0` | MIT |
| `certifi` | `2026.11.20` | MPL-2.0 |
| `colorama` | `0.4.6` | BSD-3-Clause |
| `coverage` | `7.16.0` | Apache-2.0 |
| `fonttools` | `4.66.1` | MIT |
| `httpcore` | `1.0.9` | BSD-3-Clause |
| `httpx` | `0.28.1` | BSD-3-Clause |
| `hypothesis` | `6.167.1` | MPL-2.0 |
| `iniconfig` | `2.3.0` | MIT |
| `interrogate` | `1.7.0` | MIT |
| `librt` | `0.15.0` | MIT |
| `mypy` | `2.3.1` | MIT |
| `mypy-extensions` | `1.1.0` | MIT |
| `packaging` | `26.3` | Apache-2.0 OR BSD-2-Clause |
| `pathspec` | `1.1.1` | MPL-2.0 |
| `pluggy` | `1.6.0` | MIT |
| `py` | `1.11.0` | MIT |
| `pygments` | `2.21.0` | BSD-2-Clause |
| `pypdf` | `6.19.0` | BSD-3-Clause |
| `pytest` | `9.1.1` | MIT |
| `pytest-asyncio` | `1.4.0` | Apache-2.0 |
| `pytest-cov` | `7.1.0` | MIT |
| `ruff` | `0.16.5` | MIT |
| `sortedcontainers` | `2.4.0` | Apache-2.0 |
| `tabulate` | `0.10.0` | MIT |

## 后端可选 AI 组（默认不安装）

> `pyproject.toml` 的 `[project.optional-dependencies].ai` 默认不安装，当前 AI 端点未启用。以下仅登记锁定包名/版本；启用前须补做许可证核验并更新本清单。

| 包 | 版本 | 许可证 |
|---|---|---|
| `certifi` | `2026.11.20` | MPL-2.0 |
| `distro` | `1.9.0` | 未安装 / 未核验 |
| `httpcore` | `1.0.9` | BSD-3-Clause |
| `httpcore2` | `2.18.1` | 未安装 / 未核验 |
| `httpx` | `0.28.1` | BSD-3-Clause |
| `httpx2` | `2.18.1` | 未安装 / 未核验 |
| `httpx2-jsfetch` | `1.0` | 未安装 / 未核验 |
| `jsonpatch` | `1.48` | 未安装 / 未核验 |
| `jsonpointer` | `3.12` | 未安装 / 未核验 |
| `langchain` | `1.6.0` | 未安装 / 未核验 |
| `langchain-core` | `1.9.4` | 未安装 / 未核验 |
| `langchain-protocol` | `0.0.22` | 未安装 / 未核验 |
| `langgraph` | `1.3.3` | 未安装 / 未核验 |
| `langgraph-checkpoint` | `4.3.2` | 未安装 / 未核验 |
| `langgraph-prebuilt` | `1.1.3` | 未安装 / 未核验 |
| `langgraph-sdk` | `0.4.17` | 未安装 / 未核验 |
| `langsmith` | `0.16.12` | 未安装 / 未核验 |
| `meteorjson` | `3.13.0` | 未安装 / 未核验 |
| `ollama` | `0.6.5` | 未安装 / 未核验 |
| `ormsgpack` | `1.13.1` | 未安装 / 未核验 |
| `packaging` | `26.3` | Apache-2.0 OR BSD-2-Clause |
| `requests` | `2.34.2` | 未安装 / 未核验 |
| `requests-toolbelt` | `1.0.0` | 未安装 / 未核验 |
| `sniffio` | `1.3.1` | 未安装 / 未核验 |
| `tenacity` | `9.2.1` | 未安装 / 未核验 |
| `truststore` | `0.10.5` | 未安装 / 未核验 |
| `urllib3` | `2.8.0` | 未安装 / 未核验 |
| `uuid-utils` | `0.20.0` | 未安装 / 未核验 |
| `xxhash` | `4.1.0` | 未安装 / 未核验 |
| `zstandard` | `0.26.0` | 未安装 / 未核验 |

## 前端依赖（package-lock.json）

许可证分布：MIT 413 · ISC 28 · Apache-2.0 22 · MPL-2.0 12 · BSD-2-Clause 7 · BSD-3-Clause 6 · BlueOak-1.0.0 2 · (MIT OR CC0-1.0) 2 · MIT-0 1 · Python-2.0 1 · CC-BY-4.0 1

| 包 | 版本 | 许可证 | 范围 |
|---|---|---|---|
| `@adobe/css-tools` | `4.5.0` | MIT | dev |
| `@ant-design/colors` | `7.2.1` | MIT | runtime |
| `@ant-design/cssinjs` | `1.24.0` | MIT | runtime |
| `@ant-design/cssinjs-utils` | `1.1.3` | MIT | runtime |
| `@ant-design/fast-color` | `2.0.6` | MIT | runtime |
| `@ant-design/icons` | `5.6.1` | MIT | runtime |
| `@ant-design/icons-svg` | `4.6.0` | MIT | runtime |
| `@ant-design/react-slick` | `1.1.2` | MIT | runtime |
| `@asamuzakjp/css-color` | `3.2.0` | MIT | dev |
| `@babel/code-frame` | `7.29.20` | MIT | dev |
| `@babel/compat-data` | `7.29.17` | MIT | dev |
| `@babel/core` | `7.29.21` | MIT | dev |
| `@babel/generator` | `7.29.21` | MIT | dev |
| `@babel/helper-compilation-targets` | `7.29.17` | MIT | dev |
| `@babel/helper-globals` | `7.29.17` | MIT | dev |
| `@babel/helper-module-imports` | `7.29.17` | MIT | dev |
| `@babel/helper-module-transforms` | `7.29.20` | MIT | dev |
| `@babel/helper-string-parser` | `7.29.20` | MIT | dev |
| `@babel/helper-validator-identifier` | `7.29.20` | MIT | dev |
| `@babel/helper-validator-option` | `7.29.17` | MIT | dev |
| `@babel/helpers` | `7.29.20` | MIT | dev |
| `@babel/parser` | `7.29.21` | MIT | dev |
| `@babel/runtime` | `7.29.20` | MIT | runtime |
| `@babel/template` | `7.29.17` | MIT | dev |
| `@babel/traverse` | `7.29.20` | MIT | dev |
| `@babel/types` | `7.29.20` | MIT | dev |
| `@cacheable/memory` | `2.2.2` | MIT | dev |
| `@cacheable/utils` | `2.5.2` | MIT | dev |
| `@csstools/color-helpers` | `5.1.0` | MIT-0 | dev |
| `@csstools/css-calc` | `2.1.4` | MIT | dev |
| `@csstools/css-color-parser` | `3.1.0` | MIT | dev |
| `@csstools/css-parser-algorithms` | `3.0.5` | MIT | dev |
| `@csstools/css-tokenizer` | `3.0.4` | MIT | dev |
| `@emotion/hash` | `0.8.0` | MIT | runtime |
| `@emotion/unitless` | `0.7.5` | MIT | runtime |
| `@eslint-community/eslint-utils` | `4.10.1` | MIT | dev |
| `@eslint-community/regexpp` | `4.12.4` | MIT | dev |
| `@eslint/config-array` | `0.23.7` | Apache-2.0 | dev |
| `@eslint/config-helpers` | `0.7.0` | Apache-2.0 | dev |
| `@eslint/core` | `1.2.1` | Apache-2.0 | dev |
| `@eslint/js` | `10.0.1` | MIT | dev |
| `@eslint/object-schema` | `3.0.5` | Apache-2.0 | dev |
| `@eslint/plugin-kit` | `0.7.3` | Apache-2.0 | dev |
| `@humanfs/core` | `0.19.2` | Apache-2.0 | dev |
| `@humanfs/node` | `0.16.8` | Apache-2.0 | dev |
| `@humanfs/types` | `0.15.0` | Apache-2.0 | dev |
| `@humanwhocodes/module-importer` | `1.0.1` | Apache-2.0 | dev |
| `@humanwhocodes/retry` | `0.4.3` | Apache-2.0 | dev |
| `@inquirer/ansi` | `2.1.2` | MIT | dev |
| `@inquirer/confirm` | `6.4.2` | MIT | dev |
| `@inquirer/core` | `12.1.2` | MIT | dev |
| `@inquirer/figures` | `2.1.1` | MIT | dev |
| `@inquirer/type` | `4.3.2` | MIT | dev |
| `@isaacs/nonrecursive-glob-match` | `1.1.9` | BlueOak-1.0.0 | dev |
| `@jridgewell/gen-mapping` | `0.3.13` | MIT | dev |
| `@jridgewell/remapping` | `2.3.5` | MIT | dev |
| `@jridgewell/resolve-uri` | `3.1.3` | MIT | dev |
| `@jridgewell/sourcemap-codec` | `1.6.0` | MIT | dev |
| `@jridgewell/trace-mapping` | `0.3.31` | MIT | dev |
| `@keyv/bigmap` | `1.3.1` | MIT | dev |
| `@keyv/serialize` | `1.1.1` | MIT | dev |
| `@mswjs/interceptors` | `0.41.9` | MIT | dev |
| `@open-draft/deferred-promise` | `2.2.0` | MIT | dev |
| `@open-draft/deferred-promise` | `3.0.0` | MIT | dev |
| `@open-draft/logger` | `0.3.0` | MIT | dev |
| `@open-draft/until` | `2.1.0` | MIT | dev |
| `@oxc-project/types` | `0.163.0` | MIT | dev |
| `@playwright/test` | `1.66.1` | Apache-2.0 | dev |
| `@polka/url` | `1.0.0-next.29` | MIT | dev |
| `@rc-component/async-validator` | `5.1.2` | MIT | runtime |
| `@rc-component/color-picker` | `2.0.1` | MIT | runtime |
| `@rc-component/context` | `1.4.0` | MIT | runtime |
| `@rc-component/mini-decimal` | `1.1.4` | MIT | runtime |
| `@rc-component/mutate-observer` | `1.1.0` | MIT | runtime |
| `@rc-component/portal` | `1.1.2` | MIT | runtime |
| `@rc-component/qrcode` | `1.1.3` | MIT | runtime |
| `@rc-component/tour` | `1.15.1` | MIT | runtime |
| `@rc-component/trigger` | `2.3.1` | MIT | runtime |
| `@reactflow/background` | `11.3.14` | MIT | runtime |
| `@reactflow/controls` | `11.2.14` | MIT | runtime |
| `@reactflow/core` | `11.11.4` | MIT | runtime |
| `@reactflow/minimap` | `11.7.14` | MIT | runtime |
| `@reactflow/node-resizer` | `2.2.14` | MIT | runtime |
| `@reactflow/node-toolbar` | `1.3.14` | MIT | runtime |
| `@redocly/ajv` | `8.11.2` | MIT | dev |
| `@redocly/config` | `0.22.0` | MIT | dev |
| `@redocly/openapi-core` | `1.34.25` | MIT | dev |
| `@rolldown/binding-android-arm-eabi` | `1.5.1` | MIT | dev |
| `@rolldown/binding-android-arm64` | `1.5.1` | MIT | dev |
| `@rolldown/binding-darwin-arm64` | `1.5.1` | MIT | dev |
| `@rolldown/binding-darwin-x64` | `1.5.1` | MIT | dev |
| `@rolldown/binding-freebsd-x64` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-arm-gnueabihf` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-arm64-gnu` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-arm64-musl` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-ppc64-gnu` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-s390x-gnu` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-x64-gnu` | `1.5.1` | MIT | dev |
| `@rolldown/binding-linux-x64-musl` | `1.5.1` | MIT | dev |
| `@rolldown/binding-openharmony-arm64` | `1.5.1` | MIT | dev |
| `@rolldown/binding-wasm32-wasi` | `1.5.1` | MIT | dev |
| `@rolldown/binding-win32-arm64-msvc` | `1.5.1` | MIT | dev |
| `@rolldown/binding-win32-x64-msvc` | `1.5.1` | MIT | dev |
| `@rolldown/pluginutils` | `1.1.2` | MIT | dev |
| `@testing-library/dom` | `10.4.2` | MIT | dev |
| `@testing-library/jest-dom` | `6.9.1` | MIT | dev |
| `@testing-library/react` | `16.3.3` | MIT | dev |
| `@testing-library/user-event` | `14.6.15` | MIT | dev |
| `@types/aria-query` | `5.0.4` | MIT | dev |
| `@types/chai` | `5.2.3` | MIT | dev |
| `@types/d3` | `7.4.3` | MIT | runtime |
| `@types/d3-array` | `3.2.2` | MIT | runtime |
| `@types/d3-axis` | `3.0.6` | MIT | runtime |
| `@types/d3-brush` | `3.0.6` | MIT | runtime |
| `@types/d3-chord` | `3.0.6` | MIT | runtime |
| `@types/d3-color` | `3.1.3` | MIT | runtime |
| `@types/d3-contour` | `3.0.6` | MIT | runtime |
| `@types/d3-delaunay` | `6.0.4` | MIT | runtime |
| `@types/d3-dispatch` | `3.0.7` | MIT | runtime |
| `@types/d3-drag` | `3.0.7` | MIT | runtime |
| `@types/d3-dsv` | `3.0.7` | MIT | runtime |
| `@types/d3-ease` | `3.0.2` | MIT | runtime |
| `@types/d3-fetch` | `3.0.7` | MIT | runtime |
| `@types/d3-force` | `3.0.10` | MIT | runtime |
| `@types/d3-format` | `3.0.4` | MIT | runtime |
| `@types/d3-geo` | `3.1.1` | MIT | runtime |
| `@types/d3-hierarchy` | `3.1.7` | MIT | runtime |
| `@types/d3-interpolate` | `3.0.4` | MIT | runtime |
| `@types/d3-path` | `3.1.1` | MIT | runtime |
| `@types/d3-polygon` | `3.0.2` | MIT | runtime |
| `@types/d3-quadtree` | `3.0.6` | MIT | runtime |
| `@types/d3-random` | `3.0.4` | MIT | runtime |
| `@types/d3-scale` | `4.0.9` | MIT | runtime |
| `@types/d3-scale-chromatic` | `3.1.0` | MIT | runtime |
| `@types/d3-selection` | `3.0.14` | MIT | runtime |
| `@types/d3-shape` | `3.2.0` | MIT | runtime |
| `@types/d3-time` | `3.0.4` | MIT | runtime |
| `@types/d3-time-format` | `4.0.3` | MIT | runtime |
| `@types/d3-timer` | `3.0.2` | MIT | runtime |
| `@types/d3-transition` | `3.0.9` | MIT | runtime |
| `@types/d3-zoom` | `3.0.9` | MIT | runtime |
| `@types/dagre` | `0.7.54` | MIT | dev |
| `@types/deep-eql` | `4.0.2` | MIT | dev |
| `@types/estree` | `1.0.11` | MIT | dev |
| `@types/geojson` | `7946.0.16` | MIT | runtime |
| `@types/json-schema` | `7.0.15` | MIT | dev |
| `@types/node` | `26.6.12` | MIT | dev |
| `@types/prop-types` | `15.7.15` | MIT | dev |
| `@types/react` | `18.3.33` | MIT | dev |
| `@types/react-dom` | `18.3.7` | MIT | dev |
| `@types/set-cookie-parser` | `2.4.10` | MIT | dev |
| `@types/statuses` | `2.0.6` | MIT | dev |
| `@typescript-eslint/eslint-plugin` | `8.76.0` | MIT | dev |
| `@typescript-eslint/parser` | `8.76.0` | MIT | dev |
| `@typescript-eslint/project-service` | `8.76.0` | MIT | dev |
| `@typescript-eslint/scope-manager` | `8.76.0` | MIT | dev |
| `@typescript-eslint/tsconfig-utils` | `8.76.0` | MIT | dev |
| `@typescript-eslint/type-utils` | `8.76.0` | MIT | dev |
| `@typescript-eslint/types` | `8.76.0` | MIT | dev |
| `@typescript-eslint/typescript-estree` | `8.76.0` | MIT | dev |
| `@typescript-eslint/utils` | `8.76.0` | MIT | dev |
| `@typescript-eslint/visitor-keys` | `8.76.0` | MIT | dev |
| `@vitejs/plugin-react` | `6.3.1` | MIT | dev |
| `@vitest/mocker` | `5.1.2` | MIT | dev |
| `@vitest/pretty-format` | `5.1.2` | MIT | dev |
| `@vitest/spy` | `5.1.2` | MIT | dev |
| `@vitest/ui` | `5.1.2` | MIT | dev |
| `@vitest/utils` | `5.1.2` | MIT | dev |
| `acorn` | `8.19.2` | MIT | dev |
| `acorn-jsx` | `5.3.2` | MIT | dev |
| `agent-base` | `6.0.2` | MIT | runtime |
| `agent-base` | `7.1.4` | MIT | dev |
| `ajv` | `6.15.0` | MIT | dev |
| `ajv` | `8.20.0` | MIT | dev |
| `ansi-colors` | `4.1.3` | MIT | dev |
| `ansi-regex` | `5.0.1` | MIT | dev |
| `ansi-styles` | `4.3.0` | MIT | dev |
| `ansi-styles` | `5.2.0` | MIT | dev |
| `antd` | `5.29.3` | MIT | runtime |
| `argparse` | `2.0.1` | Python-2.0 | dev |
| `aria-query` | `5.3.0` | Apache-2.0 | dev |
| `assertion-error` | `2.0.1` | MIT | dev |
| `asynckit` | `0.4.0` | MIT | runtime |
| `axios` | `1.22.0` | MIT | runtime |
| `balanced-match` | `1.0.2` | MIT | dev |
| `balanced-match` | `4.0.4` | MIT | dev |
| `baseline-browser-mapping` | `2.11.45` | Apache-2.0 | dev |
| `brace-expansion` | `2.1.8` | MIT | dev |
| `brace-expansion` | `5.1.6` | MIT | dev |
| `browserslist` | `4.29.6` | MIT | dev |
| `cacheable` | `2.6.0` | MIT | dev |
| `call-bind-apply-helpers` | `1.0.2` | MIT | runtime |
| `caniuse-lite` | `1.0.30001835` | CC-BY-4.0 | dev |
| `chai` | `6.3.0` | MIT | dev |
| `change-case` | `5.4.4` | MIT | dev |
| `classcat` | `5.0.5` | MIT | runtime |
| `classnames` | `2.5.1` | MIT | runtime |
| `cli-width` | `4.1.0` | ISC | dev |
| `cliui` | `8.0.1` | ISC | dev |
| `color-convert` | `2.0.1` | MIT | dev |
| `color-name` | `1.1.4` | MIT | dev |
| `colorette` | `1.4.0` | MIT | dev |
| `combined-stream` | `1.0.8` | MIT | runtime |
| `compute-scroll-into-view` | `3.2.2` | MIT | runtime |
| `convert-source-map` | `2.0.0` | MIT | dev |
| `cookie` | `1.1.1` | MIT | runtime |
| `copy-to-clipboard` | `3.3.3` | MIT | runtime |
| `cross-spawn` | `7.1.2` | MIT | dev |
| `css.escape` | `1.5.1` | MIT | dev |
| `cssstyle` | `4.6.0` | MIT | dev |
| `csstype` | `3.2.4` | MIT | runtime |
| `d3-color` | `3.1.1` | ISC | runtime |
| `d3-dispatch` | `3.0.2` | ISC | runtime |
| `d3-drag` | `3.0.1` | ISC | runtime |
| `d3-ease` | `3.0.2` | BSD-3-Clause | runtime |
| `d3-interpolate` | `3.0.2` | ISC | runtime |
| `d3-selection` | `3.0.1` | ISC | runtime |
| `d3-timer` | `3.0.2` | ISC | runtime |
| `d3-transition` | `3.0.2` | ISC | runtime |
| `d3-zoom` | `3.0.1` | ISC | runtime |
| `dagre` | `0.8.5` | MIT | runtime |
| `data-urls` | `5.0.0` | MIT | dev |
| `dayjs` | `1.11.23` | MIT | runtime |
| `debug` | `4.4.3` | MIT | runtime |
| `decimal.js` | `10.6.0` | MIT | dev |
| `deep-is` | `0.1.4` | MIT | dev |
| `delayed-stream` | `1.0.0` | MIT | runtime |
| `dequal` | `2.0.3` | MIT | dev |
| `detect-libc` | `2.1.2` | Apache-2.0 | dev |
| `dom-accessibility-api` | `0.5.16` | MIT | dev |
| `dom-accessibility-api` | `0.6.3` | MIT | dev |
| `dunder-proto` | `1.0.1` | MIT | runtime |
| `electron-to-chromium` | `1.5.513` | ISC | dev |
| `emoji-regex` | `8.0.0` | MIT | dev |
| `entities` | `6.0.1` | BSD-2-Clause | dev |
| `es-define-property` | `1.0.1` | MIT | runtime |
| `es-errors` | `1.3.0` | MIT | runtime |
| `es-module-lexer` | `2.3.2` | MIT | dev |
| `es-object-atoms` | `1.1.2` | MIT | runtime |
| `es-set-tostringtag` | `2.1.0` | MIT | runtime |
| `escalade` | `3.2.0` | MIT | dev |
| `escape-string-regexp` | `4.0.0` | MIT | dev |
| `eslint` | `10.17.0` | MIT | dev |
| `eslint-plugin-react-hooks` | `7.1.1` | MIT | dev |
| `eslint-plugin-react-refresh` | `0.4.26` | MIT | dev |
| `eslint-scope` | `9.1.3` | BSD-2-Clause | dev |
| `eslint-visitor-keys` | `3.4.3` | Apache-2.0 | dev |
| `eslint-visitor-keys` | `5.0.1` | Apache-2.0 | dev |
| `espree` | `11.2.0` | BSD-2-Clause | dev |
| `esquery` | `1.7.0` | BSD-3-Clause | dev |
| `estraverse` | `5.3.0` | BSD-2-Clause | dev |
| `estree-walker` | `3.0.3` | MIT | dev |
| `esutils` | `2.0.3` | BSD-2-Clause | dev |
| `expect-type` | `1.4.0` | Apache-2.0 | dev |
| `fast-deep-equal` | `3.1.3` | MIT | dev |
| `fast-json-stable-stringify` | `2.1.0` | MIT | dev |
| `fast-levenshtein` | `2.0.6` | MIT | dev |
| `fast-string-truncated-width` | `3.0.3` | MIT | dev |
| `fast-string-width` | `3.0.2` | MIT | dev |
| `fast-uri` | `3.1.9` | BSD-3-Clause | dev |
| `fast-wrap-ansi` | `0.2.4` | MIT | dev |
| `fdir` | `6.5.0` | MIT | dev |
| `fflate` | `0.8.4` | MIT | dev |
| `file-entry-cache` | `11.1.7` | MIT | dev |
| `find-up` | `5.0.0` | MIT | dev |
| `flat-cache` | `6.1.25` | MIT | dev |
| `flatted` | `3.6.1` | ISC | dev |
| `follow-redirects` | `1.16.3` | MIT | runtime |
| `form-data` | `4.0.7` | MIT | runtime |
| `fsevents` | `2.3.3` | MIT | dev |
| `function-bind` | `1.1.2` | MIT | runtime |
| `gensync` | `1.0.0-beta.2` | MIT | dev |
| `get-caller-file` | `2.0.5` | ISC | dev |
| `get-intrinsic` | `1.3.0` | MIT | runtime |
| `get-proto` | `1.0.1` | MIT | runtime |
| `glob-parent` | `6.0.2` | ISC | dev |
| `globals` | `17.15.0` | MIT | dev |
| `gopd` | `1.2.0` | MIT | runtime |
| `graphlib` | `2.1.8` | MIT | runtime |
| `graphql` | `16.15.0` | MIT | dev |
| `has-symbols` | `1.1.0` | MIT | runtime |
| `has-tostringtag` | `1.0.2` | MIT | runtime |
| `hashery` | `1.5.1` | MIT | dev |
| `hashery` | `3.0.6` | MIT | dev |
| `hasown` | `2.0.4` | MIT | runtime |
| `headers-polyfill` | `5.0.1` | MIT | dev |
| `hermes-estree` | `0.25.1` | MIT | dev |
| `hermes-parser` | `0.25.1` | MIT | dev |
| `hookified` | `1.15.1` | MIT | dev |
| `hookified` | `3.3.0` | MIT | dev |
| `html-encoding-sniffer` | `4.0.0` | MIT | dev |
| `http-proxy-agent` | `7.0.2` | MIT | dev |
| `https-proxy-agent` | `5.0.1` | MIT | runtime |
| `https-proxy-agent` | `7.0.6` | MIT | dev |
| `iconv-lite` | `0.6.3` | MIT | dev |
| `ignore` | `5.3.2` | MIT | dev |
| `ignore` | `7.0.18` | MIT | dev |
| `imurmurhash` | `0.1.4` | MIT | dev |
| `indent-string` | `4.0.0` | MIT | dev |
| `index-to-position` | `1.2.0` | MIT | dev |
| `is-extglob` | `2.1.1` | MIT | dev |
| `is-fullwidth-code-point` | `3.0.0` | MIT | dev |
| `is-glob` | `4.0.3` | MIT | dev |
| `is-node-process` | `1.2.0` | MIT | dev |
| `is-potential-custom-element-name` | `1.0.1` | MIT | dev |
| `isexe` | `2.0.0` | ISC | dev |
| `js-levenshtein` | `1.1.6` | MIT | dev |
| `js-tokens` | `4.0.0` | MIT | runtime |
| `js-yaml` | `4.3.3` | MIT | dev |
| `jsdom` | `25.0.1` | MIT | dev |
| `jsesc` | `3.1.0` | MIT | dev |
| `json-schema-traverse` | `0.4.1` | MIT | dev |
| `json-schema-traverse` | `1.0.0` | MIT | dev |
| `json-stable-stringify-without-jsonify` | `1.0.1` | MIT | dev |
| `json2mq` | `0.2.0` | MIT | runtime |
| `json5` | `2.2.3` | MIT | dev |
| `keyv` | `5.6.0` | MIT | dev |
| `levn` | `0.4.1` | MIT | dev |
| `lightningcss` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-android-arm64` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-darwin-arm64` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-darwin-x64` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-freebsd-x64` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-linux-arm-gnueabihf` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-linux-arm64-gnu` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-linux-arm64-musl` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-linux-x64-gnu` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-linux-x64-musl` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-win32-arm64-msvc` | `1.33.0` | MPL-2.0 | dev |
| `lightningcss-win32-x64-msvc` | `1.33.0` | MPL-2.0 | dev |
| `locate-path` | `6.0.0` | MIT | dev |
| `lodash` | `4.18.1` | MIT | runtime |
| `loose-envify` | `1.4.0` | MIT | runtime |
| `lru-cache` | `10.4.3` | ISC | dev |
| `lru-cache` | `5.1.1` | ISC | dev |
| `lz-string` | `1.5.0` | MIT | dev |
| `magic-string` | `1.5.1` | MIT | dev |
| `math-intrinsics` | `1.1.0` | MIT | runtime |
| `mime-db` | `1.52.0` | MIT | runtime |
| `mime-types` | `2.1.35` | MIT | runtime |
| `min-indent` | `1.0.1` | MIT | dev |
| `minimatch` | `11.0.19` | BlueOak-1.0.0 | dev |
| `minimatch` | `5.1.9` | ISC | dev |
| `mrmime` | `2.0.1` | MIT | dev |
| `ms` | `2.1.3` | MIT | runtime |
| `msw` | `2.15.0` | MIT | dev |
| `mute-stream` | `3.0.0` | ISC | dev |
| `nanoid` | `3.3.20` | MIT | dev |
| `napi-windows-process-start-time` | `0.1.0` | MIT | dev |
| `natural-compare` | `1.4.0` | MIT | dev |
| `node-releases` | `2.0.70` | MIT | dev |
| `nwsapi` | `2.2.28` | MIT | dev |
| `obug` | `3.0.0` | MIT | dev |
| `openapi-typescript` | `7.13.0` | MIT | dev |
| `optionator` | `0.9.4` | MIT | dev |
| `outvariant` | `1.4.3` | MIT | dev |
| `p-limit` | `3.1.0` | MIT | dev |
| `p-locate` | `5.0.0` | MIT | dev |
| `parse-json` | `8.3.0` | MIT | dev |
| `parse5` | `7.3.0` | MIT | dev |
| `path-exists` | `4.0.0` | MIT | dev |
| `path-key` | `3.1.1` | MIT | dev |
| `path-to-regexp` | `6.3.0` | MIT | dev |
| `pathe` | `2.0.3` | MIT | dev |
| `picocolors` | `1.1.1` | ISC | dev |
| `picomatch` | `4.0.7` | MIT | dev |
| `playwright` | `1.66.1` | Apache-2.0 | dev |
| `playwright-core` | `1.66.1` | Apache-2.0 | dev |
| `pluralize` | `8.0.0` | MIT | dev |
| `postcss` | `8.5.35` | MIT | dev |
| `prelude-ls` | `1.2.1` | MIT | dev |
| `pretty-format` | `27.5.1` | MIT | dev |
| `punycode` | `2.3.1` | MIT | dev |
| `qified` | `0.13.4` | MIT | dev |
| `rc-cascader` | `3.34.0` | MIT | runtime |
| `rc-checkbox` | `3.5.0` | MIT | runtime |
| `rc-collapse` | `3.9.0` | MIT | runtime |
| `rc-dialog` | `9.6.0` | MIT | runtime |
| `rc-drawer` | `7.3.0` | MIT | runtime |
| `rc-dropdown` | `4.2.1` | MIT | runtime |
| `rc-field-form` | `2.7.1` | MIT | runtime |
| `rc-image` | `7.12.0` | MIT | runtime |
| `rc-input` | `1.8.0` | MIT | runtime |
| `rc-input-number` | `9.5.0` | MIT | runtime |
| `rc-mentions` | `2.20.0` | MIT | runtime |
| `rc-menu` | `9.16.1` | MIT | runtime |
| `rc-motion` | `2.9.5` | MIT | runtime |
| `rc-notification` | `5.6.4` | MIT | runtime |
| `rc-overflow` | `1.5.0` | MIT | runtime |
| `rc-pagination` | `5.1.0` | MIT | runtime |
| `rc-picker` | `4.11.3` | MIT | runtime |
| `rc-progress` | `4.0.0` | MIT | runtime |
| `rc-rate` | `2.13.1` | MIT | runtime |
| `rc-resize-observer` | `1.4.3` | MIT | runtime |
| `rc-segmented` | `2.7.1` | MIT | runtime |
| `rc-select` | `14.16.8` | MIT | runtime |
| `rc-slider` | `11.1.9` | MIT | runtime |
| `rc-steps` | `6.0.1` | MIT | runtime |
| `rc-switch` | `4.1.0` | MIT | runtime |
| `rc-table` | `7.54.0` | MIT | runtime |
| `rc-tabs` | `15.7.0` | MIT | runtime |
| `rc-textarea` | `1.10.2` | MIT | runtime |
| `rc-tooltip` | `6.4.0` | MIT | runtime |
| `rc-tree` | `5.13.1` | MIT | runtime |
| `rc-tree-select` | `5.27.0` | MIT | runtime |
| `rc-upload` | `4.11.0` | MIT | runtime |
| `rc-util` | `5.44.4` | MIT | runtime |
| `rc-virtual-list` | `3.19.2` | MIT | runtime |
| `react` | `18.3.1` | MIT | runtime |
| `react-dom` | `18.3.1` | MIT | runtime |
| `react-is` | `17.0.2` | MIT | dev |
| `react-is` | `18.3.1` | MIT | runtime |
| `react-router` | `7.18.8` | MIT | runtime |
| `react-router-dom` | `7.18.8` | MIT | runtime |
| `reactflow` | `11.11.4` | MIT | runtime |
| `redent` | `3.0.0` | MIT | dev |
| `require-directory` | `2.1.1` | MIT | dev |
| `require-from-string` | `2.0.2` | MIT | dev |
| `resize-observer-polyfill` | `1.5.1` | MIT | runtime |
| `rettime` | `0.11.13` | MIT | dev |
| `rolldown` | `1.5.1` | MIT | dev |
| `rrweb-cssom` | `0.7.1` | MIT | dev |
| `rrweb-cssom` | `0.8.0` | MIT | dev |
| `safer-buffer` | `2.1.2` | MIT | dev |
| `saxes` | `6.0.0` | ISC | dev |
| `scheduler` | `0.23.2` | MIT | runtime |
| `scroll-into-view-if-needed` | `3.2.1` | MIT | runtime |
| `semver` | `6.3.2` | ISC | dev |
| `semver` | `7.8.6` | ISC | dev |
| `set-cookie-parser` | `2.7.3` | MIT | runtime |
| `set-cookie-parser` | `3.2.3` | MIT | dev |
| `shebang-command` | `2.0.0` | MIT | dev |
| `shebang-regex` | `3.0.0` | MIT | dev |
| `signal-exit` | `4.1.0` | ISC | dev |
| `sirv` | `3.0.2` | MIT | dev |
| `source-map-js` | `1.3.0` | BSD-3-Clause | dev |
| `statuses` | `2.0.2` | MIT | dev |
| `std-env` | `4.3.0` | MIT | dev |
| `strict-event-emitter` | `0.5.1` | MIT | dev |
| `string-convert` | `0.2.1` | MIT | runtime |
| `string-width` | `4.2.3` | MIT | dev |
| `strip-ansi` | `6.0.1` | MIT | dev |
| `strip-indent` | `3.0.0` | MIT | dev |
| `stylis` | `4.4.0` | MIT | runtime |
| `supports-color` | `10.2.2` | MIT | dev |
| `symbol-tree` | `3.2.4` | MIT | dev |
| `tagged-tag` | `1.0.0` | MIT | dev |
| `throttle-debounce` | `5.0.2` | MIT | runtime |
| `tinybench` | `6.2.5` | MIT | dev |
| `tinyexec` | `1.5.1` | MIT | dev |
| `tinyglobby` | `0.2.17` | MIT | dev |
| `tinyrainbow` | `3.2.1` | MIT | dev |
| `tldts` | `6.1.86` | MIT | dev |
| `tldts` | `7.6.9` | MIT | dev |
| `tldts-core` | `6.1.86` | MIT | dev |
| `tldts-core` | `7.6.9` | MIT | dev |
| `toggle-selection` | `1.0.6` | MIT | runtime |
| `totalist` | `3.0.1` | MIT | dev |
| `tough-cookie` | `5.1.2` | BSD-3-Clause | dev |
| `tough-cookie` | `6.1.1` | BSD-3-Clause | dev |
| `tr46` | `5.1.1` | MIT | dev |
| `ts-api-utils` | `2.5.0` | MIT | dev |
| `type-check` | `0.4.0` | MIT | dev |
| `type-fest` | `4.41.0` | (MIT OR CC0-1.0) | dev |
| `type-fest` | `5.10.0` | (MIT OR CC0-1.0) | dev |
| `typescript` | `5.9.3` | Apache-2.0 | dev |
| `undici-types` | `8.9.0` | MIT | dev |
| `until-async` | `3.0.3` | MIT | dev |
| `update-browserslist-db` | `1.4.0` | MIT | dev |
| `uri-js` | `4.4.1` | BSD-2-Clause | dev |
| `uri-js-replace` | `1.0.3` | MIT | dev |
| `use-sync-external-store` | `1.7.0` | MIT | runtime |
| `vite` | `8.4.4` | MIT | dev |
| `vitest` | `5.1.2` | MIT | dev |
| `w3c-xmlserializer` | `5.0.0` | MIT | dev |
| `webidl-conversions` | `7.0.0` | BSD-2-Clause | dev |
| `whatwg-encoding` | `3.1.1` | MIT | dev |
| `whatwg-mimetype` | `4.0.0` | MIT | dev |
| `whatwg-url` | `14.2.0` | MIT | dev |
| `which` | `2.0.2` | ISC | dev |
| `why-is-node-running` | `3.2.1` | MIT | dev |
| `word-wrap` | `1.2.5` | MIT | dev |
| `wrap-ansi` | `7.0.0` | MIT | dev |
| `ws` | `8.23.4` | MIT | dev |
| `xml-name-validator` | `5.0.0` | Apache-2.0 | dev |
| `xmlchars` | `2.2.0` | MIT | dev |
| `y18n` | `5.0.8` | ISC | dev |
| `yallist` | `3.1.1` | ISC | dev |
| `yaml-ast-parser` | `0.0.43` | Apache-2.0 | dev |
| `yargs` | `17.7.3` | MIT | dev |
| `yargs-parser` | `21.1.1` | ISC | dev |
| `yocto-queue` | `0.1.0` | MIT | dev |
| `zod` | `4.6.7` | MIT | dev |
| `zod-validation-error` | `4.0.2` | MIT | dev |
| `zustand` | `4.5.7` | MIT | runtime |

## 说明

- `runtime` 指前端生产依赖闭包；`dev` 指测试、类型检查、构建与 lint 依赖（可能包含平台特定二进制包）。
- 未列出的可选依赖、本地忽略目录（`sample/`、`rdkit/`、`neqsim/`）不随仓库分发，也不属于本清单。
- LGPL / MPL / Artistic-2.0 / OFL / CC-BY-4.0 组件的义务说明见 [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md)。
