"use client";

import { ExternalLink } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Loader } from "@/components/Brand";
import { RiskBar, RiskCounts } from "@/components/Risk";
import { Button, Card, Notice, cx, inputCls } from "@/components/ui";
import { getJSON, postJSON } from "@/lib/api";
import { RISK_LABEL, type ScanResult } from "@/lib/methodology";

type Kind = "domain" | "api" | "device" | "network";
const KINDS: { id: Kind; label: string; hint: string; port: number; protocol: "tls" | "ssh"; placeholder: string }[] = [
  { id: "domain", label: "Website or domain", hint: "HTTPS on a public or internal site", port: 443, protocol: "tls", placeholder: "example.com" },
  { id: "api", label: "API endpoint", hint: "The host of a REST or gRPC API over TLS", port: 443, protocol: "tls", placeholder: "api.example.com" },
  { id: "device", label: "Device or server", hint: "SSH on a server, router, firewall or appliance", port: 22, protocol: "ssh", placeholder: "192.168.1.10" },
  { id: "network", label: "Network service", hint: "Any TLS service: mail, LDAPS, VPN portal, database", port: 993, protocol: "tls", placeholder: "mail.example.com" },
];

export default function ScanPage() {
  const [health, setHealth] = useState<{ scan_enabled: boolean; reports_dir: string | null; pro_url?: string } | null>(null);
  const [kind, setKind] = useState<Kind>("domain");
  const [target, setTarget] = useState("");
  const [port, setPort] = useState(443);
  const [protocol, setProtocol] = useState<"tls" | "ssh">("tls");
  const [sensitivity, setSensitivity] = useState("medium");
  const [authorised, setAuthorised] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResult | null>(null);

  useEffect(() => { getJSON<typeof health>("/health").then(setHealth).catch(() => setHealth({ scan_enabled: false, reports_dir: null })); }, []);
  const pick = (k: Kind) => {
    const d = KINDS.find((x) => x.id === k)!;
    setKind(k); setPort(d.port); setProtocol(d.protocol);
  };

  async function scan(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null); setResult(null);
    try {
      setResult(await postJSON<ScanResult>("/scan", { target: target.trim(), port, protocol, data_sensitivity: sensitivity, authorised }));
    } catch (x) { setError((x as Error).message); } finally { setBusy(false); }
  }

  if (!health) return <Loader label="Checking the scanner" />;
  if (!health.scan_enabled) {
    return (
      <div className="mx-auto max-w-[620px] py-12">
        <h1 className="text-[26px] font-medium tracking-tight text-text">Endpoint scan</h1>
        <Notice>The endpoint scan runs only when you install HawCrypt Community on your own machine, so scans start from your
          network and reports stay on your disk. See the README for the two-command setup.</Notice>
      </div>
    );
  }
  const active = KINDS.find((x) => x.id === kind)!;
  return (
    <div className="enter mx-auto max-w-[920px]">
      <header className="mb-6">
        <h1 className="text-[28px] font-medium tracking-tight text-text">Scan one endpoint</h1>
        <p className="mt-2 max-w-[64ch] text-[15px] leading-relaxed text-text-2">
          HawCrypt connects to one host and port from this computer, reads the cryptography it offers and negotiates, and maps
          each item to its NIST post-quantum replacement. The HTML report is saved on this machine.
        </p>
      </header>

      <Card>
        <form onSubmit={scan} className="space-y-6">
          <fieldset>
            <legend className="text-[13px] text-text-2">What are you checking?</legend>
            <div className="mt-2 grid gap-2 sm:grid-cols-4">
              {KINDS.map((k) => (
                <label key={k.id} className={cx("flex min-h-11 cursor-pointer flex-col rounded-xl border px-3.5 py-2.5 transition-colors",
                  kind === k.id ? "border-accent bg-accent-soft" : "border-line hover:border-line-strong")}>
                  <span className="flex items-center gap-2 text-[14px] text-text">
                    <input type="radio" name="kind" className="accent-[var(--accent)]" checked={kind === k.id} onChange={() => pick(k.id)} />
                    {k.label}
                  </span>
                  <span className="mt-1 text-[12px] leading-snug text-text-3">{k.hint}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-[1fr_120px_140px]">
            <label className="block">
              <span className="text-[13px] text-text-2">Host name or IP address</span>
              <input className={cx(inputCls, "mt-1.5 font-mono")} required value={target} onChange={(e) => setTarget(e.target.value)}
                placeholder={active.placeholder} autoComplete="off" spellCheck={false} maxLength={253} />
            </label>
            <label className="block">
              <span className="text-[13px] text-text-2">Port</span>
              <input className={cx(inputCls, "mt-1.5 font-mono")} type="number" min={1} max={65535} required value={port}
                onChange={(e) => setPort(Number(e.target.value))} />
            </label>
            <label className="block">
              <span className="text-[13px] text-text-2">Protocol</span>
              <select className={cx(inputCls, "mt-1.5")} value={protocol} onChange={(e) => setProtocol(e.target.value as "tls" | "ssh")}>
                <option value="tls">TLS</option><option value="ssh">SSH</option>
              </select>
            </label>
          </div>

          <label className="block max-w-[320px]">
            <span className="text-[13px] text-text-2">How sensitive is the data it handles?</span>
            <select className={cx(inputCls, "mt-1.5")} value={sensitivity} onChange={(e) => setSensitivity(e.target.value)}>
              <option value="low">Low</option><option value="medium">Medium</option><option value="high">High (personal, financial, health, secrets)</option>
            </select>
          </label>

          <label className="flex items-start gap-3 text-[14px] text-text-2">
            <input type="checkbox" className="mt-1 size-4 accent-[var(--accent)]" checked={authorised} onChange={(e) => setAuthorised(e.target.checked)} required />
            I own this endpoint or have written permission to test it.
          </label>

          {error && <Notice tone="error">{error}</Notice>}
          <div className="flex flex-wrap items-center gap-4">
            <Button type="submit" disabled={busy || !authorised || !target.trim()}>{busy ? "Scanning" : "Scan endpoint"}</Button>
            <span className="text-[12px] text-text-3">One host and one port per scan · reports saved to {health.reports_dir}</span>
          </div>
        </form>
      </Card>

      {busy && <Loader label={`Scanning ${target}:${port}`} />}
      {result && <Result r={result} proUrl={health.pro_url} />}
    </div>
  );
}

function Result({ r, proUrl }: { r: ScanResult; proUrl?: string }) {
  const url = `/api/scan-reports/${r.report_id}`;
  return (
    <section className="enter mt-6 space-y-4">
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-[13px] text-text-3">{r.protocol.toUpperCase()} · {r.target}:{r.port} · {r.ip} · {r.duration_seconds}s</p>
            <h2 className="mt-2 max-w-[60ch] text-[19px] font-medium leading-snug text-text">{r.summary.headline}</h2>
          </div>
          <div className="flex gap-2">
            <a href={url} target="_blank" rel="noopener" className="inline-flex min-h-10 items-center gap-2 rounded-xl bg-accent px-4 text-[14px] font-medium text-accent-ink hover:opacity-90">
              Open HTML report <ExternalLink className="size-4" strokeWidth={1.5} />
            </a>
            <a href={`${url}?download=true`} className="inline-flex min-h-10 items-center rounded-xl border border-line-strong px-4 text-[14px] text-text hover:bg-surface-2">Download</a>
          </div>
        </div>
        <RiskBar risk={r.summary.risk} className="mt-5" />
        <RiskCounts risk={r.summary.risk} className="mt-4" />
        {r.errors.length > 0 && <p className="mt-4 text-[13px] text-text-3">Problems during the scan: {r.errors.join("; ")}</p>}
      </Card>
      <Card title={`${r.findings.length} findings`} meta="Most urgent first. The HTML report has every detail">
        <ul className="divide-y divide-line">
          {r.findings.slice(0, 12).map((f, i) => (
            <li key={i} className="grid gap-1 py-3 sm:grid-cols-[150px_1fr_1fr] sm:gap-4">
              <span className="flex items-center gap-2 text-[13px] text-text-2">
                <span className="size-2 rounded-full" style={{ background: `var(--${f.quantum_risk})` }} />{RISK_LABEL[f.quantum_risk]}
              </span>
              <span><span className="block font-mono text-[13px] text-text">{f.algorithm}</span>
                <span className="text-[13px] text-text-3">{f.observation}</span></span>
              <span className="text-[13px] text-text-2">{f.pqc_target ?? (f.quantum_risk === "none" ? "No change" : "Investigate first")}</span>
            </li>
          ))}
        </ul>
        <Link href="/reports" className="mt-4 inline-block text-[14px] text-accent underline-offset-4 hover:underline">All saved reports</Link>
      </Card>
      {proUrl?.startsWith("http") && (
        <p className="px-1 text-[13px] text-text-3">
          This covers one endpoint. For every endpoint, your code, certificates and keys, with a plan mapped to your regulator,{" "}
          <a href={proUrl} target="_blank" rel="noopener noreferrer" className="text-text-2 underline underline-offset-4 hover:text-text">see HawCrypt Pro</a>.
        </p>
      )}
    </section>
  );
}
