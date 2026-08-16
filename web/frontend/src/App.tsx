import { useEffect, useState } from "react";
import { Layout, Menu, Tag, Typography } from "antd";
import {
  DashboardOutlined,
  DatabaseOutlined,
  ExperimentOutlined,
  EyeOutlined,
  FileTextOutlined,
  FolderOpenOutlined,
  HddOutlined,
  LineChartOutlined,
  PlayCircleOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { useHashRoute, navigate } from "./router";
import Dashboard from "./pages/Dashboard";
import ProjectsPage from "./pages/ProjectsPage";
import ProjectDetailPage from "./pages/ProjectDetailPage";
import DatasetsPage from "./pages/DatasetsPage";
import DatasetDetailPage from "./pages/DatasetDetailPage";
import RunsPage from "./pages/RunsPage";
import RunDetailPage from "./pages/RunDetailPage";
import ReviewPage from "./ReviewPage";
import TrainingPage from "./pages/TrainingPage";
import ModelsPage from "./pages/ModelsPage";
import EvaluationPage from "./pages/EvaluationPage";
import ReportsPage from "./pages/ReportsPage";
import SettingsPage from "./pages/SettingsPage";

const MENU = [
  { key: "dashboard", icon: <DashboardOutlined />, label: "Dashboard" },
  { key: "projects", icon: <FolderOpenOutlined />, label: "Projects" },
  { key: "datasets", icon: <DatabaseOutlined />, label: "Datasets" },
  { key: "runs", icon: <PlayCircleOutlined />, label: "Runs" },
  { key: "review", icon: <EyeOutlined />, label: "Review" },
  { key: "training", icon: <ExperimentOutlined />, label: "Training" },
  { key: "models", icon: <HddOutlined />, label: "Models" },
  { key: "evaluation", icon: <LineChartOutlined />, label: "Evaluation" },
  { key: "reports", icon: <FileTextOutlined />, label: "Reports" },
  { key: "settings", icon: <SettingOutlined />, label: "Settings" },
];

const TITLES: Record<string, string> = {
  dashboard: "Dashboard",
  projects: "Projects",
  datasets: "Datasets",
  runs: "Runs",
  review: "Review",
  training: "Training",
  models: "Models",
  evaluation: "Evaluation",
  reports: "Reports",
  settings: "Settings",
};

export default function App() {
  const seg = useHashRoute();
  const [health, setHealth] = useState<string>("…");
  const [collapsed, setCollapsed] = useState(false);
  const top = seg[0] || "dashboard";

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then((h) => setHealth(h.status))
      .catch(() => setHealth("unreachable"));
  }, []);

  const go = (key: string) => {
    if (key === "dashboard") navigate();
    else navigate(key);
  };

  let page: React.ReactNode;
  if (top === "projects" && seg[1]) page = <ProjectDetailPage projectId={seg[1]} />;
  else if (top === "datasets" && seg[1]) page = <DatasetDetailPage datasetId={seg[1]} />;
  else if (top === "runs" && seg[1]) page = <RunDetailPage runId={seg[1]} />;
  else if (top === "review" && seg[1]) page = <ReviewPage runId={seg[1]} />;
  else {
    switch (top) {
      case "projects": page = <ProjectsPage />; break;
      case "datasets": page = <DatasetsPage />; break;
      case "runs": page = <RunsPage />; break;
      case "review": page = <ReviewPage />; break;
      case "training": page = <TrainingPage />; break;
      case "models": page = <ModelsPage />; break;
      case "evaluation": page = <EvaluationPage />; break;
      case "reports": page = <ReportsPage />; break;
      case "settings": page = <SettingsPage />; break;
      default: page = <Dashboard />;
    }
  }

  const healthColor = health === "ok" ? "success" : health === "unreachable" ? "error" : "processing";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Layout.Sider theme="dark" width={216} collapsible breakpoint="lg" collapsed={collapsed} onCollapse={setCollapsed}>
        <div style={{
          color: "#fff", height: 56, display: "flex", alignItems: "center",
          justifyContent: collapsed ? "center" : "flex-start",
          padding: collapsed ? 0 : "0 20px", fontSize: 17, fontWeight: 700,
          letterSpacing: 0.5, overflow: "hidden", whiteSpace: "nowrap",
        }}>
          {collapsed ? (
            <span style={{ fontSize: 15 }}>LF</span>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", lineHeight: 1.2 }}>
              <span>LocateFlow</span>
              <span style={{ fontSize: 11, fontWeight: 400, opacity: 0.65, marginTop: 2 }}>Annotation Platform</span>
            </div>
          )}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[top]}
          items={MENU}
          onClick={(e) => go(e.key)}
        />
      </Layout.Sider>
      <Layout>
        <Layout.Header
          style={{
            background: "#fff",
            padding: "0 24px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          <div style={{ flex: 1, minWidth: 0 }}>
            <Typography.Title level={4} ellipsis style={{ margin: 0 }}>
              {TITLES[top] ?? "LocateFlow"}
            </Typography.Title>
          </div>
          <Tag color={healthColor}>control plane: {health}</Tag>
        </Layout.Header>
        <Layout.Content style={{ margin: 16 }}>
          <div style={{ background: "#fff", padding: 24, borderRadius: 8, minHeight: "calc(100vh - 140px)" }}>
            {page}
          </div>
        </Layout.Content>
      </Layout>
    </Layout>
  );
}
