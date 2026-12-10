/** Cài môi trường riêng cho sáu chặng, không thay đổi Python toàn máy. */
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
function run(command, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      cwd: root,
      stdio: "inherit",
      env: {
        ...process.env,
        MPLCONFIGDIR: path.join(root, "runtime/matplotlib-cache"),
        PYTHONPYCACHEPREFIX: path.join(root, "runtime/pycache"),
      },
    });
    child.once("error", reject);
    child.once("exit", (code) =>
      code === 0
        ? resolve()
        : reject(new Error("Cài môi trường chưa hoàn tất.")),
    );
  });
}
try {
  await run("python3", ["-m", "venv", "runtime/python"]);
  const python = path.join(root, "runtime/python/bin/python");
  await run(python, [
    "-m",
    "pip",
    "install",
    "--upgrade",
    "pip",
    "setuptools",
    "wheel",
  ]);
  await run(python, ["-m", "pip", "install", "-r", "server/requirements.txt"]);
  await run(python, [
    "-c",
    "import numpy,pandas,sklearn,torch,torchvision;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot;print('Các thư viện đã sẵn sàng.')",
  ]);
  console.log("Đã chuẩn bị Python cho phần thực hành trên web.");
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
