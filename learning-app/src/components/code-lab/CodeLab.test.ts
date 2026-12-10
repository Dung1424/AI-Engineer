import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { shallowRef } from "vue";
import CodeLab from "./CodeLab.vue";
import {
  activeRun,
  getRun,
  getRunnerInfo,
  runCode,
  RunnerApiError,
  type RunResult,
} from "../../services/runner";
vi.mock("./CodeEditor.vue", () => ({
  __esModule: true,
  default: {
    props: ["modelValue", "label"],
    emits: ["update:modelValue"],
    template:
      '<textarea :aria-label="label" :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
  },
}));
vi.mock("../../services/runner", async (original) => ({
  ...(await original<typeof import("../../services/runner")>()),
  activeRun: shallowRef(null),
  getRunnerInfo: vi.fn(),
  runCode: vi.fn(),
  getRun: vi.fn(),
  cancelRun: vi.fn(),
  trackRun: vi.fn(),
}));
let wrapper: VueWrapper;
const done = (mode = "run"): RunResult => ({
  id: "run-1",
  status: "completed",
  output: "42\n",
  exitCode: 0,
  durationMs: 100,
  mode,
  artifacts: [],
  message: "",
});
const path = "01-python-and-data/01-python-basics/exercises.py";
function editor() {
  return wrapper.get("textarea");
}
function button(text: string) {
  return wrapper.findAll("button").find((item) => item.text().includes(text))!;
}
beforeEach(() => {
  const storage = () => {
    const values = new Map<string, string>();
    return {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
      removeItem: (key: string) => values.delete(key),
      clear: () => values.clear(),
    };
  };
  vi.stubGlobal("localStorage", storage());
  vi.stubGlobal("sessionStorage", storage());
  localStorage.clear();
  sessionStorage.clear();
  vi.clearAllMocks();
  activeRun.value = null;
  vi.mocked(getRunnerInfo).mockResolvedValue({
    token: "token",
    pythonReady: true,
    languages: ["python"],
    maxSeconds: 60,
  });
  vi.mocked(runCode).mockResolvedValue(done());
  vi.mocked(getRun).mockResolvedValue(done());
});
afterEach(() => {
  wrapper?.unmount();
  activeRun.value = null;
  vi.unstubAllGlobals();
});
it("Chỉ chạy khi bấm, gửi đúng code đang viết và không tự đánh dấu đạt bài", async () => {
  wrapper = mount(CodeLab, {
    props: { path, source: "print(1)", language: "python" },
  });
  await flushPromises();
  expect(runCode).not.toHaveBeenCalled();
  await editor().setValue("print(42)");
  await button("Chạy code").trigger("click");
  await flushPromises();
  expect(vi.mocked(runCode).mock.calls[0]![0]).toMatchObject({
    path,
    code: "print(42)",
    mode: "run",
    snippet: false,
  });
  expect(wrapper.get(".lab-output").text()).toBe("42");
  expect(wrapper.text()).not.toContain("Bài làm đạt kiểm tra");
});
it("Nút kiểm bài chạy mode check và hiển thị trạng thái khác chạy thông thường", async () => {
  vi.mocked(getRun).mockResolvedValue(done("check"));
  wrapper = mount(CodeLab, {
    props: { path, source: "def answer(): return 42", language: "python" },
  });
  await flushPromises();
  await button("Kiểm tra bài làm").trigger("click");
  await flushPromises();
  expect(vi.mocked(runCode).mock.calls[0]![0].mode).toBe("check");
  expect(wrapper.text()).toContain("Bài làm đạt kiểm tra");
});
it("Bản nháp còn khi mở lại file, không đụng tới tiến độ", async () => {
  localStorage.setItem("learning-progress", "giữ nguyên");
  wrapper = mount(CodeLab, { props: { path, source: "print(1)" } });
  await flushPromises();
  await editor().setValue('print("Bài của tôi")');
  wrapper.unmount();
  wrapper = mount(CodeLab, { props: { path, source: "print(1)" } });
  await flushPromises();
  expect((editor().element as HTMLTextAreaElement).value).toBe(
    'print("Bài của tôi")',
  );
  expect(localStorage.getItem("learning-progress")).toBe("giữ nguyên");
});
it("Mất ACK giữ nguyên key và snapshot code khi xác nhận lại", async () => {
  vi.mocked(runCode)
    .mockRejectedValueOnce(new Error("Mất kết nối"))
    .mockResolvedValue(done());
  wrapper = mount(CodeLab, { props: { path, source: "print(1)" } });
  await flushPromises();
  await button("Chạy code").trigger("click");
  await flushPromises();
  const first = vi.mocked(runCode).mock.calls[0]![0];
  await editor().setValue("print(2)");
  await button("Xác nhận lần chạy cũ").trigger("click");
  await flushPromises();
  expect(vi.mocked(runCode).mock.calls[1]![0]).toEqual(first);
  expect(wrapper.text()).toContain("Bạn đã sửa code sau lần chạy này");
});
it("Lỗi 4xx bỏ yêu cầu không hợp lệ để sửa và chạy mới", async () => {
  vi.mocked(runCode).mockRejectedValue(
    new RunnerApiError("Code vượt giới hạn", 400),
  );
  wrapper = mount(CodeLab, { props: { path, source: "print(1)" } });
  await flushPromises();
  await button("Chạy code").trigger("click");
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain("Code vượt giới hạn");
  expect(wrapper.text()).not.toContain("Xác nhận lần chạy cũ");
  expect(button("Chạy code").attributes("disabled")).toBeUndefined();
});
it("JSON được kiểm và HTML preview bị cô lập, không chạy lệnh trên máy", async () => {
  wrapper = mount(CodeLab, {
    props: {
      path: "docs/demo.md",
      source: '{"answer":42}',
      language: "json",
      snippetId: 1,
    },
  });
  await flushPromises();
  await button("Xem kết quả").trigger("click");
  await flushPromises();
  expect(wrapper.get(".lab-output").text()).toContain('"answer": 42');
  expect(runCode).not.toHaveBeenCalled();
  wrapper.unmount();
  wrapper = mount(CodeLab, {
    props: {
      path: "docs/demo.md",
      source: "<h1>Thử HTML</h1>",
      language: "html",
      snippetId: 2,
    },
  });
  await flushPromises();
  await button("Xem kết quả").trigger("click");
  expect(wrapper.get("iframe").attributes("sandbox")).toBe("");
  expect(wrapper.get("iframe").attributes("srcdoc")).toContain(
    "script-src 'none'",
  );
});
