import { afterEach, expect, it, vi } from "vitest";
import { api, displayNumber } from "./api";
afterEach(() => vi.unstubAllGlobals());
it("Định dạng số bằng chuỗi không làm mất chữ số lớn", () => {
  expect(displayNumber("9007199254740993.123456")).toBe(
    "9.007.199.254.740.993,123456",
  );
  expect(displayNumber("-25.5")).toBe("-25,5");
});
it("Multipart không gắn Content-Type JSON và DELETE 204 không parse body", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({ dataset: { id: "csv" }, duplicate: false }),
        { status: 201 },
      ),
    )
    .mockResolvedValueOnce(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetcher);
  await api.upload("CSV mẫu", "semicolon", new File(["a;b"], "test.csv"));
  const options = fetcher.mock.calls[0]![1];
  expect(options.body).toBeInstanceOf(FormData);
  expect(options.headers).not.toHaveProperty("Content-Type");
  expect(options.body.get("delimiter")).toBe("semicolon");
  await expect(api.remove("csv")).resolves.toBeUndefined();
});
it("Giữ code/status từ lỗi backend", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          error: { code: "invalid_values", message: "Có ô sai số" },
        }),
        { status: 422 },
      ),
    ),
  );
  await expect(api.analysis("a")).rejects.toMatchObject({
    code: "invalid_values",
    status: 422,
  });
});
