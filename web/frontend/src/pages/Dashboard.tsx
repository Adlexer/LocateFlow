import { useEffect, useState } from "react";
import { Button, Card, Col, Row, Space, Statistic, Table, Tag, Typography } from "antd";
import {
  DatabaseOutlined,
  FileTextOutlined,
  HddOutlined,
  PlayCircleOutlined,
  SyncOutlined,
} from "@ant-design/icons";
import { api, Convergence, Dataset, Model, Run } from "../api";
import { href } from "../router";

const STATE_COLOR: Record<string, string> = {
  COMPLETED: "success",
  RUNNING: "processing",
  WAITING_REVIEW: "warning",
  REVIEWING: "warning",
  FAILED: "error",
  CANCELLED: "default",
  ROLLED_BACK: "default",
  CREATED: "default",
  QUEUED: "processing",
  WAITING_TRAINING: "processing",
  TRAINING: "processing",
  EVALUATING: "processing",
};

export default function Dashboard() {
  const [health, setHealth] = useState("loading");
  const [runs, setRuns] = useState<Run[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [conv, setConv] = useState<Convergence | null>(null);

  useEffect(() => {
    api<{ status: string }>("GET", "/api/health").then((h) => setHealth(h.status)).catch(() => setHealth("unreachable"));
    api<Run[]>("GET", "/api/runs").then(setRuns).catch(() => setRuns([]));
    api<Model[]>("GET", "/api/models").then(setModels).catch(() => setModels([]));
    api<Dataset[]>("GET", "/api/datasets").then(setDatasets).catch(() => setDatasets([]));
    api<Convergence>("GET", "/api/convergence").then(setConv).catch(() => setConv(null));
  }, []);

  const latest = [...runs].reverse().slice(0, 10);
  const waitingReview = runs.filter((r) => ["WAITING_REVIEW", "REVIEWING"].includes(r.state));
  const activeModels = models.filter((m) => ["VALIDATED", "RELEASED", "ACTIVE"].includes(m.state));

  const columns = [
    { title: "Run ID", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
    { title: "State", dataIndex: "state", render: (v: string) => <Tag color={STATE_COLOR[v] ?? "default"}>{v}</Tag> },
    { title: "Stages", dataIndex: "stages", render: (v: string[]) => <span style={{ fontSize: 12 }}>{v.join(" · ")}</span> },
    { title: "Created", dataIndex: "created_at", render: (v: string) => <span style={{ fontSize: 12 }}>{v.slice(0, 19)}</span> },
  ];

  return (
    <div>
      <Row gutter={16}>
        <Col span={6}><Card><Statistic title="Runs" value={runs.length} prefix={<PlayCircleOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="Models" value={models.length} prefix={<HddOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="Datasets" value={datasets.length} prefix={<DatabaseOutlined />} /></Card></Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="收敛状态"
              value={conv?.status ?? "-"}
              valueStyle={{ fontSize: 20 }}
            />
            <div style={{ fontSize: 12, color: "#888" }}>
              连续通过 {conv?.consecutive_passes ?? 0}/{conv?.required_consecutive ?? "-"} 轮
            </div>
          </Card>
        </Col>
      </Row>

      <Card title="快捷操作" style={{ marginTop: 16 }}>
        <Space wrap>
          <Button type="primary" icon={<PlayCircleOutlined />} href={href("runs")}>新建 Run（全流程闭环起点）</Button>
          <Button icon={<SyncOutlined />} href={href("review")} disabled={waitingReview.length === 0}>
            进入审核（{waitingReview.length} 个待审 Run）
          </Button>
          <Button icon={<FileTextOutlined />} href={href("reports")}>Reports（自动报告）</Button>
          <Button href={href("settings")}>Settings（运行环境）</Button>
        </Space>
      </Card>

      <Card
        title="最新 Runs"
        style={{ marginTop: 16 }}
        extra={<a href={href("runs")}>全部 Runs →</a>}
      >
        <Table rowKey="id" size="small" columns={columns} dataSource={latest} pagination={false} />
      </Card>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="模型状态（VALIDATED / RELEASED / ACTIVE）" size="small">
            {activeModels.length === 0 ? (
              <Typography.Text type="secondary">暂无已验收模型</Typography.Text>
            ) : (
              <Space direction="vertical" style={{ width: "100%" }}>
                {activeModels.map((m) => (
                  <div key={m.kind + m.id}>
                    <Tag color={m.kind === "teacher" ? "purple" : "blue"}>{m.kind}</Tag>
                    <code>{m.id}</code> <Tag color="success">{m.state}</Tag>
                    {m.metrics?.mAP50 != null && <span style={{ fontSize: 12, marginLeft: 8 }}>mAP50={m.metrics.mAP50}</span>}
                  </div>
                ))}
              </Space>
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card title="环境" size="small">
            <p style={{ margin: 0 }}>Control Plane：<Tag color={health === "ok" ? "success" : "error"}>{health}</Tag></p>
            <p style={{ margin: "8px 0 0" }}>运行时分派：WSL first → Windows conda fallback（见 reports/12）</p>
          </Card>
        </Col>
      </Row>
    </div>
  );
}
