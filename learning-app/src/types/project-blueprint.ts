import type { DiagramDefinition } from "../services/project-diagrams";

export interface ProjectPlanPhase {
  id: string;
  title: string;
  status: string;
  statusNote: string;
  reportPath: string;
  tasks: string[];
  acceptance: string;
  commit: string;
}
export interface ProjectBlueprintLayer {
  id: string;
  name: string;
  role: string;
  boundary: string;
  phase: string;
  files: { path: string; note: string; available: boolean }[];
}
export interface ProjectBlueprint {
  projectId: string;
  sourcePath: string;
  sourceHash: string;
  revision: number;
  goal: string;
  scope: { included: string; later: string }[];
  deliveries: { name: string; required: string; deferred: string }[];
  journey: string[];
  phases: ProjectPlanPhase[];
  diagram: DiagramDefinition;
  layers: ProjectBlueprintLayer[];
}
