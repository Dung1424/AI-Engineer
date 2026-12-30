import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import App from "./App.vue";

describe("Mây Pilot Studio UI", () => {
  it("hiển thị màn hình khởi chạy gọn gàng kiểu Operator, nhận diện Chrome và 4 thẻ kịch bản 1-click", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/health")) {
        return new Response(
          JSON.stringify({
            status: "ok",
            service: "may-pilot",
            api_port: 8025,
            sandbox_base_url: "http://127.0.0.1:8025/sandbox",
            browsers: {
              chrome: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              coccoc: "/Applications/CocCoc.app/Contents/MacOS/CocCoc",
            },
            providers: ["heuristic"],
            default_browser: "chrome",
          }),
          { status: 200 },
        );
      }
      if (url.endsWith("/api/tasks")) {
        return new Response(
          JSON.stringify({
            tasks: [
              {
                id: "shop-hitl-checkout",
                title: "Mây Shop: Tìm bàn phím rẻ nhất & chờ duyệt thanh toán (HITL)",
                badge: "HITL An toàn",
                start_url: "http://127.0.0.1:8025/sandbox/",
                goal: "Lọc Bàn phím và thanh toán",
                max_steps: 10,
                require_hitl: true,
              },
            ],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ runs: [] }), { status: 200 });
    });

    vi.stubGlobal("fetch", fetchMock);
    const wrapper = mount(App);
    await flushPromises();

    expect(wrapper.text()).toContain("Mây Pilot");
    expect(wrapper.text()).toContain("Chrome");
    expect(wrapper.text()).toContain("Cốc Cốc");
    expect(wrapper.text()).toContain("Chạy Agent");
    expect(wrapper.text()).toContain("Mua bàn phím rẻ nhất + HITL");
  });
});
