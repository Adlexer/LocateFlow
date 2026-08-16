export interface StageResult {
  status: string;
  error?: string | null;
  outputs: Record<string, any>;
}

export interface Run {
  id: string;
  project_id: string;
  state: string;
  stages: string[];
  config: Record<string, any>;
  created_at: string;
  dataset_version?: string | null;
  teacher_version?: string | null;
  student_version?: string | null;
  stage_results?: Record<string, StageResult>;
}

export interface Model {
  id: string;
  kind: string;
  state: string;
  run_id?: string | null;
  checkpoint?: string | null;
  recipe?: Record<string, any>;
  metrics?: Record<string, any>;
  regression?: { passed: boolean; detail: Record<string, any> };
  history?: { from: string; to: string; ts: string }[];
}

export interface Dataset {
  dataset_id: string;
  version: string;
  project_id?: string | null;
  purpose: string;
  sha256?: string | null;
  manifest_path: string;
}

export interface Convergence {
  status: string;
  consecutive_passes: number;
  required_consecutive: number;
  rounds: { metrics: any; pass: any }[];
}

export const ALL_STAGES = [
  "SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT",
  "YOLO_TRAIN", "EVALUATE", "TEACHER_FEEDBACK", "TEACHER_TRAIN",
];

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(path, {
    method,
    headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    let detail = r.statusText;
    try {
      const d = await r.json();
      detail = d.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(`${method} ${path} -> ${r.status}: ${detail}`);
  }
  return r.json();
}

export function fmtJSON(v: unknown): string {
  return v === undefined || v === null ? "-" : JSON.stringify(v);
}