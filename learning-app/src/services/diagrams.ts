/** Tuần tự hóa render vì Mermaid dùng cấu hình toàn cục giữa bài đọc và trang dự án. */
let queue: Promise<void> = Promise.resolve();
let sequence = 0;

export function renderDiagram(
  source: string,
  variant: "project" | "lesson" = "project",
) {
  const task = queue.then(async () => {
    const { default: mermaid } = await import("mermaid");
    const project = variant === "project";
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: "strict",
      theme: "base",
      fontFamily: "system-ui, sans-serif",
      flowchart: {
        htmlLabels: false,
        nodeSpacing: 28,
        rankSpacing: 42,
        useMaxWidth: false,
      },
      themeVariables: {
        primaryColor: project ? "#163e65" : "#eef3ff",
        primaryTextColor: project ? "#edf5ff" : "#253454",
        primaryBorderColor: project ? "#32668e" : "#9cb3ed",
        secondaryColor: project ? "#e8f1fb" : "#f5f7ff",
        tertiaryColor: "#f5f8fd",
        lineColor: "#7b94af",
        textColor: "#48617e",
        edgeLabelBackground: "#f5f8fc",
        fontSize: "15px",
      },
    });
    const result = await mermaid.render(
      `ai-path-diagram-${Date.now()}-${sequence++}`,
      source,
    );
    return result.svg;
  });
  queue = task.then(
    () => undefined,
    () => undefined,
  );
  return task;
}
