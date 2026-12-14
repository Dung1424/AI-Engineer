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
export interface ProjectArchitecture {
  introduction: string;
  diagram: DiagramDefinition;
  components: {
    name: string;
    technology: string;
    responsibility: string;
    location: string;
  }[];
  folders: {
    title: string;
    description: string;
    entries: { path: string; responsibility: string; examplePath: string }[];
  }[];
  groups: {
    title: string;
    description: string;
    units: {
      name: string;
      kind: string;
      responsibility: string;
      dependsOn: string[];
      file: string;
    }[];
  }[];
}
export interface ProjectBlueprint {
  projectId: string;
  sourcePath: string;
  sourceHash: string;
  revision: number;
  currentStatus: string;
  goal: string;
  scope: { included: string; later: string }[];
  deliveries: { name: string; required: string; deferred: string }[];
  journey: string[];
  phases: ProjectPlanPhase[];
  diagram: DiagramDefinition;
  layers: ProjectBlueprintLayer[];
  architecture?: ProjectArchitecture;
}
