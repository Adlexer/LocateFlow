import { useEffect, useMemo, useState } from "react";
import {
  Alert, App, Button, Checkbox, Form, Input, Popconfirm, Select, Space, Table, Tag, Typography,
} from "antd";
import { ArrowRightOutlined, PlayCircleOutlined, PlusOutlined, ReloadOutlined, RollbackOutlined, StopOutlined } from "@ant-design/icons";
import { ALL_STAGES, STAGE_LABEL, api, Run, stageChainIssues } from "../api";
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

  // ---- live stage-chain guard ----
  const configText = Form.useWatch("config", form) ?? DEFAULT_CONFIG;
  const stagesSel = Form.useWatch("stages", form) ?? [];
  const parsedConfig = useMemo(() => {
    try { return JSON.parse(configText) as Record<string, unknown>; } catch { return {}; }
  }, [configText]);
  const issues = useMemo(() => stageChainIssues(stagesSel, parsedConfig), [stagesSel, parsedConfig]);
  const looseChain = parsedConfig.allow_loose_chain === true;

  const create = () => {
    const v = form.getFieldsValue();
    let config: Record<string, unknown>;
    try {
      config = JSON.parse(v.config || "{}");
    } catch (e) {
      message.error("config 不是合法 JSON: " + String(e));
      return;
    }
    const chainIssues = stageChainIssues(v.stages ?? [], config);
    if (chainIssues.length > 0 && config.allow_loose_chain !== true) {
      message.error(
        "阶段链路不完整：\n" +
        chainIssues.map((i) => "· " + i.stage + " 需要前置 " + i.producer + (i.key ? "（或 config." + i.key + "）" : "")).join("\n") +
        "\n提示：config 加 allow_loose_chain: true 可跳过前置校验（高级场景）。"
      );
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
    { title: "Stages", dataIndex: "stages", render: (v: string[]) => <span style={{ fontSize: 12 }}>{v.map((s) => STAGE_LABEL[s] ?? s).join(" · ")}</span> },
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
        一条 Run 串起采样 → 标注 → 交叉校验 → 审核 → 构建真值标注 → 训练 → 评估 → 教师反馈/训练 的完整闭环（PROJECT.md §1.10-1.13）。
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
        </Space>

        <Typography.Text strong>stages（执行链路，按规范顺序勾选子集）</Typography.Text>
        <div style={{ margin: "8px 0 4px" }}>
          <Space wrap size={[0, 8]}>
            {ALL_STAGES.map((s, i) => (
              <span key={s} style={{ display: "inline-flex", alignItems: "center" }}>
                {i > 0 && <ArrowRightOutlined style={{ margin: "0 6px", color: "#bbb", fontSize: 12 }} />}
                <Tag color={stagesSel.includes(s) ? "blue" : "default"} style={{ margin: 0 }}>{STAGE_LABEL[s] ?? s}</Tag>
              </span>
            ))}
          </Space>
        </div>
        <Form.Item name="stages" initialValue={["SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT"]} style={{ marginBottom: 8 }}>
          <Checkbox.Group options={ALL_STAGES.map((s) => ({ label: STAGE_LABEL[s] ?? s, value: s }))} />
        </Form.Item>
        {stagesSel.length > 0 && (
          issues.length === 0 ? (
            <Alert type="success" showIcon style={{ marginBottom: 8 }}
              message={"链路完整：" + stagesSel.length + " 个阶段按规范顺序执行"}
              description="支持任意有序子集（如仅 EVALUATE、或 SAMPLE→BUILD_GT）；跳过前置阶段会被拒绝，除非 config 提供其产出。" />
          ) : (
            <Alert type={looseChain ? "info" : "warning"} showIcon style={{ marginBottom: 8 }}
              message={looseChain ? "已开启 allow_loose_chain，前置校验跳过" : "阶段链路不完整（创建会被拦截）"}
              description={issues.map((i) => "· " + i.stage + " 需要前置 " + i.producer + (i.key ? "（或 config." + i.key + "）" : "")).join(" ")} />
          )
        )}

        <Form.Item name="config" label="config (JSON)" initialValue={DEFAULT_CONFIG} style={{ marginBottom: 8 }}
          extra="提示：EVALUATE/YOLO_TRAIN 需要 model/data_yaml；TEACHER_TRAIN 需要 recipe_path（或先跑 TEACHER_FEEDBACK）。高级场景：allow_loose_chain: true 跳过前置校验。" >
          <Input.TextArea rows={5} style={{ fontFamily: "monospace", fontSize: 12, maxWidth: 720 }} />
        </Form.Item>
        <Button type="primary" icon={<PlusOutlined />} onClick={create}>创建 Run</Button>
      </Form>

      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
      <Table rowKey="id" size="small" columns={columns} dataSource={[...runs].reverse()} pagination={{ pageSize: 15 }} />
    </div>
  );
}
