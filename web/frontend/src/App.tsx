import { useEffect, useState } from "react";
import ReviewPage from "./ReviewPage";

interface ProjectRow {
  id: string;
  name: string;
  classes: { id: number; name: string }[];
  created_at: string;
}

interface DatasetRow {
  dataset_id: string;
  version: string;
  purpose: string;
  manifest_path: string;
}

interface ConvergenceData {
  status: string;
  consecutive_passes: number;
  required_consecutive: number;
  rounds: { metrics: { round_id: string; teacher_boxes: number; agreement: number; correction_rate: number | null }; pass: { all: boolean } }[];
}
interface RunRow {
  id: string;
  project_id: string;
  state: string;
  stages: string[];
  stage_results?: Record<string, { status: string; error?: string }>;
}

export default function App() {
  const path = window.location.pathname;
  const reviewMatch = path.match(/^\/review\/([^/]+)/);
  if (reviewMatch) return <ReviewPage runId={decodeURIComponent(reviewMatch[1])} />;

  const [health, setHealth] = useState<string>("loading");
  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [datasets, setDatasets] = useState<DatasetRow[]>([]);
  const [runs, setRuns] = useState<RunRow[]>([]);
  const [conv, setConv] = useState<ConvergenceData | null>(null);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then((h) => setHealth(h.status))
      .catch(() => setHealth("unreachable"));
    fetch("/api/projects")
      .then((r) => r.json())
      .then(setProjects)
      .catch(() => setProjects([]));
    fetch("/api/datasets")
      .then((r) => r.json())
      .then(setDatasets)
      .catch(() => setDatasets([]));
    fetch("/api/runs")
      .then((r) => r.json())
      .then(setRuns)
      .catch(() => setRuns([]));
    fetch("/api/convergence")
      .then((r) => r.json())
      .then(setConv)
      .catch(() => setConv(null));
  }, []);

  const startRun = (id: string) =>
    fetch(`/api/runs/${id}/start`, { method: "POST" })
      .then((r) => r.json())
      .then((updated) =>
        setRuns((prev) => prev.map((x) => (x.id === id ? { ...x, ...updated } : x)))
      )
      .catch(() => alert("start failed"));

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: 24 }}>
      <h1>LocateFlow Dashboard</h1>
      <p>Control Plane: <strong>{health}</strong></p>

      <h2>Projects</h2>
      {projects.length === 0 ? (
        <p>（暂无项目）</p>
      ) : (
        <ul>
          {projects.map((p) => (
            <li key={p.id}>
              <code>{p.id}</code> — {p.name} (
              {p.classes.map((c) => c.name).join(", ")})
            </li>
          ))}
        </ul>
      )}

      <h2>Convergence</h2>
      {conv ? (
        <p>
          状态：<strong>{conv.status}</strong>（连续通过 {conv.consecutive_passes}/{conv.required_consecutive} 轮）—— 阈值：修正率&lt;5%、一致率&gt;95%、窗口≥500 框
        </p>
      ) : (
        <p>（暂无收敛数据）</p>
      )}

      <h2>Runs</h2>
      {runs.length === 0 ? (
        <p>（暂无 Run）</p>
      ) : (
        <ul>
          {runs.map((run) => (
            <li key={run.id}>
              <code>{run.id}</code> — {run.state} [{run.stages.join(", ")}]{" "}
              {run.state !== "COMPLETED" && run.state !== "RUNNING" && (
                <button onClick={() => startRun(run.id)}>start</button>
              )}{" "}
              <a href={`/review/${run.id}`}>review</a>
            </li>
          ))}
        </ul>
      )}

      <h2>Datasets</h2>
      {datasets.length === 0 ? (
        <p>（暂无数据集）</p>
      ) : (
        <ul>
          {datasets.map((d) => (
            <li key={d.dataset_id + "/" + d.version}>
              <code>{d.dataset_id}/{d.version}</code> — {d.purpose}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}