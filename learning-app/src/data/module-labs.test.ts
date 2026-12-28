// @vitest-environment node
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import type { Catalog } from "../types";
import {
  ALL_MODULE_LABS,
  buildChallengeScript,
  getModuleLab,
  parseChallengeOutput,
} from "./module-labs";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;

const venvPython = path.resolve("runtime/python/bin/python");
const pythonBin = existsSync(venvPython) ? venvPython : "python3";

describe("Bộ 106 thử thách thực hành mới cho đủ 7 chặng (53 phần học)", () => {
  it("mọi phần học (không tính 00-setup) của cả 7 chặng đều có ít nhất 2 thử thách rõ ràng", () => {
    const ids = new Set<string>();
    let moduleCount = 0;
    for (const course of catalog.courses) {
      for (const mod of course.modules) {
        if (mod.id.startsWith("00-")) continue;
        moduleCount++;
        const lab = getModuleLab(course.id, mod.id);
        expect(lab, `Thiếu lab cho ${course.id}/${mod.id}`).not.toBeNull();
        expect(lab!.challenges.length, lab!.key).toBeGreaterThanOrEqual(2);
        for (const ch of lab!.challenges) {
          expect(ids.has(ch.id), ch.id).toBe(false);
          ids.add(ch.id);
          expect(ch.examples.length, ch.id).toBeGreaterThanOrEqual(1);
          expect(ch.tests.length, ch.id).toBeGreaterThanOrEqual(1);
          expect(ch.explanation.length, ch.id).toBeGreaterThanOrEqual(1);
        }
      }
    }
    expect(moduleCount).toBe(53);
    expect(ALL_MODULE_LABS.length).toBe(53);
    expect(ids.size).toBe(106);
  });

  it("chạy thật Python kiểm chứng 106/106 đáp án mẫu vượt qua 100% test case", () => {
    const failures: string[] = [];
    for (const lab of ALL_MODULE_LABS) {
      for (const ch of lab.challenges) {
        const script = buildChallengeScript(ch.solutionCode, ch);
        const stdout = execFileSync(pythonBin, ["-c", script], {
          encoding: "utf8",
          timeout: 15_000,
        });
        const parsed = parseChallengeOutput(stdout);
        if (!parsed.results || parsed.results.some((r) => !r.passed)) {
          failures.push(
            `${ch.id}: ${JSON.stringify(parsed.results ?? stdout)}`,
          );
        }
      }
    }
    expect(failures).toEqual([]);
  }, 60_000);
});
