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
  "docs/AI_COST_LATENCY_STACK.md": {
    title: "Chi phí, VRAM, Độ trễ & Chọn Stack AI",
    description:
      "Công thức nhẩm VRAM GPU (7B–70B), ước tính chi phí token, ngân sách độ trễ TTFT/WebRTC và ma trận chọn công nghệ.",
    topic: "Hiệu năng & Chi phí",
    icon: "ChartNoAxesCombined",
    color: "emerald",
    language: "Tiếng Việt",
  },
  "docs/AI_DEBUGGING_PLAYBOOK.md": {
    title: "Sổ tay Gỡ lỗi & Xử lý Sự cố AI",
    description:
      "Tra cứu nhanh theo Triệu chứng → Nguyên nhân gốc → Cách sửa cho ML/DL, RAG, Agent, Voice và Computer Vision.",
    topic: "Gỡ lỗi thực chiến",
    icon: "AlertTriangle",
    color: "rose",
    language: "Tiếng Việt",
  },
  "docs/AI_EVAL_AND_SECURITY.md": {
    title: "Đánh giá (Eval) & An toàn Hệ thống AI",
    description:
      "Bảng Metric chuẩn cho từng bài toán, cách dựng Golden Dataset, LLM-as-a-Judge và checklist bảo mật OWASP LLM.",
    topic: "Eval & Bảo mật",
    icon: "ShieldCheck",
    color: "indigo",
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
      "Tóm lược tiếng Việt đối chiếu 7 chặng học cùng tài liệu tham khảo 17 Phase từ nền tảng tới production.",
    topic: "Lộ trình tham khảo",
    icon: "Map",
    color: "orange",
    language: "Việt – Anh",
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
