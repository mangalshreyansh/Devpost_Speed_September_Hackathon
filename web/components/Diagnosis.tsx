"use client";

import type { Candidate, TracePublic } from "@/lib/api";
import { ArrowIcon, SparkIcon } from "./Brand";
import { Trace } from "./Trace";

type Props = {
  diagnosed: Candidate;
  trace: TracePublic;
  studentAnswer: string;
  onContinue: () => void;
  busy?: boolean;
};

function splitCitation(description: string): [string, string | null] {
  const match = description.match(/\(([^()]*\d{4}[^()]*)\)\.?\s*$/);
  if (!match) return [description, null];
  return [description.slice(0, match.index).trim(), match[1]];
}

export function Diagnosis({ diagnosed, trace, studentAnswer, onContinue, busy }: Props) {
  const [prose, citation] = splitCitation(diagnosed.description);
  const isHypothesis = diagnosed.match_type !== "exact";
  const title = isHypothesis
    ? diagnosed.learner_summary ?? "I found a possible pattern in your method."
    : diagnosed.name;

  return (
    <div className="rise mx-auto w-full max-w-6xl">
      <div className="mb-5">
        <p className="eyebrow">{isHypothesis ? "Working hypothesis" : "Pattern found"}</p>
        <p className="mt-1 font-prose text-sm text-muted">
          {isHypothesis
            ? "DARPAN has a best reading of your method. Arjun will help you test it."
            : "Your answer and working were reproduced by an executable reasoning pattern."}
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <section className="overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white shadow-[0_28px_80px_-52px_rgba(16,44,79,0.55)]">
          <div className="relative overflow-hidden border-b border-coral/10 bg-[linear-gradient(130deg,#fff5f7_0%,#ffffff_72%)] px-6 py-8 sm:px-9 sm:py-10">
            <div className="absolute -right-20 -top-24 h-64 w-64 rounded-full border border-coral/10" />
            <div className="absolute -right-12 -top-16 h-48 w-48 rounded-full border border-coral/10" />
            <div className="relative">
              <span className="inline-flex items-center gap-2 rounded-full border border-coral/15 bg-white px-3 py-1.5 font-display text-[0.62rem] font-bold uppercase tracking-[0.13em] text-coral-deep shadow-sm">
                <SparkIcon className="h-3.5 w-3.5" />
                {isHypothesis ? "AI-assisted reading" : "Your mirror found this"}
              </span>
              <h1 className="mt-5 max-w-[760px] text-balance font-display text-[2rem] font-bold leading-[1.05] tracking-[-0.045em] text-coral-deep sm:text-[2.75rem]">
                {title}
              </h1>
              <p className="mt-5 max-w-[720px] font-prose text-[1.05rem] leading-relaxed text-slate">
                {isHypothesis
                  ? diagnosed.evidence ?? "This is a starting hypothesis, not a label."
                  : prose}
              </p>
              {!isHypothesis && citation && (
                <p className="mt-4 inline-flex rounded-lg bg-navy/[0.045] px-3 py-2 font-display text-[0.63rem] font-bold uppercase tracking-[0.1em] text-navy/58">
                  documented in {citation}
                </p>
              )}
              {isHypothesis && (
                <p className="mt-4 inline-flex rounded-lg bg-teal-soft px-3 py-2 font-display text-[0.63rem] font-bold uppercase tracking-[0.1em] text-teal">
                  Correct the mirror if this is not what you meant
                </p>
              )}
            </div>
          </div>

          <div className="p-5 sm:p-8">
            <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="font-display text-[0.68rem] font-bold uppercase tracking-[0.12em] text-navy">Your reasoning trace</p>
                <p className="mt-1 font-prose text-sm text-muted">
                  {isHypothesis
                    ? "The evidence used to build this first hypothesis."
                    : "The path DARPAN matched to a documented procedure."}
                </p>
              </div>
              {trace.divergence_index !== null && (
                <span className="rounded-full bg-coral-soft px-3 py-1.5 font-display text-[0.65rem] font-bold text-coral-deep">
                  turns at step {trace.divergence_index + 1}
                </span>
              )}
            </div>
            <Trace steps={trace.steps} divergenceIndex={trace.divergence_index} answer={studentAnswer} tone="buggy" />
          </div>
        </section>

        <aside className="space-y-5">
          <div className="rounded-[1.5rem] bg-navy p-6 text-white shadow-[0_24px_60px_-42px_rgba(16,44,79,0.9)]">
            <span className="font-mono text-xs font-bold text-coral-light">01 → 02</span>
            <h2 className="mt-5 font-display text-xl font-bold tracking-[-0.025em]">
              {isHypothesis ? "Test the mirror—don’t trust it blindly." : "Now meet the rule from the outside."}
            </h2>
            <p className="mt-3 font-prose text-[0.98rem] leading-relaxed text-white/68">
              {isHypothesis
                ? "Arjun will try the closest grounded version of your method on a fresh problem. If he misunderstood you, say so; that correction is diagnostic evidence."
                : "Arjun has a fresh problem, but he is running the same procedure. Find where his path turns and explain why."}
            </p>
            <button type="button" onClick={onContinue} disabled={busy} className="button-coral mt-6 w-full justify-center">
              {busy ? "Building your mirror…" : isHypothesis ? "See Arjun try it" : "Meet your AI classmate"}
              {!busy && <ArrowIcon />}
            </button>
          </div>

          <div className="rounded-[1.5rem] border border-navy/10 bg-white/75 p-5">
            <p className="font-display text-[0.65rem] font-bold uppercase tracking-[0.12em] text-muted">A better frame</p>
            <p className="mt-3 font-prose text-[0.98rem] leading-relaxed text-slate">
              {isHypothesis
                ? "AI supplies a testable hypothesis, not a permanent label. Your explanation can confirm it, refine it, or prove it wrong."
                : "This is not a character flaw or “carelessness.” It is a consistent rule—which means it can be named, challenged, and changed."}
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

export function NoDiagnosis({ onNext }: { onNext: () => void }) {
  return (
    <div className="rise mx-auto w-full max-w-2xl overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white text-center shadow-[0_28px_80px_-52px_rgba(16,44,79,0.55)]">
      <div className="bg-[linear-gradient(145deg,#edf9f6_0%,#ffffff_75%)] px-7 py-10">
        <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-teal font-display text-2xl font-bold text-white">
          ✓
        </span>
        <p className="eyebrow mt-6">Correct reasoning</p>
        <h1 className="mt-3 font-display text-3xl font-bold tracking-[-0.035em] text-teal">
          Your reasoning held.
        </h1>
        <p className="mx-auto mt-4 max-w-[54ch] font-prose text-[1.05rem] leading-relaxed text-slate">
          Your answer is correct. There is no faulty method for Arjun to mirror, so you can move straight to another challenge.
        </p>
        <button type="button" onClick={onNext} className="button-primary mt-7">
          Try another challenge
          <ArrowIcon />
        </button>
      </div>
    </div>
  );
}
