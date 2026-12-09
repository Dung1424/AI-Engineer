import { afterEach, expect, it, vi } from "vitest";
import { api } from "./api";
import { features } from "../testFixtures";
afterEach(() => vi.unstubAllGlobals());
it("Gửi đúng snapshot đặc trưng và key", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValue(
      new Response(
        JSON.stringify({ prediction: { id: "p" }, duplicate: false }),
        { status: 201 },
      ),
    );
  vi.stubGlobal("fetch", fetcher);
  await api.predict("run", "key", features);
  const [path, options] = fetcher.mock.calls[0]!;
  expect(path).toBe("/api/runs/run/predictions");
  expect(JSON.parse(options.body)).toEqual({ request_id: "key", features });
});
it("Giữ mã lỗi và xử lý DELETE 204", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: { code: "run_not_ready", message: "Chưa sẵn sàng" },
        }),
        { status: 409 },
      ),
    )
    .mockResolvedValueOnce(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetcher);
  await expect(api.run("r")).rejects.toMatchObject({
    code: "run_not_ready",
    status: 409,
  });
  await expect(api.remove("d")).resolves.toBeUndefined();
});
