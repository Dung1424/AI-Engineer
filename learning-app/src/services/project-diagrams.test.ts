import { expect, it } from "vitest";
import mermaid from "mermaid";
import { projectDiagrams } from "./project-diagrams";
import { projectGuides } from "./project-guides";

mermaid.initialize({
  startOnLoad: false,
  securityLevel: "strict",
  flowchart: { htmlLabels: false },
});
it("kiến trúc và các luồng khớp đúng 12 dự án, không dùng chung một sơ đồ mẫu", () => {
  expect(Object.keys(projectDiagrams).sort()).toEqual(
    projectGuides.map((guide) => guide.id).sort(),
  );
  expect(
    new Set(
      Object.values(projectDiagrams).map(
        (diagram) => diagram.architecture.source,
      ),
    ).size,
  ).toBe(12);
  for (const guide of projectGuides)
    expect(projectDiagrams[guide.id]!.flows.map((flow) => flow.title)).toEqual(
      guide.flows.map((flow) => flow.title),
    );
  for (const guide of projectGuides) {
    for (const [index, flow] of projectDiagrams[guide.id]!.flows.entries()) {
      for (const stage of flow.stages ?? []) {
        expect(stage.afterStep).toBeGreaterThanOrEqual(0);
        expect(stage.afterStep).toBeLessThan(guide.flows[index]!.steps.length);
        expect(
          guide.flows[index]!.steps[stage.afterStep]!.narrative?.length,
        ).toBeGreaterThan(0);
      }
    }
  }
});
it.each(Object.entries(projectDiagrams))(
  "%s: Mermaid parse được mọi nhánh kiến trúc và luồng",
  async (_id, diagrams) => {
    for (const diagram of [
      diagrams.architecture,
      ...diagrams.flows,
      ...diagrams.flows.flatMap(
        (flow) => flow.stages?.map((stage) => stage.diagram) ?? [],
      ),
    ]) {
      expect(diagram.source).toMatch(/^flowchart TD/);
      expect(diagram.source).not.toMatch(/<br|click |%%\{/);
      const parsed = await mermaid.parse(diagram.source);
      expect(parsed && parsed.diagramType).toContain("flowchart");
    }
  },
  15_000,
);
