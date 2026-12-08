import type { Catalog, SearchEntry } from "../types";

export const readerPath = (path: string) =>
  "/read/" + path.split("/").map(encodeURIComponent).join("/");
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
  const response = await fetch(url);
  if (!response.ok)
    throw new Error("Chưa tải được nội dung. Bạn thử tải lại trang nhé.");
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
