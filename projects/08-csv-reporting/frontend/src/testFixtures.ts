import type {
  Analysis,
  AnalysisDetail,
  DatasetDetail,
  Note,
  Workspace,
} from "./types";
export function dataset(id = "csv-1"): DatasetDetail {
  return {
    dataset: {
      id,
      title: "CSV kiểm thử",
      hash: "hash",
      delimiter: "comma",
      created_at: "",
      row_count: 3,
      columns: [
        {
          name: "category",
          kind: "text",
          missing: 0,
          numbers: 0,
          non_numeric: 3,
          distinct: 2,
        },
        {
          name: "amount",
          kind: "number",
          missing: 0,
          numbers: 3,
          non_numeric: 0,
          distinct: 3,
        },
      ],
      rows: [{ record: 1, line: 2, cells: ["A", "0.1"] }],
    },
    page: 1,
    page_size: 50,
    analyses: [],
  };
}
export function analysis(id = "a1"): Analysis {
  return {
    id,
    dataset_id: "csv-1",
    dataset_hash: "hash",
    created_at: "",
    query: {
      metric: "sum",
      value_column: "amount",
      group_by: "category",
      invalid_policy: "reject",
      filters: [],
    },
    result: {
      engine: "test",
      total_rows: 3,
      matched_rows: 3,
      used_rows: 3,
      filtered_rows: 0,
      missing_rows: 0,
      invalid_rows: 0,
      overall: { exact: "3/10", display: "0.3", rounded: false },
      groups: [
        {
          id: "g001",
          key: "A",
          missing: false,
          count: 2,
          value: { exact: "3/10", display: "0.3", rounded: false },
          records: [1, 2],
        },
      ],
      excluded: [],
      facts: [{ id: "coverage", text: "Có 3 dòng nguồn." }],
      warnings: [],
    },
  };
}
export function note(id = "n1", status = "ready"): Note {
  return {
    id,
    analysis_id: "a1",
    provider: "template",
    status,
    selected_fact_ids: status === "ready" ? ["coverage"] : [],
    engine: "test",
    fingerprint: "test",
    error: "",
    revision: 0,
    review_status: "draft",
    review_note: "",
    created_at: "",
  };
}
export function detail(id = "a1", notes: Note[] = []): AnalysisDetail {
  return { analysis: analysis(id), notes };
}
export function workspace(): Workspace {
  return {
    datasets: [dataset().dataset],
    ollama: { ready: false, model: "test", digest: "" },
    samples: [],
  };
}
