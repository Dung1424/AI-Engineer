import type { Evidence } from "../types";
export function sourceParts(text: string, evidence?: Evidence) {
  // Backend đếm ký tự Unicode, trong khi String.slice của JavaScript đếm UTF-16.
  const characters = Array.from(text);
  if (
    !evidence ||
    evidence.start < 0 ||
    evidence.end <= evidence.start ||
    evidence.end > characters.length
  )
    return { before: text, highlight: "", after: "" };
  const highlight = characters.slice(evidence.start, evidence.end).join("");
  if (highlight !== evidence.quote)
    return { before: text, highlight: "", after: "" };
  return {
    before: characters.slice(0, evidence.start).join(""),
    highlight,
    after: characters.slice(evidence.end).join(""),
  };
}
