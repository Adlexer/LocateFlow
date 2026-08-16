import { useEffect, useMemo, useState } from "react";
import {
  Alert, App, Button, Checkbox, Form, Input, Popconfirm, Segmented, Select, Space, Table, Tag, Typography,
} from "antd";
import {
  ArrowRightOutlined, PlayCircleOutlined, PlusOutlined, ReloadOutlined, RollbackOutlined, StopOutlined,
} from "@ant-design/icons";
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

// ---- 任务类型 → config 模板（用户不需要手填 config） ----
interface TaskPreset {
  key: string;
  label: string;
  stages: string[];
  config: Record<string, unknown>;
  note: string;
}
const TASK_PRESETS: TaskPreset[] = [
  {
    key: "full",
    label: "完整采样链路",
    stages: ["SAMPLE", "TEACHER_ANNOTATE", "CROSSCHECK", "REVIEW", "BUILD_GT"],
    config: { source_dir: "C:/Data/datasets/elevator_test_pool", count: 10, seed: 7 },
    note: "采样 → 教师标注 → 交叉校验 → 人工审核 → 构建真值标注。审核完成后可在 Run Detail 一键“注册为数据集（反哺）”。",
  },
  {
    key: "train",
    label: "单独训练",
    stages: ["YOLO_TRAIN"],
    config: {
      data_yaml: "C:/Data/datasets/yolo_detect_tw2k/data.yaml",
      weights: "/home/xu/data/yolo_runs/tw_run_v3/weights/best.pt",
      epochs: 2, imgsz: 640, batch: 16, seed: 42,
    },
    note: "训练 YOLO。缺 data_yaml 时，若同 run 先跑了 BUILD_GT，会自动使用其产物 data.yaml；epochs=2 为冒烟值，正式训练请调大。",
  },
  {
    key: "evaluate",
    label: "单独评估",
    stages: ["EVALUATE"],
    config: {
      model: "/home/xu/data/yolo_runs/tw_run_v3/weights/best.pt",
      data_yaml: "C:/Data/datasets/yolo_detect_tw2k/data.yaml",
      imgsz: 640,
    },
    note: "在指定数据集上评估模型，输出 mAP50 / mAP50-95 / P / R。",
  },
  {
    key: "teacher",
    label: "教师反馈+训练",
    stages: ["TEACHER_FEEDBACK", "TEACHER_TRAIN"],
    config: {
      gt_dir: "C:/Data/datasets/tw_hgt",
      holdout: 12, seed: 42, repeat: 3.0,
      name: "teacher_tw_v1", steps: 3, save_steps: 3, seq: 1536,
    },
    note: "人工 GT → LoRA 数据集 → 教师微调。steps=3 为冒烟值，正式训练 150。",
  },
];
const DEFAULT_PRESET = "full";

// 数据集选择 → 按任务类型写入 config 的键
const DATASET_CONFIG_KEY: Record<string, string> = {
  full: "source_dir",
  train: "data_yaml",
  evaluate: "data_yaml",
  teacher: "gt_dir",
};

function fmtPresetConfig(cfg: Record<string, unknown>): string {
  return JSON.stringify(cfg, null, 2);
}

export default function RunsPage() {
  const { message } = App.useApp();
  const [runs, setRuns] = useState<Run[]>([]);
  const [projects, setProjects] = useState<{ id: string; name: string }[]>([]);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [taskType, setTaskType] = useState<string>(DEFAULT_PRESET);
  const [form] = Form.useForm();

  const reload = () => {
    api<Run[]>("GET", "/api/runs").then(setRuns).catch((e) => setErr(String(e)));
    api<{ id: string; name: string }[]>("GET", "/api/projects").then(setProjects).catch(() => {});
    api<any[]>("GET", "/api/datasets").then(setDatasets).catch(() => {});
  };
  useEffect(() => { reload(); }, []);

  const act = (label: string, path: string) => {
    api<Run>("POST", path)
      .then((updated) => { message.success(label + " 成功 → " + updated.state); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  // ---- live stage-chain guard ----
  const configText = Form.useWatch("config", form) ?? "";
  const stagesSel: string[] = Form.useWatch("stages", form) ?? [];
  const parsedConfig = useMemo(() => {
    try { return JSON.parse(configText) as Record<string, unknown>; } catch { return {}; }
  }, [configText]);
  const issues = useMemo(() => stageChainIssues(stagesSel, parsedConfig), [stagesSel, parsedConfig]);
  const looseChain = parsedConfig.allow_loose_chain === true;

  const currentPreset = TASK_PRESETS.find((p) => p.key === taskType);

  const applyPreset = (key: string) => {
    const preset = TASK_PRESETS.find((p) => p.key === key);
    if (!preset) return;
    setTaskType(key);
    form.setFieldsValue({ stages: preset.stages, config: fmtPresetConfig(preset.config) });
    message.success("已载入「" + preset.label + "」config 模板，可再按需修改");
  };

  const onDatasetChange = (val: string | undefined) => {
    form.setFieldValue("dataset_version", val ?? undefined);
    if (!val) return;
    const ds = datasets.find((d) => d.dataset_id + "/" + d.version === val);
    if (!ds) return;
    const key = DATASET_CONFIG_KEY[taskType];
    if (!key) { message.info("自定义任务：dataset 仅记录 dataset_version，不自动改写 config"); return; }
    if (!ds.data_root) {
      message.warning("该数据集未登记数据路径（data_root），请在注册时补充，或手动填写 config");
      return;
    }
    let cfg: Record<string, unknown>;
    try { cfg = JSON.parse(configText) as Record<string, unknown>; } catch { cfg = {}; }
    const value = key === "data_yaml" ? ds.data_root + "/data.yaml" : ds.data_root;
    cfg[key] = value;
    form.setFieldValue("config", fmtPresetConfig(cfg));
    message.success("已按数据集填入 config." + key + " = " + value);
  };

  const create = () => {
    const v = form.getFieldsValue();
    let config: Record<string, unknown>;
    try { config = JSON.parse(v.config || "{}"); } catch (e) {
      message.error("config 不是合法 JSON: " + String(e)); return;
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
    api<Run>("POST", "/api/runs", {
      project_id: v.project_id,
      stages: v.stages ?? [],
      dataset_version: v.dataset_version || null,
      config,
    })
      .then((r) => { message.success("Run 已创建：" + r.id); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const canStart = (s: string) => ["CREATED", "FAILED", "WAITING_REVIEW", "REVIEWING"].includes(s);
  const canCancel = (s: string) => ["CREATED", "QUEUED", "RUNNING", "WAITING_REVIEW", "REVIEWING", "WAITING_TRAINING", "TRAINING", "EVALUATING"].includes(s);

  const columns = [
    { title: "Run ID", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
    { title: "State", dataIndex: "state", render: (v: string) => <Tag color={STATE_COLOR[v] ?? "default"}>{v}</Tag> },
    { title: "Stages", dataIndex: "stages", render: (v: string[]) => <span style={{ fontSize: 12 }}>{v.map((s) => STAGE_LABEL[s] ?? s).join(" · ")}</span> },
    { title: "Dataset", dataIndex: "dataset_version", render: (v: string | null) => (v ? <Tag>{v}</Tag> : "-") },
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
        <Typography.Title level={5}>新建 Run（按任务类型选模板，无需手填 config）</Typography.Title>
        <Space align="start" wrap style={{ marginBottom: 8 }}>
          <Form.Item name="project_id" label="project" initialValue="elevator_two_wheel" rules={[{ required: true }]} style={{ marginBottom: 8 }}>
            <Select
              style={{ width: 220 }} showSearch
              options={projects.map((p) => ({ value: p.id, label: p.id }))}
              placeholder="选择或输入 project id"
              onSearch={(s) => { if (s) form.setFieldValue("project_id", s); }}
            />
          </Form.Item>
          <Form.Item label="任务类型" style={{ marginBottom: 8 }}>
            <Segmented
              value={taskType}
              onChange={(v) => applyPreset(String(v))}
              options={[
                ...TASK_PRESETS.map((p) => ({ label: p.label, value: p.key })),
                { label: "自定义", value: "custom" },
              ]}
            />
          </Form.Item>
          <Form.Item name="dataset_version" label="数据集（已注册，可选）" style={{ marginBottom: 8 }}>
            <Select
              allowClear showSearch style={{ width: 420 }}
              placeholder="选择已注册数据集（自动填 dataset_version + 数据路径）"
              onChange={onDatasetChange}
              options={datasets.map((d) => ({
                value: d.dataset_id + "/" + d.version,
                label: d.dataset_id + "/" + d.version + " · " + d.purpose + (d.data_root ? " · " + d.data_root : "（未登记路径）"),
              }))}
            />
          </Form.Item>
        </Space>

        {currentPreset && (
          <Alert type="info" showIcon style={{ marginBottom: 8 }}
            message={"「" + currentPreset.label + "」模板说明"}
            description={currentPreset.note} />
        )}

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
        <Form.Item name="stages" initialValue={TASK_PRESETS[0].stages} style={{ marginBottom: 8 }}>
          <Checkbox.Group options={ALL_STAGES.map((s) => ({ label: STAGE_LABEL[s] ?? s, value: s }))} />
        </Form.Item>
        {stagesSel.length > 0 && (
          issues.length === 0 ? (
            <Alert type="success" showIcon style={{ marginBottom: 8 }}
              message={"链路完整：" + stagesSel.length + " 个阶段按规范顺序执行"}
              description="支持任意有序子集；跳过前置阶段会被拒绝，除非 config 提供其产出。" />
          ) : (
            <Alert type={looseChain ? "info" : "warning"} showIcon style={{ marginBottom: 8 }}
              message={looseChain ? "已开启 allow_loose_chain，前置校验跳过" : "阶段链路不完整（创建会被拦截）"}
              description={issues.map((i) => "· " + i.stage + " 需要前置 " + i.producer + (i.key ? "（或 config." + i.key + "）" : "")).join(" ")} />
          )
        )}

        <Form.Item name="config" label="config (JSON) — 模板已预填，按需修改" initialValue={fmtPresetConfig(TASK_PRESETS[0].config)} style={{ marginBottom: 8 }}
          extra="提示：选数据集会自动写入 source_dir / data_yaml / gt_dir；EVALUATE/YOLO_TRAIN 需要 model/data_yaml；高级场景 allow_loose_chain: true 跳过前置校验。" >
          <Input.TextArea rows={5} style={{ fontFamily: "monospace", fontSize: 12, maxWidth: 720 }} />
        </Form.Item>
        <Button type="primary" icon={<PlusOutlined />} onClick={create}>创建 Run</Button>
      </Form>

      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
      <Table rowKey="id" size="small" columns={columns} dataSource={[...runs].reverse()} pagination={{ pageSize: 15 }} />
    </div>
  );
}
