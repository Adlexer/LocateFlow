import { useEffect, useState } from "react";

export function parseHash(): string[] {
  const h = window.location.hash.replace(/^#\/?/, "");
  if (!h) return [];
  return h.split("/").map((s) => decodeURIComponent(s)).filter(Boolean);
}

export function useHashRoute(): string[] {
  const [seg, setSeg] = useState<string[]>(parseHash());
  useEffect(() => {
    const on = () => setSeg(parseHash());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return seg;
}

export function href(...parts: (string | number)[]): string {
  return "#/" + parts.map((p) => encodeURIComponent(String(p))).join("/");
}

export function navigate(...parts: (string | number)[]): void {
  window.location.hash = href(...parts);
}
