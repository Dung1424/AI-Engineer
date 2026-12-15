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
  purposeStory?: {
    title: string;
    introduction: string;
    sections: { title: string; paragraphs: string[] }[];
  };
  flowStory?: {
    title: string;
    introduction: string;
    background?: string;
    chapters: { flowIndex: number; title: string; introduction: string }[];
  };
  runGuide?: {
    introduction: string;
    command: string;
    portReset?: { stopCommand: string; checkCommand: string };
    terminals: { title: string; command: string }[];
    links: { label: string; url: string }[];
    accounts?: {
      description: string;
      entries: { role: string; email: string; password: string }[];
    };
  };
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
