import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert, App, Button, Checkbox, Descriptions, InputNumber, Modal, Progress, Select, Space, Table, Tag, Typography,
} from "antd";
import {
  AimOutlined, ArrowLeftOutlined, ArrowRightOutlined, DeleteOutlined, MinusOutlined,
  PlusOutlined, ScissorOutlined, StepForwardOutlined,
} from "@ant-design/icons";
import { api, Run } from "./api";
import { href } from "./router";

interface Box {
  id: number;
  class: string;
  xyxy: number[];
  yolo_verdict?: string;
}
interface YoloBox {
  class: string;
  xyxy: number[];
  conf?: number;
}
interface ReviewImage {
  image: string;
  src: string;
  boxes: Box[];
  yolo_boxes: YoloBox[];
  priority: number;
}
interface MissingBox {
  image: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  class?: string;
}
interface ReviewData {
  run_id: string;
  title: string;
  classes: string[];
  images: ReviewImage[];
  decisions: Record<string, string>;
  missing: MissingBox[];
  empty_images?: string[];
  progress: { total_boxes: number; reviewed_boxes: number; pending: number };
  queue: string[];
}

const CLASS_COLOR: Record<string, string> = {
  "electric scooter": "#1a7ff7",
  bicycle: "#e03131",
};
const PRIORITY_META: Record<number, { label: string; color: string }> = {
  0: { label: "P0 class mismatch", color: "error" },
  1: { label: "P1 teacher/student only", color: "warning" },
  2: { label: "P2 low IoU", color: "gold" },
  3: { label: "P3 agreement", color: "default" },
};
const VERDICT_LABEL: Record<string, string> = {
  class_mismatch: "class mismatch",
  teacher_only: "teacher only",
  yolo_only: "student only",
  fragmentation: "fragmentation",
  agree: "agree",
};
const BASE_W = 800;
const LOW_IOU = 0.35;

function iou(a: number[], b: number[]): number {
  const ix1 = Math.max(a[0], b[0]);
  const iy1 = Math.max(a[1], b[1]);
  const ix2 = Math.min(a[2], b[2]);
  const iy2 = Math.min(a[3], b[3]);
  const iw = Math.max(0, ix2 - ix1);
  const ih = Math.max(0, iy2 - iy1);
  const inter = iw * ih;
  const ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter;
  return ua <= 0 ? 0 : inter / ua;
}
function fmt(n: number): string {
  return Number.isFinite(n) ? n.toFixed(3) : "-";
}
function flipClass(c: string): string {
  return c === "bicycle" ? "electric scooter" : "bicycle";
}

// ============ Review hub (no runId) ============
function ReviewHub() {
  const [runs, setRuns] = useState<Run[]>([]);
  useEffect(() => {
    api<Run[]>("GET", "/api/runs").then(setRuns).catch(() => {});
  }, []);
  const reviewable = runs.filter((r) => r.stages.includes("REVIEW")).reverse();
  return (
    <div>
      <Typography.Title level={4}>Review（人工审核）</Typography.Title>
      <Typography.Paragraph type="secondary">
        选择一条包含 REVIEW 阶段的 Run 进入标注审核（PROJECT.md §1.30）。审核是 GT 建链前的人工门控。
      </Typography.Paragraph>
      <Table
        rowKey="id"
        size="small"
        dataSource={reviewable}
        pagination={false}
        columns={[
          { title: "Run", dataIndex: "id", render: (v: string) => <a href={href("review", v)}><code>{v}</code></a> },
          { title: "State", dataIndex: "state", render: (v: string) => <Tag color={["WAITING_REVIEW", "REVIEWING"].includes(v) ? "warning" : "default"}>{v}</Tag> },
          { title: "Created", dataIndex: "created_at", render: (v: string) => v.slice(0, 19) },
        ]}
      />
      {reviewable.length === 0 && (
        <Alert type="info" showIcon message="暂无含 REVIEW 阶段的 Run — 先在 Runs 页创建并启动一条完整链路。" />
      )}
    </div>
  );
}

// ============ Review workspace ============
export default function ReviewPage({ runId }: { runId?: string }) {
  if (!runId) return <ReviewHub />;
  return <ReviewWorkspace runId={runId} />;
}

function ReviewWorkspace({ runId }: { runId: string }) {
  const { message, modal } = App.useApp();
  const [data, setData] = useState<ReviewData | null>(null);
  const [idx, setIdx] = useState(0);
  const [err, setErr] = useState("");
  const [zoom, setZoom] = useState(1);
  const [layers, setLayers] = useState({ teacher: true, yolo: true, gt: true });
  const [mode, setMode] = useState<"normal" | "add" | "merge" | "split">("normal");
  const [selected, setSelected] = useState<number[]>([]);
  const [dragRect, setDragRect] = useState<{ x1: number; y1: number; x2: number; y2: number } | null>(null);
  const [addClass, setAddClass] = useState("electric scooter");
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [pendingAdd, setPendingAdd] = useState<{ x1: number; y1: number; x2: number; y2: number } | null>(null);
  const [modifyBox, setModifyBox] = useState<Box | null>(null);
  const [modifyClass, setModifyClass] = useState("electric scooter");
  const [modifyRect, setModifyRect] = useState<{ x1: number; y1: number; x2: number; y2: number }>({ x1: 0, y1: 0, x2: 0, y2: 0 });
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const dragStart = useRef<{ x: number; y: number } | null>(null);
  const dragCur = useRef<{ x: number; y: number } | null>(null);

  const reload = useCallback(() => {
    api<ReviewData>("GET", "/api/reviews/" + encodeURIComponent(runId))
      .then(setData)
      .catch((e) => setErr(String(e)));
  }, [runId]);

  useEffect(() => { reload(); }, [reload]);

  const im: ReviewImage | undefined = data?.images[idx];
  const missingForImage = useMemo(
    () => (data && im ? data.missing.filter((m) => m.image === im.image) : []),
    [data, im]
  );
  const emptyImgs = data?.empty_images ?? [];

  // ---- draw scene ----
  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img || !data || !im) return;
    const scale = (BASE_W * zoom) / img.naturalWidth;
    canvas.width = Math.round(img.naturalWidth * scale);
    canvas.height = Math.round(img.naturalHeight * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    const px = (v: number[]) => [v[0] * canvas.width, v[1] * canvas.height, v[2] * canvas.width, v[3] * canvas.height];
    const drawBox = (xyxy: number[], color: string, dashed: boolean, lw = 3) => {
      const [x1, y1, x2, y2] = px(xyxy);
      ctx.strokeStyle = color;
      ctx.lineWidth = lw;
      ctx.setLineDash(dashed ? [8, 6] : []);
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      ctx.setLineDash([]);
    };
    const label = (xyxy: number[], text: string, bg: string) => {
      const [x1, y1] = px(xyxy);
      ctx.font = "12px monospace";
      const w = ctx.measureText(text).width + 8;
      ctx.fillStyle = bg;
      ctx.fillRect(x1, Math.max(0, y1 - 18), w, 18);
      ctx.fillStyle = "#fff";
      ctx.fillText(text, x1 + 4, Math.max(13, y1 - 4));
    };
    // GT layer first (under), then teacher, then yolo on top
    if (layers.gt) {
      for (const m of missingForImage) {
        drawBox([m.x1, m.y1, m.x2, m.y2], "#2f9e44", false, 2);
        label([m.x1, m.y1, m.x2, m.y2], "ADD " + (m.class ?? ""), "#2f9e44");
      }
    }
    if (layers.teacher) {
      for (const b of im.boxes) {
        const d = data.decisions[String(b.id)] ?? "pending";
        if (d === "delete") continue;
        const flipped = d === "wrong_class";
        const color = d === "accept" ? "#2f9e44" : CLASS_COLOR[flipped ? flipClass(b.class) : b.class] ?? "#495057";
        drawBox(b.xyxy, color, false, selected.includes(b.id) ? 5 : 3);
        const tag = (flipped ? "→" + flipClass(b.class) : b.class) + (b.yolo_verdict && b.yolo_verdict !== "agree" ? " [" + VERDICT_LABEL[b.yolo_verdict] + "]" : "");
        label(b.xyxy, "#" + b.id + " " + tag, color);
      }
    }
    if (layers.yolo) {
      for (const y of im.yolo_boxes) {
        drawBox(y.xyxy, "#f59f00", true);
        label(y.xyxy, "YOLO " + (y.conf != null ? fmt(y.conf) : "") + " " + y.class, "#f59f00");
      }
    }
    if (mode === "add" && dragRect) {
      drawBox([dragRect.x1, dragRect.y1, dragRect.x2, dragRect.y2], "#7048e8", true, 2);
    }
  }, [data, im, zoom, layers, selected, mode, dragRect, missingForImage]);

  useEffect(() => {
    if (!data || !im) return;
    const img = new Image();
    img.onload = () => {
      imgRef.current = img;
      draw();
    };
    img.src = im.src;
  }, [data, idx, im, draw]);

  // ---- keyboard shortcuts ----
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (t && ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName)) return;
      if (!data || !im) return;
      const pendingBoxes = im.boxes.filter((b) => (data.decisions[String(b.id)] ?? "pending") === "pending");
      const focus = selected.length === 1 ? im.boxes.find((b) => b.id === selected[0]) : pendingBoxes[0];
      switch (e.key) {
        case "ArrowLeft": setIdx((i) => Math.max(0, i - 1)); e.preventDefault(); break;
        case "ArrowRight": setIdx((i) => Math.min(data.images.length - 1, i + 1)); e.preventDefault(); break;
        case "a": if (focus) decide(focus.id, "accept"); break;
        case "d": if (focus) decide(focus.id, "delete"); break;
        case "w": if (focus) decide(focus.id, "wrong_class"); break;
        case "s": if (focus) decide(focus.id, "skip"); break;
        case "m": if (focus) openModify(focus); break;
        case "e": confirmEmpty(); break;
        case "n": toggleAdd(); break;
        case "+": case "=": setZoom((z) => Math.min(4, z * 1.2)); break;
        case "-": setZoom((z) => Math.max(0.25, z / 1.2)); break;
        case "0": setZoom(1); break;
        case "Escape": setMode("normal"); setSelected([]); setDragRect(null); break;
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, im, selected]);

  // ---- canvas mouse for add mode ----
  const onMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (mode !== "add" || !canvasRef.current) return;
    const r = canvasRef.current.getBoundingClientRect();
    dragStart.current = { x: (e.clientX - r.left) / r.width, y: (e.clientY - r.top) / r.height };
    dragCur.current = dragStart.current;
    setDragRect({ x1: dragStart.current.x, y1: dragStart.current.y, x2: dragStart.current.x, y2: dragStart.current.y });
  };
  const onMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (mode !== "add" || !dragStart.current || !canvasRef.current) return;
    const r = canvasRef.current.getBoundingClientRect();
    const x = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    const y = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    dragCur.current = { x, y };
    setDragRect({ x1: dragStart.current.x, y1: dragStart.current.y, x2: x, y2: y });
  };
  const onMouseUp = () => {
    if (mode !== "add" || !dragStart.current || !dragCur.current) return;
    const a = dragStart.current;
    const b = dragCur.current;
    dragStart.current = null;
    dragCur.current = null;
    setDragRect(null);
    const x1 = Math.min(a.x, b.x), y1 = Math.min(a.y, b.y);
    const x2 = Math.max(a.x, b.x), y2 = Math.max(a.y, b.y);
    if (x2 - x1 < 0.01 || y2 - y1 < 0.01) return;
    setPendingAdd({ x1, y1, x2, y2 });
    setAddModalOpen(true);
  };

  // ---- actions ----
  const decide = (boxId: number, decision: string) => {
    if (!im) return;
    api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: boxId, decision })
      .then((updated) => { setData(updated); afterDecision(updated); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };
  const addBox = (box: { x1: number; y1: number; x2: number; y2: number }, cls: string) => {
    if (!im) return;
    api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: null, decision: "add", box: { ...box, class: cls } })
      .then((updated) => { setData(updated); afterDecision(updated); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };
  const acceptYolo = (y: YoloBox) => {
    if (!im) return;
    modal.confirm({
      title: "接受 YOLO 框加入 GT？",
      content: y.class + "  conf=" + (y.conf != null ? fmt(y.conf) : "-") + "  （将以 add 决策写入 GT）",
      onOk: () => addBox({ x1: y.xyxy[0], y1: y.xyxy[1], x2: y.xyxy[2], y2: y.xyxy[3] }, y.class),
    });
  };
  const emptyImage = () => {
    if (!im) return;
    api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: null, decision: "empty_image" })
      .then((updated) => { setData(updated); afterDecision(updated); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };
  const confirmEmpty = () => {
    if (!im) return;
    modal.confirm({
      title: "标记为空图？",
      content: "将删除本图全部教师框（共 " + im.boxes.length + " 个）。",
      okButtonProps: { danger: true },
      onOk: emptyImage,
    });
  };
  const skipImage = () => {
    if (!im) return;
    im.boxes.filter((b) => (data!.decisions[String(b.id)] ?? "pending") === "pending")
      .forEach((b, i) => {
        setTimeout(() => {
          api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: b.id, decision: "skip" })
            .then(setData).catch(() => {});
        }, i * 150);
      });
  };
  const afterDecision = (updated: ReviewData) => {
    if (!im) return;
    const remaining = updated.images.find((x) => x.image === im.image)?.boxes.some((b) => (updated.decisions[String(b.id)] ?? "pending") === "pending");
    if (!remaining && updated.queue.length > 0) {
      const next = updated.images.findIndex((x) => x.image === updated.queue[0]);
      if (next >= 0) setIdx(next);
    }
  };

  // ---- modify ----
  const openModify = (b: Box) => {
    setModifyBox(b);
    setModifyClass(b.class);
    setModifyRect({ x1: b.xyxy[0], y1: b.xyxy[1], x2: b.xyxy[2], y2: b.xyxy[3] });
  };
  const submitModify = () => {
    if (!modifyBox || !im) return;
    const r = modifyRect;
    if (r.x2 - r.x1 < 0.01 || r.y2 - r.y1 < 0.01) { message.error("框过小"); return; }
    // delete old + add new (two decisions; final state from the add response)
    api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: modifyBox.id, decision: "delete" })
      .then(() => addBox(r, modifyClass))
      .then(() => { message.success("已修改（删除原框 + 新增框）"); setModifyBox(null); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };

  // ---- merge / split ----
  const submitMerge = () => {
    if (!im || selected.length < 2) return;
    const chosen = im.boxes.filter((b) => selected.includes(b.id));
    const x1 = Math.min(...chosen.map((b) => b.xyxy[0]));
    const y1 = Math.min(...chosen.map((b) => b.xyxy[1]));
    const x2 = Math.max(...chosen.map((b) => b.xyxy[2]));
    const y2 = Math.max(...chosen.map((b) => b.xyxy[3]));
    let chain = Promise.resolve<ReviewData | null>(null);
    chosen.forEach((b) => {
      chain = chain.then(() => api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: b.id, decision: "delete" }));
    });
    chain.then(() => api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: null, decision: "add", box: { x1, y1, x2, y2, class: modifyClass } }))
      .then((updated) => { setData(updated); message.success("已合并 " + chosen.length + " 个框"); setMode("normal"); setSelected([]); afterDecision(updated); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };
  const submitSplit = () => {
    if (!im || selected.length !== 1) return;
    const b = im.boxes.find((x) => x.id === selected[0]);
    if (!b) return;
    const [x1, y1, x2, y2] = b.xyxy;
    const mid = (x1 + x2) / 2;
    api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: b.id, decision: "delete" })
      .then(() => api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: null, decision: "add", box: { x1, y1, x2: mid, y2, class: b.class } }))
      .then(() => api<ReviewData>("POST", "/api/reviews/" + runId + "/decision", { image: im.image, box_id: null, decision: "add", box: { x1: mid, y1, x2, y2, class: b.class } }))
      .then((updated) => { setData(updated); message.success("已纵向拆分"); setMode("normal"); setSelected([]); afterDecision(updated); })
      .catch((e) => { message.error(String(e)); setErr(String(e)); });
  };
  const toggleAdd = () => {
    setMode((m) => (m === "add" ? "normal" : "add"));
    setSelected([]);
  };

  if (err) return <Alert type="error" showIcon message={err} />;
  if (!data) return <Typography.Paragraph>loading…</Typography.Paragraph>;
  if (data.images.length === 0) return <Alert type="info" showIcon message="（无审核图片）" />;
  const current = im!;
  const p = data.progress;
  const pendingCount = current.boxes.filter((b) => (data.decisions[String(b.id)] ?? "pending") === "pending").length;

  const mergedMeta = PRIORITY_META[current.priority] ?? PRIORITY_META[3];

  return (
    <div>
      <Typography.Title level={4}>
        Review：<code>{data.run_id}</code> <Tag color="warning">{data.title}</Tag>
        <Button size="small" style={{ marginLeft: 12 }} href={href("runs", data.run_id)}>Run Detail</Button>
      </Typography.Title>
      <Space wrap style={{ marginBottom: 8 }}>
        <Tag color={mergedMeta.color}>{mergedMeta.label}</Tag>
        <Tag>进度 {p.reviewed_boxes}/{p.total_boxes}（剩余 {p.pending}）</Tag>
        {emptyImgs.includes(current.image) && <Tag color="error">已标空图</Tag>}
      </Space>
      <Progress percent={p.total_boxes ? Math.round((p.reviewed_boxes / p.total_boxes) * 100) : 0} size="small" style={{ marginBottom: 12 }} />

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
        {/* canvas panel */}
        <div style={{ flex: "1 1 640px", minWidth: 420 }}>
          <Space wrap style={{ marginBottom: 8 }}>
            <Button size="small" icon={<ArrowLeftOutlined />} disabled={idx === 0} onClick={() => setIdx((i) => i - 1)}>上一张</Button>
            <Button size="small" disabled={idx >= data.images.length - 1} onClick={() => setIdx((i) => i + 1)}>下一张<ArrowRightOutlined /></Button>
            <Button size="small" icon={<MinusOutlined />} onClick={() => setZoom((z) => Math.max(0.25, z / 1.2))}>zoom-</Button>
            <Button size="small" icon={<PlusOutlined />} onClick={() => setZoom((z) => Math.min(4, z * 1.2))}>zoom+</Button>
            <Button size="small" onClick={() => setZoom(1)}>100%</Button>
            <Checkbox checked={layers.teacher} onChange={(e) => setLayers({ ...layers, teacher: e.target.checked })}>Teacher 层</Checkbox>
            <Checkbox checked={layers.yolo} onChange={(e) => setLayers({ ...layers, yolo: e.target.checked })}>YOLO 层</Checkbox>
            <Checkbox checked={layers.gt} onChange={(e) => setLayers({ ...layers, gt: e.target.checked })}>GT 层</Checkbox>
            <Tag color={mode === "add" ? "processing" : "default"}>{mode === "add" ? "添加框模式（拖拽）" : "正常模式"}</Tag>
          </Space>
          <div style={{ border: "1px solid #e5e7eb", borderRadius: 8, overflow: "auto", maxHeight: "72vh", background: "#111" }}>
            <canvas
              ref={canvasRef}
              onMouseDown={onMouseDown}
              onMouseMove={onMouseMove}
              onMouseUp={onMouseUp}
              onWheel={(e) => { e.preventDefault(); setZoom((z) => Math.min(4, Math.max(0.25, z * (e.deltaY < 0 ? 1.1 : 0.9)))); }}
              style={{ display: "block", cursor: mode === "add" ? "crosshair" : "default" }}
            />
          </div>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            图 {idx + 1}/{data.images.length} <code>{current.image}</code> — 蓝=电瓶车 红=自行车 橙虚线=YOLO 绿=GT；滚轮缩放，←/→ 切图
          </Typography.Text>
        </div>

        {/* actions panel */}
        <div style={{ flex: "0 0 340px" }}>
          <Space wrap style={{ marginBottom: 8 }}>
            <Button size="small" type="primary" icon={<AimOutlined />} onClick={toggleAdd}>{mode === "add" ? "取消添加" : "添加框(N)"}</Button>
            <Button size="small" danger icon={<DeleteOutlined />} onClick={confirmEmpty}>空图(E)</Button>
            <Button size="small" icon={<StepForwardOutlined />} onClick={skipImage}>跳过本图(S)</Button>
            <Button size="small" icon={<ScissorOutlined />} disabled={selected.length < 2} onClick={() => { setMode("merge"); }}>
              合并{selected.length >= 2 ? "(" + selected.length + ")" : ""}
            </Button>
            <Button size="small" disabled={selected.length !== 1} onClick={() => { setMode("split"); }}>
              拆分{selected.length === 1 ? "(1)" : ""}
            </Button>
          </Space>
          {mode === "merge" && (
            <Alert style={{ marginBottom: 8 }} type="warning" showIcon
              message={"合并模式：已选 " + selected.length + " 个框 → 合并为包围盒"}
              action={<Button size="small" type="primary" onClick={submitMerge}>确认合并</Button>} />
          )}
          {mode === "split" && (
            <Alert style={{ marginBottom: 8 }} type="warning" showIcon
              message="拆分模式：将选中框纵向拆为两个"
              action={<Button size="small" type="primary" onClick={submitSplit}>确认拆分</Button>} />
          )}

          <Typography.Title level={5}>教师框裁决（{current.boxes.length}，待审 {pendingCount}）</Typography.Title>
          {current.boxes.length === 0 ? <Typography.Text type="secondary">（本图无教师框）</Typography.Text> : (
            <div style={{ maxHeight: 420, overflow: "auto", border: "1px solid #f0f0f0", borderRadius: 6 }}>
              {current.boxes.map((b) => {
                const d = data.decisions[String(b.id)] ?? "pending";
                const isSel = selected.includes(b.id);
                return (
                  <div key={b.id} style={{ padding: 8, borderBottom: "1px solid #f0f0f0", background: isSel ? "#e7f5ff" : d === "pending" ? "#fff" : "#fafafa" }}>
                    <Space wrap>
                      <Checkbox checked={isSel} onChange={(e) => setSelected((s) => (e.target.checked ? [...s, b.id] : s.filter((x) => x !== b.id)))} />
                      <code>#{b.id}</code>
                      <Tag color={CLASS_COLOR[b.class] ?? "default"}>{b.class}</Tag>
                      {b.yolo_verdict && b.yolo_verdict !== "agree" && <Tag color="gold">{VERDICT_LABEL[b.yolo_verdict]}</Tag>}
                      <Tag>{d === "pending" ? "待审" : d}</Tag>
                    </Space>
                    <div style={{ marginTop: 6 }}>
                      <Space size={4} wrap>
                        <Button size="small" type={d === "accept" ? "primary" : "default"} onClick={() => decide(b.id, "accept")}>保留</Button>
                        <Button size="small" type={d === "wrong_class" ? "primary" : "default"} onClick={() => decide(b.id, "wrong_class")}>类别错</Button>
                        <Button size="small" danger onClick={() => decide(b.id, "delete")}>删除</Button>
                        <Button size="small" onClick={() => decide(b.id, "skip")}>跳过</Button>
                        <Button size="small" onClick={() => openModify(b)}>修改</Button>
                      </Space>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          <Typography.Title level={5} style={{ marginTop: 12 }}>YOLO 框（接受为 GT）</Typography.Title>
          {current.yolo_boxes.length === 0 ? <Typography.Text type="secondary">（本图无 YOLO 框）</Typography.Text> : (
            <div style={{ maxHeight: 200, overflow: "auto", border: "1px solid #f0f0f0", borderRadius: 6 }}>
              {current.yolo_boxes.map((y, i) => {
                const maxIou = current.boxes.reduce((m, b) => Math.max(m, iou(y.xyxy, b.xyxy)), 0);
                return (
                  <div key={i} style={{ padding: 8, borderBottom: "1px solid #f0f0f0" }}>
                    <Space wrap>
                      <Tag color="orange">{y.class}</Tag>
                      <Typography.Text style={{ fontSize: 12 }}>conf={y.conf != null ? fmt(y.conf) : "-"} IoU={fmt(maxIou)}</Typography.Text>
                      {maxIou < LOW_IOU && <Tag color="gold">student only</Tag>}
                      <Button size="small" type="primary" ghost onClick={() => acceptYolo(y)}>接受为 GT</Button>
                    </Space>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* add modal */}
      <Modal
        title="添加框到 GT"
        open={addModalOpen}
        onOk={() => { if (pendingAdd) addBox(pendingAdd, addClass); setAddModalOpen(false); setPendingAdd(null); }}
        onCancel={() => { setAddModalOpen(false); setPendingAdd(null); }}
        okText="添加"
      >
        <Descriptions column={2} size="small" bordered>
          <Descriptions.Item label="x1">{pendingAdd?.x1.toFixed(3)}</Descriptions.Item>
          <Descriptions.Item label="y1">{pendingAdd?.y1.toFixed(3)}</Descriptions.Item>
          <Descriptions.Item label="x2">{pendingAdd?.x2.toFixed(3)}</Descriptions.Item>
          <Descriptions.Item label="y2">{pendingAdd?.y2.toFixed(3)}</Descriptions.Item>
        </Descriptions>
        <div style={{ marginTop: 12 }}>
          <Typography.Text>类别：</Typography.Text>
          <Select style={{ width: 200 }} value={addClass} onChange={setAddClass}
            options={data.classes.map((c) => ({ value: c, label: c }))} />
        </div>
      </Modal>

      {/* modify modal */}
      <Modal
        title={"修改框 #" + (modifyBox?.id ?? "")}
        open={!!modifyBox}
        onOk={submitModify}
        onCancel={() => setModifyBox(null)}
        okText="保存（删旧+新增）"
      >
        {modifyBox && (
          <div>
            <Space style={{ marginBottom: 12 }}>
              <Typography.Text>类别：</Typography.Text>
              <Select style={{ width: 200 }} value={modifyClass} onChange={setModifyClass}
                options={data.classes.map((c) => ({ value: c, label: c }))} />
            </Space>
            <Space wrap>
              <span>x1 <InputNumber style={{ width: 90 }} min={0} max={1} step={0.01} value={modifyRect.x1} onChange={(v) => setModifyRect({ ...modifyRect, x1: v ?? 0 })} /></span>
              <span>y1 <InputNumber style={{ width: 90 }} min={0} max={1} step={0.01} value={modifyRect.y1} onChange={(v) => setModifyRect({ ...modifyRect, y1: v ?? 0 })} /></span>
              <span>x2 <InputNumber style={{ width: 90 }} min={0} max={1} step={0.01} value={modifyRect.x2} onChange={(v) => setModifyRect({ ...modifyRect, x2: v ?? 0 })} /></span>
              <span>y2 <InputNumber style={{ width: 90 }} min={0} max={1} step={0.01} value={modifyRect.y2} onChange={(v) => setModifyRect({ ...modifyRect, y2: v ?? 0 })} /></span>
            </Space>
          </div>
        )}
      </Modal>
    </div>
  );
}
