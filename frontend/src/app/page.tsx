import Link from "next/link";
import { Logo } from "@/components/Brand";

const DOMAINS = [
  ["Cryptographic visibility", 25, "Do you know where cryptography is used and who owns it?"],
  ["Infrastructure readiness", 25, "Can networks, PKI and key management take new algorithms?"],
  ["Application and dependency readiness", 20, "Can software and suppliers change algorithms?"],
  ["Data sensitivity and retention", 15, "Which data must stay secret for years?"],
  ["Governance and migration preparedness", 15, "Is there an owner, a plan and a budget?"],
] as const;

export default function Home() {
  return (
    <div className="enter">
      <section className="grid gap-10 lg:grid-cols-[1.1fr_1fr] lg:items-start">
        <div>
          <div className="flex items-center gap-3">
            <Logo className="h-9 w-auto text-text sm:h-11" />
            <span className="rounded-md border border-line-strong px-1.5 py-0.5 text-[12px] text-text-2">Community</span>
          </div>
          <p className="mt-8 text-[13px] font-medium text-accent">Free and open source</p>
          <h1 className="mt-3 text-[32px] font-medium leading-[1.12] tracking-tight text-text sm:text-[42px]">
            How ready is your organisation for post-quantum cryptography?
          </h1>
          <p className="mt-5 max-w-[56ch] text-[16px] leading-relaxed text-text-2">
            Twenty-five questions across five areas, about fifteen minutes, for a readiness score and a report to share
            with management. Then scan one endpoint, a website, API, device or network service, to see the cryptography
            it actually uses and what replaces it.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/assess" className="inline-flex min-h-11 items-center rounded-xl bg-accent px-5 text-[15px] font-medium text-accent-ink hover:opacity-90">
              Start the assessment
            </Link>
            <Link href="/scan" className="inline-flex min-h-11 items-center rounded-xl border border-line-strong px-5 text-[15px] text-text hover:bg-surface">
              Scan an endpoint
            </Link>
          </div>
          <ul className="mt-10 space-y-3 text-[14px] leading-relaxed text-text-2">
            <li><span className="text-text">No account.</span> Answers stay in your browser. The server scores them and keeps nothing.</li>
            <li><span className="text-text">&ldquo;Unknown&rdquo; is a valid answer.</span> It lowers coverage, never your score.</li>
            <li><span className="text-text">A self-assessment, not an audit.</span> It measures how prepared you are to change your cryptography, not whether systems are vulnerable today.</li>
          </ul>
        </div>

        <div className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
          <h2 className="text-[15px] font-medium text-text">Five areas, weighted</h2>
          <ul className="mt-4 divide-y divide-line">
            {DOMAINS.map(([name, weight, q]) => (
              <li key={name} className="py-3.5">
                <div className="flex items-baseline justify-between gap-4">
                  <span className="text-[14px] text-text">{name}</span>
                  <span className="num text-[13px] text-text-3">{weight}%</span>
                </div>
                <div className="mt-2 h-1 rounded-full bg-surface-2">
                  <div className="h-1 rounded-full bg-accent/70" style={{ width: `${weight * 4}%` }} />
                </div>
                <p className="mt-2 text-[13px] text-text-3">{q}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="mt-16 grid gap-4 sm:grid-cols-3">
        {[
          ["Assess", "Answer 25 questions about owners, inventory, infrastructure, data and plans. Get a score, maturity band, strengths, gaps and a PDF for leadership."],
          ["Scan one endpoint", "Point HawCrypt at one host and port. It reads protocol versions, key exchange, certificates or the SSH offer, and checks for hybrid ML-KEM."],
          ["Keep the report", "Every scan is saved as a self-contained HTML report on your own machine, ready to open, print or share."],
        ].map(([t, d]) => (
          <div key={t} className="rounded-2xl border border-line p-5">
            <h3 className="text-[15px] font-medium text-text">{t}</h3>
            <p className="mt-2 text-[14px] leading-relaxed text-text-2">{d}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
