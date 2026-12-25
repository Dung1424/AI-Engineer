import type { Catalog, Flashcard, SearchEntry } from "../types";

export const readerPath = (path: string) =>
  "/read/" + path.split("/").map(encodeURIComponent).join("/");
export const projectPath = (id: string) => "/projects/" + encodeURIComponent(id);
export const filePath = (path: string) =>
  "/content/files/" + path.split("/").map(encodeURIComponent).join("/");
export const normalize = (text: string) =>
  text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
const cache = new Map<string, Promise<string>>();
async function fetchChecked(url: string) {
  let response: Response;
  try {
    response = await fetch(url);
  } catch {
    throw new Error(
      "Không kết nối được với AI Path. Kiểm tra ứng dụng học còn chạy trên máy, rồi bấm thử lại. Ghi chú và tiến độ đã lưu vẫn được giữ.",
    );
  }
  if (response.status === 404)
    throw new Error(
      "Chưa tìm thấy nội dung này. Cập nhật bộ tài liệu rồi thử lại.",
    );
  if (!response.ok)
    throw new Error("Máy chủ chưa tải được nội dung. Bạn bấm thử lại nhé.");
  if (
    response.headers.get("content-type")?.includes("text/html") &&
    !url.toLowerCase().endsWith(".html")
  )
    throw new Error(
      "Nội dung chưa có trong bộ tài liệu đang chạy. Cập nhật tài liệu rồi thử lại.",
    );
  return response;
}
export async function loadCatalog(): Promise<Catalog> {
  return (await fetchChecked("/content/catalog.json")).json();
}
export function loadText(path: string) {
  if (!cache.has(path))
    cache.set(
      path,
      fetchChecked(filePath(path))
        .then((response) => response.text())
        .catch((error) => {
          cache.delete(path);
          throw error;
        }),
    );
  return cache.get(path)!;
}
let searchPromise: Promise<SearchEntry[]> | undefined;
export function loadSearch() {
  return (searchPromise ??= fetchChecked("/content/search.json")
    .then((response) => response.json())
    .catch((error) => {
      searchPromise = undefined;
      throw error;
    }));
}
let flashcardsPromise: Promise<Flashcard[]> | undefined;
export function loadFlashcards(): Promise<Flashcard[]> {
  return (flashcardsPromise ??= fetchChecked("/content/flashcards.json")
    .then((response) => response.json())
    .catch((error) => {
      flashcardsPromise = undefined;
      throw error;
    }));
}
export function searchEntries(entries: SearchEntry[], query: string) {
  const terms = normalize(query.trim()).split(/\s+/).filter(Boolean);
  if (!terms.length) return [];
  return entries
    .map((entry) => {
      const title = normalize(entry.title),
        text = normalize(entry.text);
      const score = terms.every(
        (term) => title.includes(term) || text.includes(term),
      )
        ? terms.reduce((sum, term) => sum + (title.includes(term) ? 8 : 1), 0) +
          (title.includes(normalize(query)) ? 15 : 0)
        : 0;
      const position = text.indexOf(terms[0]!);
      return {
        ...entry,
        score,
        snippet: entry.text.slice(
          Math.max(0, position - 45),
          Math.max(0, position - 45) + 180,
        ),
      };
    })
    .filter((entry) => entry.score > 0)
    .sort((a, b) => b.score - a.score || a.path.localeCompare(b.path))
    .slice(0, 30);
}
