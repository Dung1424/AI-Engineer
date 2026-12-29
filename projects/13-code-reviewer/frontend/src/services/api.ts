import type {
  BenchmarkSummary,
  FolderGroup,
  HealthReady,
  HistoryItem,
  ReviewReport,
  ReviewRequestPayload,
  SamplePrMeta,
  ScopeProfile,
} from "../types";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Lỗi API (${response.status})`;
    try {
      const data = await response.json();
      if (data?.detail) message = String(data.detail);
    } catch {
      /* Bỏ qua nếu body không phải JSON. */
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  return parseResponse<T>(response);
}

export const api = {
  getHealth: () => requestJson<HealthReady>("/api/health/ready"),
  listSamples: async (): Promise<SamplePrMeta[]> => {
    const data = await requestJson<{ samples: SamplePrMeta[] }>("/api/samples");
    return data.samples;
  },
  listReviews: async (): Promise<HistoryItem[]> => {
    const data = await requestJson<{ reviews: HistoryItem[] }>("/api/reviews");
    return data.reviews;
  },
  createReview: (payload: ReviewRequestPayload) =>
    requestJson<ReviewReport>("/api/reviews", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  previewRepoFolders: async (repoPath: string): Promise<FolderGroup[]> => {
    const data = await requestJson<{ folders: FolderGroup[] }>("/api/repo/preview", {
      method: "POST",
      body: JSON.stringify({ repo_path: repoPath }),
    });
    return data.folders;
  },
  uploadRepoReview: async (
    files: Array<{ file: File; path: string }>,
    title: string,
    scopeProfile: ScopeProfile,
    useAi: boolean,
    onReadProgress?: (read: number, total: number) => void,
  ): Promise<ReviewReport> => {
    // Nếu tải lên nhiều file văn bản từ thư mục (không phải .zip), gom thành 1 JSON bundle để vượt hoàn toàn giới hạn multipart & nhanh gấp 10 lần
    const hasZip = files.some((item) => item.path.toLowerCase().endsWith(".zip"));
    if (!hasZip && files.length > 0) {
      const bundleFiles: Array<{ path: string; content: string }> = [];
      const total = files.length;
      for (let i = 0; i < total; i += 1) {
        const item = files[i]!;
        const text = await item.file.text();
        if (text.trim()) {
          bundleFiles.push({ path: item.path, content: text });
        }
        if (onReadProgress && (i === total - 1 || i % 15 === 0)) {
          onReadProgress(i + 1, total);
        }
      }
      return requestJson<ReviewReport>("/api/reviews/upload-bundle", {
        method: "POST",
        body: JSON.stringify({
          title,
          scope_profile: scopeProfile,
          use_ai: useAi,
          files: bundleFiles,
        }),
      });
    }

    const form = new FormData();
    form.append("title", title);
    form.append("scope_profile", scopeProfile);
    form.append("use_ai", useAi ? "true" : "false");
    for (const item of files) {
      form.append("files", item.file, item.path);
    }
    const response = await fetch("/api/reviews/upload", {
      method: "POST",
      body: form,
    });
    return parseResponse<ReviewReport>(response);
  },
  getReview: (id: string) => requestJson<ReviewReport>(`/api/reviews/${id}`),
  deleteReview: (id: string) =>
    requestJson<{ deleted: boolean; id: string }>(`/api/reviews/${id}`, {
      method: "DELETE",
    }),
  clearReviews: () =>
    requestJson<{ cleared: number }>("/api/reviews", {
      method: "DELETE",
    }),
  runBenchmark: (useAi = false) =>
    requestJson<BenchmarkSummary>(`/api/benchmark/run?use_ai=${useAi ? "true" : "false"}`, {
      method: "POST",
    }),
};
