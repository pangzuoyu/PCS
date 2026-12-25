/**
 * 公式页面模型 ↔ `ConfigVersion.content_json` 映射。
 *
 * 后端 `FormulaService` 读取的键：
 * - `expression`
 * - `parameters_json.parameters[]`（`{name, unit, description, min, max, default}`）
 * - `unit_tests_json.unit_tests[]`（`{params, expected, tolerance}`）
 * - `preconditions[]`
 */
import type {
  FormulaEditor,
  FormulaParam,
  FormulaPrecondition,
  FormulaTestCase,
} from './FormulaEditorPage';

type JsonRecord = Record<string, unknown>;

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function asString(value: unknown, fallback = ''): string {
  return typeof value === 'string' ? value : fallback;
}

/** 页面模型 → 待落库内容（供新建资产 / 追加版本 / 分叉）。 */
export function formulaToContent(formula: FormulaEditor): JsonRecord {
  const parameters = formula.params.map((p) => {
    const defaultNum =
      typeof p.default_value === 'number'
        ? p.default_value
        : typeof p.default_value === 'string' && p.default_value.trim() !== ''
          ? Number(p.default_value)
          : undefined;
    return {
      name: p.name,
      unit: p.unit || undefined,
      description: p.description || undefined,
      default: defaultNum !== undefined && Number.isFinite(defaultNum) ? defaultNum : undefined,
    };
  });
  const unitTests = formula.test_cases.map((tc) => {
    const params: Record<string, number> = {};
    for (const [k, v] of Object.entries(tc.params)) {
      const n = typeof v === 'number' ? v : Number(v);
      if (Number.isFinite(n)) params[k] = n;
    }
    const expected = typeof tc.expected === 'number' ? tc.expected : Number(tc.expected);
    return {
      params,
      expected: Number.isFinite(expected) ? expected : 0,
      tolerance: 0.01,
    };
  });
  return {
    name: formula.name,
    module: formula.module,
    expression: formula.expression,
    parameters_json: { parameters },
    preconditions: formula.preconditions,
    standard_source: formula.standard_source,
    unit_tests_json: { unit_tests: unitTests },
  };
}

/** 待落库内容 → 页面模型（缺字段回退到空值）。 */
export function contentToFormula(
  formulaId: string,
  assetName: string,
  content: unknown,
): FormulaEditor {
  const c = isRecord(content) ? content : {};
  const paramsRaw = isRecord(c['parameters_json']) ? c['parameters_json']['parameters'] : [];
  const params: FormulaParam[] = Array.isArray(paramsRaw)
    ? paramsRaw.filter(isRecord).map((p) => ({
        name: asString(p['name']),
        unit: asString(p['unit']),
        description: asString(p['description']),
        default_value:
          typeof p['default'] === 'number' ? p['default'] : undefined,
      }))
    : [];

  const preconditions: FormulaPrecondition[] = Array.isArray(c['preconditions'])
    ? c['preconditions'].filter(isRecord).map((p, i) => ({
        id: asString(p['id'], `pre-${i + 1}`),
        expression: asString(p['expression']),
        source: asString(p['source'], 'input') as FormulaPrecondition['source'],
        reject_message: typeof p['reject_message'] === 'string' ? p['reject_message'] : undefined,
      }))
    : [];

  const testsRaw = isRecord(c['unit_tests_json']) ? c['unit_tests_json']['unit_tests'] : [];
  const testCases: FormulaTestCase[] = Array.isArray(testsRaw)
    ? testsRaw.filter(isRecord).map((t, i) => ({
        case_id: `tc-${i + 1}`,
        name: `用例 ${i + 1}`,
        params: isRecord(t['params']) ? (t['params'] as Record<string, number | string>) : {},
        expected:
          typeof t['expected'] === 'number' || typeof t['expected'] === 'string'
            ? t['expected']
            : 0,
      }))
    : [];

  return {
    formula_id: formulaId,
    name: asString(c['name'], assetName),
    module: asString(c['module']),
    expression: asString(c['expression']),
    params,
    preconditions,
    standard_source: asString(c['standard_source']),
    test_cases: testCases,
  };
}

/** 空公式（新建 / 无可用资产时）。 */
export function emptyFormula(): FormulaEditor {
  return {
    formula_id: '',
    name: '',
    module: '',
    expression: '',
    params: [],
    preconditions: [],
    standard_source: '',
    test_cases: [],
  };
}
