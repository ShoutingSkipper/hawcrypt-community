"use client";

import { ExternalLink, Trash2 } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Loader } from "@/components/Brand";
import { RiskBar } from "@/components/Risk";
import { Card, Notice } from "@/components/ui";
import { getJSON } from "@/lib/api";
import type { SavedReport } from "@/lib/methodology";

export default function Reports() {
  const [data, setData] = useState<{ folder: string; reports: SavedReport[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => getJSON<{ folder: string; reports: SavedReport[] }>("/scan-reports").then(setData)
    .catch((e) => setError((e as Error).message)), []);
  useEffect(() => { load(); }, [load]);

  async function remove(id: string) {
    if (!confirm("Delete this report from your disk? This cannot be undone.")) return;
    const res = await fetch(`/api/scan-reports/${id}`, { method: "DELETE" });
    if (res.ok || res.status === 404) load(); else setError("Could not delete the report");
  }

  if (error) return <Notice tone="error">{error}</Notice>;
  if (!data) return <Loader label="Loading saved reports" />;
  return (
    <div className="enter mx-auto max-w-[920px]">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[28px] font-medium tracking-tight text-text">Saved scan reports</h1>
          <p className="mt-2 text-[14px] text-text-2">HTML files on this computer, in <span className="font-mono text-[13px]">{data.folder}</span></p>
        </div>
        <Link href="/scan" className="inline-flex min-h-10 items-center rounded-xl bg-accent px-4 text-[14px] font-medium text-accent-ink">New scan</Link>
      </header>
      {data.reports.length === 0 ? (
        <Card><p className="text-[14px] text-text-2">No scans yet. <Link href="/scan" className="text-accent underline">Scan an endpoint</Link></p></Card>
      ) : (
        <Card>
          <ul className="divide-y divide-line">
            {data.reports.map((r) => (
              <li key={r.id} className="grid gap-3 py-4 sm:grid-cols-[1fr_200px_auto] sm:items-center">
                <div className="min-w-0">
                  <p className="truncate font-mono text-[14px] text-text">{r.target}:{r.port} <span className="text-text-3">{r.protocol.toUpperCase()}</span></p>
                  <p className="mt-0.5 text-[13px] text-text-3">{new Date(r.scanned_at).toLocaleString()} · {r.summary.total} findings, {r.summary.quantum_vulnerable} quantum-vulnerable</p>
                </div>
                <RiskBar risk={r.summary.risk} />
                <div className="flex gap-1">
                  <a href={`/api/scan-reports/${r.id}`} target="_blank" rel="noopener" aria-label={`Open report for ${r.target}`}
                    className="inline-flex min-h-10 items-center gap-1.5 rounded-xl px-3 text-[14px] text-accent hover:bg-surface-2">
                    Open <ExternalLink className="size-4" strokeWidth={1.5} />
                  </a>
                  <button onClick={() => remove(r.id)} aria-label={`Delete report for ${r.target}`}
                    className="inline-flex size-10 items-center justify-center rounded-xl text-text-3 hover:bg-surface-2 hover:text-text">
                    <Trash2 className="size-4" strokeWidth={1.5} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
