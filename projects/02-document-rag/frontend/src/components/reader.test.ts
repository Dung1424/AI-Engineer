import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import DocumentReader from "./DocumentReader.vue";
import { api } from "../services/api";

vi.mock("../services/api", () => ({ api: { document: vi.fn() } }));

describe("Đọc nguồn theo vị trí ký tự backend", () => {
  it("tô đúng quote khi trước đoạn trích có emoji ngoài BMP", async () => {
    vi.mocked(api.document).mockResolvedValue({
      id: "doc-1",
      title: "Giờ mở cửa",
      filename: "hours.txt",
      format: "txt",
      sha256: "a".repeat(64),
      character_count: 15,
      created_at: "2026-12-08T00:00:00Z",
      page_count: 1,
      chunk_count: 1,
      pages: ["📘 Mở lúc 09:00."],
      chunks: [],
    });
    const wrapper = mount(DocumentReader, {
      props: { documentId: null, source: null },
      attachTo: document.body,
    });
    try {
      await wrapper.setProps({
        documentId: "doc-1",
        source: {
          chunk_id: "chunk-1",
          document_id: "doc-1",
          document_title: "Giờ mở cửa",
          document_sha256: "a".repeat(64),
          page: 1,
          start: 9,
          end: 14,
          quote: "09:00",
          score: 0.8,
        },
      });
      await flushPromises();
      expect(wrapper.find("mark").text()).toBe("09:00");
      expect(wrapper.find(".document-text").text()).toContain(
        "📘 Mở lúc 09:00.",
      );
    } finally {
      wrapper.unmount();
    }
  });
});
