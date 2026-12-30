/** Quản lý kiểm tra trạng thái & bật/dừng nhanh 15 repo dự án local từ learning-app. */
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { createWriteStream, existsSync, mkdirSync } from "node:fs";
import path from "node:path";
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Plugin } from "vite";

export interface ProjectTarget {
  id: string;
  port: number;
  ports: number[];
  url: string;
  command: string;
}

export const PROJECT_TARGETS: ProjectTarget[] = [
  { id: "01-customer-support-chatbot", port: 5174, ports: [8010, 5174] },
  { id: "02-document-rag", port: 5175, ports: [8011, 5175] },
  { id: "03-document-extraction", port: 5177, ports: [8012, 5177] },
  { id: "04-image-classification-moderation", port: 5178, ports: [8013, 5178] },
  { id: "05-semantic-search", port: 5179, ports: [8014, 5179] },
  { id: "06-recommendation-system", port: 5180, ports: [8015, 5180] },
  { id: "07-call-processing", port: 5181, ports: [8016, 5181] },
  { id: "08-csv-reporting", port: 5182, ports: [8017, 5182] },
  { id: "09-prediction-anomaly", port: 5183, ports: [8018, 5183] },
  { id: "10-task-agent", port: 5184, ports: [8019, 5184] },
  { id: "11-voice-agent", port: 5185, ports: [7880, 8020, 5185] },
  { id: "12-video-analytics", port: 5186, ports: [8022, 5186] },
  { id: "13-code-reviewer", port: 5187, ports: [8023, 5187] },
  { id: "14-multi-agent-research", port: 5189, ports: [8024, 5189] },
  { id: "15-browser-agent", port: 5190, ports: [8025, 5190] },
].map((item) => ({
  ...item,
  url: `http://127.0.0.1:${item.port}/`,
  command: `cd projects/${item.id} && python3 scripts/dev.py`,
}));

export const PROJECT_MAP = new Map(
  PROJECT_TARGETS.map((target) => [target.id, target]),
);

interface ManagedProcess {
  child: ChildProcess;
  startedAt: number;
  logPath: string;
}

function isLocalOrigin(request: IncomingMessage) {
  const origin = request.headers.origin;
  if (!origin) return true;
  try {
    const parsed = new URL(origin);
    return (
      parsed.hostname === "127.0.0.1" ||
      parsed.hostname === "localhost" ||
      parsed.hostname === "[::1]"
    );
  } catch {
    return false;
  }
}

function sendJson(response: ServerResponse, status: number, payload: unknown) {
  response.statusCode = status;
  response.setHeader("Content-Type", "application/json; charset=utf-8");
  response.setHeader("Cache-Control", "no-store");
  response.end(JSON.stringify(payload));
}

async function pingUrl(url: string, timeoutMs = 450): Promise<boolean> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    await fetch(url, { method: "GET", signal: controller.signal });
    return true;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

function stopProcessGroup(child: ChildProcess) {
  const pid = child.pid;
  if (!pid) return;
  try {
    process.kill(-pid, "SIGTERM");
  } catch {
    try {
      child.kill("SIGTERM");
    } catch {
      /* Tiến trình đã kết thúc trước đó. */
    }
  }
}

export function listListeningPids(ports: number[]): number[] {
  const found = new Set<number>();
  for (const port of ports) {
    if (!Number.isInteger(port) || port <= 0) continue;
    try {
      const output = execFileSync(
        "lsof",
        [`-tiTCP:${port}`, "-sTCP:LISTEN"],
        { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] },
      );
      for (const line of output.split(/\r?\n/)) {
        const pid = Number.parseInt(line.trim(), 10);
        if (Number.isInteger(pid) && pid > 1 && pid !== process.pid) {
          found.add(pid);
        }
      }
    } catch {
      /* Không có tiến trình nào lắng nghe cổng này hoặc lsof trả mã 1. */
    }
  }
  return [...found];
}

function sendSignalToPids(pids: number[], signal: NodeJS.Signals) {
  for (const pid of pids) {
    if (pid === process.pid) continue;
    try {
      process.kill(pid, signal);
    } catch {
      /* Tiến trình đã kết thúc trước đó. */
    }
  }
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export class ProjectManager {
  managed = new Map<string, ManagedProcess>();
  constructor(
    public appRoot: string,
    public repositoryRoot = path.dirname(appRoot),
  ) {}

  resolveTarget(id: string) {
    return PROJECT_MAP.get(id) ?? null;
  }

  async statusAll() {
    const entries = await Promise.all(
      PROJECT_TARGETS.map(async (target) => {
        const running = await pingUrl(target.url);
        const proc = this.managed.get(target.id);
        const managed = !!proc && proc.child.exitCode === null;
        const starting = managed && !running && Date.now() - proc.startedAt < 45_000;
        return [
          target.id,
          {
            running,
            managed,
            starting,
            port: target.port,
            url: target.url,
            command: target.command,
          },
        ] as const;
      }),
    );
    return Object.fromEntries(entries);
  }

  async start(id: string) {
    const target = this.resolveTarget(id);
    if (!target)
      return { status: 404, body: { ok: false, error: "Repo không nằm trong danh sách cho phép." } };

    if (await pingUrl(target.url)) {
      return {
        status: 200,
        body: {
          ok: true,
          alreadyRunning: true,
          managed: this.managed.has(id),
          url: target.url,
        },
      };
    }

    const existing = this.managed.get(id);
    if (existing && existing.child.exitCode === null) {
      return {
        status: 202,
        body: { ok: true, starting: true, pid: existing.child.pid, url: target.url },
      };
    }

    const projectDir = path.join(this.repositoryRoot, "projects", id);
    const devScript = path.join(projectDir, "scripts", "dev.py");
    if (!existsSync(devScript)) {
      return {
        status: 404,
        body: { ok: false, error: `Không thấy scripts/dev.py trong projects/${id}.` },
      };
    }

    const logDir = path.join(this.appRoot, "runtime", "projects");
    mkdirSync(logDir, { recursive: true });
    const logPath = path.join(logDir, `${id}.log`);
    const logStream = createWriteStream(logPath, { flags: "a" });
    logStream.on("error", () => {});
    logStream.write(`\n--- Khởi động ${id} lúc ${new Date().toISOString()} ---\n`);

    const child = spawn("python3", ["scripts/dev.py"], {
      cwd: projectDir,
      detached: true,
      stdio: ["ignore", "pipe", "pipe"],
      env: { ...process.env, PYTHONUNBUFFERED: "1" },
    });
    child.stdout?.pipe(logStream, { end: false });
    child.stderr?.pipe(logStream, { end: false });
    child.on("close", () => {
      if (this.managed.get(id)?.child === child) this.managed.delete(id);
      if (!logStream.writableEnded) logStream.end();
    });
    child.on("error", () => {
      if (this.managed.get(id)?.child === child) this.managed.delete(id);
      if (!logStream.writableEnded) logStream.end();
    });

    this.managed.set(id, { child, startedAt: Date.now(), logPath });
    return {
      status: 202,
      body: { ok: true, starting: true, pid: child.pid, url: target.url },
    };
  }

  async stop(id: string) {
    const target = this.resolveTarget(id);
    if (!target)
      return { status: 404, body: { ok: false, error: "Repo không nằm trong danh sách cho phép." } };

    const proc = this.managed.get(id);
    let signaled = false;
    if (proc && proc.child.exitCode === null) {
      stopProcessGroup(proc.child);
      signaled = true;
    }
    this.managed.delete(id);

    const listeningPids = listListeningPids(target.ports);
    if (listeningPids.length > 0) {
      sendSignalToPids(listeningPids, "SIGTERM");
      signaled = true;
    }

    if (!signaled) {
      return {
        status: 200,
        body: {
          ok: true,
          stopped: false,
          message: "Repo hiện không chạy.",
        },
      };
    }

    const deadline = Date.now() + 2000;
    let remaining = listListeningPids(target.ports);
    let forceSent = false;
    while (remaining.length > 0 && Date.now() < deadline) {
      await sleep(150);
      remaining = listListeningPids(target.ports);
      if (remaining.length > 0 && !forceSent && Date.now() > deadline - 700) {
        sendSignalToPids(remaining, "SIGKILL");
        forceSent = true;
      }
    }

    const stillRunning = remaining.length > 0 || (await pingUrl(target.url));
    return {
      status: 200,
      body: {
        ok: true,
        stopped: !stillRunning,
        ports: target.ports,
        message: stillRunning
          ? `Một số tiến trình trên cổng ${target.ports.join(", ")} chưa thoát kịp.`
          : `Đã dừng repo ${id} (đã giải phóng cổng ${target.ports.join(", ")}).`,
      },
    };
  }

  async stopAll() {
    const stoppedIds: string[] = [];
    for (const target of PROJECT_TARGETS) {
      const hasManaged = this.managed.has(target.id);
      const hasListening = listListeningPids(target.ports).length > 0;
      if (!hasManaged && !hasListening) continue;
      const result = await this.stop(target.id);
      if (result.body.stopped) stoppedIds.push(target.id);
    }
    return {
      status: 200,
      body: {
        ok: true,
        stoppedCount: stoppedIds.length,
        stoppedIds,
      },
    };
  }

  dispose() {
    for (const proc of this.managed.values()) stopProcessGroup(proc.child);
    this.managed.clear();
  }
}

export function projectsManagerPlugin(): Plugin {
  let manager: ProjectManager | null = null;
  return {
    name: "ai-path-projects-manager",
    configureServer(server) {
      const appRoot = server.config.root;
      manager = new ProjectManager(appRoot);
      server.httpServer?.once("close", () => manager?.dispose());

      server.middlewares.use("/_ai-path/projects", async (request, response, next) => {
        const urlPath = (request.url ?? "").split("?")[0] ?? "";
        const method = request.method ?? "GET";

        if (method === "GET" && (urlPath === "/status" || urlPath === "/status/")) {
          const projects = await manager!.statusAll();
          sendJson(response, 200, { available: true, projects });
          return;
        }

        if (method === "POST" && (urlPath === "/stop-all" || urlPath === "/stop-all/")) {
          if (!isLocalOrigin(request)) {
            sendJson(response, 403, { ok: false, error: "Chỉ chấp nhận yêu cầu từ localhost." });
            return;
          }
          const result = await manager!.stopAll();
          sendJson(response, result.status, result.body);
          return;
        }

        const actionMatch = urlPath.match(/^\/([a-z0-9-]+)\/(start|stop)$/);
        if (method === "POST" && actionMatch) {
          if (!isLocalOrigin(request)) {
            sendJson(response, 403, { ok: false, error: "Chỉ chấp nhận yêu cầu từ localhost." });
            return;
          }
          const [, id, action] = actionMatch;
          const result =
            action === "start"
              ? await manager!.start(id!)
              : await manager!.stop(id!);
          sendJson(response, result.status, result.body);
          return;
        }

        next();
      });
    },
  };
}
