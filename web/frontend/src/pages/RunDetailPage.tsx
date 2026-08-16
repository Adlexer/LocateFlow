import { useCallback, useEffect, useState } from "react";
import {
  App, Button, Card, Descriptions, Form, Input, Modal, Popconfirm, Progress, Select, Skeleton, Space, Tabs, Tag, Typography,
} from "antd";
import {
  DatabaseOutlined, PauseCircleOutlined, PlayCircleOutlined, ReloadOutlined, RollbackOutlined, StopOutlined,
} from "@ant-design/icons";
import { api, Run } from "../api";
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

const DONE = new Set(["EXECUTED", "SKIPPED"]);

function stageSummary(sr?: { status?: string; error?: string | null; outputs?: Record<string, any> }): string {
  if (!sr) return "-";
  const m = sr.outputs?.metrics;
  if (m) return "mAP50=" + m.mAP50 + "  mAP50-95=" + m.mAP50_95 + "  P=" + m.precision + "  R=" + m.recall;
  if (sr.error) return "ERROR: " + sr.error;
  const o = sr.outputs ?? {};
  if (o.best_pt) return "best.pt=" + o.best_pt;
  if (o.gt_dir) return "gt_dir=" + o.gt_dir;
  if (o.total_boxes !== undefined) return "boxes=" + o.total_boxes;
  if (o.cmd) return "cmd=" + String(o.cmd).slice(0, 120);
  const keys = Object.keys(o);
  return keys.length ? keys.map((k) => k + "=" + JSON.stringify(o[k])).join("  ").slice(0, 200) : "-";
}

export default function RunDetailPage({ runId }: { runId: string }) {
  const { message } = App.useApp();
  const [run, setRun] = useState<Run | null>(null);
  const [err, setErr] = useState("");
  const [logs, setLogs] = useState<{ path: string; size: number; tail: string }[]>([]);
  const [logPath, setLogPath] = useState<string>("");
  const [artifacts, setArtifacts] = useState<{ path: string; type: string; size: number | null }[]>([]);
  const [metrics, setMetrics] = useState<{ name: string; content: unknown }[]>([]);
  const [promoteOpen, setPromoteOpen] = useState(false);
  const [promoteForm] = Form.useForm();

  const reload = useCallback(() => {
    api<Run>("GET", "/api/runs/" + encodeURIComponent(runId)).then(setRun).catch((e) => setErr(String(e)));
  }, [runId]);

  useEffect(() => { reload(); }, [reload]);

  useEffect(() => {
    if (!run) return;
    api<{ files: { path: string; size: number; tail: string }[] }>("GET", "/api/runs/" + runId + "/logs")
      .then((d) => { setLogs(d.files); setLogPath((p) => (p && d.files.some((f) => f.path === p) ? p : (d.files[0]?.path ?? ""))); })
      .catch(() => setLogs([]));
    api<{ tree: { path: string; type: string; size: number | null }[] }>("GET", "/api/runs/" + runId + "/artifacts")
      .then((d) => setArtifacts(d.tree)).catch(() => setArtifacts([]));
    api<{ files: { name: string; content: unknown }[] }>("GET", "/api/runs/" + runId + "/metrics")
      .then((d) => setMetrics(d.files)).catch(() => setMetrics([]));
  }, [runId, run]);

  const act = (label: string, path: string) => {
    api<Run>("POST", path)
      .then((updated) => { message.success(label + " 成功 → " + updated.state); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  // ---- 反哺：注册为数据集版本（Q2/Q3 闭环） ----
  const gtReady = run?.stage_results?.BUILD_GT?.status === "EXECUTED";
  const openPromote = () => {
    const dv = run?.dataset_version;
    const m = dv ? /^(.+?)_v\d+$/.exec(dv) : null;
    const base = m ? m[1] : "elevator_tw";
    promoteForm.setFieldsValue({ dataset_id: base + "_gt", version: "v1", purpose: "gt_training" });
    setPromoteOpen(true);
  };
  const submitPromote = () => {
    const v = promoteForm.getFieldsValue();
    api<any>("POST", "/api/runs/" + runId + "/promote-gt", {
      dataset_id: v.dataset_id, version: v.version, purpose: v.purpose,
    })
      .then((res) => {
        message.success("已注册数据集 " + res.dataset_id + "/" + res.version + "（" + res.images + " 图 / " + res.boxes + " 框）");
        setPromoteOpen(false);
      })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  if (err) return <Typography.Text type="danger">{err}</Typography.Text>;
  if (!run) return <Skeleton active />;

  const stages = run.stages;
  const sr = run.stage_results ?? {};
  const doneCount = stages.filter((s) => DONE.has(sr[s]?.status ?? "")).length;
  const currentStage = stages.find((s) => !DONE.has(sr[s]?.status ?? "")) ?? null;
  const progress = stages.length ? Math.round((doneCount / stages.length) * 100) : 0;

  const canStart = ["CREATED", "FAILED", "WAITING_REVIEW", "REVIEWING"].includes(run.state);
  const canCancel = ["CREATED", "QUEUED", "RUNNING", "WAITING_REVIEW", "REVIEWING", "WAITING_TRAINING", "TRAINING", "EVALUATING"].includes(run.state);
  const atReviewGate = ["WAITING_REVIEW", "REVIEWING"].includes(run.state);

  const logFile = logs.find((l) => l.path === logPath);

  const tabs = [
    {
      key: "logs",
      label: "Logs（" + logs.length + "）",
      children: (
        <div>
          {logs.length === 0 ? (
            <Typography.Text type="secondary">（暂无日志文件）</Typography.Text>
          ) : (
            <>
              <Select style={{ width: 420, marginBottom: 12 }} value={logPath} onChange={setLogPath}
                options={logs.map((l) => ({ value: l.path, label: l.path + " (" + l.size + " B)" }))} />
              <pre style={{ background: "#f6f8fa", border: "1px solid #eee", borderRadius: 6, padding: 12, fontSize: 12, maxHeight: 480, overflow: "auto", whiteSpace: "pre-wrap" }}>
                {logFile?.tail || "（空日志）"}
              </pre>
            </>
          )}
        </div>
      ),
    },
    {
      key: "artifacts",
      label: "Artifacts（" + artifacts.filter((a) => a.type === "file").length + "）",
      children: (
        <div>
          {artifacts.length === 0 ? (
            <Typography.Text type="secondary">（暂无 artifacts）</Typography.Text>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <tbody>
                {artifacts.filter((a) => a.type === "file").map((a) => (
                  <tr key={a.path} style={{ borderTop: "1px solid #f0f0f0" }}>
                    <td style={{ padding: "4px 8px" }}><code>{a.path}</code></td>
                    <td style={{ textAlign: "right", color: "#888" }}>{a.size ?? ""} B</td>
                    <td style={{ textAlign: "right" }}>
                      <a href={"/runs/" + runId + "/artifacts/" + a.path} target="_blank" rel="noreferrer">打开 ↗</a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ),
    },
    {
      key: "metrics",
      label: "Metrics（" + metrics.length + "）",
      children: (
        <div>
          {metrics.length === 0 ? (
            <Typography.Text type="secondary">（暂无 metrics 文件；阶段指标见上方“阶段结果”）</Typography.Text>
          ) : (
            metrics.map((m) => (
              <Card key={m.name} size="small" title={m.name} style={{ marginBottom: 12 }}>
                <pre style={{ fontSize: 12, margin: 0, maxHeight: 300, overflow: "auto" }}>{JSON.stringify(m.content, null, 2)}</pre>
              </Card>
            ))
          )}
        </div>
      ),
    },
    {
      key: "report",
      label: "Report",
      children: (
        <div>
          <Typography.Paragraph>
            平台自动报告（progress / result / INDEX）由 Reports 页生成：
          </Typography.Paragraph>
          <Button href={href("reports")}>前往 Reports</Button>
        </div>
      ),
    },
  ];

  return (
    <div>
      <Typography.Title level={4}>
        Run Console：<code>{run.id}</code> <Tag color={STATE_COLOR[run.state] ?? "default"}>{run.state}</Tag>
        <Button size="small" style={{ marginLeft: 12 }} href={href("runs")}>← Runs</Button>
      </Typography.Title>

      <Space wrap style={{ marginBottom: 16 }}>
        {canStart && (
          <Button type="primary" icon={<PlayCircleOutlined />} onClick={() => act("start/continue", "/api/runs/" + runId + "/start")}>
            {run.state === "CREATED" ? "Start" : "Resume"}
          </Button>
        )}
        {run.state === "FAILED" && (
          <Button icon={<ReloadOutlined />} onClick={() => act("retry", "/api/runs/" + runId + "/retry")}>Retry（FAILED → QUEUED）</Button>
        )}
        {atReviewGate && (
          <Button icon={<PauseCircleOutlined />} onClick={() => act("pause", "/api/runs/" + runId + "/pause")}>Pause（审核门控）</Button>
        )}
        {canCancel && (
          <Popconfirm title="取消该 Run？" onConfirm={() => act("cancel", "/api/runs/" + runId + "/cancel")}>
            <Button danger icon={<StopOutlined />}>Cancel</Button>
          </Popconfirm>
        )}
        {run.state === "FAILED" && (
          <Popconfirm title="回滚该 Run？" onConfirm={() => act("rollback", "/api/runs/" + runId + "/rollback")}>
            <Button icon={<RollbackOutlined />}>Rollback（FAILED → ROLLED_BACK）</Button>
          </Popconfirm>
        )}
        {run.stages.includes("REVIEW") && (
          <Button type="primary" ghost href={href("review", runId)}>进入审核（Review）</Button>
        )}
        {gtReady && (
          <Button icon={<DatabaseOutlined />} onClick={openPromote}>注册为数据集（反哺）</Button>
        )}
      </Space>

      <Card size="small" title="元信息" style={{ marginBottom: 16 }}>
        <Descriptions bordered size="small" column={3}>
          <Descriptions.Item label="Run ID"><code>{run.id}</code></Descriptions.Item>
          <Descriptions.Item label="Project"><a href={href("projects", run.project_id)}>{run.project_id}</a></Descriptions.Item>
          <Descriptions.Item label="Dataset">{run.dataset_version ?? "-"}</Descriptions.Item>
          <Descriptions.Item label="Teacher">{run.teacher_version ?? "-"}</Descriptions.Item>
          <Descriptions.Item label="Student">{run.student_version ?? "-"}</Descriptions.Item>
          <Descriptions.Item label="Created">{run.created_at.slice(0, 19)}</Descriptions.Item>
          <Descriptions.Item label="Current Stage"><b>{currentStage ?? "（全部完成）"}</b></Descriptions.Item>
          <Descriptions.Item label="GPU">scheduler 全局锁（§1.15）</Descriptions.Item>
          <Descriptions.Item label="Memory">按 stage 运行时分配</Descriptions.Item>
        </Descriptions>
        <div style={{ marginTop: 12 }}>
          <Typography.Text type="secondary">进度：{doneCount}/{stages.length} 阶段完成</Typography.Text>
          <Progress percent={progress} status={run.state === "FAILED" ? "exception" : "active"} />
        </div>
      </Card>

      <Card size="small" title="阶段结果" style={{ marginBottom: 16 }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: "left", color: "#888" }}><th style={{ padding: "6px 8px" }}>Stage</th><th>Status</th><th>摘要 / Error</th></tr>
          </thead>
          <tbody>
            {stages.map((s) => {
              const r = sr[s];
              const st = r?.status ?? "pending";
              return (
                <tr key={s} style={{ borderTop: "1px solid #f0f0f0" }}>
                  <td style={{ padding: "6px 8px" }}><b>{s}</b>{s === currentStage && <Tag color="processing" style={{ marginLeft: 8 }}>current</Tag>}</td>
                  <td><Tag color={st === "EXECUTED" ? "success" : st === "FAILED" ? "error" : st === "SKIPPED" ? "default" : "processing"}>{st}</Tag></td>
                  <td style={{ fontSize: 12 }}>{stageSummary(r)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </Card>

      {run.config && Object.keys(run.config).length > 0 && (
        <Card size="small" title="config" style={{ marginBottom: 16 }}>
          <pre style={{ fontSize: 12, margin: 0 }}>{JSON.stringify(run.config, null, 2)}</pre>
        </Card>
      )}

      <Card size="small" title="运行产物（Logs / Artifacts / Metrics / Report）">
        <Tabs items={tabs} />
      </Card>

      <Modal
        title="注册为数据集版本（反哺）"
        open={promoteOpen}
        onOk={submitPromote}
        onCancel={() => setPromoteOpen(false)}
        okText="注册"
      >
        <Typography.Paragraph type="secondary" style={{ marginTop: 0 }}>
          把本 run 的 BUILD_GT 真值标注（<code>artifacts/gt/</code>）注册为版本化数据集，下游训练/评估可直接引用。
        </Typography.Paragraph>
        <Form form={promoteForm} layout="vertical">
          <Form.Item name="dataset_id" label="dataset_id" rules={[{ required: true }]}>
            <Input placeholder="如 elevator_tw_gt" />
          </Form.Item>
          <Form.Item name="version" label="version" rules={[{ required: true }]}>
            <Input style={{ width: 120 }} placeholder="v1" />
          </Form.Item>
          <Form.Item name="purpose" label="purpose" rules={[{ required: true }]}>
            <Select options={["gt_training", "training", "review", "independent_test"].map((p) => ({ value: p, label: p }))} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
