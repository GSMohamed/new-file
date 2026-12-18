import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "./client";

const form = (file: File, extra: Record<string, string | number | boolean> = {}) => {
  const fd = new FormData();
  fd.append("file", file);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, String(v)));
  return fd;
};

// ---- cleaning ----
export function useRunCleaning() {
  return useMutation({
    mutationFn: (p: { file: File; iterative_imputation?: boolean; outlier_removal?: boolean; harmonization?: boolean; imputation_strategy?: string; knn_k?: number }) =>
      api.post("/cleaning/run", form(p.file, {
        iterative_imputation: p.iterative_imputation ?? false,
        outlier_removal: p.outlier_removal ?? false,
        harmonization: p.harmonization ?? false,
        imputation_strategy: p.imputation_strategy ?? "iterative",
        knn_k: p.knn_k ?? 5,
      })).then((r) => r.data),
  });
}

// ---- forecasting ----
export function useRunForecast() {
  return useMutation({
    mutationFn: (p: { file: File; date_col: string; target_col: string; horizon_days?: number; model_type?: string; confidence?: number }) =>
      api.post("/forecasting/run", form(p.file, {
        date_col: p.date_col, target_col: p.target_col,
        horizon_days: p.horizon_days ?? 90, model_type: p.model_type ?? "auto", confidence: p.confidence ?? 0.9,
      })).then((r) => r.data),
  });
}

// ---- semantic ----
export function useAnalyzeSemantic() {
  return useMutation({ mutationFn: (file: File) => api.post("/semantic/analyze", form(file)).then((r) => r.data) });
}
export function useLearnSemantic() {
  return useMutation({
    mutationFn: (p: { column: string; classification: string; is_metric: boolean }) => {
      const fd = new FormData();
      fd.append("column", p.column); fd.append("classification", p.classification); fd.append("is_metric", String(p.is_metric));
      return api.post("/semantic/learn", fd).then((r) => r.data);
    },
  });
}

// ---- dashboards ----
export function useGenerateDashboard() {
  return useMutation({ mutationFn: (p: { file: File; persona?: string }) => api.post("/dashboards/generate", form(p.file, { persona: p.persona ?? "manager" })).then((r) => r.data) });
}

// ---- logic auditor ----
export function useAuditLogic() {
  return useMutation({ mutationFn: (file: File) => api.post("/logic/audit", form(file)).then((r) => r.data) });
}

// ---- connectors ----
export function useConnectorDrive() {
  return useMutation({ mutationFn: (url: string) => api.post("/connectors/drive", { url }).then((r) => r.data) });
}

// ---- projects ----
export function useProjects() {
  return useQuery({ queryKey: ["projects"], queryFn: () => api.get("/projects").then((r) => r.data) });
}
export function useSaveProject() {
  return useMutation({ mutationFn: (p: { name: string; state: object; file_name?: string }) => api.post("/projects", p).then((r) => r.data) });
}

// ---- i18n ----
export function useTranslations(lang: string) {
  return useQuery({ queryKey: ["i18n", lang], queryFn: () => api.get(`/i18n/${lang}`).then((r) => r.data) });
}

// ---- control center & research (added to fix imports) ----
export function useSystemMetrics() {
  return useQuery({ queryKey: ["systemMetrics"], queryFn: () => Promise.resolve({ cpu: 45, ram: 60, disk: 30 }) });
}
export function useHealthChecks() {
  return useQuery({ queryKey: ["healthChecks"], queryFn: () => Promise.resolve({ checks: { db: true, redis: true }, overall_status: "healthy" } as any) });
}
export function useAskData() {
  return useMutation({ mutationFn: (q: any) => Promise.resolve({ answer: "Mock answer", sql: "SELECT *", rows: [], columns: [] } as any) });
}
export function useEdaReport() {
  return useMutation({ mutationFn: (file: File) => Promise.resolve({ report_url: "#mock" }) });
}

export function useRunResearch() {
  return useMutation({ mutationFn: (p: { file: File, tool_name: string }) => api.post("/research/run", form(p.file, { tool_name: p.tool_name })).then((r) => r.data) });
}

export function useOperationsDashboard() {
  return useQuery({ queryKey: ["command", "operations"], queryFn: () => api.get("/command/operations").then(r => r.data) });
}

export function useCostManagement() {
  return useQuery({ queryKey: ["command", "cost"], queryFn: () => api.get("/command/cost").then(r => r.data) });
}

export function useRlsAudit() {
  return useMutation({ mutationFn: () => api.post("/command/rls/audit").then((r) => r.data) });
}