/** Giữ server local chạy độc lập với Terminal, không tác động process của ứng dụng khác. */
import { spawn } from "node:child_process";
import { mkdir, open, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const runtime = path.join(root, "runtime");
const statePath = path.join(runtime, "local-server.json");
const url = "http://127.0.0.1:5176";
const command = process.argv[2] ?? "start";

async function health() {
  try {
    const response = await fetch(url + "/_ai-path/health", {
      signal: AbortSignal.timeout(1200),
    });
    const value = await response.json();
    return response.ok && value.app === "ai-path" && Number.isInteger(value.pid)
      ? value
      : null;
  } catch {
    return null;
  }
}

async function main() {
  if (command === "serve") {
    const { createServer } = await import("vite");
    const server = await createServer({
      root,
      server: { host: "127.0.0.1", port: 5176, strictPort: true },
    });
    await server.listen();
    console.log("AI Path đang chạy:", url);
    const close = async () => {
      await server.close();
      process.exit(0);
    };
    process.on("SIGTERM", close);
    process.on("SIGINT", close);
    return;
  }
  if (!["start", "status", "stop"].includes(command))
    throw new Error("Dùng start, status hoặc stop.");
  const current = await health();
  if (command === "status") {
    console.log(
      current
        ? `AI Path đang chạy: ${url}`
        : "AI Path chưa chạy trên cổng 5176.",
    );
    return;
  }
  if (command === "stop") {
    if (!current) {
      console.log("Không có server AI Path để dừng.");
      return;
    }
    let saved;
    try {
      saved = JSON.parse(await readFile(statePath, "utf8"));
    } catch {
      /* Không dừng process không có dấu vết của script. */
    }
    if (saved?.pid !== current.pid)
      throw new Error(
        "Server hiện tại không do lệnh start này quản lý. Dừng ở Terminal đã chạy npm run dev.",
      );
    process.kill(current.pid, "SIGTERM");
    console.log("Đã gửi yêu cầu dừng AI Path.");
    return;
  }
  if (current) {
    console.log(`AI Path đã chạy: ${url}`);
    return;
  }
  const { buildContent } = await import("./build-content.mjs");
  await buildContent();
  await mkdir(runtime, { recursive: true });
  const log = await open(path.join(runtime, "local-server.log"), "a");
  const child = spawn(
    process.execPath,
    [fileURLToPath(import.meta.url), "serve"],
    {
      cwd: root,
      detached: true,
      stdio: ["ignore", log.fd, log.fd],
      env: process.env,
    },
  );
  const started = new Promise((resolve, reject) => {
    child.once("spawn", resolve);
    child.once("error", reject);
  });
  child.unref();
  await log.close();
  await started;
  for (let attempt = 0; attempt < 40; attempt++) {
    const ready = await health();
    if (ready?.pid === child.pid) {
      await writeFile(statePath, JSON.stringify({ pid: child.pid }, null, 2));
      console.log(
        `Đã chạy AI Path: ${url}\nĐóng Terminal vẫn tiếp tục học. Dừng bằng npm run stop:local.`,
      );
      return;
    }
    if (child.exitCode !== null) break;
    await delay(200);
  }
  try {
    process.kill(child.pid, "SIGTERM");
  } catch {
    /* Child có thể đã dừng vì cổng bận. */
  }
  throw new Error(
    "Chưa khởi động được AI Path. Kiểm tra cổng 5176 và runtime/local-server.log; không tắt ứng dụng khác.",
  );
}
main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
