import { useEffect, useState } from "react";
import { App, Button, Form, Input, Table, Tag, Typography } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { api } from "../api";
import { href } from "../router";

export default function DatasetsPage() {
  const { message } = App.useApp();
  const [datasets, setDatasets] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [form] = Form.useForm();

  const reload = () => api<any[]>("GET", "/api/datasets").then(setDatasets).catch((e) => setErr(String(e)));
  useEffect(() => { reload(); }, []);

  const register = () => {
    const v = form.getFieldsValue();
    let classes: { id: number; name: string }[];
    try {
      classes = JSON.parse(v.classes || "[]");
    } catch (e) {
      setErr("classes 不是合法 JSON: " + String(e));
      return;
    }
    api<any>("POST", "/api/datasets", {
      dataset_id: v.dataset_id,
      version: v.version,
      project_id: v.project_id || null,
      purpose: v.purpose,
      data_root: v.data_root || null,
      classes,
      images: [],
    })
      .then(() => { message.success("Dataset 版本已注册"); setErr(""); form.resetFields(); reload(); })
      .catch((e) => setErr(String(e)));
  };

  const columns = [
    { title: "Dataset", dataIndex: "dataset_id", render: (v: string) => <a href={href("datasets", v)}><code>{v}</code></a> },
    { title: "Version", dataIndex: "version", render: (v: string) => <Tag>{v}</Tag> },
    { title: "Purpose", dataIndex: "purpose" },
    { title: "Project", dataIndex: "project_id", render: (v: string | null) => (v ? <a href={href("projects", v)}>{v}</a> : "-") },
    { title: "SHA256", dataIndex: "sha256", render: (v: string | null) => (v ? <Typography.Text code style={{ fontSize: 11 }}>{v.slice(0, 12)}…</Typography.Text> : "-") },
    { title: "Data root", dataIndex: "data_root", render: (v: string | null) => (v ? <Typography.Text style={{ fontSize: 11 }}>{v}</Typography.Text> : "-") },
    { title: "Manifest", dataIndex: "manifest_path", render: (v: string) => <Typography.Text style={{ fontSize: 11 }}>{v}</Typography.Text> },
  ];

  return (
    <div>
      <Typography.Title level={4}>Datasets（Manifest 注册）</Typography.Title>
      <Typography.Paragraph type="secondary">
        数据集版本化注册（dataset_id + version 主键）；data 目录本身不入库，仅登记 manifest 与 SHA256。
      </Typography.Paragraph>
      <Form form={form} layout="inline" style={{ marginBottom: 16 }}>
        <Form.Item name="dataset_id" rules={[{ required: true }]}><Input placeholder="dataset_id" style={{ width: 180 }} /></Form.Item>
        <Form.Item name="version" initialValue="v1" rules={[{ required: true }]}><Input placeholder="version" style={{ width: 80 }} /></Form.Item>
        <Form.Item name="project_id" initialValue="elevator_two_wheel"><Input placeholder="project_id" style={{ width: 160 }} /></Form.Item>
        <Form.Item name="purpose" initialValue="training"><Input placeholder="purpose" style={{ width: 110 }} /></Form.Item>
        <Form.Item name="data_root" initialValue="C:/Data/datasets/"><Input placeholder="data_root（数据目录绝对路径）" style={{ width: 280 }} /></Form.Item>
        <Form.Item name="classes" initialValue='[{"id":0,"name":"electric scooter"},{"id":1,"name":"bicycle"}]'>
          <Input.TextArea placeholder="classes JSON" style={{ width: 300 }} rows={1} />
        </Form.Item>
        <Form.Item><Button type="primary" icon={<PlusOutlined />} onClick={register}>注册</Button></Form.Item>
      </Form>
      {err && <Typography.Text type="danger">{err}</Typography.Text>}
      <Table rowKey={(r) => r.dataset_id + r.version} size="small" columns={columns} dataSource={datasets} pagination={false} />
    </div>
  );
}
