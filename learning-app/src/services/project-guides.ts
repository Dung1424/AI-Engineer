import guides from "../data/project-guides.json";
import type { ProjectGuide } from "../types/project-guide";

export const projectGuides: ProjectGuide[] = guides;
export const guideFor = (id: string) =>
  projectGuides.find((guide) => guide.id === id);
