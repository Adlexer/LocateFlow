import { useEffect, useState } from "react";
import { Button, Card, Col, Row, Space, Table, Tag, Typography } from "antd";
import { ExperimentOutlined, PlayCircleOutlined } from "@ant-design/icons";
import { api, Model, Run } from "../api";
import { href } from "../router";

const TRAIN_STAGES = ["YOLO_TRAIN", "TEACHER_TRAIN"];

export default function TrainingPage() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [err, setErr] = useState("");

  const reload = () => {
    api<Run[]>("GET", "/api/runs").then(setRuns).catch((e) => setErr(String(e)));
    api<Model[]>("GET", "/api/models").then(setModels).catch(() => {});
  };
  useEffect(() => { reload(); }, []);

  const trainRuns = runs.filter((r) => r.stages.some((s) => TRAIN_STAGES.includes(s))).reverse();
  const trainingModels = models.filter((m) => ["TRAINING", "CANDIDATE"].includes(m.state));

  const start = (id: string) => {
    api<Run>("POST", "/api/runs/" + id + "/start")
      .then(() => reload())
      .catch((e) => setErr(String(e)));
  };

  return (
    <div>
      <Typography.Title level={4}>Training（训练）</Typography.Title>
      <Typography.Paragraph type="secondary">
        训练作为 Run 内的 YOLO_TRAIN / TEACHER_TRAIN 阶段执行（GPU 由 scheduler 全局锁保护，§1.15）。教师 LoRA 训练经 WSL 后端派发（reports/12）。
      </Typography.Paragraph>

      <Row gutter={16}>
        <Col span={12}>
          <Card title={"包含训练阶段的 Runs（" + trainRuns.length + "）"} size="small">
            {trainRuns.length === 0 ? (
              <Typography.Text type="secondary">（暂无训练 Run）</Typography.Text>
            ) : (
              <Table
                rowKey="id"
                size="small"
                pagination={false}
                dataSource={trainRuns}
                columns={[
                  { title: "Run", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
                  { title: "State", dataIndex: "state", render: (v: string) => <Tag>{v}</Tag> },
                  {
                    title: "训练阶段",
                    dataIndex: "stage_results",
                    render: (_: unknown, r: Run) => TRAIN_STAGES.filter((s) => r.stages.includes(s)).map((s) => {
                      const st = r.stage_results?.[s]?.status ?? "pending";
                      return <Tag key={s} color={st === "EXECUTED" ? "success" : st === "FAILED" ? "error" : "processing"}>{s}:{st}</Tag>;
                    }),
                  },
                  {
                    title: "操作",
                    render: (_: unknown, r: Run) =>
                      ["CREATED", "FAILED", "WAITING_REVIEW", "REVIEWING"].includes(r.state) ? (
                        <Button size="small" icon={<PlayCircleOutlined />} onClick={() => start(r.id)}>启动/继续</Button>
                      ) : null,
                  },
                ]}
              />
            )}
          </Card>
        </Col>
        <Col span={12}>
          <Card title={"训练中/候选模型（" + trainingModels.length + "）"} size="small">
            {trainingModels.length === 0 ? (
              <Typography.Text type="secondary">（暂无 TRAINING / CANDIDATE 模型）</Typography.Text>
            ) : (
              <Space direction="vertical" style={{ width: "100%" }}>
                {trainingModels.map((m) => (
                  <div key={m.kind + m.id}>
                    <Tag color={m.kind === "teacher" ? "purple" : "blue"}>{m.kind}</Tag>
                    <code>{m.id}</code> <Tag>{m.state}</Tag>
                    {m.metrics?.mAP50 != null && <span style={{ fontSize: 12, marginLeft: 8 }}>mAP50={m.metrics.mAP50}</span>}
                    {m.run_id && <span style={{ fontSize: 12, marginLeft: 8 }}>run=<a href={href("runs", m.run_id)}>{m.run_id}</a></span>}
                  </div>
                ))}
              </Space>
            )}
          </Card>
        </Col>
      </Row>
      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
      <Typography.Paragraph style={{ marginTop: 12 }}>
        <ExperimentOutlined /> 提示：训练进度与 GPU 占用请在 Run Detail 的“阶段结果”与 Logs 中查看。
      </Typography.Paragraph>
    </div>
  );
}
