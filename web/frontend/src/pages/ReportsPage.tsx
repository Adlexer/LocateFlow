import { useEffect, useState } from "react";
import { App, Button, Card, Select, Typography } from "antd";
import { ReloadOutlined } from "@ant-design/icons";

export default function ReportsPage() {
  const { message } = App.useApp();
  const [data, setData] = useState<Record<string, string | null> | null>(null);
  const [active, setActive] = useState("progress_report");
  const [msg, setMsg] = useState("");

  const load = () => fetch("/api/reports").then((r) => r.json()).then(setData).catch((e) => setMsg(String(e)));
  useEffect(() => { load(); }, []);

  const generate = () =>
    fetch("/api/reports/generate", { method: "POST" })
      .then((r) => r.json())
      .then((d) => { message.success("报告已重新生成"); setMsg("已重新生成"); load(); return d; })
      .catch((e) => { message.error(String(e)); setMsg(String(e)); });

  const keys = ["progress_report", "result_report", "INDEX"];
  const content = data?.[active];

  return (
    <div>
      <Typography.Title level={4}>Reports（自动报告）</Typography.Title>
      <Typography.Paragraph type="secondary">
        由 ReportService 自动生成于 reports/platform/（progress_report.md / result_report.md / INDEX.md），跨 Session 恢复项目状态（report skill）。
      </Typography.Paragraph>
      <Button type="primary" icon={<ReloadOutlined />} onClick={generate} style={{ marginBottom: 12 }}>
        重新生成
      </Button>{" "}
      {msg && <Typography.Text type="secondary">{msg}</Typography.Text>}

      <Card size="small" title="报告查看">
        <Select style={{ width: 260, marginBottom: 12 }} value={active} onChange={setActive}
          options={keys.map((k) => ({ value: k, label: k + (data?.[k] ? "" : "（空）") }))} />
        <pre style={{ background: "#f6f8fa", border: "1px solid #eee", borderRadius: 6, padding: 16, fontSize: 12, maxHeight: 560, overflow: "auto", whiteSpace: "pre-wrap" }}>
          {content ?? "（无内容，请先生成）"}
        </pre>
      </Card>
    </div>
  );
}
