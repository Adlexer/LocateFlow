import { useEffect, useState } from "react";
import { Descriptions, Skeleton, Table, Tag, Typography } from "antd";
import { api } from "../api";
import { href } from "../router";

interface ProjectDetail {
  id: string;
  name: string;
  classes: { id: number; name: string }[];
  created_at: string;
  datasets: { dataset_id: string; version: string; purpose: string }[];
  runs: { id: string; state: string; created_at: string }[];
}

export default function ProjectDetailPage({ projectId }: { projectId: string }) {
  const [p, setP] = useState<ProjectDetail | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<ProjectDetail>("GET", "/api/projects/" + encodeURIComponent(projectId))
      .then(setP).catch((e) => setErr(String(e)));
  }, [projectId]);

  if (err) return <Typography.Text type="danger">{err}</Typography.Text>;
  if (!p) return <Skeleton active />;

  return (
    <div>
      <Typography.Title level={4}>Project Detail：<code>{p.id}</code></Typography.Title>
      <Descriptions bordered size="small" column={2} style={{ marginBottom: 16 }}>
        <Descriptions.Item label="Name">{p.name}</Descriptions.Item>
        <Descriptions.Item label="Created">{p.created_at}</Descriptions.Item>
        <Descriptions.Item label="Classes" span={2}>
          {(p.classes || []).map((c) => <Tag key={c.id}>{c.name} (#{c.id})</Tag>)}
        </Descriptions.Item>
      </Descriptions>
      <Typography.Title level={5}>关联 Datasets（{p.datasets?.length ?? 0}）</Typography.Title>
      <Table
        rowKey={(r) => r.dataset_id + r.version}
        size="small"
        dataSource={p.datasets ?? []}
        pagination={false}
        style={{ marginBottom: 16 }}
        columns={[
          { title: "Dataset", dataIndex: "dataset_id", render: (v: string) => <a href={href("datasets", v)}><code>{v}</code></a> },
          { title: "Version", dataIndex: "version" },
          { title: "Purpose", dataIndex: "purpose" },
        ]}
      />
      <Typography.Title level={5}>关联 Runs（{p.runs?.length ?? 0}）</Typography.Title>
      <Table
        rowKey="id"
        size="small"
        dataSource={p.runs ?? []}
        pagination={false}
        columns={[
          { title: "Run", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
          { title: "State", dataIndex: "state", render: (v: string) => <Tag>{v}</Tag> },
          { title: "Created", dataIndex: "created_at", render: (v: string) => v.slice(0, 19) },
        ]}
      />
    </div>
  );
}
