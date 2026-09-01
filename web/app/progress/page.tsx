"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Brand } from "@/components/Brand";
import { DecayCurve } from "@/components/DecayCurve";
import { studentId } from "@/lib/student";

/*
  Your own misconceptions, and what you have done about them.

  This is the reward layer we settled on. Repaired bugs are not cleared away;
  they stay on the page in teal, permanently, as a record of a rule you
  personally unpicked. That is a truer thing to show a learner than a streak,
  because it is cumulative, it is specific, and it survives you taking a week
  off. Nobody ever lost a misconception by missing a Tuesday.
*/

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Bug = {
  bug_id: string;
  name: string;
  category: string;
  description: string;
  p_holds: number;
  encounters: number;
  curve: number[];
  is_repaired: boolean;
};

type Profile = {
  student_id: string;
  live_bugs: Bug[];
  repaired_bugs: Bug[];
  encounters: number;
  is_new: boolean;
};

export default function ProgressPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // ?as=s00 views a seeded classmate instead of yourself. For screenshots
    // and the demo recording, so neither has to depend on whatever happens to
    // be in this browser's localStorage.
    const as = new URLSearchParams(window.location.search).get("as");
    fetch(`${BASE}/api/me/${as ?? studentId()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then(setProfile)
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div className="learning-page flex min-h-screen flex-1 flex-col">
      <header className="sticky top-0 z-20 border-b border-navy/10 bg-canvas/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-5 py-3 sm:px-8">
          <Brand compact />
          <nav className="flex items-center gap-5">
            <Link href="/learn" className="nav-link">Keep learning</Link>
            <Link href="/" className="nav-link">Home</Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-5 pb-24 pt-10 sm:px-8 lg:pt-14">
        {error && (
          <p className="font-prose text-ink-2">
            Could not reach the DARPAN server ({error}).
          </p>
        )}

        {!profile && !error && (
          <div className="animate-pulse space-y-3">
            {[0, 1, 2].map((i) => (
              <div key={i} className="h-16 rounded-xl bg-rule" />
            ))}
          </div>
        )}

        {profile && profile.is_new && (
          <div className="rise">
            <h1 className="font-display text-[1.8rem] font-bold tracking-tight">
              Nothing here yet
            </h1>
            <p className="mt-4 max-w-[54ch] font-prose text-[1.05rem] leading-relaxed text-ink-2">
              Answer a few questions and anything you are consistently getting
              wrong will show up here, named, with what you did about it.
            </p>
            <Link href="/learn" className="button-primary mt-6">
              start
            </Link>
          </div>
        )}

        {profile && !profile.is_new && (
          <div className="rise">
            <div className="flex flex-col gap-7 rounded-[1.7rem] border border-navy/10 bg-white p-7 shadow-[0_28px_80px_-54px_rgba(16,44,79,0.55)] sm:p-9 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <p className="eyebrow">Your misconception map</p>
                <h1 className="mt-3 font-display text-[2rem] font-bold leading-tight tracking-[-0.04em] text-navy sm:text-[2.7rem]">
                  The rules you were running
                </h1>
                <p className="mt-3 max-w-[58ch] font-prose text-[1.03rem] leading-relaxed text-slate">
                  Not questions you got wrong. The specific procedures underneath them, and the evidence that each one is changing.
                </p>
              </div>
              <div className="flex gap-3">
                <ProfileStat value={profile.live_bugs.length} label="still live" tone="coral" />
                <ProfileStat value={profile.repaired_bugs.length} label="repaired" tone="teal" />
                <ProfileStat value={profile.encounters} label="encounters" />
              </div>
            </div>

            <BugList
              title="still live"
              hint="these will keep biting until they are unpicked"
              bugs={profile.live_bugs}
            />
            <BugList
              title="you fixed these"
              hint="kept here on purpose, they are the record"
              bugs={profile.repaired_bugs}
              repaired
            />
          </div>
        )}
      </main>
    </div>
  );
}

function BugList({
  title,
  hint,
  bugs,
  repaired,
}: {
  title: string;
  hint: string;
  bugs: Bug[];
  repaired?: boolean;
}) {
  if (!bugs.length) return null;
  return (
    <section className="mt-9">
      <div className="mb-3 flex items-baseline gap-3">
        <h2
          className={`font-display text-[0.72rem] font-semibold uppercase tracking-[0.11em] ${
            repaired ? "text-correct" : "text-accent"
          }`}
        >
          {title}
        </h2>
        <span className="font-display text-[0.72rem] text-muted">{hint}</span>
      </div>

      <div className="overflow-hidden rounded-[1.4rem] border border-navy/10 bg-white shadow-[0_18px_55px_-48px_rgba(16,44,79,0.55)]">
        {bugs.map((bug, i) => (
          <div
            key={bug.bug_id}
            className={`flex flex-wrap items-center gap-5 px-5 py-5 transition-colors hover:bg-navy/[0.025] ${
              i ? "border-t border-navy/8" : ""
            }`}
          >
            <div className="min-w-0 flex-1">
              <p className="font-display text-[0.95rem] font-semibold">
                {bug.name}
              </p>
              <p className="mt-0.5 font-display text-[0.72rem] text-muted">
                {bug.category} &middot; met {bug.encounters}{" "}
                {bug.encounters === 1 ? "time" : "times"}
              </p>
            </div>

            <DecayCurve curve={bug.curve} repaired={Boolean(repaired)} />

            <div className="w-16 text-right">
              <span
                className={`font-mono text-[0.95rem] font-bold tnum ${
                  repaired ? "text-correct" : "text-accent"
                }`}
              >
                {Math.round(bug.p_holds * 100)}%
              </span>
              <span className="block font-display text-[0.62rem] uppercase tracking-[0.08em] text-muted">
                {repaired ? "gone" : "still"}
              </span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

function ProfileStat({ value, label, tone }: { value: number; label: string; tone?: "coral" | "teal" }) {
  const colour = tone === "coral" ? "text-coral" : tone === "teal" ? "text-teal" : "text-navy";
  return (
    <div className="min-w-[76px] rounded-xl border border-navy/8 bg-[#f8f9fb] px-3 py-3 text-center">
      <span className={`block font-display text-xl font-bold ${colour}`}>{value}</span>
      <span className="mt-1 block font-display text-[0.55rem] font-bold uppercase tracking-[0.1em] text-muted">{label}</span>
    </div>
  );
}
