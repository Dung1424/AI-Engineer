// @vitest-environment node
import path from "node:path";
import { existsSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { PROJECT_TARGETS, ProjectManager } from "./projects";

describe("Quản lý 14 repo dự án local an toàn theo allowlist", () => {
  it("đủ 14 repo và mọi repo đều có scripts/dev.py", () => {
    const appRoot = path.resolve(".");
    const repoRoot = path.dirname(appRoot);
    expect(PROJECT_TARGETS).toHaveLength(14);
    for (const target of PROJECT_TARGETS) {
      expect(target.ports).toContain(target.port);
      expect(target.ports).not.toContain(5176);
      expect(
        existsSync(path.join(repoRoot, "projects", target.id, "scripts/dev.py")),
        target.id,
      ).toBe(true);
    }
  });

  it("từ chối repo ngoài allowlist khi start hoặc stop", async () => {
    const manager = new ProjectManager(path.resolve("."));
    const startResult = await manager.start("../evil");
    expect(startResult.status).toBe(404);
    expect(startResult.body.ok).toBe(false);

    const stopResult = await manager.stop("99-unknown");
    expect(stopResult.status).toBe(404);
    expect(stopResult.body.ok).toBe(false);
  });
});
