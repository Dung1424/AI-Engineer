/** Đọc nội dung gốc theo allowlist, tạo bản web; không sửa bài học hoặc đọc dữ liệu runtime. */
import {
  readdir,
  readFile,
  mkdir,
  copyFile,
  writeFile,
  rm,
} from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildProjectBlueprints } from "./build-project-blueprints.mjs";

export const appRoot = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
);
export const repositoryRoot = path.dirname(appRoot);
export const stageDefinitions = [
  {
    id: "01-python-and-data",
    number: 1,
    title: "Python & dữ liệu",
    shortTitle: "Python & dữ liệu",
    eyebrow: "BẮT ĐẦU TỪ NỀN TẢNG",
    description:
      "Viết chương trình đầu tiên, xử lý dữ liệu và xây một API hoàn chỉnh.",
    icon: "Code2",
    color: "blue",
    duration: "4–6 tuần",
    outcome: "Tự xây pipeline CSV và ứng dụng CRUD có giao diện.",
    tags: ["Python", "NumPy", "pandas"],
  },
  {
    id: "02-math-for-ai",
    number: 2,
    title: "Toán cho AI",
    shortTitle: "Toán cho AI",
    eyebrow: "HIỂU ĐƯỢC BẢN CHẤT",
    description:
      "Từ tỷ lệ, vector đến xác suất và gradient. Đi từng phép tính nhỏ.",
    icon: "Sigma",
    color: "violet",
    duration: "6 tuần trở lên",
    outcome: "Giải thích phép tính và tự viết vòng học tuyến tính bằng NumPy.",
    tags: ["Đại số", "Xác suất", "Gradient"],
  },
  {
    id: "03-machine-learning",
    number: 3,
    title: "Machine Learning",
    shortTitle: "Machine Learning",
    eyebrow: "HỌC TỪ DỮ LIỆU",
    description:
      "Đặt bài toán, chọn model, kiểm chứng và đưa dự đoán vào ứng dụng.",
    icon: "ChartNoAxesCombined",
    color: "teal",
    duration: "6 tuần tham khảo",
    outcome: "Xây pipeline train, đánh giá và phục vụ một model qua API.",
    tags: ["scikit-learn", "Đánh giá", "Pipeline"],
  },
  {
    id: "04-deep-learning",
    number: 4,
    title: "Deep Learning",
    shortTitle: "Deep Learning",
    eyebrow: "ĐI VÀO MẠNG NEURAL",
    description:
      "Hiểu tensor, autograd, vòng train và làm việc với dữ liệu hình ảnh.",
    icon: "BrainCircuit",
    color: "orange",
    duration: "6 tuần tham khảo",
    outcome: "Train, lưu/nạp và phục vụ model ảnh bằng PyTorch.",
    tags: ["PyTorch", "CNN", "Transfer learning"],
  },
  {
    id: "05-llm-and-rag",
    number: 5,
    title: "LLM & RAG",
    shortTitle: "LLM & RAG",
    eyebrow: "KẾT NỐI MODEL VỚI TRI THỨC",
    description:
      "Từ token và attention tới tìm kiếm, context và câu trả lời có nguồn.",
    icon: "Sparkles",
    color: "indigo",
    duration: "6 tuần tham khảo",
    outcome: "Tự xây và đánh giá luồng hỏi đáp tài liệu có nguồn đối chiếu.",
    tags: ["Transformer", "Embedding", "RAG"],
  },
  {
    id: "06-tools-and-workflows",
    number: 6,
    title: "Tools & Workflows",
    shortTitle: "Tools & Workflows",
    eyebrow: "TỪ CÂU TRẢ LỜI TỚI HÀNH ĐỘNG",
    description:
      "Thiết kế tool, điều phối công việc, xử lý lỗi và giới hạn agent.",
    icon: "Workflow",
    color: "rose",
    duration: "4 tuần tham khảo",
    outcome: "Xây workflow báo cáo có state, retry và kiểm soát hành động.",
    tags: ["Tool calling", "Workflow", "Agent"],
  },
  {
    id: "07-deployment-and-mlops",
    number: 7,
    title: "Triển khai & MLOps",
    shortTitle: "Triển khai & MLOps",
    eyebrow: "ĐƯA AI RA PRODUCTION",
    description:
      "Docker, CI/CD, GPU/Quantization/vLLM, LLMOps (Routing, Cache, Guardrails), Canary Rollout và AI System Design.",
    icon: "Rocket",
    color: "emerald",
    duration: "5 tuần tham khảo",
    outcome:
      "Đóng gói, tối ưu GPU/vLLM, kiểm thử tự động, phát hành an toàn và thiết kế hệ thống AI cấp production.",
    tags: ["Docker", "vLLM & GPU", "LLMOps", "System Design"],
  },
];
export const contentRoots = [
  ...stageDefinitions.map((stage) => stage.id),
  "projects",
  "docs",
];
const excluded = new Set([
  "node_modules",
  ".venv",
  "venv",
  "runtime",
  "outputs",
  "dist",
  ".npm-cache",
  ".matplotlib-cache",
  ".torch-cache",
  "__pycache__",
  ".git",
  ".codebase-memory",
  "checkpoints",
  "models",
]);
const allowed = new Set([
  ".md",
  ".go",
  ".mod",
  ".sum",
  ".sql",
  ".py",
  ".csv",
  ".json",
  ".svg",
  ".png",
  ".jpg",
  ".jpeg",
  ".webp",
  ".txt",
  ".toml",
  ".ini",
  ".yaml",
  ".yml",
  ".js",
  ".ts",
  ".vue",
  ".css",
  ".html",
  ".docx",
]);
const binaries = new Set([".png", ".jpg", ".jpeg", ".webp", ".svg", ".docx"]);
const clean = (text) =>
  text
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/[`*#_]/g, "")
    .replace(/\s+/g, " ")
    .trim();
const titleFrom = (text, fallback) =>
  clean(text.match(/^#\s+(.+)$/m)?.[1] ?? fallback);
const stripNumber = (title) =>
  title.replace(/^(?:Bài|Phần|Chặng)\s+\d+(?:\.\d+)?\s*[—–:-]?\s*/i, "").trim();
async function walk(directory) {
  const results = [];
  for (const entry of (await readdir(directory, { withFileTypes: true })).sort(
    (a, b) => a.name.localeCompare(b.name, "en"),
  )) {
    if (entry.name.startsWith(".") || excluded.has(entry.name)) continue;
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) results.push(...(await walk(full)));
    else if (entry.isFile() && allowed.has(path.extname(entry.name)))
      results.push(full);
  }
  return results;
}

export async function buildContent() {
  const output = path.join(appRoot, "public/content");
  await rm(output, { recursive: true, force: true });
  await mkdir(output, { recursive: true });
  const sources = [path.join(repositoryRoot, "README.md")];
  try {
    await readFile(path.join(appRoot, "README.md"));
    sources.push(path.join(appRoot, "README.md"));
  } catch {
    /* Hướng dẫn của ứng dụng có thể chưa tồn tại khi dựng lần đầu. */
  }
  for (const directory of contentRoots)
    sources.push(...(await walk(path.join(repositoryRoot, directory))));
  const documents = [],
    search = [];
  for (const full of sources) {
    const relative = path
      .relative(repositoryRoot, full)
      .split(path.sep)
      .join("/");
    const extension = path.extname(full).toLowerCase();
    const courseId =
      stageDefinitions.find((stage) => relative.startsWith(stage.id + "/"))
        ?.id ?? null;
    const parts = relative.split("/");
    const moduleId =
      courseId && /^\d{2}-/.test(parts[1] ?? "") ? parts[1] : null;
    const binary = binaries.has(extension);
    const text = binary ? "" : await readFile(full, "utf8");
    const markdown = extension === ".md";
    const primary =
      !!courseId &&
      !!moduleId &&
      !moduleId.startsWith("00-") &&
      (courseId.startsWith("01-")
        ? parts.length === 3 && parts[2] === "README.md"
        : parts.length === 4 &&
          parts[2] === "lessons" &&
          /^\d{2}-/.test(parts[3]));
    const rawTitle = titleFrom(text, path.basename(relative));
    const title = markdown ? stripNumber(rawTitle) : path.basename(relative);
    const excerpt = markdown
      ? clean(
          text
            .split("\n")
            .filter(
              (line) =>
                line.trim() &&
                !line.startsWith("#") &&
                !line.startsWith("|") &&
                !line.startsWith("```"),
            )
            .slice(0, 3)
            .join(" "),
        ).slice(0, 200)
      : "";
    const document = {
      path: relative,
      title,
      rawTitle,
      excerpt,
      courseId,
      moduleId,
      primary,
      kind: markdown
        ? "markdown"
        : binary
          ? extension === ".docx"
            ? "download"
            : "image"
          : "code",
      extension,
      readingMinutes: Math.max(2, Math.ceil(text.split(/\s+/).length / 190)),
      lessonNumber: primary
        ? (rawTitle.match(/Bài\s+(\d+(?:\.\d+)?)/i)?.[1] ??
          moduleId.slice(0, 2))
        : null,
      bytes: (await readFile(full)).byteLength,
    };
    documents.push(document);
    if (markdown)
      search.push({ path: relative, title, courseId, text: clean(text) });
    const destination = path.join(output, "files", relative);
    await mkdir(path.dirname(destination), { recursive: true });
    await copyFile(full, destination);
  }
  documents.sort((a, b) => a.path.localeCompare(b.path, "en"));
  const courses = stageDefinitions.map((stage) => {
    const stageDocuments = documents.filter(
      (document) => document.courseId === stage.id,
    );
    const modules = [
      ...new Set(
        stageDocuments.map((document) => document.moduleId).filter(Boolean),
      ),
    ]
      .sort()
      .map((id) => ({
        id,
        title:
          stageDocuments.find(
            (document) => document.path === `${stage.id}/${id}/README.md`,
          )?.title ?? id,
        introPath: `${stage.id}/${id}/README.md`,
        lessons: stageDocuments
          .filter((document) => document.moduleId === id && document.primary)
          .map((document) => document.path),
        practice: stageDocuments
          .filter(
            (document) =>
              document.moduleId === id &&
              document.kind === "code" &&
              document.extension === ".py" &&
              document.path.split("/").length === 3,
          )
          .map((document) => document.path),
      }));
    return {
      ...stage,
      introPath: `${stage.id}/README.md`,
      modules,
      lessonPaths: modules.flatMap((module) => module.lessons),
      resources: stageDocuments
        .filter(
          (document) =>
            !document.primary &&
            document.kind === "markdown" &&
            !document.moduleId,
        )
        .map((document) => document.path),
      setupPath:
        stageDocuments.find(
          (document) => document.path === `${stage.id}/00-setup/README.md`,
        )?.path ?? null,
    };
  });
  const catalog = {
    version: 1,
    courses,
    documents,
    projects: [
      {
        id: "01-customer-support-chatbot",
        title: "Chatbot chăm sóc khách hàng",
        icon: "MessagesSquare",
        color: "blue",
        tags: ["FastAPI", "Vue 3", "Cloudflare Workers AI"],
        introPath: "projects/01-customer-support-chatbot/README.md",
        architecturePath:
          "projects/01-customer-support-chatbot/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5174/",
      },
      {
        id: "02-document-rag",
        title: "Hỏi đáp tài liệu có nguồn",
        icon: "Files",
        color: "violet",
        tags: ["RAG", "Hybrid + Rerank", "Vue 3"],
        introPath: "projects/02-document-rag/README.md",
        architecturePath: "projects/02-document-rag/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5175/",
      },
      {
        id: "03-document-extraction",
        title: "Đọc hóa đơn và hợp đồng",
        icon: "Files",
        color: "teal",
        tags: ["IDP", "Hybrid AI + OCR", "RBAC"],
        introPath: "projects/03-document-extraction/README.md",
        architecturePath:
          "projects/03-document-extraction/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5177/",
      },
      {
        id: "04-image-classification-moderation",
        title: "Phân loại và duyệt ảnh",
        icon: "BrainCircuit",
        color: "orange",
        tags: ["PyTorch + dHash", "Moderation", "RBAC"],
        introPath: "projects/04-image-classification-moderation/README.md",
        architecturePath:
          "projects/04-image-classification-moderation/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5178/",
      },
      {
        id: "05-semantic-search",
        title: "Tìm kiếm văn bản và ảnh",
        icon: "Search",
        color: "violet",
        tags: ["Embeddings", "OpenCLIP", "Vue 3"],
        introPath: "projects/05-semantic-search/README.md",
        architecturePath: "projects/05-semantic-search/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5179/",
      },
      {
        id: "06-recommendation-system",
        title: "Hệ thống gợi ý có giải thích",
        icon: "Sparkles",
        color: "teal",
        tags: ["Recommender", "scikit-learn", "Vue 3"],
        introPath: "projects/06-recommendation-system/README.md",
        architecturePath:
          "projects/06-recommendation-system/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5180/",
      },
      {
        id: "07-call-processing",
        title: "Xử lý cuộc gọi & QA tổng đài",
        icon: "Headphones",
        color: "blue",
        tags: ["Whisper v3", "Call QA", "Sentiment"],
        introPath: "projects/07-call-processing/README.md",
        architecturePath: "projects/07-call-processing/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5181/",
      },
      {
        id: "08-csv-reporting",
        title: "Phân tích CSV/Excel & Báo cáo tự động",
        icon: "ChartNoAxesCombined",
        color: "teal",
        tags: ["Go", "CSV & Excel", "Cloudflare AI"],
        introPath: "projects/08-csv-reporting/README.md",
        architecturePath: "projects/08-csv-reporting/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5182/",
      },
      {
        id: "09-prediction-anomaly",
        title: "Dự báo tải, Bất thường & Data Drift",
        icon: "ChartNoAxesCombined",
        color: "violet",
        tags: ["scikit-learn", "PSI Drift", "AIOps"],
        introPath: "projects/09-prediction-anomaly/README.md",
        architecturePath: "projects/09-prediction-anomaly/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5183/",
      },
      {
        id: "10-task-agent",
        title: "AI Agent điều phối công việc có duyệt",
        icon: "Workflow",
        color: "teal",
        tags: ["LangGraph", "Cloudflare AI", "Human-in-the-Loop"],
        introPath: "projects/10-task-agent/README.md",
        architecturePath: "projects/10-task-agent/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5184/",
      },
      {
        id: "11-voice-agent",
        title: "Tổng đài AI đàm thoại 2 chiều thời gian thực",
        icon: "Headphones",
        color: "rose",
        tags: ["LiveKit WebRTC", "Silero VAD", "Llama 3.3 70B"],
        introPath: "projects/11-voice-agent/README.md",
        architecturePath: "projects/11-voice-agent/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5185/",
      },
      {
        id: "12-video-analytics",
        title: "Phân tích Video & Giám sát Khu vực AI",
        icon: "BrainCircuit",
        color: "orange",
        tags: ["YOLO11s / Pose", "Homography km/h", "Face ONNX"],
        introPath: "projects/12-video-analytics/README.md",
        architecturePath: "projects/12-video-analytics/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5186/",
      },
      {
        id: "13-code-reviewer",
        title: "AI Code Reviewer, Security & OSV CVE Auditor",
        icon: "ShieldCheck",
        color: "indigo",
        tags: ["33+ Tech · OSV CVE", "Qwen2.5-Coder 32B", "MCP Server"],
        introPath: "projects/13-code-reviewer/README.md",
        architecturePath: "projects/13-code-reviewer/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5187/",
      },
      {
        id: "14-multi-agent-research",
        title: "Nghiên cứu Sâu Đa Tác Nhân (Anthropic Orchestrator–Worker)",
        icon: "Workflow",
        color: "blue",
        tags: ["Orchestrator–Worker", "HITL + Nén ngữ cảnh", "Model Routing 70B/8B"],
        introPath: "projects/14-multi-agent-research/README.md",
        architecturePath: "projects/14-multi-agent-research/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5189/",
      },
      {
        id: "15-browser-agent",
        title: "AI Tự động hóa Trình duyệt Chrome / Cốc Cốc (Mây Pilot)",
        icon: "Workflow",
        color: "teal",
        tags: ["Playwright Chrome/Cốc Cốc", "Set-of-Mark [1..N]", "HITL Safety Gate"],
        introPath: "projects/15-browser-agent/README.md",
        architecturePath: "projects/15-browser-agent/docs/ARCHITECTURE.md",
        demoUrl: "http://127.0.0.1:5190/",
      },
    ],
    stats: {
      lessons: courses.reduce(
        (sum, course) => sum + course.lessonPaths.length,
        0,
      ),
      markdown: documents.filter((document) => document.kind === "markdown")
        .length,
      files: documents.length,
    },
  };
  // Mục đích ở danh sách và trang chi tiết dùng chung một nguồn nội dung.
  const projectGuides = JSON.parse(
    await readFile(path.join(appRoot, "src/data/project-guides.json"), "utf8"),
  );
  catalog.projects = catalog.projects.map((project) => {
    const guide = projectGuides.find((item) => item.id === project.id);
    if (!guide?.purpose)
      throw new Error(`Chưa có mục đích cho repo ${project.id}.`);
    return { ...project, description: guide.purpose };
  });
  await buildProjectBlueprints({ appRoot, repositoryRoot, documents });
  const flashcards = await buildFlashcards({
    repositoryRoot,
    courses,
    documents,
  });
  await writeFile(path.join(output, "catalog.json"), JSON.stringify(catalog));
  await writeFile(path.join(output, "search.json"), JSON.stringify(search));
  await writeFile(
    path.join(output, "flashcards.json"),
    JSON.stringify(flashcards),
  );
  console.log(
    `Đã lập mục lục: ${courses.length} chặng · ${catalog.stats.lessons} bài chính · ${catalog.stats.markdown} tài liệu Markdown · ${documents.length} file · ${flashcards.length} flashcard.`,
  );
  return catalog;
}

async function buildFlashcards({ repositoryRoot, courses, documents }) {
  const cards = [];
  const stageAnswers = new Map();
  for (const course of courses) {
    const answerFile = path.join(repositoryRoot, course.id, "WORKBOOK_ANSWERS.md");
    try {
      const content = await readFile(answerFile, "utf8");
      const map = new Map();
      const lines = content.split("\n");
      for (const line of lines) {
        const match = line.match(/^\*\*(\d+\.\d+[A-Z])\.\*\*\s+(.+)$/);
        if (match) map.set(match[1], clean(match[2]));
      }
      stageAnswers.set(course.id, map);
    } catch {
      /* Chặng không có WORKBOOK_ANSWERS.md riêng thì dùng đáp án ngắn ngay trong bài. */
    }
  }

  for (const course of courses) {
    const fallbackAnswers = stageAnswers.get(course.id) ?? new Map();
    for (const lessonPath of course.lessonPaths) {
      const doc = documents.find((item) => item.path === lessonPath);
      if (!doc) continue;
      let text = "";
      try {
        text = await readFile(path.join(repositoryRoot, lessonPath), "utf8");
      } catch {
        continue;
      }
      const inlineAnswers = new Map();
      for (const match of text.matchAll(/^-\s+\*\*(\d+\.\d+[A-Z]):\*\*\s+(.+)$/gm)) {
        inlineAnswers.set(match[1], clean(match[2]));
      }
      for (const match of text.matchAll(/^\*\*(\d+\.\d+[A-Z])\.\*\*\s+(.+)$/gm)) {
        const code = match[1];
        const question = clean(match[2]);
        const answer = inlineAnswers.get(code) ?? fallbackAnswers.get(code);
        if (!question || !answer) continue;
        cards.push({
          id: `${course.id}:${code}`,
          kind: "exercise",
          code,
          courseId: course.id,
          groupLabel: `Chặng ${course.number} · ${course.shortTitle}`,
          topic: doc.title,
          question,
          answer,
          sourcePath: lessonPath,
        });
      }
    }
  }

  try {
    const glossaryPath = "docs/GLOSSARY.md";
    const glossary = await readFile(
      path.join(repositoryRoot, glossaryPath),
      "utf8",
    );
    const sections = glossary.split(/^###\s+/m).slice(1);
    let idx = 0;
    for (const section of sections) {
      const [headerLine, ...restLines] = section.split("\n");
      const term = clean(headerLine ?? "");
      if (!term) continue;
      const bodyLines = [];
      for (const line of restLines) {
        if (/^##\s+/.test(line)) break;
        const trimmed = line.trim();
        if (!trimmed || trimmed.startsWith("---")) continue;
        bodyLines.push(clean(trimmed.replace(/^[-*]\s+/, "")));
      }
      const answer = bodyLines.join(" ").trim();
      if (!answer) continue;
      idx++;
      cards.push({
        id: `glossary:${idx}`,
        kind: "glossary",
        code: `T-${String(idx).padStart(2, "0")}`,
        courseId: "glossary",
        groupLabel: "Sổ tay thuật ngữ AI",
        topic: term,
        question: `Giải thích khái niệm: ${term}`,
        answer,
        sourcePath: glossaryPath,
      });
    }
  } catch {
    /* Bỏ qua nếu chưa có docs/GLOSSARY.md */
  }

  return cards;
}
if (
  process.argv[1] &&
  path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)
)
  await buildContent();
