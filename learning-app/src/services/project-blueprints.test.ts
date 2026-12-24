import { createHash } from "node:crypto";
import { readFileSync, existsSync } from "node:fs";
import { expect, it } from "vitest";
import mermaid from "mermaid";
import { blueprintFor } from "./project-blueprints";
import type { Catalog } from "../types";

const blueprint = blueprintFor("01-customer-support-chatbot")!;
const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;

it("kế hoạch trên app được dựng từ đúng bản tài liệu đang lưu, không giữ snapshot cũ", () => {
  const source = readFileSync("../" + blueprint.sourcePath, "utf8");
  expect(blueprint.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(blueprint.revision).toBe(
    Number(source.match(/Bản chỉnh sau review:\s*(\d+)/)![1]),
  );
  expect(source).toContain(blueprint.currentStatus);
  expect(blueprint.phases.map((phase) => phase.id)).toEqual([
    "M0",
    "M1",
    "M2",
    "M3",
    "M4",
    "M5",
    "M6",
    "M7",
  ]);
  for (const phase of blueprint.phases) {
    expect(phase.tasks.length).toBeGreaterThan(0);
    expect(phase.acceptance.length).toBeGreaterThan(0);
    expect(source.replace(/[`*]/g, "")).toContain(phase.tasks[0]!);
  }
  expect(blueprint.journey).toHaveLength(8);
  expect(blueprint.scope).toHaveLength(11);
  expect(blueprint.deliveries).toHaveLength(2);
  const m0Source = source.split("### M0")[1]!.split("### M1")[0]!;
  expect(blueprint.phases[0]!.status).toBe(
    m0Source.match(/\*\*Trạng thái:\*\*\s*(\w+)/)![1],
  );
  expect(blueprint.phases[0]!.reportPath).toBe(
    "projects/01-customer-support-chatbot/docs/M0_REPORT.md",
  );
  expect(
    catalog.documents.some(
      (document) => document.path === blueprint.phases[0]!.reportPath,
    ),
  ).toBe(true);
  const m1 = blueprint.phases.find((phase) => phase.id === "M1")!;
  expect(m1.status).toBe("completed");
  expect(m1.reportPath).toBe(
    "projects/01-customer-support-chatbot/docs/M1_REPORT.md",
  );
  expect(
    catalog.documents.some((document) => document.path === m1.reportPath),
  ).toBe(true);
  const m5 = blueprint.phases.find((phase) => phase.id === "M5")!;
  expect(m5.status).toBe("completed");
  expect(m5.reportPath).toBe(
    "projects/01-customer-support-chatbot/docs/M5_REPORT.md",
  );
  expect(
    catalog.documents.some((document) => document.path === m5.reportPath),
  ).toBe(true);
  expect(blueprint.phases.find((phase) => phase.id === "M6")!.status).toBe(
    "planned",
  );
  expect(blueprint.phases.find((phase) => phase.id === "M7")!.status).toBe(
    "planned",
  );
  expect(
    catalog.documents.some(
      (document) => document.path === blueprint.sourcePath,
    ),
  ).toBe(true);
});

it("đường dẫn code có thể mở chỉ trỏ tới file tồn tại trong đúng repo; lớp đích chưa tạo được nhận diện", () => {
  const documents = new Map(
    catalog.documents.map((document) => [document.path, document]),
  );
  expect(new Set(blueprint.layers.map((layer) => layer.id)).size).toBe(
    blueprint.layers.length,
  );
  for (const layer of blueprint.layers) {
    expect(layer.role.length).toBeGreaterThan(0);
    expect(layer.boundary.length).toBeGreaterThan(0);
    for (const file of layer.files) {
      expect(file.path).toMatch(/^projects\/01-customer-support-chatbot\//);
      expect(file.available, file.path).toBe(existsSync("../" + file.path));
      if (file.available)
        expect(documents.get(file.path)?.kind, file.path).toBe("code");
    }
  }
  const orchestrator = blueprint.layers.find(
    (layer) => layer.id === "orchestrator",
  )!;
  expect(orchestrator.files.some((file) => file.available)).toBe(true);
  expect(
    orchestrator.files.some(
      (file) => file.available && file.path.endsWith("bounded_chat.py"),
    ),
  ).toBe(true);
  const reply = blueprint.layers.find((layer) => layer.id === "reply")!;
  expect(
    reply.files.some(
      (file) => file.available && file.path.endsWith("reply_validator.py"),
    ),
  ).toBe(true);
  expect(
    blueprintFor("02-document-rag")?.architecture?.groups.length,
  ).toBeGreaterThan(0);
  const architecture = blueprint.architecture!;
  for (const folder of architecture.folders) {
    for (const entry of folder.entries)
      expect(documents.get(entry.examplePath)?.kind).toBe("code");
  }
  for (const unit of architecture.groups.flatMap((group) => group.units)) {
    expect(documents.get(unit.file)?.kind).toBe("code");
    expect(unit.responsibility.length).toBeGreaterThan(0);
    expect(unit.dependsOn.length).toBeGreaterThan(0);
    const code = readFileSync("../" + unit.file, "utf8");
    if (unit.kind !== "Module hàm")
      expect(code).toMatch(new RegExp(`(?:class|def) ${unit.name}\\b`));
  }
});

it("sơ đồ kiến trúc hiện tại trên app khớp tài liệu và render được Mermaid", async () => {
  const source = readFileSync("../" + blueprint.sourcePath, "utf8");
  const diagram = source.match(/```mermaid\n([\s\S]*?)\n```/)![1]!.trim();
  expect(blueprint.diagram.source).toBe(diagram);
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    flowchart: { htmlLabels: false },
  });
  expect(await mermaid.parse(diagram)).toBeTruthy();
  expect(
    await mermaid.parse(blueprint.architecture!.diagram.source),
  ).toBeTruthy();
});

it("repo 02 mô tả đúng kiến trúc dùng thật và giữ M6 chưa hoàn tất", async () => {
  const rag = blueprintFor("02-document-rag")!;
  const source = readFileSync("../" + rag.sourcePath, "utf8");
  expect(rag.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(rag.revision).toBe(5);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = rag.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(rag.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = rag.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "LibraryService",
      "IndexingService",
      "AnswerService",
      "CloudflareEmbedder",
      "CloudflareGenerator",
      "CloudflareClient",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(rag.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(rag.architecture!.diagram.source)).toBeTruthy();
});

it("repo 03 mô tả đúng kiến trúc IDP dùng thật và giữ M6 chưa hoàn tất", async () => {
  const intake = blueprintFor("03-document-extraction")!;
  const source = readFileSync("../" + intake.sourcePath, "utf8");
  expect(intake.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(intake.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = intake.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(intake.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = intake.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "DocumentService",
      "ParsingService",
      "extract_document",
      "CloudflareExtractor",
      "validate_fields",
      "DocumentRepository",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(intake.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(intake.architecture!.diagram.source)).toBeTruthy();
});

it("repo 04 mô tả đúng kiến trúc Moderation dùng thật và giữ M6 chưa hoàn tất", async () => {
  const lens = blueprintFor("04-image-classification-moderation")!;
  const source = readFileSync("../" + lens.sourcePath, "utf8");
  expect(lens.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(lens.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = lens.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(lens.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = lens.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "ImageService",
      "AnalysisService",
      "detect_qr_codes",
      "compute_dhash",
      "CloudflareVisionClient",
      "evaluate",
      "ImageRepository",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(lens.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(lens.architecture!.diagram.source)).toBeTruthy();
});

it("repo 05 mô tả đúng kiến trúc Search Workstation dùng thật và giữ M6 chưa hoàn tất", async () => {
  const search = blueprintFor("05-semantic-search")!;
  const source = readFileSync("../" + search.sourcePath, "utf8");
  expect(search.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(search.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = search.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(search.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = search.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "LocalEncoder",
      "QueryTranslator",
      "rank_hybrid",
      "SearchService",
      "CatalogRepository",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(search.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(search.architecture!.diagram.source)).toBeTruthy();
});

it("repo 06 mô tả đúng kiến trúc Recommender System 2 tầng và giữ M6 chưa hoàn tất", async () => {
  const recsys = blueprintFor("06-recommendation-system")!;
  const source = readFileSync("../" + recsys.sourcePath, "utf8");
  expect(recsys.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(recsys.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = recsys.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(recsys.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = recsys.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "fit_model",
      "recommend",
      "similar_items",
      "RecommendationService",
      "ProfileRepository",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(recsys.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(recsys.architecture!.diagram.source)).toBeTruthy();
});

it("repo 07 mô tả đúng kiến trúc Call QA & Sentiment và giữ M6 chưa hoàn tất", async () => {
  const callQa = blueprintFor("07-call-processing")!;
  const source = readFileSync("../" + callQa.sourcePath, "utf8");
  expect(callQa.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(callQa.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = callQa.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(callQa.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = callQa.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "transcribe_cloudflare",
      "summarize_cloudflare",
      "validate_report",
      "redact_pii",
      "CallService",
      "CallRepository",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(callQa.diagram.source)).toBeTruthy();
  expect(await mermaid.parse(callQa.architecture!.diagram.source)).toBeTruthy();
});

it("repo 08 mô tả đúng kiến trúc CSV/Excel Reporting và giữ M6 chưa hoàn tất", async () => {
  const reports = blueprintFor("08-csv-reporting")!;
  const source = readFileSync("../" + reports.sourcePath, "utf8");
  expect(reports.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(reports.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = reports.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(reports.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = reports.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "ParseXLSX",
      "Combine",
      "NormalizeNFC",
      "Analyze",
      "roundSharesTo100",
      "renderDocxReport",
      "EnrichColumn",
      "ClassifyTexts",
      "PlanQuery",
      "WriteBrief",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`func (?:\\([^)]+\\) )?${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(reports.diagram.source)).toBeTruthy();
  expect(
    await mermaid.parse(reports.architecture!.diagram.source),
  ).toBeTruthy();
});

it("repo 09 mô tả đúng kiến trúc AIOps Forecasting, Anomaly & PSI Drift và giữ M6 chưa hoàn tất", async () => {
  const signals = blueprintFor("09-prediction-anomaly")!;
  const source = readFileSync("../" + signals.sourcePath, "utf8");
  expect(signals.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(signals.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = signals.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(signals.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = signals.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "WorkspaceService",
      "JobManager",
      "chronological_split",
      "compute_drift_report",
      "SeasonalNaiveRegressor",
      "train",
      "predict_batch",
      "CloudflareOpsAdvisor",
      "Store",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(signals.diagram.source)).toBeTruthy();
  expect(
    await mermaid.parse(signals.architecture!.diagram.source),
  ).toBeTruthy();
});

it("repo 10 mô tả đúng kiến trúc LangGraph + Cloudflare AI Tool-Calling Agent và giữ M6 chưa hoàn tất", async () => {
  const agent = blueprintFor("10-task-agent")!;
  const source = readFileSync("../" + agent.sourcePath, "utf8");
  expect(agent.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(agent.revision).toBe(2);
  for (const id of ["M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = agent.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(agent.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = agent.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "WorkspaceService",
      "JobManager",
      "TicketGraph",
      "CloudflarePlanner",
      "DemoPlanner",
      "detect_injection_signals",
      "prepare_proposal",
      "Store",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(agent.diagram.source)).toBeTruthy();
  expect(
    await mermaid.parse(agent.architecture!.diagram.source),
  ).toBeTruthy();
});

it("repo 11 mô tả đúng kiến trúc Mây Voice (LiveKit WebRTC + Silero VAD + Llama 3.3 70B) và giữ M6 chưa hoàn tất", async () => {
  const voice = blueprintFor("11-voice-agent")!;
  const source = readFileSync("../" + voice.sourcePath, "utf8");
  expect(voice.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(voice.revision).toBe(2);
  for (const id of ["M0", "M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = voice.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    if (phase.reportPath) expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(voice.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = voice.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "LiveKitCallManager",
      "LiveKitVoiceSession",
      "VoiceService",
      "SpeechProvider",
      "clean_for_speech",
      "VoiceAgentBrain",
      "verify_response_grounding",
      "normalize_spoken_transcript",
      "detect_injection_signals",
      "Store",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(voice.diagram.source)).toBeTruthy();
  expect(
    await mermaid.parse(voice.architecture!.diagram.source),
  ).toBeTruthy();
});

it("repo 12 mô tả đúng kiến trúc Mây Vision 5 chế độ (YOLO11s/Pose + Homography km/h + Face ONNX + FFmpeg H.264) và giữ M6 chưa hoàn tất", async () => {
  const vision = blueprintFor("12-video-analytics")!;
  const source = readFileSync("../" + vision.sourcePath, "utf8");
  expect(vision.sourceHash).toBe(
    createHash("sha256").update(source).digest("hex"),
  );
  expect(vision.revision).toBe(2);
  for (const id of ["M0", "M1", "M2", "M3", "M4", "M5", "M7"]) {
    const phase = vision.phases.find((item) => item.id === id)!;
    expect(phase.status).toBe("completed");
    if (phase.reportPath) expect(existsSync("../" + phase.reportPath)).toBe(true);
  }
  expect(vision.phases.find((item) => item.id === "M6")!.status).toBe(
    "in_progress",
  );
  const units = vision.architecture!.groups.flatMap((group) => group.units);
  expect(units.map((unit) => unit.name)).toEqual(
    expect.arrayContaining([
      "create_app",
      "WorkspaceService",
      "JobManager",
      "VideoAnalysisPipeline",
      "YoloByteTrackProvider",
      "VelocityHybridMatcher",
      "FaceAnalyticsSession",
      "MotionCentroidTracker",
      "ShiftNarrator",
      "RuleEvaluationEngine",
      "HomographyCalibrator",
      "analyze_pose_posture",
      "point_in_polygon",
      "detect_line_crossing",
      "Store",
    ]),
  );
  for (const unit of units) {
    expect(existsSync("../" + unit.file), unit.file).toBe(true);
    expect(readFileSync("../" + unit.file, "utf8")).toMatch(
      new RegExp(`(?:class|def) ${unit.name}\\b`),
    );
  }
  expect(await mermaid.parse(vision.diagram.source)).toBeTruthy();
  expect(
    await mermaid.parse(vision.architecture!.diagram.source),
  ).toBeTruthy();
});
