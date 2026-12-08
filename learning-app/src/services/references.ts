import type { Catalog, LearningDocument } from "../types";

interface ReferenceDetails {
  title: string;
  description: string;
  topic: string;
  icon: string;
  color: string;
  language: string;
}

const featured: Record<string, ReferenceDetails> = {
  "docs/AI_MODELS_GUIDE.md": {
    title: "Bản đồ các mô hình AI",
    description:
      "Tra cứu các nhóm model, bài toán phù hợp và cách lựa chọn hướng tiếp cận cho một ứng dụng AI.",
    topic: "Model & ứng dụng",
    icon: "BrainCircuit",
    color: "violet",
    language: "Tiếng Việt",
  },
  "docs/AI_OPERATING_MODELS.md": {
    title: "Cách hệ thống AI hoạt động",
    description:
      "Đọc các mô hình hoạt động và luồng xử lý để nối kiến thức đã học với kiến trúc một hệ thống AI.",
    topic: "Kiến trúc & luồng xử lý",
    icon: "Workflow",
    color: "teal",
    language: "Tiếng Việt",
  },
  "docs/GLOSSARY.md": {
    title: "Sổ tay thuật ngữ AI Engineer",
    description:
      "Tra lại những khái niệm và từ viết tắt khi đọc bài, xem code hoặc tìm hiểu một công nghệ mới.",
    topic: "Thuật ngữ",
    icon: "BookOpen",
    color: "blue",
    language: "Tiếng Việt",
  },
  "docs/AI Engineer Roadmap.md": {
    title: "Lộ trình AI Engineer mở rộng",
    description:
      "Tham khảo bức tranh kiến thức rộng hơn và các hướng phát triển sau những chặng nền tảng.",
    topic: "Lộ trình tham khảo",
    icon: "Map",
    color: "orange",
    language: "Tiếng Anh",
  },
  "docs/AI_Engineer_Cam_Nang_Hoc_Tap_Va_Kien_Truc.docx": {
    title: "Cẩm nang học tập & kiến trúc AI Engineer",
    description:
      "Bản Word tổng hợp để lưu, đọc bằng ứng dụng trên máy hoặc dùng làm tài liệu đối chiếu.",
    topic: "Cẩm nang tổng hợp",
    icon: "Files",
    color: "indigo",
    language: "Tiếng Việt",
  },
};

export const isReferenceDocument = (path: string) => path.startsWith("docs/");
export function referenceDetails(document: LearningDocument): ReferenceDetails {
  return (
    featured[document.path] ?? {
      title: document.title,
      description:
        document.excerpt || "Tài liệu tham khảo bổ sung trong kho kiến thức.",
      topic: "Tham khảo",
      icon: "BookOpen",
      color: "blue",
      language: "",
    }
  );
}
export function referenceDocuments(catalog: Catalog) {
  const order = Object.keys(featured);
  return catalog.documents
    .filter(
      (document) =>
        isReferenceDocument(document.path) &&
        ["markdown", "download"].includes(document.kind),
    )
    .map((document) => ({
      document,
      ...referenceDetails(document),
    }))
    .sort((left, right) => {
      const rank = (document: LearningDocument) =>
        order.includes(document.path)
          ? order.indexOf(document.path)
          : order.length;
      return (
        rank(left.document) - rank(right.document) ||
        left.title.localeCompare(right.title, "vi")
      );
    });
}
