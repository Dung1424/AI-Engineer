import diagrams from "../data/project-diagrams.json";

export interface DiagramDefinition {
  title: string;
  description: string;
  source: string;
}
export interface ProjectDiagrams {
  architecture: DiagramDefinition;
  flows: (DiagramDefinition & {
    stages?: { afterStep: number; diagram: DiagramDefinition }[];
  })[];
}
export const projectDiagrams: Record<string, ProjectDiagrams> = diagrams;
export const diagramsFor = (id: string) => projectDiagrams[id];
