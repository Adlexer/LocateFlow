import { useEffect, useState } from "react";
import { App, Button, Form, Input, Modal, Popconfirm, Select, Space, Table, Tag, Typography } from "antd";
import { PlusOutlined, RiseOutlined } from "@ant-design/icons";
import { api, Model } from "../api";

const STATE_COLOR: Record<string, string> = {
  TRAINING: "processing",
  CANDIDATE: "gold",
  VALIDATED: "success",
  RELEASED: "cyan",
  ACTIVE: "green",
  ARCHIVED: "default",
  REJECTED: "error",
};

export default function ModelsPage() {
  const { message } = App.useApp();
  const [models, setModels] = useState<Model[]>([]);
  const [err, setErr] = useState("");
  const [form] = Form.useForm();
  const [gate, setGate] = useState<Model | null>(null);
  const [gatePass, setGatePass] = useState<boolean>(true);

  const reload = () => api<Model[]>("GET", "/api/models").then(setModels).catch((e) => setErr(String(e)));
  useEffect(() => { reload(); }, []);

  const act = (label: string, path: string) => {
    api<Model>("POST", path)
      .then(() => { message.success(label + " 成功"); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const register = () => {
    const v = form.getFieldsValue();
    let metrics: Record<string, unknown>;
    try {
      metrics = JSON.parse(v.metrics || "{}");
    } catch (e) {
      message.error("metrics 不是合法 JSON: " + String(e));
      return;
    }
    api<Model>("POST", "/api/models", { id: v.id, kind: v.kind, state: v.state, checkpoint: v.checkpoint || null, metrics })
      .then(() => { message.success("模型已注册"); form.resetFields(); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const submitGate = () => {
    if (!gate) return;
    api<Model>("POST", "/api/models/" + gate.id + "/regression?kind=" + gate.kind, { passed: gatePass, detail: { source: "UI", note: gatePass ? "regression passed" : "regression failed" } })
      .then(() => { message.success("回归门已记录：" + (gatePass ? "PASS" : "FAIL")); setGate(null); reload(); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  const columns = [
    { title: "ID", dataIndex: "id", render: (v: string) => <code>{v}</code> },
    { title: "Kind", dataIndex: "kind", render: (v: string) => <Tag color={v === "teacher" ? "purple" : "blue"}>{v}</Tag> },
    { title: "State", dataIndex: "state", render: (v: string) => <Tag color={STATE_COLOR[v] ?? "default"}>{v}</Tag> },
    { title: "mAP50", dataIndex: "metrics", render: (m: Record<string, any>) => m?.mAP50 ?? "-" },
    { title: "mAP50-95", dataIndex: "metrics", render: (m: Record<string, any>) => m?.mAP50_95 ?? "-" },
    { title: "Regression", dataIndex: "regression", render: (r: { passed: boolean } | undefined) => r ? (r.passed ? <Tag color="success">PASS</Tag> : <Tag color="error">FAIL</Tag>) : "-" },
    {
      title: "操作",
      render: (_: unknown, m: Model) => (
        <Space size={4} wrap>
          <Button size="small" type="primary" icon={<RiseOutlined />} onClick={() => act("promote", "/api/models/" + m.id + "/promote?kind=" + m.kind)}>promote</Button>
          {m.kind === "teacher" && (
            <Button size="small" onClick={() => { setGate(m); setGatePass(true); }}>回归门</Button>
          )}
          <Popconfirm title="回滚模型？" onConfirm={() => act("rollback", "/api/models/" + m.id + "/rollback?kind=" + m.kind)}>
            <Button size="small">rollback</Button>
          </Popconfirm>
          <Popconfirm title="拒绝该模型？" onConfirm={() => act("reject", "/api/models/" + m.id + "/reject?kind=" + m.kind)}>
            <Button size="small" danger>reject</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Typography.Title level={4}>Models（Model Registry）</Typography.Title>
      <Typography.Paragraph type="secondary">
        生命周期 TRAINING → CANDIDATE → VALIDATED → RELEASED → ACTIVE（§1.16-1.18）。教师模型进入 VALIDATED 前必须通过回归门（§1.25）。
      </Typography.Paragraph>

      <Form form={form} layout="inline" style={{ marginBottom: 16 }}>
        <Form.Item name="id" rules={[{ required: true }]}><Input placeholder="model id" style={{ width: 220 }} /></Form.Item>
        <Form.Item name="kind" initialValue="student">
          <Select style={{ width: 110 }} options={[{ value: "student", label: "student" }, { value: "teacher", label: "teacher" }]} />
        </Form.Item>
        <Form.Item name="state" initialValue="CANDIDATE">
          <Select style={{ width: 130 }} options={["TRAINING", "CANDIDATE", "VALIDATED", "RELEASED", "ACTIVE", "ARCHIVED", "REJECTED"].map((s) => ({ value: s, label: s }))} />
        </Form.Item>
        <Form.Item name="checkpoint"><Input placeholder="checkpoint path" style={{ width: 260 }} /></Form.Item>
        <Form.Item name="metrics" initialValue='{"mAP50": 0.995, "mAP50_95": 0.8}'><Input style={{ width: 240 }} placeholder="metrics JSON" /></Form.Item>
        <Form.Item><Button type="primary" icon={<PlusOutlined />} onClick={register}>注册</Button></Form.Item>
      </Form>
      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}

      <Table rowKey={(m) => m.kind + "/" + m.id} size="small" columns={columns} dataSource={models} pagination={false} />

      <Modal
        title={"回归门：" + (gate?.id ?? "") + "（" + (gate?.kind ?? "") + "）"}
        open={!!gate}
        onOk={submitGate}
        onCancel={() => setGate(null)}
        okText="记录"
      >
        <Typography.Paragraph>
          教师模型 promote 到 VALIDATED 需要回归门 PASS（实测 F1 不低于基线，见 reports/01-16 与 PROJECT.md §1.25）。
        </Typography.Paragraph>
        <Select
          style={{ width: 200 }}
          value={gatePass ? "PASS" : "FAIL"}
          onChange={(v) => setGatePass(v === "PASS")}
          options={[{ value: "PASS", label: "PASS（无回归）" }, { value: "FAIL", label: "FAIL（有回归）" }]}
        />
      </Modal>
    </div>
  );
}
