import MarkdownIt from "markdown-it";
import katex from "katex";
import hljs from "highlight.js/lib/core";
import python from "highlight.js/lib/languages/python";
import bash from "highlight.js/lib/languages/bash";
import json from "highlight.js/lib/languages/json";
import javascript from "highlight.js/lib/languages/javascript";
import typescript from "highlight.js/lib/languages/typescript";
import xml from "highlight.js/lib/languages/xml";
import css from "highlight.js/lib/languages/css";
import go from "highlight.js/lib/languages/go";
import sql from "highlight.js/lib/languages/sql";
import type { Catalog } from "../types";
import { filePath, readerPath, normalize } from "./content";

for (const [name, language] of Object.entries({
  python,
  bash,
  json,
  javascript,
  typescript,
  xml,
  css,
  go,
  sql,
}))
  hljs.registerLanguage(name, language);
export function highlight(code: string, language: string) {
  const aliases: Record<string, string> = {
    py: "python",
    sh: "bash",
    shell: "bash",
    js: "javascript",
    ts: "typescript",
    vue: "xml",
    html: "xml",
  };
  const lang = aliases[language] ?? language;
  return hljs.getLanguage(lang)
    ? hljs.highlight(code, { language: lang }).value
    : escapeHtml(code);
}
export function escapeHtml(text: string) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
export function headingSlug(text: string) {
  return (
    "h-" +
    normalize(text)
      .replace(/[^a-z0-9\s-]/g, "")
      .trim()
      .replace(/\s+/g, "-")
  );
}
export interface Heading {
  id: string;
  title: string;
  level: number;
}
export function resolveContentLink(
  current: string,
  href: string,
  catalog: Catalog,
) {
  if (href.startsWith("#"))
    return {
      href:
        "#" + headingSlug(decodeURIComponent(href.slice(1)).replace(/^h-/, "")),
      internal: false,
    };
  if (/^(https?:|mailto:)/i.test(href))
    return { href, internal: false, external: true };
  try {
    const url = new URL(href, "https://content.local/" + current);
    if (url.origin !== "https://content.local")
      return { href: null, internal: false };
    let target = decodeURIComponent(url.pathname.slice(1));
    if (!target || target.endsWith("/")) target += "README.md";
    const document = catalog.documents.find(
      (document) => document.path === target,
    );
    if (!document) return { href: null, internal: false };
    const hash = url.hash
      ? "#" +
        headingSlug(decodeURIComponent(url.hash.slice(1)).replace(/^h-/, ""))
      : "";
    return { href: readerPath(target) + hash, internal: true };
  } catch {
    return { href: null, internal: false };
  }
}
export function renderMarkdown(
  source: string,
  current: string,
  catalog: Catalog,
) {
  const headings: Heading[] = [],
    duplicates = new Map<string, number>();
  const md = new MarkdownIt({ html: false, linkify: true, typographer: false });
  md.inline.ruler.before("escape", "math_inline", (state, silent) => {
    if (state.src[state.pos] !== "$" || state.src[state.pos + 1] === "$")
      return false;
    let end = state.pos + 1;
    while (
      (end = state.src.indexOf("$", end)) >= 0 &&
      state.src[end - 1] === "\\"
    )
      end++;
    if (
      end < 0 ||
      end === state.pos + 1 ||
      state.src.slice(state.pos, end).includes("\n")
    )
      return false;
    if (!silent) {
      const token = state.push("math_inline", "math", 0);
      token.content = state.src.slice(state.pos + 1, end);
    }
    state.pos = end + 1;
    return true;
  });
  md.block.ruler.before("fence", "math_block", (state, start, end, silent) => {
    const first = state.src
      .slice(state.bMarks[start]! + state.tShift[start]!, state.eMarks[start])
      .trim();
    if (!first.startsWith("$$")) return false;
    if (silent) return true;
    let cursor = start,
      content = first.slice(2);
    if (content.endsWith("$$")) content = content.slice(0, -2);
    else {
      while (++cursor < end) {
        const line = state.src.slice(
          state.bMarks[cursor],
          state.eMarks[cursor],
        );
        if (line.trim().endsWith("$$")) {
          content += "\n" + line.slice(0, line.lastIndexOf("$$"));
          break;
        }
        content += "\n" + line;
      }
    }
    const token = state.push("math_block", "math", 0);
    token.content = content;
    token.block = true;
    state.line = Math.min(cursor + 1, end);
    return true;
  });
  const math = (text: string, display: boolean) =>
    katex.renderToString(text, {
      displayMode: display,
      throwOnError: false,
      trust: false,
      strict: "warn",
      maxExpand: 500,
    });
  md.renderer.rules.math_block = (tokens, index) =>
    `<div class="math-block">${math(tokens[index]!.content, true)}</div>`;
  // Renderer nhận token ở vị trí index, không mặc định token đầu tiên của tài liệu.
  md.renderer.rules.math_inline = (tokens, index) =>
    math(tokens[index]!.content, false);
  md.renderer.rules.answer_spoiler_open = () =>
    `<details class="answer-spoiler"><summary><span>Hiện đáp án gợi ý</span><small>Tự trả lời trước khi mở</small></summary><div class="answer-spoiler-body">`;
  md.renderer.rules.answer_spoiler_close = () => `</div></details>`;
  md.renderer.rules.fence = (tokens, index) => {
    const token = tokens[index]!,
      language = token.info.trim().split(/\s+/)[0] ?? "";
    if (language === "mermaid")
      return `<div class="diagram"><div class="diagram-label">SƠ ĐỒ LUỒNG XỬ LÝ</div><div class="diagram-canvas"><pre class="mermaid-source">${escapeHtml(token.content)}</pre></div></div>`;
    const runnable = [
      "python",
      "py",
      "javascript",
      "js",
      "typescript",
      "ts",
      "sql",
      "html",
      "css",
      "json",
    ].includes(language);
    const runButton = runnable
      ? `<button type="button" data-run-code="${index}" data-run-language="${escapeHtml(language)}">Viết & chạy thử</button>`
      : "";
    return `<div class="code-block"><div class="code-toolbar"><span>${escapeHtml(language || "text")}</span><div class="code-actions">${runButton}<button type="button" data-copy-code>Sao chép</button></div></div><pre><code class="hljs">${highlight(token.content, language)}</code></pre></div>`;
  };
  const headingDefault = md.renderer.rules.heading_open;
  md.renderer.rules.heading_open = (tokens, index, options, env, self) => {
    const title = tokens[index + 1]?.content ?? "",
      base = headingSlug(title),
      count = duplicates.get(base) ?? 0;
    duplicates.set(base, count + 1);
    const id = base + (count ? "-" + count : "");
    tokens[index]!.attrSet("id", id);
    headings.push({ id, title, level: Number(tokens[index]!.tag.slice(1)) });
    return headingDefault
      ? headingDefault(tokens, index, options, env, self)
      : self.renderToken(tokens, index, options);
  };
  md.renderer.rules.link_open = (tokens, index, options, env, self) => {
    const token = tokens[index]!,
      original = token.attrGet("href") ?? "",
      resolved = resolveContentLink(current, original, catalog);
    if (resolved.href) {
      token.attrSet("href", resolved.href);
      if (resolved.internal) token.attrSet("data-content-link", "true");
      else if (resolved.external) {
        token.attrSet("target", "_blank");
        token.attrSet("rel", "noopener noreferrer");
      }
    } else {
      token.attrs = token.attrs?.filter(([name]) => name !== "href") ?? null;
      token.attrSet("class", "unavailable-link");
      token.attrSet("aria-disabled", "true");
      token.attrSet(
        "title",
        "Đường dẫn gốc chưa có trong bộ nội dung: " + original,
      );
    }
    return self.renderToken(tokens, index, options);
  };
  const imageDefault = md.renderer.rules.image!;
  md.renderer.rules.image = (tokens, index, options, env, self) => {
    const token = tokens[index]!,
      src = token.attrGet("src") ?? "";
    try {
      const url = new URL(src, "https://content.local/" + current);
      const target = decodeURIComponent(url.pathname.slice(1));
      if (
        url.origin === "https://content.local" &&
        catalog.documents.some((document) => document.path === target)
      )
        token.attrSet("src", filePath(target));
      else if (url.origin === "https://content.local") token.attrSet("src", "");
    } catch {
      token.attrSet("src", "");
    }
    token.attrSet("loading", "lazy");
    return imageDefault(tokens, index, options, env, self);
  };
  const tokens = md.parse(source, {});
  const document = catalog.documents.find((item) => item.path === current);
  const hasLessonNavigation = catalog.courses.some(
    (course) => course.id === document?.courseId && course.lessonPaths.length,
  );
  // Bản web dùng một thanh chuyển bài chung; giữ nguyên liên kết trong file Markdown gốc.
  if (hasLessonNavigation) {
    for (let index = tokens.length - 3; index >= 0; index--) {
      const opening = tokens[index],
        inline = tokens[index + 1],
        closing = tokens[index + 2];
      if (
        opening?.type !== "paragraph_open" ||
        opening.level !== 0 ||
        inline?.type !== "inline" ||
        closing?.type !== "paragraph_close"
      )
        continue;
      const children = inline.children ?? [];
      let links = 0,
        navigationOnly = true;
      for (let cursor = 0; cursor < children.length; cursor++) {
        const child = children[cursor]!;
        if (child.type === "link_open") {
          const end = children.findIndex(
            (item, position) => position > cursor && item.type === "link_close",
          );
          const label = normalize(
            children
              .slice(cursor + 1, end)
              .map((item) => item.content)
              .join(""),
          );
          const target = resolveContentLink(
            current,
            child.attrGet("href") ?? "",
            catalog,
          );
          if (
            end < 0 ||
            !target.internal ||
            !/^(bai (truoc|tiep)(?:\s|$)|hoc tiep bai(?:\s|$)|muc luc (phan|chang)(?:\s|$))/.test(
              label,
            )
          ) {
            navigationOnly = false;
            break;
          }
          links++;
          cursor = end;
        } else if (
          child.type !== "softbreak" &&
          !(child.type === "text" && /^[\s·|←→«»–—-]*$/.test(child.content))
        ) {
          navigationOnly = false;
          break;
        }
      }
      if (navigationOnly && links) tokens.splice(index, 3);
    }
  }
  if (tokens[0]?.type === "heading_open" && tokens[0].tag === "h1")
    tokens.splice(0, 3);
  // Tự động gom khối "**Đáp án ngắn:**" vào thẻ <details> để người học tự nghĩ trước khi đối chiếu.
  for (let index = 0; index < tokens.length - 2; index++) {
    const opening = tokens[index],
      inline = tokens[index + 1],
      closing = tokens[index + 2];
    if (
      opening?.type !== "paragraph_open" ||
      opening.level !== 0 ||
      inline?.type !== "inline" ||
      closing?.type !== "paragraph_close"
    )
      continue;
    const labelText = normalize(
      (inline.children ?? []).map((child) => child.content).join("").trim(),
    );
    const labelMatch = labelText.match(/^dap an (?:ngan|goi y)\s*:\s*(.*)$/);
    if (!labelMatch) continue;
    let bodyEnd = index + 3;
    let depth = 0;
    while (bodyEnd < tokens.length) {
      const token = tokens[bodyEnd]!;
      if (depth === 0 && (token.type === "heading_open" || token.type === "hr"))
        break;
      depth += token.nesting;
      bodyEnd++;
    }
    if (bodyEnd === index + 3 && !labelMatch[1]) continue;
    const onlyHeadingLabel = !labelMatch[1];
    const TokenCtor = new md.core.State("", md, {}).Token;
    const openToken = new TokenCtor("answer_spoiler_open", "details", 1);
    const closeToken = new TokenCtor("answer_spoiler_close", "details", -1);
    if (onlyHeadingLabel) {
      const inner = tokens.slice(index + 3, bodyEnd);
      tokens.splice(index, bodyEnd - index, openToken, ...inner, closeToken);
      index += inner.length + 1;
    } else {
      const inner = tokens.slice(index, bodyEnd);
      tokens.splice(index, bodyEnd - index, openToken, ...inner, closeToken);
      index += inner.length + 1;
    }
  }
  return { html: md.renderer.render(tokens, md.options, {}), headings };
}
