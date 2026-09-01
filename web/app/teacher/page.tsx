"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Brand } from "@/components/Brand";

/*
  The teacher's Monday morning.

  A dashboard is scanned, not read, so this is information design rather than
  typography: severity encoded in form as well as number, the summary before
  the detail, and the thing that needs attention readable at a glance.

  The claim it makes is one a mastery model cannot make. Mastery says nine
  students are below threshold. This says nine students are running the same
  faulty procedure, names it, cites the research, and that is the only version
  a teacher can plan a lesson around.
*/

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Cluster = {
  bug_id: string;
  name: string;
  category: string;
  description: string;
  count: number;
  share: number;
  mean_p: number;
  students: { student_id: string; name: string; p_holds: number }[];
};

type Cohort = {
  class_id: string;
  student_count: number;
  clusters: Cluster[];
  students: {
    student_id: string;
    name: string;
    live_count: number;
    repaired_count: number;
  }[];
  synthetic: boolean;
  note: string;
};

export default function TeacherPage() {
  const [data, setData] = useState<Cohort | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${BASE}/api/cohort`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <Shell>
        <p className="font-prose text-ink-2">
          Could not reach the DARPAN server ({error}). Start it with{" "}
          <code className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-[0.85em]">
            uvicorn api.main:app --port 8000
          </code>
          .
        </p>
      </Shell>
    );
  }

  if (!data) {
    return (
      <Shell>
        <div className="animate-pulse space-y-3">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-20 rounded-xl bg-rule" />
          ))}
        </div>
      </Shell>
    );
  }

  const widespread = data.clusters.filter((c) => c.share >= 0.2);
  const tail = data.clusters.filter((c) => c.share < 0.2);
  const totalLive = data.students.reduce((n, s) => n + s.live_count, 0);
  const totalRepaired = data.students.reduce((n, s) => n + s.repaired_count, 0);

  return (
    <Shell>
      <div className="mb-8 flex flex-col gap-7 rounded-[1.7rem] border border-navy/10 bg-white p-7 shadow-[0_28px_80px_-54px_rgba(16,44,79,0.55)] sm:p-9 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <div className="mb-3 flex items-center gap-2.5">
            <span className="h-2 w-2 rounded-full bg-coral shadow-[0_0_0_4px_rgba(220,63,103,0.1)]" />
            <span className="eyebrow">
              class {data.class_id}
            </span>
          </div>
          <h1 className="font-display text-[2rem] font-bold leading-tight tracking-[-0.04em] text-navy sm:text-[2.7rem]">
            What this class is getting wrong
          </h1>
          <p className="mt-3 max-w-[62ch] font-prose text-base leading-relaxed text-slate">Shared faulty procedures, grouped into the lessons worth teaching and the conversations worth having.</p>
        </div>
        <dl className="flex gap-7">
          <Stat label="students" value={data.student_count} />
          <Stat label="live bugs" value={totalLive} tone="accent" />
          <Stat label="repaired" value={totalRepaired} tone="correct" />
        </dl>
      </div>

      {data.synthetic && (
        <div className="mb-8 flex gap-3 rounded-xl border border-navy/8 bg-white/70 px-4 py-3.5">
          <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-navy/[0.06] font-display text-xs font-bold text-navy">i</span>
          <p className="font-prose text-sm leading-relaxed text-slate">
            <strong className="font-display text-xs text-navy">{data.note}</strong>{" "}
            Every figure below is generated so this workflow can be demonstrated without inventing claims about real children.
          </p>
        </div>
      )}

      <Section
        title="Worth a lesson"
        hint="held by a fifth of the class or more"
        clusters={widespread}
        open={open}
        setOpen={setOpen}
      />

      <Section
        title="Worth a word with a few people"
        hint="the long tail, better handled one to one"
        clusters={tail}
        open={open}
        setOpen={setOpen}
        muted
      />
    </Shell>
  );
}

function Section({
  title,
  hint,
  clusters,
  open,
  setOpen,
  muted,
}: {
  title: string;
  hint: string;
  clusters: Cluster[];
  open: string | null;
  setOpen: (v: string | null) => void;
  muted?: boolean;
}) {
  if (!clusters.length) return null;
  return (
    <section className="mb-10">
      <div className="mb-3 flex flex-wrap items-baseline gap-3">
        <h2 className="font-display text-[0.72rem] font-bold uppercase tracking-[0.12em] text-navy">
          {title}
        </h2>
        <span className="font-prose text-sm text-muted">{hint}</span>
      </div>
      <div className="overflow-hidden rounded-[1.4rem] border border-navy/10 bg-white shadow-[0_18px_55px_-48px_rgba(16,44,79,0.55)]">
        {clusters.map((c, i) => (
          <ClusterRow
            key={c.bug_id}
            cluster={c}
            first={i === 0}
            expanded={open === c.bug_id}
            onToggle={() => setOpen(open === c.bug_id ? null : c.bug_id)}
            muted={muted}
          />
        ))}
      </div>
    </section>
  );
}

function ClusterRow({
  cluster,
  first,
  expanded,
  onToggle,
  muted,
}: {
  cluster: Cluster;
  first: boolean;
  expanded: boolean;
  onToggle: () => void;
  muted?: boolean;
}) {
  return (
    <div className={first ? "" : "border-t border-navy/8"}>
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={expanded}
        className="flex w-full items-center gap-4 px-5 py-4 text-left transition-colors hover:bg-navy/[0.025]"
      >
        {/* Severity as a bar, not only a number, so the shape reads at a glance. */}
        <span
          className="h-8 w-1 shrink-0 rounded-full"
          style={{
            background: muted ? "var(--rule-2)" : "var(--accent)",
            opacity: muted ? 1 : 0.35 + cluster.share * 0.65,
          }}
        />
        <span className={`w-14 shrink-0 font-mono text-lg font-bold tnum ${muted ? "text-slate" : "text-coral-deep"}`}>
          {cluster.count}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate font-display text-[0.95rem] font-semibold">
            {cluster.name}
          </span>
          <span className="font-display text-[0.72rem] text-muted">
            {cluster.category} &middot; {Math.round(cluster.share * 100)}% of the
            class
          </span>
        </span>
        <span className="hidden shrink-0 font-display text-[0.72rem] text-muted sm:block">
          {expanded ? "hide" : "who"}
        </span>
      </button>

      {expanded && (
        <div className="border-t border-navy/8 bg-[#f8f9fb] px-5 py-5">
          <p className="mb-4 max-w-[68ch] font-prose text-[0.98rem] leading-relaxed text-ink-2">
            {cluster.description}
          </p>
          <div className="flex flex-wrap gap-1.5">
            {cluster.students.map((s) => (
              <span
                key={s.student_id}
                title={`p(still holds) = ${s.p_holds.toFixed(2)}`}
                className="rounded-md border border-rule bg-surface px-2 py-1 font-display text-[0.75rem]"
              >
                {s.name}
                <span className="ml-1.5 font-mono text-[0.68rem] tnum text-muted">
                  {s.p_holds.toFixed(2)}
                </span>
              </span>
            ))}
          </div>
          <p className="mt-5 max-w-[66ch] rounded-xl border border-teal/10 bg-teal-soft p-4 font-prose text-[0.95rem] leading-relaxed text-slate">
            Five minutes on contrasting cases: put a correct worked example
            beside one built from this exact rule, and ask the class which is
            which and why. Every student above will be looking at their own
            reasoning.
          </p>
        </div>
      )}
    </div>
  );
}

function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone?: "accent" | "correct";
}) {
  const colour =
    tone === "accent"
      ? "text-accent"
      : tone === "correct"
        ? "text-correct"
        : "text-ink";
  return (
    <div className="min-w-[82px] rounded-xl border border-navy/8 bg-[#f8f9fb] px-3 py-3 text-center">
      <dt className="font-display text-[0.58rem] font-bold uppercase tracking-[0.1em] text-muted">
        {label}
      </dt>
      <dd className={`mt-1 font-display text-2xl font-bold tnum ${colour}`}>
        {value}
      </dd>
    </div>
  );
}

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="learning-page flex min-h-screen flex-1 flex-col">
      <header className="sticky top-0 z-20 border-b border-navy/10 bg-canvas/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-3 sm:px-8">
          <Brand compact />
          <nav className="flex items-center gap-5">
            <Link href="/learn" className="nav-link">Student experience</Link>
            <Link href="/" className="nav-link">Home</Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-5 pb-24 pt-10 sm:px-8 lg:pt-14">
        {children}
      </main>
    </div>
  );
}
