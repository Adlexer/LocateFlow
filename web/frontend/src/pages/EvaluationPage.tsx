import { useEffect, useState } from "react";
import { Card, Col, Row, Space, Table, Tag, Typography } from "antd";
import { api, Model, Run } from "../api";
import { href } from "../router";

export default function EvaluationPage() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<Run[]>("GET", "/api/runs").then(setRuns).catch((e) => setErr(String(e)));
    api<Model[]>("GET", "/api/models").then(setModels).catch(() => {});
  }, []);

  const evalRuns = runs.filter((r) => r.stages.includes("EVALUATE") && r.stage_results?.EVALUATE?.outputs?.metrics).reverse();
  const evaluated = models.filter((m) => m.metrics && Object.keys(m.metrics).length > 0);

  return (
    <div>
      <Typography.Title level={4}>Evaluation（评估）</Typography.Title>
      <Typography.Paragraph type="secondary">
        学生/教师模型评估结果汇总：mAP50 / mAP50-95 / Precision / Recall。完整评估在 Run Detail 的阶段结果中。
      </Typography.Paragraph>

      <Row gutter={16}>
        <Col span={12}>
          <Card title={"Run 评估指标（" + evalRuns.length + "）"} size="small">
            {evalRuns.length === 0 ? (
              <Typography.Text type="secondary">（暂无已评估 Run）</Typography.Text>
            ) : (
              <Table
                rowKey="id"
                size="small"
                pagination={false}
                dataSource={evalRuns}
                columns={[
                  { title: "Run", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
                  { title: "mAP50", dataIndex: ["stage_results", "EVALUATE", "outputs", "metrics", "mAP50"], render: (v: unknown) => (v ?? "-") as React.ReactNode },
                  { title: "mAP50-95", dataIndex: ["stage_results", "EVALUATE", "outputs", "metrics", "mAP50_95"], render: (v: unknown) => (v ?? "-") as React.ReactNode },
                  { title: "P", dataIndex: ["stage_results", "EVALUATE", "outputs", "metrics", "precision"], render: (v: unknown) => (v ?? "-") as React.ReactNode },
                  { title: "R", dataIndex: ["stage_results", "EVALUATE", "outputs", "metrics", "recall"], render: (v: unknown) => (v ?? "-") as React.ReactNode },
                ]}
              />
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card title={"已注册模型指标（" + evaluated.length + "）"} size="small">
            {evaluated.length === 0 ? (
              <Typography.Text type="secondary">（暂无带指标模型）</Typography.Text>
            ) : (
              <Space direction="vertical" style={{ width: "100%" }}>
                {evaluated.map((m) => (
                  <div key={m.kind + m.id}>
                    <Tag color={m.kind === "teacher" ? "purple" : "blue"}>{m.kind}</Tag>
                    <code>{m.id}</code> <Tag>{m.state}</Tag>
                    <span style={{ fontSize: 12, marginLeft: 8 }}>
                      mAP50={m.metrics?.mAP50} · mAP50-95={m.metrics?.mAP50_95} · P={m.metrics?.precision} · R={m.metrics?.recall}
                    </span>
                  </div>
                ))}
              </Space>
            )}
          </Card>
        </Col>
      </Row>
      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
    </div>
  );
}
