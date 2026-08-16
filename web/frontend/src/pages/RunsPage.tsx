import { useEffect, useState } from "react";
import {
  App, Button, Checkbox, Form, Input, Popconfirm, Select, Space, Table, Tag, Typography,
} from "antd";
import { PlayCircleOutlined, PlusOutlined, ReloadOutlined, RollbackOutlined, StopOutlined } from "@ant-design/icons";
import { ALL_STAGES, api, Run } from "../api";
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

const DEFAULT_CONFIG = JSON.stringify({
  source_dir: "C:/Data/datasets/elevator_test_pool",
  count: 10,
  seed: 7,
}, null, 2);

export default function RunsPage() {
  const { message } = App.useApp();
  const [runs, setRuns] = useState<Run[]>([]);
  const [projects, setProjects] = useState<{ id: string; name: string }[]>([]);
  const [err, setErr] = useState("");
  const [form] = Form.useForm();

  const reload = () => {
    api<Run[]>("GET", "/api/runs").then(setRuns).catch((e) => setErr(String(e)));
    api<{ id: string; name: string }[]>("GET", "/api/projects").then(setProjects).catch(() => {});
  };
  useEffect(() => { reload(); }, []);

  const act = (label: string, path: string) => {
    api<Run>("POST", path)
      .then((updated) => {
        message.success(label + " 成功 → " + updated.state);
        reload();
      })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const create = () => {
    const v = form.getFieldsValue();
    let config: Record<string, unknown>;
    try {
      config = JSON.parse(v.config || "{}");
    } catch (e) {
      message.error("config 不是合法 JSON: " + String(e));
      return;
    }
    api<Run>("POST", "/api/runs", { project_id: v.project_id, stages: v.stages ?? [], config })
      .then((r) => { message.success("Run 已创建：" + r.id); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const canStart = (s: string) => ["CREATED", "FAILED", "WAITING_REVIEW", "REVIEWING"].includes(s);
  const canCancel = (s: string) => ["CREATED", "QUEUED", "RUNNING", "WAITING_REVIEW", "REVIEWING", "WAITING_TRAINING", "TRAINING", "EVALUATING"].includes(s);

  const columns = [
    { title: "Run ID", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
    { title: "State", dataIndex: "state", render: (v: string) => <Tag color={STATE_COLOR[v] ?? "default"}>{v}</Tag> },
    { title: "Stages", dataIndex: "stages", render: (v: string[]) => <span style={{ fontSize: 12 }}>{v.join(" · ")}</span> },
    { title: "Created", dataIndex: "created_at", render: (v: string) => <span style={{ fontSize: 12 }}>{v.slice(0, 19)}</span> },
    {
      title: "操作",
      dataIndex: "id",
      render: (_: string, r: Run) => (
        <Space size={4} wrap>
          {canStart(r.state) && (
            <Button size="small" type="primary" icon={<PlayCircleOutlined />} onClick={() => act("start/continue", "/api/runs/" + r.id + "/start")}>
              {r.state === "CREATED" ? "启动" : "继续"}
            </Button>
          )}
          {r.stages.includes("REVIEW") && (
            <Button size="small" href={href("review", r.id)}>审核</Button>
          )}
          {canCancel(r.state) && (
            <Popconfirm title="取消该 Run？" onConfirm={() => act("cancel", "/api/runs/" + r.id + "/cancel")}>
              <Button size="small" danger icon={<StopOutlined />}>取消</Button>
            </Popconfirm>
          )}
          {r.state === "FAILED" && (
            <>
              <Button size="small" icon={<ReloadOutlined />} onClick={() => act("retry", "/api/runs/" + r.id + "/retry")}>重试</Button>
              <Popconfirm title="回滚该 Run？" onConfirm={() => act("rollback", "/api/runs/" + r.id + "/rollback")}>
                <Button size="small" icon={<RollbackOutlined />}>回滚</Button>
              </Popconfirm>
            </>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Typography.Title level={4}>Runs（全流程闭环）</Typography.Title>
      <Typography.Paragraph type="secondary">
        一条 Run 串起 SAMPLE → 标注 → 交叉校验 → 审核 → 建 GT → 训练 → 评估 → 教师反馈/训练 的完整闭环（PROJECT.md §1.10-1.13）。
      </Typography.Paragraph>

      <Form form={form} layout="vertical" style={{ border: "1px solid #f0f0f0", borderRadius: 8, padding: 16, marginBottom: 16 }}>
        <Typography.Title level={5}>新建 Run</Typography.Title>
        <Space align="start" wrap>
          <Form.Item name="project_id" label="project" initialValue="elevator_two_wheel" rules={[{ required: true }]}>
            <Select
              style={{ width: 220 }}
              showSearch
              options={projects.map((p) => ({ value: p.id, label: p.id }))}
              placeholder="选择或输入 project id"
              onSearch={(s) => { if (s) form.setFieldValue("project_id", s); }}
            />
          </Form.Item>
          <Form.Item name="stages" label="stages（勾选执行链路）" initialValue={["SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT"]}>
            <Checkbox.Group options={ALL_STAGES.map((s) => ({ label: s, value: s }))} />
          </Form.Item>
        </Space>
        <Form.Item name="config" label="config (JSON)" initialValue={DEFAULT_CONFIG} style={{ marginBottom: 8 }}>
          <Input.TextArea rows={5} style={{ fontFamily: "monospace", fontSize: 12, maxWidth: 720 }} />
        </Form.Item>
        <Button type="primary" icon={<PlusOutlined />} onClick={create}>创建 Run</Button>
      </Form>

      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
      <Table rowKey="id" size="small" columns={columns} dataSource={[...runs].reverse()} pagination={{ pageSize: 15 }} />
    </div>
  );
}
