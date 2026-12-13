/**
 * 手写类型 × 生成契约的**同名清单**（TODO-064 · 清理计划 §1.5 · D7-A）。
 *
 * ## 为什么要有这个模块
 *
 * `scripts/audit-handwritten-types.mjs` 维护的是一份**手写清单**（8 个类型）
 * ⇒ 「清单外的漂移」没有任何自动化会红（TODO-064 自述）。
 * 而 `tests/types/no_handwritten_result_types.test.ts` 只钉**数量**（基线 57 ·
 * 只许减不许增）+ 「零消费方 + 同名 ⇒ 判死」⇒ ⇒ ⇒ **没有**「这 57 个各自
 * 属于哪一档」的机械判定 ⇒ ⇒ ⇒ 迁移与否全凭人记。
 *
 * ## 三档判据（D7-A · **纯机械** · 不含任何人的判断）
 *
 * | 档 | 判据 | 动作 |
 * |---|---|---|
 * | ① `DEAD` | **零消费方**（除定义文件外全仓无引用） | **删**（它在骗人：看起来是该契约，实际没人用）|
 * | ② `REEXPORT` | 有消费方 且 **手写字段 ⊆ 契约字段** 且 **必填集一致** 且 **字段粗分类一致** | **改 re-export**（`export type X = components['schemas']['X']`）⇒ **消费者零改动** |
 * | ②b `CONTRACT` | 已经是 `export type X = components['schemas']['X']` | **不用动**（② 已经做完）|
 * | ③ `MANUAL` | 其余（字段不在契约里 / 类型对不上 / 必填集不同 / 别名比不了） | **人工核清单**（脚本只**列出**差异与原因，不自动改）|
 *
 * ⚠️ ② 的「一致」只到**字段名 + 粗分类 + 必填集**这一层
 * （不比嵌套结构 / 可空性 / 枚举取值）⇒ **改 re-export 之前仍要 `tsc` 说话**
 * ⇒ 本模块只负责**分类**，不负责**改**。
 *
 * ## 棘轮（不许涨）
 *
 * `scripts/handwritten-types-baseline.json` 记着当前清单 ⇒
 * ① 清单**变大**（新增同名手写类型）⇒ **红**；
 * ② ① `DEAD` 档非空（零消费方还留着）⇒ **红**（那是在骗人）；
 * ③ 某一档从 ② 退化成 ③ ⇒ **红**（漂移）；**改进**（③→② / 减少）⇒ 只提示
 *    「基线可以更新了」⇒ 不算失败。
 */
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(dirname_(fileURLToPath(import.meta.url)), '..');

function dirname_(p) {
  return p.slice(0, p.lastIndexOf('/'));
}

/** 契约快照（生成物）。 */
export function loadContract() {
  return JSON.parse(readFileSync(join(ROOT, 'openapi.snapshot.json'), 'utf8'));
}

/** 解 $ref（可多层）。 */
export function deref(node, api, depth = 0) {
  if (!node || depth > 6) return null;
  if (node.$ref) {
    let cur = api;
    for (const k of node.$ref.replace(/^#\//, '').split('/')) cur = cur?.[k];
    return deref(cur, api, depth + 1);
  }
  return node;
}

/** schema 的字段名 + 必填集（解引用后）。 */
export function schemaFields(api, name) {
  const sc = deref(api.components?.schemas?.[name], api);
  if (!sc) return null;
  return {
    props: Object.keys(sc.properties ?? {}),
    required: sc.required ?? [],
  };
}

function walk(dir, filter) {
  const out = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) out.push(...walk(full, filter));
    else if (filter(full)) out.push(full);
  }
  return out;
}

/** `src/types/**` 下的手写类型（**排除**生成物 `api.d.ts`）。 */
export function handwrittenTypes() {
  const out = new Map();
  for (const file of walk(join(ROOT, 'src', 'types'), (f) => f.endsWith('.ts') && !f.endsWith('api.d.ts'))) {
    const src = readFileSync(file, 'utf8');
    for (const m of src.matchAll(/^export\s+(interface|type)\s+([A-Za-z0-9_]+)/gm)) {
      out.set(m[2], { name: m[2], kind: m[1], file });
    }
  }
  return out;
}

/** `src/**` 全部源码文件（`types/` 也在内 ⇒ 跨文件引用要算进去）。 */
function sourceFiles() {
  return walk(join(ROOT, 'src'), (f) => /\.(ts|tsx)$/.test(f));
}

/** 该名字在**定义文件之外**被引用了几次 ⇒ 是否被消费。 */
export function consumerCount(name, defFile, files) {
  const re = new RegExp(`\\b${name}\\b`, 'g');
  let n = 0;
  for (const file of files) {
    if (file === defFile) continue;
    n += (readFileSync(file, 'utf8').match(re) ?? []).length;
  }
  return n;
}

/**
 * 手写 `interface` 的字段名 + **必填集**（非可选的）+ 每个字段的**类型粗分类**。
 * `type` 别名抽不出 ⇒ 返回 `null`。
 *
 * ⚠️ 只比**粗分类**（string / number / boolean / array / object / unknown）——
 * 够用来拦住「同名但语义不同」的假一致（`t_c: number` vs 契约的 `t_c: string`）
 * ⇒ 那种是 ③（人工核），不是 ②（可机械改 re-export）。
 */
export function handwrittenFields(file, kind, name) {
  if (kind !== 'interface') return null;
  const src = readFileSync(file, 'utf8');
  const m = src.match(new RegExp(`export interface ${name} \\{([\\s\\S]*?)\\n\\}`, 'm'));
  if (!m) return null;
  const body = m[1];
  const fields = [...body.matchAll(/^\s{2}([a-z_][a-z0-9_]*)\??\s*:\s*([^;]+);/gm)].map((x) => ({
    name: x[1],
    type: x[2].trim(),
    optional: /^[a-z_][a-z0-9_]*\?\s*:/.test(x[0]),
  }));
  return {
    fields: fields.map((f) => f.name),
    required: fields.filter((f) => !f.optional).map((f) => f.name),
    types: Object.fromEntries(fields.map((f) => [f.name, typeKind(f.type)])),
  };
}

/** TS 类型文本 → 粗分类。 */
export function typeKind(tsType) {
  const t = tsType.replace(/\|.*/s, '').trim();
  if (/^string\b/.test(t) || /^'/.test(t)) return 'string';
  if (/^number\b/.test(t)) return 'number';
  if (/^boolean\b/.test(t)) return 'boolean';
  if (/\[\]$/.test(t)) return 'array';
  if (/^\{|Record</.test(t)) return 'object';
  if (/^null$/.test(t)) return 'null';
  return 'unknown';
}

/** 契约里某个属性的粗分类（解引用后看 `type` / `enum`）。 */
export function contractTypeKind(api, schemaName, prop) {
  const sc = deref(api.components?.schemas?.[schemaName], api);
  const p = sc?.properties?.[prop];
  if (!p) return 'missing';
  const d = deref(p, api);
  if (!d) return 'unknown';
  if (d.enum) return 'string';
  if (d.type === 'array') return 'array';
  if (d.type === 'object') return 'object';
  // ⚠️ JSON Schema 的 `integer` 在 TS 侧就是 `number` ⇒ 别当成不一致
  if (d.type === 'integer') return 'number';
  if (d.type) return d.type;
  // `anyOf` / `oneOf` / `allOf` ⇒ 判不准 ⇒ 'unknown'（**不许**当成一致）
  return 'unknown';
}

/**
 * `type` 别名的**定义体** —— 判断它是不是**已经契约派生**。
 *
 * `export type X = components['schemas']['X'];` ⇒ 已经是 ② 的成品（不用再动）。
 * `export type X = 'A' | 'B';` ⇒ 手写的字面量联合 ⇒ 与契约的 enum 重复定义
 * ⇒ 进 ③（人工核）。
 */
export function aliasBody(file, name) {
  const src = readFileSync(file, 'utf8');
  const m = src.match(new RegExp(`export type ${name}\\s*=\\s*([\\s\\S]*?);`));
  return m ? m[1].trim() : null;
}

/** 该别名是否已经是**契约派生**（`components['schemas'][...]`）。 */
export function isContractDerived(body) {
  if (!body) return false;
  return /components\[['"]schemas['"]\]\[['"][A-Za-z0-9_]+['"]\]/.test(body);
}

/**
 * 采集清单 —— 每个与生成 schema **同名**的手写类型一档。
 * @returns {Array<{name,kind,file,consumers,tier,unknownFields,missingRequired,contractFields}>}
 */
export function collectInventory() {
  const api = loadContract();
  const schemas = new Set(Object.keys(api.components?.schemas ?? {}));
  const types = handwrittenTypes();
  const files = sourceFiles();
  const rows = [];
  for (const [name, info] of types) {
    if (!schemas.has(name)) continue;
    const consumers = consumerCount(name, info.file, files);
    const contract = schemaFields(api, name);
    const mine = handwrittenFields(info.file, info.kind, name);
    const contractProps = contract?.props ?? [];
    const contractRequired = contract?.required ?? [];
    const unknownFields = mine ? mine.fields.filter((f) => !contractProps.includes(f)) : [];
    const typeMismatches = mine
      ? mine.fields
          .filter((f) => !unknownFields.includes(f))
          .filter((f) => {
            const c = contractTypeKind(api, name, f);
            const h = mine.types[f];
            // ⚠️ 契约那边判不准（'unknown' / 'missing'）⇒ **不许**当成一致
            return c !== 'unknown' && c !== 'missing' && h !== 'unknown' && c !== h;
          })
      : [];
    const derived = info.kind === 'type' && isContractDerived(aliasBody(info.file, name));
    // ⚠️ `type` 别名抽不出字段 ⇒ 一律进 ③（**人工看**），不许自动放行。
    const fieldsComparable = mine !== null;
    const requiredMatch =
      fieldsComparable &&
      mine.required.length === contractRequired.length &&
      mine.required.every((f) => contractRequired.includes(f));
    let tier;
    let reason;
    if (consumers === 0) {
      tier = 'DEAD';
      reason = 'no-consumer';
    } else if (derived) {
      tier = 'CONTRACT';
      reason = 'already-contract-derived';
    } else if (!fieldsComparable) {
      tier = 'MANUAL';
      reason = 'alias-not-comparable';
    } else if (unknownFields.length > 0) {
      tier = 'MANUAL';
      reason = 'fields-not-in-contract';
    } else if (typeMismatches.length > 0) {
      tier = 'MANUAL';
      reason = 'type-mismatch';
    } else if (!requiredMatch) {
      tier = 'MANUAL';
      reason = 'required-set-differs';
    } else {
      tier = 'REEXPORT';
      reason = 'convertible';
    }
    rows.push({
      name,
      kind: info.kind,
      file: relative(ROOT, info.file),
      consumers,
      tier,
      reason,
      contractFields: contractProps.length,
      handwrittenFields: mine ? mine.fields.length : null,
      unknownFields,
      typeMismatches,
    });
  }
  rows.sort((a, b) => a.name.localeCompare(b.name));
  return rows;
}

/** 基线文件（棘轮）。文件不存在 ⇒ 返回空基线（首次 `--write-baseline` 用）。 */
export function loadBaseline() {
  try {
    return JSON.parse(
      readFileSync(join(ROOT, 'scripts', 'handwritten-types-baseline.json'), 'utf8'),
    );
  } catch {
    return { names: [], tiers: {} };
  }
}

/**
 * 棘轮判定 —— 返回 `{problems, hints}`。
 *
 * **problems（必须红）**：
 * - 清单**变大**（新增同名手写类型）⇒ 棘轮不许涨；
 * - 出现 **① DEAD**（零消费方还留着）⇒ 那是在骗人；
 * - 档位**退化**（②/已契约派生 → ③）⇒ 漂移。
 *
 * **hints（不红，只是提示基线可以更新）**：
 * - 清单**变小**（类型被删了）；
 * - 档位**改进**（③ → ② / ③ → 已契约派生）。
 *
 * @param {Array} rows `collectInventory()` 的结果
 * @param {object} baseline `loadBaseline()` 的结果
 */
export function checkRatchet(rows, baseline) {
  const problems = [];
  const hints = [];
  const known = new Set(baseline.names ?? []);
  const tiers = baseline.tiers ?? {};
  for (const r of rows) {
    if (!known.has(r.name)) {
      problems.push(`清单变大：新增同名手写类型 \`${r.name}\`（${r.file}）`);
    }
  }
  for (const r of rows) {
    if (r.tier === 'DEAD') {
      problems.push(`① DEAD：\`${r.name}\`（${r.file}）零消费方 ⇒ 判死（必须删）`);
    }
  }
  const present = new Set(rows.map((r) => r.name));
  for (const name of known) {
    if (!present.has(name)) hints.push(`清单变小：\`${name}\` 已不在代码里 ⇒ 基线可以更新`);
  }
  for (const r of rows) {
    const before = tiers[r.name];
    if (!before || before === r.tier) continue;
    if ((before === 'REEXPORT' || before === 'CONTRACT') && r.tier === 'MANUAL') {
      problems.push(`档位退化：\`${r.name}\` 由 ${before} 变成 ③ MANUAL`);
    } else {
      hints.push(`档位改进：\`${r.name}\` 由 ${before} 变成 ${r.tier} ⇒ 基线可以更新`);
    }
  }
  // ③ 的**原因**变了 ⇒ 人工核清单的结论变了 ⇒ 提示（不红）。
  const reasons = baseline.reasons ?? {};
  for (const r of rows) {
    const before = reasons[r.name];
    if (before && before !== r.reason) {
      hints.push(`原因变了：\`${r.name}\` 由 ${before} 变成 ${r.reason} ⇒ 基线可以更新`);
    }
  }
  return { problems, hints };
}
