import type {
  DatasetDetail,
  Features,
  Report,
  RowsPage,
  RunDetail,
  Workspace,
  Prediction,
} from "./types";
export const features: Features = {
  hour: 10,
  day_of_week: 1,
  active_users: 1700,
  requests_per_minute: 260,
  error_rate: 0.015,
  latency_ms: 170,
  previous_tickets: 105,
};
export function report(): Report {
  const metric = { mae: 5, rmse: 6, r2: 0.8, count: 142 };
  const alert = {
    labeled_rows: 142,
    total_rows: 142,
    alert_count: 7,
    tp: 7,
    fp: 0,
    fn: 4,
    tn: 131,
    precision: 1,
    recall: 7 / 11,
    f1: (2 * (7 / 11)) / (1 + 7 / 11),
  };
  return {
    engine: "aiops-multi-v2",
    sklearn_version: "1.6.1",
    seed: 42,
    dataset_hash: "source",
    feature_order: Object.keys(features),
    anomaly_features: [
      "active_users",
      "requests_per_minute",
      "error_rate",
      "latency_ms",
    ],
    selected_model: "random_forest",
    selection_rule: "validation_mae",
    split: {
      train: {
        count: 432,
        start_at: "",
        end_at: "",
        first_record: 1,
        last_record: 432,
      },
      validation: {
        count: 144,
        start_at: "",
        end_at: "",
        first_record: 434,
        last_record: 577,
      },
      test: {
        count: 142,
        start_at: "",
        end_at: "",
        first_record: 579,
        last_record: 720,
      },
    },
    purged_records: [433, 578],
    validation: {
      hist_gradient_boosting: { ...metric, mae: 4.8 },
      random_forest: metric,
      baseline_naive: { ...metric, mae: 9 },
      baseline_mean: { ...metric, mae: 14 },
    },
    test: {
      hist_gradient_boosting: { ...metric, mae: 4.9 },
      random_forest: metric,
      baseline_naive: { ...metric, mae: 9.2 },
      baseline_mean: { ...metric, mae: 14 },
    },
    test_improvement_percent: 64,
    interval_half_width: 9.5,
    interval_coverage_test: 0.91,
    tail_percent: 5,
    threshold: 0.55,
    high_threshold: 0.65,
    threshold_rule: "raw_score > train_quantile",
    alert_evaluation: { validation: alert, test: alert },
    threshold_curve: [
      {
        tail_percent: 5,
        threshold: 0.55,
        labeled_rows: 142,
        total_rows: 142,
        alert_count: 7,
        precision: 1,
        recall: 7 / 11,
        f1: 0.78,
        tp: 7,
        fp: 0,
        fn: 4,
        tn: 131,
      },
    ],
    drift: {
      overall_status: "stable",
      max_psi: 0.04,
      drifted_features: [],
      moderate_features: [],
      summary: "Phân phối ổn định.",
      features: [],
    },
    feature_stats: {},
    feature_importance: [],
    warnings: [],
  };
}
export function run(id = "run-1", status = "ready"): RunDetail {
  return {
    id,
    dataset_id: "data-1",
    tail_percent: 5,
    status,
    artifact_hash: "sha",
    error: "",
    created_at: "2026-12-09T06:00:00Z",
    finished_at: "",
    duration_ms: 1000,
    report: status === "ready" ? report() : null,
    reviews: [],
    predictions: [],
  };
}
export function dataset(runs = [run()]): DatasetDetail {
  return {
    dataset: {
      id: "data-1",
      title: "720 giờ mô phỏng",
      hash: "source",
      row_count: 720,
      start_at: "",
      end_at: "",
      labeled_rows: 720,
      created_at: "",
      rows: [],
    },
    runs,
    page: 1,
    page_size: 25,
  };
}
export function workspace(): Workspace {
  return {
    datasets: [dataset().dataset],
    features: Object.entries(features).map(([name]) => ({
      name,
      label: name,
      min: 0,
      max: 100000,
      step: 1,
      unit: "",
    })),
    samples: [],
    engine: {
      name: "aiops-multi-v2",
      sklearn_version: "1.6.1",
      models: [
        "baseline_mean",
        "baseline_naive",
        "random_forest",
        "hist_gradient_boosting",
      ],
      drift_method: "PSI",
    },
    ai: {
      provider: "deterministic",
      ready: false,
      model: "deterministic",
      message: "Chạy offline xác định",
    },
  };
}
export function rows(id = "run-1"): RowsPage {
  return {
    run_id: id,
    dataset_hash: "source",
    artifact_hash: "sha",
    total: 142,
    page: 1,
    page_size: 25,
    rows: [
      {
        record: 579,
        observed_at: "2026-09-25T02:00:00Z",
        features: { ...features },
        actual: 100,
        incident: 0,
        split: "test",
        predicted: 105,
        lower_bound: 95.5,
        upper_bound: 114.5,
        baseline: 110,
        absolute_error: 5,
        residual_zscore: 0.8,
        residual_anomaly: false,
        raw_score: 0.6,
        margin: 0.05,
        is_alert: true,
        severity: "warning",
        top_reasons: [
        {
          feature: "latency_ms",
          value: 320,
          train_median: 170,
          zscore: 2.3,
          direction: "high",
        },
      ],
        review: null,
      },
    ],
  };
}
export function prediction(): Prediction {
  return {
    id: "prediction-1",
    run_id: "run-1",
    created_at: "",
    features: { ...features },
    result: {
      predicted: 105,
      lower_bound: 95.5,
      upper_bound: 114.5,
      interval_half_width: 9.5,
      baseline: 110,
      selected_model: "random_forest",
      raw_score: 0.6,
      threshold: 0.55,
      margin: 0.05,
      is_alert: true,
      severity: "warning",
      top_reasons: [
        {
          feature: "latency_ms",
          value: 320,
          train_median: 170,
          zscore: 2.3,
          direction: "high",
        },
      ],
      deviations: [],
      warnings: [],
      interpretation: "Không phải quan hệ nhân quả.",
      artifact_hash: "sha",
      reference_test_mae: 5,
    },
  };
}
