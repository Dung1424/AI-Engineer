import { inject, type InjectionKey } from "vue";
import type { Catalog } from "./types";
import type { LearningStore } from "./composables/useLearning";
export const catalogKey: InjectionKey<Catalog> = Symbol("catalog");
export const learningKey: InjectionKey<LearningStore> = Symbol("learning");
export function useCatalog() {
  const value = inject(catalogKey);
  if (!value) throw new Error("Chưa có mục lục.");
  return value;
}
export function useLearning() {
  const value = inject(learningKey);
  if (!value) throw new Error("Chưa có tiến độ.");
  return value;
}
