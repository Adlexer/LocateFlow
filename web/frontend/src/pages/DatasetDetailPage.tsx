import { useEffect, useState } from "react";
import { Descriptions, Skeleton, Table, Tag, Typography } from "antd";
import { api } from "../api";
import { href } from "../router";

export default function DatasetDetailPage({ datasetId }: { datasetId: string }) {
  const [d, setD] = useState<any | null>(null);
  const [runs, setRuns] = useState<any[]>([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<any>("GET", "/api/datasets/" + encodeURIComponent(datasetId)).then(setD).catch((e) => setErr(String(e)));
    api<any[]>("GET", "/api/runs").then((rs) => setRuns(rs.filter((r) => r.dataset_version && r.dataset_version.startsWith(datasetId + "/")))).catch(() => {});
  }, [datasetId]);

  if (err) return <Typography.Text type="danger">{err}</Typography.Text>;
  if (!d) return <Skeleton active />;

  return (
    <div>
      <Typography.Title level={4}>Dataset Detail：<code>{d.dataset_id}</code></Typography.Title>
      <Descriptions bordered size="small" column={2} style={{ marginBottom: 16 }}>
        <Descriptions.Item label="Latest Version">{d.latest?.version}</Descriptions.Item>
        <Descriptions.Item label="Purpose">{d.latest?.purpose}</Descriptions.Item>
        <Descriptions.Item label="Project">{d.latest?.project_id ?? "-"}</Descriptions.Item>
        <Descriptions.Item label="Manifest"><Typography.Text style={{ fontSize: 12 }}>{d.latest?.manifest_path}</Typography.Text></Descriptions.Item>
      </Descriptions>
      <Typography.Title level={5}>版本链（{d.versions?.length ?? 0}）</Typography.Title>
      <Table
        rowKey="version"
        size="small"
        dataSource={d.versions ?? []}
        pagination={false}
        style={{ marginBottom: 16 }}
        columns={[
          { title: "Version", dataIndex: "version", render: (v: string) => <Tag>{v}</Tag> },
          { title: "Purpose", dataIndex: "purpose" },
          { title: "SHA256", dataIndex: "sha256", render: (v: string | null) => (v ? v.slice(0, 16) + "…" : "-") },
        ]}
      />
      <Typography.Title level={5}>使用该 Dataset 的 Runs（{runs.length}）</Typography.Title>
      <Table
        rowKey="id"
        size="small"
        dataSource={runs}
        pagination={false}
        columns={[
          { title: "Run", dataIndex: "id", render: (v: string) => <a href={href("runs", v)}><code>{v}</code></a> },
          { title: "Dataset version", dataIndex: "dataset_version" },
          { title: "State", dataIndex: "state", render: (v: string) => <Tag>{v}</Tag> },
        ]}
      />
    </div>
  );
}
