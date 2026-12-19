# 同名手写类型逐条裁决（批 4c · TODO-289 · B4-2）

2026-12-19。基线（`npm run api:audit-types` 审计前）：85 个同名手写类型 =
0 DEAD · 23 REEXPORT · 17 CONTRACT · **45 MANUAL**。

- **23 REEXPORT**：机械改为 `export type X = components['schemas']['X']`。
- **17 CONTRACT**：已是契约派生，未动。
- **45 MANUAL**：逐条人工核对（下表，逐条给出 `MIG` / `FIX` / `KEEP` 结论）。
- 核对口径：把 `extends` 链与别名展开后，逐字段比字段名 / 可空性 / 必填集 /
  枚举类型，并对消费方跑 `tsc --noEmit`；每条都实际迁移并用 `tsc` 验证。
- 最终：MANUAL = 0 · REEXPORT = 0 · CONTRACT = 85（含 4c 迁入的 68 条）；
  棘轮基线用 `npm run api:audit-types -- --write-baseline` 重生成。
- `tests/types/no_handwritten_result_types.test.ts`：`SAME_NAME_BASELINE` 57 → 0，
  `ALLOWED_EXCEPTIONS` 清空（`HeatResultResponse` 已迁入契约）。
- 删掉因迁移而孤立的基类 `CostEstBase` / `OpenChannelBase` / `FiltrationBase`
  （仓内无其它引用）及 5 个文件里不再使用的 `RecordSignStatus` import。

## 45 条 MANUAL 裁决

| 类型名 | 文件 | 原因（审计脚本） | 结论 | 依据 |
|---|---|---|---|---|
| CepciAdjustmentCalcRequest | src/types/cost-est.ts | required-set-differs | MIG | 展开后 9 字段逐项一致（脚本把可选字段误判为必填）；迁移后 tsc 0 错 |
| CepciAdjustmentCalcResponse | src/types/cost-est.ts | alias-not-comparable | MIG | 契约更宽松（currency/cost_index_year 可缺省）；手写多余字段 correlation_source 无消费方 ⇒ 以契约为准 |
| ChecklistItemCreate | src/types/checklist.ts | required-set-differs | MIG | 仅 input_category 枚举 → 契约 string；字段与必填一致 |
| ChecklistItemPut | src/types/checklist.ts | required-set-differs | MIG | 仅 status 枚举 → 契约 string；字段与必填一致 |
| CoolingCoilRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| CostCorrelationCalcRequest | src/types/cost-est.ts | required-set-differs | MIG | 仅 equipment_type 枚举 → 契约 string；字段与必填一致 |
| CostCorrelationCalcResponse | src/types/cost-est.ts | required-set-differs | MIG | 契约必填集更小（仅 4 字段）；以契约为准，消费方 tsc 0 错 |
| CostEstCreateRequest | src/types/cost-est.ts | required-set-differs | MIG | 契约新增可选 `data_sheet_json`（批 4b 追加）|
| CriticalCalcRequest | src/types/open-channel.ts | alias-not-comparable | MIG | 别名指向 ManningCalcRequest；契约同名 schema 字段一致 |
| CriticalCalcResponse | src/types/open-channel.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| DewPointRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| EnthalpyRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| ErgunCalcRequest | src/types/filtration.ts | alias-not-comparable | MIG | 别名指向 RuthConstantPressureCalcRequest；契约一致 |
| ErgunCalcResponse | src/types/filtration.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| FiltrationCreateRequest | src/types/filtration.ts | alias-not-comparable | MIG | 契约新增可选 `data_sheet_json`（批 4b）；filter_type 为 string |
| FlareResultCreateRequest | src/types/flare.ts | fields-not-in-contract | **FIX** | 手写 `pass_` 契约没有（契约字段为 `pass`，wire JSON key 即 `pass`）；无消费方读 `pass_` ⇒ 随契约改用 `pass` |
| FlareTipRequest | src/types/flare.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| HeaderSizingRequest | src/types/flare.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| HeatLoadAggregatorRequest | src/types/cool_tower.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| HeatResultResponse | src/types/heat.ts | required-set-differs | MIG | 契约部分字段可选（duty / output_json 等）⇒ HeatComputePage 改为 `duty != null` 判空 |
| HumidityRatioRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| ImportHtriResponse | src/types/heat.ts | required-set-differs | MIG | 契约部分字段可选（calc_type / duty_w / output_json 等）|
| JumpCalcRequest | src/types/open-channel.ts | alias-not-comparable | MIG | 别名指向 ManningCalcRequest；契约一致 |
| JumpCalcResponse | src/types/open-channel.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| KodSizingRequest | src/types/flare.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| ManningCalcRequest | src/types/open-channel.ts | alias-not-comparable | MIG | 展开后字段与必填一致（channel_type 为 string）|
| ManningCalcResponse | src/types/open-channel.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| OpenChannelCreateRequest | src/types/open-channel.ts | alias-not-comparable | MIG | 展开后字段与必填一致 |
| PsychroResultCreateRequest | src/types/psychro.ts | required-set-differs | MIG | 契约新增可选 saturation_* 字段；calc_type / sign_status 为 string |
| RecordTransitionRequest | src/types/records.ts | required-set-differs | MIG | transition 契约为 string；字段与必填一致 |
| RuthConstantPressureCalcRequest | src/types/filtration.ts | alias-not-comparable | MIG | 展开后字段与必填一致 |
| RuthConstantPressureCalcResponse | src/types/filtration.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| RuthConstantRateCalcRequest | src/types/filtration.ts | alias-not-comparable | MIG | 别名指向 RuthConstantPressureCalcRequest；契约一致 |
| RuthConstantRateCalcResponse | src/types/filtration.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| SectionCalcRequest | src/types/open-channel.ts | alias-not-comparable | MIG | 别名指向 ManningCalcRequest；契约一致 |
| SectionCalcResponse | src/types/open-channel.ts | alias-not-comparable | MIG | 契约 record_hash 可选、sign_status 为 string |
| SixTenthsRuleCalcRequest | src/types/cost-est.ts | required-set-differs | MIG | 契约 scaling_exponent 可选（手写必填）⇒ 更宽松 |
| SixTenthsRuleCalcResponse | src/types/cost-est.ts | alias-not-comparable | MIG | 契约 currency / cost_index_year 可选；手写多余 correlation_source 无消费方 |
| SpecificVolumeRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| StackDesignRequest | src/types/flare.ts | required-set-differs | MIG | stability_class 契约 string；字段与必填一致 |
| WaterBalanceRequest | src/types/cool_tower.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| WeightEstimateRequest | src/types/heat.ts | required-set-differs | MIG | 契约中带 default 的字段在 TS 中非可选（openapi-typescript `defaultNonNullable`）⇒ `tests/api/heat_api.test.ts` 补全默认字段；字段名一致 |
| WeightEstimateResponse | src/types/heat.ts | required-set-differs | MIG | 契约 segments（WeightSegments 可选可空）/ output_json 可选 ⇒ HeatComputePage 过滤空段并做类型守卫 |
| WetBulbRequest | src/types/psychro.ts | required-set-differs | MIG | 展开后字段与必填一致 |
| WorkspaceCreate | src/types/workspace.ts | required-set-differs | MIG | workspace_type 契约 string；字段与必填一致 |

统计：**MIG 44 · FIX 1 · KEEP 0**。
