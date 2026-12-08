import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { mount } from "@vue/test-utils";
import { api } from "../services/api";
import { useLibrary } from "./useLibrary";
import { useQuestions } from "./useQuestions";
import type {
  AnswerResult,
  AskParameters,
  LibraryDocument,
  QuestionDetail,
} from "../types";
vi.mock("../services/api", () => ({
  api: {
    documents: vi.fn(),
    workspace: vi.fn(),
    system: vi.fn(),
    samples: vi.fn(),
    upload: vi.fn(),
    buildIndex: vi.fn(),
    removeDocument: vi.fn(),
    questions: vi.fn(),
    question: vi.fn(),
    ask: vi.fn(),
    removeQuestion: vi.fn(),
  },
}));
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => (resolve = done));
  return { promise, resolve };
}
function document(id: string): LibraryDocument {
  return {
    id,
    title: id,
    filename: id + ".md",
    format: "md",
    sha256: "hash",
    character_count: 50,
    created_at: "2026-12-08T00:00:00Z",
    page_count: 1,
    chunk_count: 1,
  };
}
function answer(id: string): AnswerResult {
  return {
    id,
    question: id,
    mode: "extractive",
    retrieval_backend: "tfidf",
    index_id: "index",
    corpus_revision: 1,
    answer: "7 ngày",
    abstained: false,
    citations: [],
    retrieved: [],
    context_ids: [],
    parameters: parameters(),
    trace: [],
    duration_ms: 10,
    created_at: "2026-12-08T00:00:00Z",
    completed_at: "2026-12-08T00:00:00Z",
    replayed: false,
  };
}
function detail(id: string): QuestionDetail {
  return {
    id,
    question: id,
    mode: "extractive",
    status: "completed",
    created_at: "2026-12-08T00:00:00Z",
    completed_at: "2026-12-08T00:00:00Z",
    corpus_revision: 1,
    abstained: false,
    error_code: null,
    error_message: null,
    parameters: parameters(),
    result: answer(id),
    outdated: false,
  };
}
function parameters(): AskParameters {
  return {
    question: "Đổi trả bao lâu?",
    mode: "extractive",
    top_k: 3,
    min_score: 0.18,
    document_ids: [],
    request_id: "stable-request-001",
  };
}
let wrapper: ReturnType<typeof mount>,
  library: ReturnType<typeof useLibrary>,
  questions: ReturnType<typeof useQuestions>;
beforeEach(() => {
  vi.resetAllMocks();
  wrapper = mount(
    defineComponent({
      setup() {
        library = useLibrary();
        questions = useQuestions();
        return () => null;
      },
    }),
  );
  vi.mocked(api.questions).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(api.workspace).mockResolvedValue({
    corpus_revision: 1,
    document_count: 2,
    chunk_count: 2,
    index: null,
  });
});
afterEach(() => wrapper.unmount());
describe("Kho tài liệu", () => {
  it("chọn tất cả ban đầu và tự thêm tài liệu mới khi đang chọn tất cả", async () => {
    vi.mocked(api.documents)
      .mockResolvedValueOnce({ items: [document("a")] })
      .mockResolvedValueOnce({ items: [document("a"), document("b")] });
    await library.refresh();
    expect(library.selectedIds.value).toEqual(["a"]);
    await library.refresh();
    expect(library.selectedIds.value).toEqual(["a", "b"]);
  });
  it("không tự đổi phạm vi khi người dùng chỉ chọn một phần", async () => {
    vi.mocked(api.documents)
      .mockResolvedValueOnce({ items: [document("a"), document("b")] })
      .mockResolvedValueOnce({
        items: [document("a"), document("b"), document("c")],
      });
    await library.refresh();
    library.toggle("b");
    await library.refresh();
    expect(library.selectedIds.value).toEqual(["a"]);
  });
  it("kho stale không được coi là sẵn sàng", async () => {
    vi.mocked(api.documents).mockResolvedValue({ items: [document("a")] });
    vi.mocked(api.workspace).mockResolvedValue({
      corpus_revision: 2,
      document_count: 1,
      chunk_count: 1,
      index: {
        id: "i",
        backend: "tfidf",
        corpus_revision: 1,
        chunk_count: 1,
        dimension: 2,
        created_at: "today",
        state: "stale",
      },
    });
    await library.refresh();
    expect(library.ready.value).toBe(false);
  });
  it("index lỗi không tự đổi thành thành công hoặc giữ spinner", async () => {
    vi.mocked(api.buildIndex).mockRejectedValue(
      new Error("Model chưa chuẩn bị"),
    );
    vi.mocked(api.documents).mockResolvedValue({ items: [] });
    await library.build("sentence_transformers");
    expect(library.error.value).toBe("Model chưa chuẩn bị");
    expect(library.indexing.value).toBe(false);
  });
});
describe("Lượt hỏi và lịch sử", () => {
  it("response lịch sử cũ không ghi đè lượt vừa mở", async () => {
    const old = deferred<QuestionDetail>();
    vi.mocked(api.question).mockImplementation((id) =>
      id === "old" ? old.promise : Promise.resolve(detail(id)),
    );
    const task = questions.select("old");
    await questions.select("new");
    old.resolve(detail("old"));
    await task;
    expect(questions.result.value?.id).toBe("new");
  });
  it("câu trả lời đến muộn không ghi đè lịch sử đang xem", async () => {
    const pending = deferred<AnswerResult>();
    vi.mocked(api.ask).mockReturnValue(pending.promise);
    vi.mocked(api.question).mockResolvedValue(detail("history"));
    const task = questions.ask(parameters());
    await questions.select("history");
    pending.resolve(answer("new-answer"));
    await task;
    expect(questions.result.value?.id).toBe("history");
  });
  it("retry giữ request_id và các tham số ban đầu", async () => {
    vi.mocked(api.ask)
      .mockRejectedValueOnce(new Error("Model lỗi"))
      .mockResolvedValueOnce(answer("ok"));
    await questions.ask(parameters());
    await questions.retry();
    expect(api.ask).toHaveBeenNthCalledWith(2, parameters());
  });
  it("chặn bấm gửi trùng trong khi chờ", async () => {
    const pending = deferred<AnswerResult>();
    vi.mocked(api.ask).mockReturnValue(pending.promise);
    const task = questions.ask(parameters());
    expect(await questions.ask(parameters())).toBe(false);
    expect(api.ask).toHaveBeenCalledTimes(1);
    pending.resolve(answer("done"));
    await task;
  });
  it("khi mở lịch sử lỗi không giữ lại câu trả lời của câu trước", async () => {
    vi.mocked(api.question)
      .mockResolvedValueOnce(detail("old"))
      .mockRejectedValueOnce(new Error("Không tìm thấy"));
    await questions.select("old");
    await questions.select("missing");
    expect(questions.result.value).toBeNull();
    expect(questions.error.value).toBe("Không tìm thấy");
  });
});
