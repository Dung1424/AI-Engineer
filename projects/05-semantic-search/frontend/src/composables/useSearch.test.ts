import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../services/api";
import { useSearch } from "./useSearch";
import type { SearchResponse, Workspace } from "../types";

vi.mock("../services/api", () => ({
  api: {
    workspace: vi.fn(),
    seed: vi.fn(),
    index: vi.fn(),
    search: vi.fn(),
    searchByImage: vi.fn(),
    remove: vi.fn(),
  },
}));

const workspace: Workspace = {
  user: {
    id: "u1",
    email: "admin@may.vn",
    name: "Admin",
    role: "admin",
    workspace_id: "ws-1",
  },
  assets: [
    {
      id: "a",
      kind: "text",
      title: "Tài liệu",
      body: "Đổi trả",
      tags: ["chính sách"],
      created_at: "2026-12-09",
    },
  ],
  tags: ["chính sách"],
  collections: [
    {
      kind: "text",
      revision: 1,
      indexed_revision: 1,
      fingerprint: "text-model",
      indexed_at: "now",
    },
    {
      kind: "image",
      revision: 0,
      indexed_revision: -1,
      fingerprint: "",
      indexed_at: "",
    },
  ],
  models: {
    text: { ready: true, fingerprint: "text-model", dimension: 384 },
    image: { ready: true, fingerprint: "image-model", dimension: 512 },
  },
};

const result: SearchResponse = {
  results: [],
  mode: "text",
  strategy: "hybrid",
  query: "x",
  source_id: null,
  revision: 1,
  fingerprint: "text-model",
  candidate_assets: 1,
  candidate_vectors: 1,
  dimension: 384,
  duration_ms: 16,
  metric: "hybrid_rrf",
  aggregation: "max_chunk_score",
};

beforeEach(() => {
  vi.mocked(api.workspace).mockResolvedValue(structuredClone(workspace));
});
afterEach(() => vi.resetAllMocks());

describe("Trạng thái tìm kiếm", () => {
  it("chỉ cho biết sẵn sàng khi revision và model đều khớp", async () => {
    const state = useSearch();
    state.changeMode("text");
    await state.load();
    expect(state.indexed.value).toBe(true);
    state.workspace.value!.collections[0]!.revision = 2;
    expect(state.indexed.value).toBe(false);
  });

  it("bỏ kết quả cũ sau khi thư viện đổi ở lần tải lại", async () => {
    const state = useSearch();
    await state.load();
    state.response.value = result;
    vi.mocked(api.workspace).mockResolvedValue({
      ...workspace,
      collections: [{ ...workspace.collections[0]!, revision: 2 }],
    });
    await state.load();
    expect(state.response.value).toBeNull();
  });

  it("không để phản hồi cũ ở lại khi tìm thất bại", async () => {
    const state = useSearch();
    state.changeMode("text");
    state.response.value = result;
    state.query.value = "Câu mới";
    vi.mocked(api.search).mockRejectedValue(new Error("Chỉ mục cũ"));
    await state.search();
    expect(state.response.value).toBeNull();
    expect(state.error.value).toBe("Chỉ mục cũ");
    expect(state.query.value).toBe("Câu mới");
  });

  it("chặn thao tác thứ hai khi đang đợi model", async () => {
    const state = useSearch();
    state.changeMode("text");
    let finish: (value: SearchResponse) => void;
    vi.mocked(api.search).mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    const pending = state.search();
    await state.search();
    state.changeMode("similar");
    expect(api.search).toHaveBeenCalledTimes(1);
    expect(state.mode.value).toBe("text");
    finish!(result);
    await pending;
    expect(state.busy.value).toBe("");
  });

  it("xóa kết quả khi đổi chế độ và bật/tắt lọc thẻ đúng", async () => {
    const state = useSearch();
    await state.load();
    state.response.value = result;
    state.toggleTag("chính sách");
    expect(state.selectedTags.value).toEqual(["chính sách"]);
    state.changeMode("description");
    expect(state.response.value).toBeNull();
    expect(state.kind.value).toBe("image");
    state.toggleTag("chính sách");
    expect(state.selectedTags.value).toEqual([]);
  });

  it("phân quyền canEdit đúng theo vai trò viewer vs editor", async () => {
    const state = useSearch();
    vi.mocked(api.workspace).mockResolvedValue({
      ...workspace,
      user: { ...workspace.user!, role: "viewer" },
    });
    await state.load();
    expect(state.canEdit.value).toBe(false);
  });
});
