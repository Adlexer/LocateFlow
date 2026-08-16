import { useEffect, useState } from "react";
import { Button, Form, Input, Table, Tag, Typography, App } from "antd";
import { PlusOutlined } from "@ant-design/icons";
import { api } from "../api";
import { href } from "../router";

interface Project {
  id: string;
  name: string;
  classes: { id: number; name: string }[];
  created_at: string;
}

export default function ProjectsPage() {
  const { message } = App.useApp();
  const [projects, setProjects] = useState<Project[]>([]);
  const [datasetCounts, setDatasetCounts] = useState<Record<string, number>>({});
  const [runCounts, setRunCounts] = useState<Record<string, number>>({});
  const [err, setErr] = useState("");
  const [form] = Form.useForm();

  const reload = () => {
    api<Project[]>("GET", "/api/projects").then(setProjects).catch((e) => setErr(String(e)));
    api<{ dataset_id: string; project_id?: string | null }[]>("GET", "/api/datasets")
      .then((ds) => {
        const c: Record<string, number> = {};
        ds.forEach((d) => { if (d.project_id) c[d.project_id] = (c[d.project_id] ?? 0) + 1; });
        setDatasetCounts(c);
      })
      .catch(() => {});
    api<{ id: string; project_id: string }[]>("GET", "/api/runs")
      .then((rs) => {
        const c: Record<string, number> = {};
        rs.forEach((r) => { c[r.project_id] = (c[r.project_id] ?? 0) + 1; });
        setRunCounts(c);
      })
      .catch(() => {});
  };
  useEffect(() => { reload(); }, []);

  const create = () => {
    const v = form.getFieldsValue();
    let classes: { id: number; name: string }[];
    try {
      classes = JSON.parse(v.classes || "[]");
    } catch (e) {
      setErr("classes 不是合法 JSON: " + String(e));
      return;
    }
    api<Project>("POST", "/api/projects", { id: v.id, name: v.name, classes })
      .then(() => { message.success("项目已创建"); setErr(""); form.resetFields(); reload(); })
      .catch((e) => setErr(String(e)));
  };

  const columns = [
    { title: "ID", dataIndex: "id", render: (v: string) => <a href={href("projects", v)}><code>{v}</code></a> },
    { title: "Name", dataIndex: "name" },
    { title: "Classes", dataIndex: "classes", render: (v: { name: string }[]) => (v || []).map((c) => <Tag key={c.name}>{c.name}</Tag>) },
    { title: "Datasets", dataIndex: "id", render: (v: string) => datasetCounts[v] ?? 0 },
    { title: "Runs", dataIndex: "id", render: (v: string) => runCounts[v] ?? 0 },
  ];

  return (
    <div>
      <Typography.Title level={4}>Projects（项目）</Typography.Title>
      <Typography.Paragraph type="secondary">
        项目定义类别集合（class list），是 Run 与 Dataset 的组织边界（PROJECT.md §1.5）。
      </Typography.Paragraph>
      <Form form={form} layout="inline" style={{ marginBottom: 16 }}>
        <Form.Item name="id" rules={[{ required: true, pattern: /^[a-z0-9_]+$/, message: "小写字母/数字/下划线" }]}>
          <Input placeholder="project id (e.g. elevator_two_wheel)" style={{ width: 260 }} />
        </Form.Item>
        <Form.Item name="name" rules={[{ required: true }]}>
          <Input placeholder="名称" style={{ width: 180 }} />
        </Form.Item>
        <Form.Item name="classes" initialValue='[{"id":0,"name":"electric scooter"},{"id":1,"name":"bicycle"}]'>
          <Input.TextArea placeholder="classes JSON" style={{ width: 360 }} rows={1} />
        </Form.Item>
        <Form.Item>
          <Button type="primary" icon={<PlusOutlined />} onClick={create}>创建</Button>
        </Form.Item>
      </Form>
      {err && <Typography.Text type="danger">{err}</Typography.Text>}
      <Table rowKey="id" size="small" columns={columns} dataSource={projects} pagination={false} />
    </div>
  );
}
