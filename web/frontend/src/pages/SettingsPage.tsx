import { useEffect, useState } from "react";
import { Alert, Card, Descriptions, Tag, Typography } from "antd";
import { api } from "../api";

interface Settings {
  service: string;
  version: string;
  python: string;
  python_version: string;
  os: string;
  workspace: string;
  runtime_backend: string;
  wsl_available: boolean;
  wsl_distro: string;
  runtime_mode: string;
  reports_dir: string;
  runs_dir: string;
  models_dir: string;
  api_docs: string;
}

export default function SettingsPage() {
  const [s, setS] = useState<Settings | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<Settings>("GET", "/api/settings").then(setS).catch((e) => setErr(String(e)));
  }, []);

  return (
    <div>
      <Typography.Title level={4}>Settings（平台运行环境）</Typography.Title>
      <Typography.Paragraph type="secondary">
        本地自用工具：控制面运行于 Windows conda（locateflow），训练/推理按 reports/12 的策略派发（WSL first → Windows conda fallback）。
      </Typography.Paragraph>

      <Alert
        style={{ marginBottom: 16 }}
        type={s?.runtime_backend === "wsl" ? "info" : "warning"}
        showIcon
        message={"当前运行时分派后端：" + (s?.runtime_backend ?? "…")}
        description={
          s?.runtime_backend === "wsl"
            ? "WSL 可用（" + (s?.wsl_distro ?? "") + "）。教师 LoRA / GPU 训练经 WSL 环境执行；平台 UI 仍在 Windows 侧。"
            : "WSL 不可用或未启用，回退到 Windows conda（locateflow）。所有阶段在同一 conda 环境内执行。"
        }
      />

      {err && <Typography.Paragraph type="danger">{err}</Typography.Paragraph>}
      {s && (
        <Card size="small" title="环境信息">
          <Descriptions bordered size="small" column={1}>
            <Descriptions.Item label="Service">{s.service} v{s.version}</Descriptions.Item>
            <Descriptions.Item label="Python">{s.python}（{s.python_version}）</Descriptions.Item>
            <Descriptions.Item label="OS">{s.os}</Descriptions.Item>
            <Descriptions.Item label="Workspace"><code>{s.workspace}</code></Descriptions.Item>
            <Descriptions.Item label="Runtime mode">
              {s.runtime_mode} <Tag>{s.runtime_backend}</Tag> WSL 可用: {s.wsl_available ? "是" : "否"}
            </Descriptions.Item>
            <Descriptions.Item label="Reports dir"><code>{s.reports_dir}</code></Descriptions.Item>
            <Descriptions.Item label="Runs dir"><code>{s.runs_dir}</code></Descriptions.Item>
            <Descriptions.Item label="Models dir"><code>{s.models_dir}</code></Descriptions.Item>
            <Descriptions.Item label="API Docs"><a href={s.api_docs} target="_blank" rel="noreferrer">{s.api_docs}</a></Descriptions.Item>
          </Descriptions>
        </Card>
      )}

      <Card size="small" title="项目规范参考" style={{ marginTop: 16 }}>
        <Typography.Paragraph style={{ marginBottom: 0 }}>
          UI 设计实现见 PROJECT.md §1.29（页面架构）、§1.30（Review UI）、§1.31（Run Console）。阶段报告位于 <code>reports/</code>。
        </Typography.Paragraph>
      </Card>
    </div>
  );
}
