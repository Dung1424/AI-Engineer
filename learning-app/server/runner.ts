/** Chỉ phục vụ chạy mã do người dùng chủ động gửi từ origin local. Không phải sandbox OS. */
import { spawn, type ChildProcess } from "node:child_process";
import { StringDecoder } from "node:string_decoder";
import {
  createHash,
  randomBytes,
  randomUUID,
  timingSafeEqual,
} from "node:crypto";
import { existsSync, promises as fs } from "node:fs";
import path from "node:path";
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Plugin } from "vite";

export type RunLanguage = "python" | "javascript" | "typescript" | "sql";
export interface RunInput {
  request_id: string;
  path: string;
  code: string;
  language: RunLanguage;
  mode: "run" | "check";
  snippet: boolean;
  stdin: string;
  arguments: string;
  timeout: number;
}
export interface Artifact {
  name: string;
  kind: "image" | "text";
  content: string;
}
export interface Job {
  id: string;
  owner: string;
  requestId: string;
  hash: string;
  status:
    | "running"
    | "completed"
    | "error"
    | "cancelled"
    | "timeout"
    | "output_limit";
  output: string;
  exitCode: number | null;
  startedAt: number;
  durationMs: number;
  mode: string;
  artifacts: Artifact[];
  child?: ChildProcess;
  timer?: ReturnType<typeof setTimeout>;
  message?: string;
  finished: boolean;
}
const stages = [
  "01-python-and-data",
  "02-math-for-ai",
  "03-machine-learning",
  "04-deep-learning",
  "05-llm-and-rag",
  "06-tools-and-workflows",
  "07-deployment-and-mlops",
];
const allowedArtifacts = new Set([
  ".png",
  ".jpg",
  ".jpeg",
  ".csv",
  ".json",
  ".txt",
  ".md",
]);
const codeExtensions: Record<RunLanguage, string[]> = {
  python: [".py"],
  javascript: [".js"],
  typescript: [".ts"],
  sql: [".sql"],
};
const MAX_OUTPUT = 100_000;
const cookieName = "ai_path_lab_session";
class RunnerError extends Error {
  constructor(
    message: string,
    public status = 400,
  ) {
    super(message);
  }
}
const digest = (value: string) =>
  createHash("sha256").update(value).digest("hex");

export class CodeRunner {
  jobs = new Map<string, Job>();
  private admission: Promise<void> = Promise.resolve();
  constructor(
    public appRoot: string,
    public python = path.join(appRoot, "runtime/python/bin/python"),
  ) {}
  context(sourcePath: string) {
    const parts = sourcePath.split("/");
    if (parts[0] === "projects" && /^\d{2}-[a-z0-9-]+$/.test(parts[1] ?? ""))
      return parts.slice(0, 2).join("/");
    return stages.includes(parts[0]!) ? parts[0]! : stages[0]!;
  }
  pythonFor(sourcePath: string) {
    const context = this.context(sourcePath);
    const candidate = path.join(
      this.repositoryRoot,
      context,
      "backend/.venv/bin/python",
    );
    return context.startsWith("projects/") && existsSync(candidate)
      ? candidate
      : this.python;
  }
  get repositoryRoot() {
    return path.dirname(this.appRoot);
  }
  get runtimeRoot() {
    return path.join(this.appRoot, "runtime/lab");
  }
  async submit(owner: string, input: RunInput): Promise<Job> {
    const previous = this.admission;
    let release!: () => void;
    this.admission = new Promise<void>((resolve) => {
      release = resolve;
    });
    await previous;
    try {
      return await this.reserve(owner, input);
    } finally {
      release();
    }
  }
  private async reserve(owner: string, input: RunInput): Promise<Job> {
    this.validate(input);
    const hash = digest(JSON.stringify(input));
    for (const job of this.jobs.values())
      if (job.owner === owner && job.requestId === input.request_id) {
        if (job.hash !== hash)
          throw new RunnerError("Mã chạy đã được dùng cho nội dung khác.", 409);
        return job;
      }
    for (const [id, job] of this.jobs)
      if (job.status !== "running" && Date.now() - job.startedAt > 30 * 60_000)
        this.jobs.delete(id);
    const active = [...this.jobs.values()].filter((job) => !job.finished);
    if (active.length >= 2 || active.some((job) => job.owner === owner))
      throw new RunnerError(
        "Đang có code chạy. Dừng hoặc đợi kết quả trước khi chạy tiếp.",
        409,
      );
    const catalog = JSON.parse(
      await fs.readFile(
        path.join(this.appRoot, "public/content/catalog.json"),
        "utf8",
      ),
    );
    const doc = catalog.documents.find(
      (item: { path: string }) => item.path === input.path,
    );
    if (!doc) throw new RunnerError("File nguồn không nằm trong bộ học.", 404);
    if (
      input.mode === "check" &&
      (input.snippet ||
        !stages.includes(input.path.split("/")[0]!) ||
        !/(?:^|\/)(?:[a-z_]*exercises)\.py$/.test(input.path))
    )
      throw new RunnerError(
        "Chỉ kiểm bài cho file exercises Python trong sáu chặng.",
      );
    if (input.snippet && !input.path.endsWith(".md"))
      throw new RunnerError("Ví dụ trong bài cần gắn với tài liệu Markdown.");
    if (
      !input.snippet &&
      !codeExtensions[input.language].includes(path.extname(input.path))
    )
      throw new RunnerError("Ngôn ngữ không khớp file nguồn.");
    if (input.language === "python" || input.language === "sql") {
      try {
        await fs.access(this.pythonFor(input.path));
      } catch {
        throw new RunnerError(
          "Chưa có môi trường Python. Chạy npm run setup:lab một lần.",
          503,
        );
      }
    }
    const job: Job = {
      id: randomUUID(),
      owner,
      requestId: input.request_id,
      hash,
      status: "running",
      output: "",
      exitCode: null,
      startedAt: Date.now(),
      durationMs: 0,
      mode: input.mode,
      artifacts: [],
      finished: false,
    };
    this.jobs.set(job.id, job);
    void this.execute(job, input)
      .catch((error) => {
        job.status = "error";
        job.message =
          error instanceof Error ? error.message : "Chưa chạy được code.";
        job.durationMs = Date.now() - job.startedAt;
      })
      .finally(() => {
        job.finished = true;
      });
    return job;
  }
  validate(input: RunInput) {
    const keys = [
      "request_id",
      "path",
      "code",
      "language",
      "mode",
      "snippet",
      "stdin",
      "arguments",
      "timeout",
    ];
    if (
      !input ||
      typeof input !== "object" ||
      Object.keys(input).some((key) => !keys.includes(key)) ||
      keys.some((key) => !(key in input))
    )
      throw new RunnerError("Yêu cầu chạy chưa đúng cấu trúc.");
    if (
      !/^[a-f0-9]{32}$/.test(input.request_id) ||
      typeof input.path !== "string" ||
      input.path.length > 300 ||
      input.path.startsWith("/") ||
      input.path
        .split("/")
        .some((part) => part === ".." || part.startsWith(".")) ||
      input.path.includes("\\")
    )
      throw new RunnerError("Đường dẫn hoặc mã chạy không hợp lệ.");
    if (
      typeof input.code !== "string" ||
      Buffer.byteLength(input.code) > 128_000 ||
      typeof input.stdin !== "string" ||
      Buffer.byteLength(input.stdin) > 16_000 ||
      typeof input.arguments !== "string" ||
      input.arguments.length > 512 ||
      typeof input.snippet !== "boolean" ||
      !Object.hasOwn(codeExtensions, input.language) ||
      !["run", "check"].includes(input.mode) ||
      ![10, 30, 60].includes(input.timeout)
    )
      throw new RunnerError("Code, đầu vào hoặc thời gian chạy vượt giới hạn.");
    if (input.mode === "check" && input.language !== "python")
      throw new RunnerError("Kiểm bài hiện dùng bộ kiểm Python.");
  }
  get(owner: string, id: string) {
    const job = this.jobs.get(id);
    if (!job || job.owner !== owner)
      throw new RunnerError(
        "Không tìm thấy lần chạy trong phiên này. Server có thể vừa khởi động lại.",
        404,
      );
    return job;
  }
  view(job: Job) {
    return {
      id: job.id,
      status: job.status,
      output: job.output,
      exitCode: job.exitCode,
      durationMs:
        job.status === "running" ? Date.now() - job.startedAt : job.durationMs,
      mode: job.mode,
      artifacts: job.artifacts,
      message: job.message ?? "",
    };
  }
  cancel(owner: string, id: string) {
    const job = this.get(owner, id);
    if (job.status === "running") {
      job.status = "cancelled";
      this.kill(job);
    }
    return this.view(job);
  }
  kill(job: Job) {
    if (job.timer) clearTimeout(job.timer);
    if (job.child?.pid) {
      try {
        process.kill(-job.child.pid, "SIGKILL");
      } catch {
        job.child.kill("SIGKILL");
      }
    }
  }
  close() {
    for (const job of this.jobs.values())
      if (job.status === "running") {
        job.status = "cancelled";
        this.kill(job);
      }
  }
  async workspace(owner: string, stage: string) {
    const root = path.join(this.runtimeRoot, owner, stage);
    const marker = path.join(root, ".initialized");
    try {
      await fs.access(marker);
      return root;
    } catch {
      /* Khởi tạo một bản sao theo phiên. */
    }
    const source = path.join(this.appRoot, "public/content/files", stage);
    await fs.mkdir(root, { recursive: true });
    let bytes = 0;
    const copy = async (from: string, to: string) => {
      for (const entry of await fs.readdir(from, { withFileTypes: true })) {
        if (entry.name.startsWith(".") || entry.isSymbolicLink()) continue;
        const src = path.join(from, entry.name),
          dst = path.join(to, entry.name);
        if (entry.isDirectory()) {
          await fs.mkdir(dst, { recursive: true });
          await copy(src, dst);
        } else if (entry.isFile()) {
          const stat = await fs.stat(src);
          bytes += stat.size;
          if (bytes > 80_000_000)
            throw new RunnerError("Bộ nguồn thực hành vượt giới hạn sao chép.");
          await fs.copyFile(src, dst);
          await fs.utimes(dst, stat.atime, stat.mtime);
        }
      }
    };
    await copy(source, root);
    // Artifact mẫu do chính giáo trình tạo, chỉ nạp thư mục đã biết, không lấy runtime hoặc model từ upload.
    const outputNames: Record<string, string> = {
      "03-machine-learning": "ticket-capstone",
      "04-deep-learning": "digit-capstone",
      "05-llm-and-rag": "library-capstone",
    };
    if (outputNames[stage]) {
      const from = path.join(
        this.repositoryRoot,
        stage,
        "outputs",
        outputNames[stage]!,
      );
      try {
        const stat = await fs.lstat(from);
        if (stat.isDirectory() && !stat.isSymbolicLink()) {
          const to = path.join(root, "outputs", outputNames[stage]!);
          await fs.mkdir(to, { recursive: true });
          await copy(from, to);
        }
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
      }
    }
    await fs.writeFile(marker, "v1");
    return root;
  }
  async execute(job: Job, input: RunInput) {
    const stage = this.context(input.path);
    const root = await this.workspace(job.owner, stage);
    if (job.status !== "running") return;
    const relative = input.snippet
      ? `lab_snippet.${codeExtensions[input.language][0]!.slice(1)}`
      : input.path.startsWith(stage + "/")
        ? input.path.slice(stage.length + 1)
        : `lab_file${path.extname(input.path)}`;
    const target = path.join(root, relative);
    if (!target.startsWith(root + path.sep))
      throw new RunnerError("Đường dẫn bài làm không hợp lệ.");
    await fs.mkdir(path.dirname(target), { recursive: true });
    // Từ chối symlink có sẵn trong workspace, kể cả do code ở lần trước tạo.
    let cursor = root;
    for (const part of relative.split("/")) {
      cursor = path.join(cursor, part);
      try {
        if ((await fs.lstat(cursor)).isSymbolicLink())
          throw new RunnerError("Bài làm không được trỏ qua symlink.");
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
      }
    }
    await fs.writeFile(target, input.code, "utf8");
    const requestFile = path.join(root, `.request-${job.id}.json`);
    const env: NodeJS.ProcessEnv = {
      PATH: process.env.PATH,
      LANG: "en_US.UTF-8",
      PYTHONUNBUFFERED: "1",
      MPLBACKEND: "Agg",
      MPLCONFIGDIR: path.join(this.appRoot, "runtime/matplotlib-cache"),
      PYTHONPYCACHEPREFIX: path.join(this.appRoot, "runtime/pycache"),
      TORCH_HOME: path.join(root, ".cache/torch"),
      HF_HOME: path.join(root, ".cache/huggingface"),
      OMP_NUM_THREADS: "1",
      OPENBLAS_NUM_THREADS: "1",
      MKL_NUM_THREADS: "1",
    };
    await fs.writeFile(
      requestFile,
      JSON.stringify({ ...input, stage: root, target }),
    );
    const isPython = input.language === "python" || input.language === "sql";
    let nodeTarget = target;
    if (input.language === "typescript") {
      const ts = await import("typescript");
      const compiled = ts.transpileModule(input.code, {
        compilerOptions: {
          target: ts.ScriptTarget.ES2022,
          module: ts.ModuleKind.ESNext,
        },
        fileName: target,
        reportDiagnostics: true,
      });
      const errors = compiled.diagnostics?.filter(
        (item) => item.category === ts.DiagnosticCategory.Error,
      );
      if (errors?.length)
        throw new RunnerError(
          ts.flattenDiagnosticMessageText(errors[0]!.messageText, "\n"),
        );
      nodeTarget = target.replace(/\.ts$/, ".mjs");
      await fs.writeFile(nodeTarget, compiled.outputText);
    }
    const args = isPython
      ? ["-u", path.join(this.appRoot, "server/python_worker.py"), requestFile]
      : [nodeTarget];
    const child = spawn(
      isPython ? this.pythonFor(input.path) : process.execPath,
      args,
      {
        cwd: root,
        env,
        detached: true,
        stdio: ["pipe", "pipe", "pipe"],
      },
    );
    job.child = child;
    const executedAt = Date.now();
    const decoder = new StringDecoder("utf8");
    let outputBytes = 0;
    const collect = (chunk: Buffer) => {
      outputBytes += chunk.length;
      if (outputBytes > MAX_OUTPUT) {
        if (job.status === "running") job.status = "output_limit";
        this.kill(job);
        return;
      }
      job.output += decoder.write(chunk);
    };
    child.stdout.on("data", collect);
    child.stderr.on("data", collect);
    child.stdin.on("error", () => {});
    child.stdin.end(input.stdin);
    job.timer = setTimeout(() => {
      if (job.status === "running") {
        job.status = "timeout";
        this.kill(job);
      }
    }, input.timeout * 1000);
    await new Promise<void>((resolve, reject) => {
      child.once("error", reject);
      child.once("close", (code) => {
        job.exitCode = code;
        resolve();
      });
    }).finally(() => {
      if (job.timer) clearTimeout(job.timer);
    });
    job.output += decoder.end();
    job.durationMs = Date.now() - job.startedAt;
    await fs.rm(requestFile, { force: true });
    const walk = async (directory: string) => {
      for (const entry of await fs.readdir(directory, {
        withFileTypes: true,
      })) {
        if (
          job.artifacts.length >= 8 ||
          entry.name.startsWith(".") ||
          entry.isSymbolicLink()
        )
          continue;
        const file = path.join(directory, entry.name);
        if (entry.isDirectory()) await walk(file);
        else if (
          entry.isFile() &&
          allowedArtifacts.has(path.extname(entry.name))
        ) {
          const stat = await fs.stat(file);
          if (
            stat.mtimeMs < executedAt ||
            stat.size > 2_000_000 ||
            stat.size === 0
          )
            continue;
          const name = path.relative(root, file),
            image = /\.(png|jpe?g)$/.test(name);
          const content = await fs.readFile(file);
          job.artifacts.push({
            name,
            kind: image ? "image" : "text",
            content: image
              ? `data:image/${name.endsWith(".png") ? "png" : "jpeg"};base64,${content.toString("base64")}`
              : content.toString("utf8").slice(0, 16_000),
          });
        }
      }
    };
    try {
      await walk(root);
    } catch {
      job.message = "Code đã chạy; chưa đọc được một số file kết quả.";
    }
    if (job.status === "running")
      job.status = job.exitCode === 0 ? "completed" : "error";
    job.durationMs = Date.now() - job.startedAt;
  }
}

export function codeRunnerPlugin(): Plugin {
  let runner: CodeRunner;
  const configure: NonNullable<Plugin["configureServer"]> = async (server) => {
    runner = new CodeRunner(server.config.root);
    const token = randomBytes(32).toString("hex");
    server.httpServer?.once("close", () => runner.close());
    server.middlewares.use(
      "/_ai-path/runner",
      async (request: IncomingMessage, response: ServerResponse) => {
        const send = (status: number, value: unknown) => {
          response.statusCode = status;
          response.setHeader("Content-Type", "application/json");
          response.setHeader("Cache-Control", "no-store");
          response.setHeader("X-Content-Type-Options", "nosniff");
          response.end(JSON.stringify(value));
        };
        try {
          const port =
            request.socket.localPort ?? server.config.server.port ?? 5176;
          const hosts = [`127.0.0.1:${port}`, `localhost:${port}`];
          if (
            !hosts.includes(request.headers.host ?? "") ||
            request.headers["sec-fetch-site"] === "cross-site"
          )
            throw new RunnerError("Chỉ nhận yêu cầu từ app học local.", 403);
          const origin = request.headers.origin;
          if (origin && !hosts.map((host) => "http://" + host).includes(origin))
            throw new RunnerError("Origin không hợp lệ.", 403);
          let cookie =
            request.headers.cookie
              ?.split(";")
              .map((value) => value.trim())
              .find((value) => value.startsWith(cookieName + "="))
              ?.slice(cookieName.length + 1) ?? "";
          if (!/^[a-f0-9]{64}$/.test(cookie)) {
            cookie = randomBytes(32).toString("hex");
            response.setHeader(
              "Set-Cookie",
              `${cookieName}=${cookie}; HttpOnly; SameSite=Strict; Path=/_ai-path/runner; Max-Age=2592000`,
            );
          }
          const owner = digest(cookie);
          const url = new URL(request.url ?? "/", "http://localhost");
          if (request.method === "GET" && url.pathname === "/info") {
            let pythonReady = true;
            try {
              await fs.access(runner.python);
            } catch {
              pythonReady = false;
            }
            send(200, {
              token,
              pythonReady,
              languages: ["python", "javascript", "typescript", "sql"],
              maxSeconds: 60,
              maxOutput: MAX_OUTPUT,
              scope: "local_trusted_code",
            });
            return;
          }
          if (request.method !== "GET") {
            const supplied = request.headers["x-ai-path-token"];
            if (
              origin !== "http://" + request.headers.host ||
              typeof supplied !== "string" ||
              !/^[a-f0-9]{64}$/.test(supplied) ||
              !timingSafeEqual(Buffer.from(supplied), Buffer.from(token))
            )
              throw new RunnerError(
                "Yêu cầu chạy cần token và origin của app học.",
                403,
              );
          }
          const match = url.pathname.match(
            /^\/runs\/([a-f0-9-]{36})(\/cancel)?$/,
          );
          if (request.method === "GET" && match && !match[2]) {
            send(200, runner.view(runner.get(owner, match[1]!)));
            return;
          }
          if (request.method === "POST" && match && match[2]) {
            send(200, runner.cancel(owner, match[1]!));
            return;
          }
          if (request.method === "POST" && url.pathname === "/runs") {
            const chunks: Buffer[] = [];
            let bytes = 0;
            for await (const value of request) {
              const chunk = Buffer.from(value);
              bytes += chunk.length;
              if (bytes > 180_000)
                throw new RunnerError("Nội dung chạy vượt giới hạn.", 413);
              chunks.push(chunk);
            }
            let input: RunInput;
            try {
              input = JSON.parse(Buffer.concat(chunks).toString("utf8"));
            } catch {
              throw new RunnerError("JSON không hợp lệ.");
            }
            send(202, runner.view(await runner.submit(owner, input)));
            return;
          }
          throw new RunnerError("Không tìm thấy chức năng chạy code.", 404);
        } catch (error) {
          send(error instanceof RunnerError ? error.status : 500, {
            error:
              error instanceof RunnerError
                ? error.message
                : "Chưa xử lý được yêu cầu chạy code.",
          });
        }
      },
    );
  };
  return {
    name: "ai-path-code-runner",
    configureServer: configure,
    configurePreviewServer: configure as Plugin["configurePreviewServer"],
  };
}
