// @vitest-environment node
import { afterEach, beforeEach, expect, it } from "vitest";
import path from "node:path";
import { promises as fs } from "node:fs";
import { randomUUID } from "node:crypto";
import { CodeRunner, type Job, type RunInput } from "./runner";
const appRoot = path.resolve(".");
let runner: CodeRunner, owner: string;
const input = (changes: Partial<RunInput> = {}): RunInput => ({
  request_id: randomUUID().replaceAll("-", ""),
  path: "01-python-and-data/README.md",
  code: 'print("Xin chào")',
  language: "python",
  mode: "run",
  snippet: true,
  stdin: "",
  arguments: "",
  timeout: 10,
  ...changes,
});
async function finished(job: Job) {
  const deadline = Date.now() + 20_000;
  while (!job.finished && Date.now() < deadline)
    await new Promise((resolve) => setTimeout(resolve, 25));
  expect(job.finished).toBe(true);
  return job;
}
beforeEach(() => {
  runner = new CodeRunner(appRoot);
  owner = "test-" + randomUUID();
});
afterEach(async () => {
  runner.close();
  for (const job of runner.jobs.values()) await finished(job);
  await fs.rm(path.join(runner.runtimeRoot, owner), {
    recursive: true,
    force: true,
  });
});
it("Chạy Python với stdin, biểu thức cuối và giữ file gốc", async () => {
  const source = path.join(
    appRoot,
    "../01-python-and-data/01-python-basics/exercises.py",
  );
  const before = await fs.readFile(source, "utf8");
  const job = await runner.submit(
    owner,
    input({ code: 'name = input()\n"Chào " + name', stdin: "An\n" }),
  );
  await finished(job);
  expect(job.status).toBe("completed");
  expect(job.output).toContain("Chào An");
  expect(await fs.readFile(source, "utf8")).toBe(before);
});
it("Khóa idempotency và suất chạy được kiểm trong một thứ tự duy nhất", async () => {
  const body = input({ code: "import time\ntime.sleep(0.1)\nprint(42)" });
  const [first, second] = await Promise.all([
    runner.submit(owner, body),
    runner.submit(owner, body),
  ]);
  expect(first.id).toBe(second.id);
  await expect(
    runner.submit(owner, { ...body, code: "print(43)" }),
  ).rejects.toThrow("nội dung khác");
  await expect(runner.submit(owner, input())).rejects.toThrow(
    "Đang có code chạy",
  );
  await finished(first);
});
it("Chặn đường dẫn ngoài mục lục, sai ngôn ngữ, trường thừa và đọc run ngoài phiên", async () => {
  await expect(
    runner.submit(owner, input({ path: "../secrets.py" })),
  ).rejects.toThrow("Đường dẫn");
  await expect(
    runner.submit(owner, input({ path: "missing.py", snippet: false })),
  ).rejects.toThrow("bộ học");
  await expect(
    runner.submit(
      owner,
      input({
        path: "01-python-and-data/01-python-basics/exercises.py",
        language: "javascript",
        snippet: false,
      }),
    ),
  ).rejects.toThrow("khớp file");
  await expect(
    runner.submit(owner, { ...input(), approved: true } as RunInput),
  ).rejects.toThrow("cấu trúc");
  const job = await runner.submit(owner, input());
  expect(() => runner.get("other", job.id)).toThrow("phiên này");
  await finished(job);
});
it("Code sai và TODO chưa làm trả lỗi, không đánh dấu bài đạt", async () => {
  const source = await fs.readFile(
    "../01-python-and-data/01-python-basics/exercises.py",
    "utf8",
  );
  const job = await runner.submit(
    owner,
    input({
      path: "01-python-and-data/01-python-basics/exercises.py",
      code: source,
      mode: "check",
      snippet: false,
    }),
  );
  await finished(job);
  expect(job.status).toBe("error");
  expect(job.output).toContain("CHƯA XONG");
});
it.each([
  [
    "01-python-and-data/01-python-basics/exercises.py",
    "01-python-and-data/01-python-basics/solutions.py",
  ],
  [
    "02-math-for-ai/02-linear-algebra/matrix_exercises.py",
    "02-math-for-ai/02-linear-algebra/matrix_solutions.py",
  ],
  [
    "03-machine-learning/01-foundations/exercises.py",
    "03-machine-learning/01-foundations/solutions.py",
  ],
  [
    "04-deep-learning/01-neurons-and-networks/exercises.py",
    "04-deep-learning/01-neurons-and-networks/solutions.py",
  ],
  [
    "05-llm-and-rag/01-language-model-basics/exercises.py",
    "05-llm-and-rag/01-language-model-basics/solutions.py",
  ],
  [
    "06-tools-and-workflows/01-tools-and-workflows/exercises.py",
    "06-tools-and-workflows/01-tools-and-workflows/solutions.py",
  ],
])(
  "Kiểm bài dùng đúng bộ kiểm của chặng: %s",
  async (file, solution) => {
    const code = await fs.readFile(path.resolve("..", solution), "utf8");
    const job = await runner.submit(
      owner,
      input({ path: file, code, mode: "check", snippet: false, timeout: 30 }),
    );
    await finished(job);
    expect(job.output).toContain("ĐẠT |");
    expect(job.status).toBe("completed");
  },
  20_000,
);
it("Ảnh Matplotlib được trả cùng kết quả, không lẫn ảnh mẫu", async () => {
  const job = await runner.submit(
    owner,
    input({
      code: "import matplotlib.pyplot as plt\nplt.plot([1,2,3],[1,4,9])\nplt.show()",
      timeout: 30,
    }),
  );
  await finished(job);
  expect(job.status).toBe("completed");
  expect(
    job.artifacts.some(
      (item) =>
        item.name === "outputs/lab-plots/figure-1.png" &&
        item.content.startsWith("data:image/png;base64,"),
    ),
  ).toBe(true);
  expect(
    job.artifacts.every((item) => item.name.startsWith("outputs/lab-plots/")),
  ).toBe(true);
}, 20_000);
it("SQL dùng SQLite thật và xử lý dấu chấm phẩy bên trong chuỗi", async () => {
  const job = await runner.submit(
    owner,
    input({
      language: "sql",
      code: "CREATE TABLE demo(value TEXT); INSERT INTO demo VALUES ('a;b'); SELECT value FROM demo;",
    }),
  );
  await finished(job);
  expect(job.status).toBe("completed");
  expect(job.output).toContain("a;b");
});
it.each(["javascript", "typescript"] as const)(
  "Thực thi %s trong process Node",
  async (language) => {
    const job = await runner.submit(
      owner,
      input({
        language,
        code:
          language === "typescript"
            ? "const answer: number = 6 * 7; console.log(answer);"
            : "console.log(6 * 7)",
      }),
    );
    await finished(job);
    expect(job.status).toBe("completed");
    expect(job.output).toContain("42");
  },
);
it("Có thể hủy process và giới hạn lượng log", async () => {
  const slow = await runner.submit(
    owner,
    input({ code: "import time\ntime.sleep(20)" }),
  );
  while (!slow.child) await new Promise((resolve) => setTimeout(resolve, 10));
  runner.cancel(owner, slow.id);
  await finished(slow);
  expect(slow.status).toBe("cancelled");
  const noisy = await runner.submit(
    owner,
    input({ code: 'print("x" * 200000)' }),
  );
  await finished(noisy);
  expect(noisy.status).toBe("output_limit");
  expect(Buffer.byteLength(noisy.output)).toBeLessThanOrEqual(100_000);
});
it("Hết thời gian sẽ kết thúc process chạy lâu", async () => {
  const job = await runner.submit(
    owner,
    input({ code: "import time\ntime.sleep(25)", timeout: 10 }),
  );
  await finished(job);
  expect(job.status).toBe("timeout");
}, 20_000);
