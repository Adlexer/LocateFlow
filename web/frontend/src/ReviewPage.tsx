import { useEffect, useRef, useState } from "react";

interface Box {
  id: number;
  class: string;
  xyxy: number[];
  yolo_verdict?: string;
}

interface ReviewImage {
  image: string;
  src: string;
  boxes: Box[];
  yolo_boxes: { class: string; xyxy: number[]; conf?: number }[];
  priority: number;
}

interface ReviewData {
  run_id: string;
  title: string;
  classes: string[];
  images: ReviewImage[];
  decisions: Record<string, string>;
  missing: unknown[];
  progress: { total_boxes: number; reviewed_boxes: number; pending: number };
  queue: string[];
}

const CLASS_COLOR: Record<string, string> = {
  "electric scooter": "#1a7ff7",
  bicycle: "#e03131",
};

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + " " + r.status);
  return r.json();
}

function drawOverlay(canvas: HTMLCanvasElement, img: HTMLImageElement, im: ReviewImage, decisions: Record<string, string>) {
  const W = 800;
  const scale = W / img.naturalWidth;
  canvas.width = W;
  canvas.height = Math.round(img.naturalHeight * scale);
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
  const draw = (xyxy: number[], color: string, dashed: boolean) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 3;
    ctx.setLineDash(dashed ? [6, 5] : []);
    ctx.strokeRect(xyxy[0] * canvas.width, xyxy[1] * canvas.height, (xyxy[2] - xyxy[0]) * canvas.width, (xyxy[3] - xyxy[1]) * canvas.height);
    ctx.setLineDash([]);
  };
  for (const b of im.boxes) {
    const d = decisions[String(b.id)] ?? "pending";
    if (d === "delete") continue;
    draw(b.xyxy, d === "accept" ? "#2f9e44" : CLASS_COLOR[b.class] ?? "#495057", false);
    ctx.fillStyle = "rgba(0,0,0,.55)";
    ctx.fillRect(b.xyxy[0] * canvas.width, Math.max(0, b.xyxy[1] * canvas.height - 18), 90, 18);
    ctx.fillStyle = "#fff";
    ctx.font = "12px monospace";
    ctx.fillText(`${b.id} ${b.class}`, b.xyxy[0] * canvas.width + 4, Math.max(14, b.xyxy[1] * canvas.height - 4));
  }
  for (const y of im.yolo_boxes) draw(y.xyxy, "#f59f00", true);
}

export default function ReviewPage({ runId }: { runId: string }) {
  const [data, setData] = useState<ReviewData | null>(null);
  const [idx, setIdx] = useState(0);
  const [err, setErr] = useState("");
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);

  const reload = () =>
    getJSON<ReviewData>(`/api/reviews/${runId}`)
      .then(setData)
      .catch((e) => setErr(String(e)));

  useEffect(() => {
    reload();
  }, [runId]);

  const im = data?.images[idx];

  useEffect(() => {
    if (!data || !im) return;
    const img = new Image();
    img.onload = () => {
      imgRef.current = img;
      if (canvasRef.current) drawOverlay(canvasRef.current, img, im, data.decisions);
    };
    img.src = im.src;
  }, [data, idx, im]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!data) return;
      if (e.key === "ArrowRight") setIdx((i) => Math.min(i + 1, data.images.length - 1));
      if (e.key === "ArrowLeft") setIdx((i) => Math.max(i - 1, 0));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [data]);

  if (err) return <p style={{ padding: 24 }}>Error: {err}</p>;
  if (!data) return <p style={{ padding: 24 }}>loading…</p>;
  if (data.images.length === 0) return <p style={{ padding: 24 }}>（无审核图片）</p>;
  const current = im!;

  const decide = (image: string, box_id: number | null, decision: string, box?: Record<string, number>) => {
    const body = { image, box_id, decision, box };
    fetch(`/api/reviews/${runId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })
      .then((r) => r.json())
      .then((updated) => {
        setData(updated);
        if (updated.queue.length > 0) {
          const next = updated.images.findIndex((x: ReviewImage) => x.image === updated.queue[0]);
          if (next >= 0) setIdx(next);
        }
      })
      .catch((e) => setErr(String(e)));
  };

  const p = data.progress;

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: 24 }}>
      <h1>{data.title}</h1>
      <p>
        <code>{data.run_id}</code> — 进度 {p.reviewed_boxes}/{p.total_boxes}（剩余 {p.pending}）；←/→ 切图
      </p>
      <div style={{ background: "#e9ecef", borderRadius: 6, height: 8, margin: "8px 0 16px" }}>
        <div style={{ background: "#2f9e44", height: 8, borderRadius: 6, width: `${(p.reviewed_boxes / Math.max(1, p.total_boxes)) * 100}%` }} />
      </div>
      <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
        <div>
          <canvas ref={canvasRef} style={{ border: "1px solid #ccc", maxWidth: 800 }} />
          <p style={{ fontSize: 12, color: "#666" }}>
            图 {idx + 1}/{data.images.length} <code>{current.image}</code>（P{current.priority}） — 蓝/红=教师框，橙虚线=YOLO，绿=已接受
          </p>
        </div>
        <div style={{ minWidth: 320 }}>
          <h3>教师框裁决</h3>
          {current.boxes.length === 0 ? <p>（本图无教师框）</p> : (
            <ul style={{ listStyle: "none", padding: 0 }}>
              {current.boxes.map((b) => {
                const d = data.decisions[String(b.id)] ?? "pending";
                return (
                  <li key={b.id} style={{ marginBottom: 8, padding: 8, border: "1px solid #dee2e6", borderRadius: 6, opacity: d === "pending" ? 1 : 0.6 }}>
                    <code>#{b.id}</code> {b.class}（{b.yolo_verdict}） — <b>{d}</b>
                    <div style={{ marginTop: 6 }}>
                      <button onClick={() => decide(current.image, b.id, "accept")} style={{ marginRight: 6 }}>保留</button>
                      <button onClick={() => decide(current.image, b.id, "wrong_class")} style={{ marginRight: 6 }}>类别错</button>
                      <button onClick={() => decide(current.image, b.id, "delete")}>删除</button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>
    </main>
  );
}