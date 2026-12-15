/** Dựng trang kế hoạch từ tài liệu gốc; ánh xạ code chỉ bổ sung vị trí file. */
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import MarkdownIt from "markdown-it";

const markdown = new MarkdownIt();
const plain = (value) =>
  markdown
    .parseInline(value, {})[0]
    ?.children?.filter(
      (token) => token.type === "text" || token.type === "code_inline",
    )
    .map((token) => token.content)
    .join("") ?? "";

function section(tokens, title, level) {
  const start = tokens.findIndex(
    (token, index) =>
      token.type === "heading_open" &&
      token.tag === `h${level}` &&
      tokens[index + 1]?.content === title,
  );
  if (start < 0) throw new Error(`Thiếu mục kế hoạch: ${title}`);
  const end = tokens.findIndex(
    (token, index) =>
      index > start &&
      token.type === "heading_open" &&
      Number(token.tag.slice(1)) <= level,
  );
  return tokens.slice(start + 3, end < 0 ? undefined : end);
}
function table(tokens) {
  const rows = [];
  let row = [];
  let inside = false;
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index];
    if (token.type === "table_open") inside = true;
    if (!inside) continue;
    if (token.type === "table_close") break;
    if (token.type === "tr_open") row = [];
    if (token.type === "inline") row.push(plain(token.content));
    if (token.type === "tr_close") rows.push(row);
  }
  return rows.slice(1);
}
function items(tokens) {
  const result = [];
  let depth = 0;
  for (const token of tokens) {
    if (token.type === "list_item_open") depth++;
    if (token.type === "inline" && depth === 1)
      result.push(plain(token.content));
    if (token.type === "list_item_close") depth--;
  }
  return result;
}

export function parseProjectPlan(source) {
  const tokens = markdown.parse(source, {});
  const revision = Number(source.match(/Bản chỉnh sau review:\s*(\d+)/)?.[1]);
  if (!revision) throw new Error("Kế hoạch chưa ghi phiên bản sau review.");
  const phases = tokens.flatMap((token, index) => {
    if (token.type !== "heading_open" || token.tag !== "h3") return [];
    const title = tokens[index + 1]?.content ?? "";
    const match = title.match(/^(M\d) — (.+)$/);
    if (!match) return [];
    const body = section(tokens, title, 3);
    const acceptance = body.find(
      (item) =>
        item.type === "inline" && item.content.startsWith("**Qua mốc:**"),
    )?.content;
    if (!acceptance) throw new Error(`Thiếu điều kiện hoàn thành ${match[1]}`);
    const progress = body.find(
      (item) =>
        item.type === "inline" && item.content.startsWith("**Trạng thái:**"),
    )?.content;
    const status =
      progress?.match(/^\*\*Trạng thái:\*\*\s*(\w+)/)?.[1] ?? "planned";
    if (!["planned", "in_progress", "blocked", "completed"].includes(status))
      throw new Error(`Trạng thái không hợp lệ cho ${match[1]}`);
    const report = body
      .find(
        (item) =>
          item.type === "inline" &&
          item.content.startsWith("Báo cáo triển khai:"),
      )
      ?.children?.find((item) => item.type === "link_open")
      ?.attrGet("href");
    return [
      {
        id: match[1],
        title: match[2],
        status,
        statusNote: progress
          ? plain(
              progress.replace(/^\*\*Trạng thái:\*\*\s*\w+\s*[—–-]?\s*/, ""),
            )
          : "",
        report: report ?? "",
        tasks: items(body),
        acceptance: plain(
          acceptance
            .replace(/^\*\*Qua mốc:\*\*\s*/, "")
            .split(/Commit(?: dự kiến)?:/)[0]
            .trim(),
        ),
        commit: acceptance.match(/Commit(?: dự kiến)?:\s*`([^`]+)`/)?.[1] ?? "",
      },
    ];
  });
  if (phases.map((item) => item.id).join(",") !== "M0,M1,M2,M3,M4,M5,M6,M7")
    throw new Error("Kế hoạch phải có đủ M0–M7, không trùng mốc.");
  const introduction = section(tokens, "1. Đích đến của bản đầu tiên", 2);
  const architecture = tokens.find(
    (token) => token.type === "fence" && token.info === "mermaid",
  );
  if (!architecture?.content.startsWith("flowchart TD"))
    throw new Error("Thiếu sơ đồ kiến trúc dự án.");
  return {
    revision,
    currentStatus: source.match(/Trạng thái:\s*\*\*(.+?)\*\*/)?.[1] ?? "",
    goal: plain(
      introduction.find((token) => token.type === "inline")?.content ?? "",
    ),
    scope: table(section(tokens, "Giới hạn phạm vi", 3)).map(
      ([included, later]) => ({ included, later }),
    ),
    deliveries: table(
      section(
        tokens,
        "Hai điểm dừng để tránh làm quá nhiều trước khi dùng thử",
        3,
      ),
    ).map(([name, required, deferred]) => ({ name, required, deferred })),
    journey: items(section(tokens, "Một hành trình để nghiệm thu", 3)),
    phases,
    responsibilities: table(
      section(tokens, "Trách nhiệm và quy tắc phụ thuộc", 3),
    ),
    diagram: {
      title: "Kiến trúc hiện tại của Mây Support",
      description:
        "Mũi tên từ A đến B nghĩa là A sử dụng B. Sơ đồ thể hiện quan hệ giữa các lớp chính trong backend; bảng bên dưới giải thích trách nhiệm và file của từng thành phần.",
      source: architecture.content.trim(),
    },
  };
}

export async function buildProjectBlueprints({
  appRoot,
  repositoryRoot,
  documents,
}) {
  const mappings = JSON.parse(
    await readFile(
      path.join(appRoot, "src/data/project-code-map.json"),
      "utf8",
    ),
  );
  const known = new Map(documents.map((item) => [item.path, item]));
  const blueprints = {};
  for (const [projectId, mapping] of Object.entries(mappings)) {
    if (!known.has(mapping.sourcePath))
      throw new Error(
        `Tài liệu kế hoạch chưa có trong mục lục: ${mapping.sourcePath}`,
      );
    const source = await readFile(
      path.join(repositoryRoot, mapping.sourcePath),
      "utf8",
    );
    const plan = parseProjectPlan(source);
    if (mapping.diagramTitle) plan.diagram.title = mapping.diagramTitle;
    const layers = mapping.layers.map((layer) => {
      const row = plan.responsibilities.find(([name]) => name === layer.name);
      if (!row) throw new Error(`Lớp không khớp tài liệu: ${layer.name}`);
      return {
        id: layer.id,
        name: row[0],
        role: row[1],
        boundary: row[2],
        phase: layer.phase,
        files: layer.files.map((file) => {
          const filePath = path.posix.normalize(
            `projects/${projectId}/${file.path}`,
          );
          if (
            !filePath.startsWith(`projects/${projectId}/`) ||
            file.path.includes("..")
          )
            throw new Error(`Đường dẫn ngoài repo: ${file.path}`);
          const entry = known.get(filePath);
          if (entry && entry.kind !== "code")
            throw new Error(`File của lớp không phải code: ${filePath}`);
          return {
            path: filePath,
            note: file.note,
            available: entry?.kind === "code",
          };
        }),
      };
    });
    if (
      layers.length !== plan.responsibilities.length ||
      new Set(layers.map((layer) => layer.id)).size !== layers.length ||
      new Set(layers.map((layer) => layer.name)).size !== layers.length
    )
      throw new Error(`Chưa ánh xạ đủ lớp: ${projectId}`);
    const phases = plan.phases.map(({ report, ...phase }) => {
      const reportPath = report
        ? path.posix.normalize(
            path.posix.join(path.posix.dirname(mapping.sourcePath), report),
          )
        : "";
      if (
        reportPath &&
        (!reportPath.startsWith(`projects/${projectId}/`) ||
          known.get(reportPath)?.kind !== "markdown")
      )
        throw new Error(`Báo cáo mốc chưa có trong mục lục: ${reportPath}`);
      return { ...phase, reportPath };
    });
    const resolveCode = (relative) => {
      const filePath = path.posix.normalize(
        `projects/${projectId}/${relative}`,
      );
      if (
        relative.includes("..") ||
        !filePath.startsWith(`projects/${projectId}/`) ||
        known.get(filePath)?.kind !== "code"
      )
        throw new Error(`Code kiến trúc chưa có trong mục lục: ${relative}`);
      return filePath;
    };
    const architecture = mapping.architecture
      ? {
          ...mapping.architecture,
          folders: mapping.architecture.folders.map((group) => ({
            ...group,
            entries: group.entries.map((entry) => ({
              ...entry,
              examplePath: resolveCode(entry.examplePath),
            })),
          })),
          groups: mapping.architecture.groups.map((group) => ({
            ...group,
            units: group.units.map((unit) => ({
              ...unit,
              file: resolveCode(unit.file),
            })),
          })),
        }
      : undefined;
    blueprints[projectId] = {
      projectId,
      sourcePath: mapping.sourcePath,
      sourceHash: createHash("sha256").update(source).digest("hex"),
      ...plan,
      phases,
      responsibilities: undefined,
      layers,
      architecture,
    };
  }
  const directory = path.join(appRoot, "src/generated");
  await mkdir(directory, { recursive: true });
  await writeFile(
    path.join(directory, "project-blueprints.json"),
    JSON.stringify(blueprints, null, 2) + "\n",
  );
  return blueprints;
}
