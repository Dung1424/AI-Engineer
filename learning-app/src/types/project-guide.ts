export interface ProjectStep {
  title: string;
  actor: string;
  input: string;
  action: string;
  output: string;
  why: string;
  file: string;
  branch: string;
  technicalActor?: string;
  narrative?: string[];
}
export interface ProjectFlow {
  title: string;
  summary: string;
  steps: ProjectStep[];
  example?: string;
}
export interface ProjectGuide {
  id: string;
  purpose: string;
  audience: string;
  outcome: string;
  intent: {
    problem: string;
    manual: string;
    assisted: string;
    aiRole: string;
    learningGoal: string;
    comparison: { projectId: string; difference: string };
  };
  scenario: {
    title: string;
    input: string;
    action: string;
    output: string;
    verify: string;
  };
  concepts: { term: string; meaning: string; example: string }[];
  flows: ProjectFlow[];
  layers: {
    name: string;
    role: string;
    files: { path: string; lookFor: string }[];
  }[];
  storage: { name: string; content: string; lifecycle: string }[];
  ai: {
    role: string;
    training: string;
    inference: string;
    available: string;
    limits: string[];
  };
  practice: {
    title: string;
    action: string;
    observe: string;
    explanation: string;
  }[];
  troubleshooting: { symptom: string; cause: string; check: string }[];
}
