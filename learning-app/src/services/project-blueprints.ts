import data from "../generated/project-blueprints.json";
import type { ProjectBlueprint } from "../types/project-blueprint";

export const projectBlueprints: Record<string, ProjectBlueprint> = data;
export const blueprintFor = (projectId: string) => projectBlueprints[projectId];
