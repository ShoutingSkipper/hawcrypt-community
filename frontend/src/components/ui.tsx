import type { ButtonHTMLAttributes, ReactNode } from "react";

export function cx(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

export function Card({ title, meta, action, children, className }: {
  title?: string; meta?: ReactNode; action?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={cx("rounded-2xl border border-line bg-surface p-5 sm:p-6", className)}>
      {(title || action) && (
        <header className="mb-5 flex items-start justify-between gap-4">
          <div>
            {title && <h2 className="text-[15px] font-medium text-text">{title}</h2>}
            {meta && <p className="mt-1 text-[13px] leading-relaxed text-text-3">{meta}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Button({ variant = "primary", className, ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" }) {
  return (
    <button {...props} className={cx(
      "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 text-[14px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-40 sm:min-h-10",
      variant === "primary" && "bg-accent text-accent-ink hover:opacity-90",
      variant === "secondary" && "border border-line-strong text-text hover:bg-surface-2",
      variant === "ghost" && "text-text-2 hover:bg-surface-2 hover:text-text",
      className)} />
  );
}

export function Notice({ tone = "info", children }: { tone?: "info" | "error"; children: ReactNode }) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className={cx("rounded-xl border px-4 py-3 text-[14px] leading-relaxed",
      tone === "error" ? "border-high/40 text-text" : "border-line-strong text-text-2")}>
      {children}
    </div>
  );
}

export const inputCls = "min-h-11 w-full rounded-xl border border-line-strong bg-bg px-3 text-[14px] text-text placeholder:text-text-3 sm:min-h-10";
