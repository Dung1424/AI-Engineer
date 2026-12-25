import { LABS_PART1 } from "./labs-part1";
import { LABS_PART2 } from "./labs-part2";
import { LABS_PART3 } from "./labs-part3";

export interface LabExample {
  input: string;
  output: string;
  note?: string;
}

export interface LabTestCase {
  label: string;
  /** Biểu thức Python trả True nếu đạt, hoặc câu lệnh assert/kiểm tra ngắn (có thể dùng `fn` hoặc tên hàm trực tiếp). */
  check: string;
}

export interface LabChallenge {
  id: string;
  title: string;
  scenario: string;
  examples: LabExample[];
  starterCode: string;
  hint: string;
  solutionCode: string;
  explanation: string[];
  tests: LabTestCase[];
}

export interface ModuleLab {
  /** Key dạng "<courseId>/<moduleId>", ví dụ "01-python-and-data/01-python-basics" */
  key: string;
  summary: string;
  challenges: LabChallenge[];
}

export interface ParsedTestResult {
  label: string;
  passed: boolean;
  detail: string;
}

export const ALL_MODULE_LABS: ModuleLab[] = [
  ...LABS_PART1,
  ...LABS_PART2,
  ...LABS_PART3,
];

const LAB_MAP = new Map(ALL_MODULE_LABS.map((lab) => [lab.key, lab]));

export function getModuleLab(
  courseId: string | null,
  moduleId: string | null,
): ModuleLab | null {
  if (!courseId || !moduleId) return null;
  return LAB_MAP.get(`${courseId}/${moduleId}`) ?? null;
}

const MARKER = "__AI_PATH_LAB_RESULTS__:";

/** Bọc code người học với bộ chấm từng test case an toàn để trả về danh sách Xanh/Đỏ bằng tiếng Việt. */
export function buildChallengeScript(
  userCode: string,
  challenge: LabChallenge,
): string {
  const serializedTests = JSON.stringify(challenge.tests);
  return `${userCode}

# === Bộ chấm bài tự động AI Path ===
import json as _ai_json
import math as _ai_math

_ai_tests = _ai_json.loads(${JSON.stringify(serializedTests)})
_ai_results = []
for _ai_t in _ai_tests:
    try:
        _ai_ok = bool(eval(_ai_t["check"], globals()))
        _ai_results.append({
            "label": _ai_t["label"],
            "passed": _ai_ok,
            "detail": "Đạt yêu cầu" if _ai_ok else "Kết quả trả về chưa khớp mong đợi",
        })
    except Exception as _ai_err:
        _ai_results.append({
            "label": _ai_t["label"],
            "passed": False,
            "detail": f"{type(_ai_err).__name__}: {_ai_err}",
        })
print("${MARKER}" + _ai_json.dumps(_ai_results, ensure_ascii=False))
`;
}

/** Tách kết quả chấm từng test case và phần log print() thường của người học. */
export function parseChallengeOutput(rawOutput: string): {
  results: ParsedTestResult[] | null;
  logs: string;
} {
  const lines = rawOutput.split("\n");
  const logLines: string[] = [];
  let results: ParsedTestResult[] | null = null;
  for (const line of lines) {
    if (line.startsWith(MARKER)) {
      try {
        results = JSON.parse(line.slice(MARKER.length));
      } catch {
        results = null;
      }
    } else {
      logLines.push(line);
    }
  }
  return { results, logs: logLines.join("\n").trim() };
}
