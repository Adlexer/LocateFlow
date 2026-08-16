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
  data_root?: string | null;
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

// ---- stage chain metadata (must mirror backend run_service._STAGE_REQUIRES) ----
export const STAGE_LABEL: Record<string, string> = {
  SAMPLE: "SAMPLE（数据采样）",
  TEACHER_ANNOTATE: "TEACHER_ANNOTATE（教师标注）",
  CROSSCHECK: "CROSSCHECK（交叉校验）",
  REVIEW: "REVIEW（人工审核）",
  BUILD_GT: "BUILD_GT（构建真值标注）",
  YOLO_TRAIN: "YOLO_TRAIN（学生训练）",
  EVALUATE: "EVALUATE（评估）",
  TEACHER_FEEDBACK: "TEACHER_FEEDBACK（教师反馈）",
  TEACHER_TRAIN: "TEACHER_TRAIN（教师训练）",
};

export interface StageRequire {
  stage: string;
  key?: string;
}

export const STAGE_REQUIRES: Record<string, StageRequire[]> = {
  TEACHER_ANNOTATE: [{ stage: "SAMPLE", key: "sample_dir" }],
  CROSSCHECK: [{ stage: "SAMPLE", key: "sample_dir" }],
  REVIEW: [{ stage: "CROSSCHECK" }],
  BUILD_GT: [{ stage: "REVIEW" }],
  TEACHER_FEEDBACK: [{ stage: "BUILD_GT", key: "gt_dir" }],
  TEACHER_TRAIN: [{ stage: "TEACHER_FEEDBACK", key: "recipe_path" }],
};

export interface ChainIssue {
  stage: string;
  producer: string;
  key?: string;
}

export function stageChainIssues(stages: string[], config: Record<string, unknown>): ChainIssue[] {
  const selected = new Set(stages);
  const issues: ChainIssue[] = [];
  for (const s of stages) {
    for (const req of STAGE_REQUIRES[s] ?? []) {
      if (selected.has(req.stage)) continue;
      if (req.key && config[req.key] !== undefined) continue;
      issues.push({ stage: s, producer: req.stage, key: req.key });
    }
  }
  return issues;
}
