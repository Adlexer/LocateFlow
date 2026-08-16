import { useEffect, useState } from "react";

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

export default function App() {
  const [health, setHealth] = useState<string>("loading");
  const [projects, setProjects] = useState<ProjectRow[]>([]);
  const [datasets, setDatasets] = useState<DatasetRow[]>([]);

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
  }, []);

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