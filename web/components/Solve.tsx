"use client";

import { useRef, useState } from "react";
import type { Problem } from "@/lib/api";
import { ArrowIcon, SparkIcon } from "./Brand";

type Props = {
  problem: Problem;
  onSubmit: (answer: string, steps: string[]) => void;
  onSkip: () => void;
  busy?: boolean;
  initialAnswer?: string;
  initialSteps?: string[];
};

export function Solve({
  problem,
  onSubmit,
  onSkip,
  busy,
  initialAnswer,
  initialSteps,
}: Props) {
  const [steps, setSteps] = useState<string[]>(
    initialSteps?.length ? initialSteps : [""],
  );
  const [answer, setAnswer] = useState(initialAnswer ?? "");
  const rowRefs = useRef<(HTMLInputElement | null)[]>([]);

  const setStep = (index: number, value: string) =>
    setSteps((current) => current.map((step, item) => (item === index ? value : step)));

  const addRow = (after: number) => {
    setSteps((current) => [
      ...current.slice(0, after + 1),
      "",
      ...current.slice(after + 1),
    ]);
    requestAnimationFrame(() => rowRefs.current[after + 1]?.focus());
  };

  const removeRow = (index: number) =>
    setSteps((current) =>
      current.length === 1 ? [""] : current.filter((_, item) => item !== index),
    );

  const cleanSteps = () => steps.map((step) => step.trim()).filter(Boolean);
  const canSubmit = answer.trim().length > 0 && !busy;
  const submit = () => canSubmit && onSubmit(answer.trim(), cleanSteps());

  return (
    <div className="rise mx-auto w-full max-w-6xl">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="eyebrow">Diagnostic challenge</p>
          <p className="mt-1 font-prose text-sm text-muted">
            DARPAN reads the method, not only the final number.
          </p>
        </div>
        <button type="button" onClick={onSkip} className="button-ghost">
          Skip this question
          <span aria-hidden>↻</span>
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
        <section className="overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white shadow-[0_28px_80px_-52px_rgba(16,44,79,0.55)]">
          <div className="border-b border-navy/8 bg-[linear-gradient(125deg,#ffffff_0%,#f7f8fb_100%)] px-6 py-7 sm:px-8 sm:py-9">
            <div className="flex items-center gap-2.5">
              <span className="rounded-full bg-coral-soft px-3 py-1.5 font-display text-[0.63rem] font-bold uppercase tracking-[0.13em] text-coral-deep">
                {problem.category}
              </span>
              <span className="font-display text-[0.65rem] font-bold uppercase tracking-[0.12em] text-muted">
                reveal the path
              </span>
            </div>
            <h1 className="mt-6 max-w-[820px] text-balance font-display text-[1.72rem] font-bold leading-[1.25] tracking-[-0.035em] text-navy sm:text-[2.2rem]">
              {problem.problem_text}
            </h1>
          </div>

          <div className="p-5 sm:p-8">
            <div className="overflow-hidden rounded-2xl border border-navy/10 bg-[#fbfcfe]">
              <div className="flex items-center justify-between border-b border-navy/8 bg-navy/[0.035] px-4 py-3 sm:px-5">
                <div className="flex items-center gap-2.5">
                  <span className="grid h-7 w-7 place-items-center rounded-lg bg-navy text-xs font-bold text-white">∴</span>
                  <span className="font-display text-[0.68rem] font-bold uppercase tracking-[0.12em] text-navy">
                    Your working
                  </span>
                </div>
                <span className="hidden font-prose text-xs text-muted sm:inline">
                  optional, but makes the diagnosis sharper
                </span>
              </div>

              <ol className="divide-y divide-navy/8">
                {steps.map((step, index) => (
                  <li key={index} className="group flex items-center gap-3 px-4 sm:px-5">
                    <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full border border-navy/10 bg-white font-mono text-[0.65rem] font-bold text-muted">
                      {index + 1}
                    </span>
                    <input
                      ref={(element) => {
                        rowRefs.current[index] = element;
                      }}
                      value={step}
                      onChange={(event) => setStep(index, event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter") {
                          event.preventDefault();
                          addRow(index);
                        }
                        if (event.key === "Backspace" && step === "" && steps.length > 1) {
                          event.preventDefault();
                          removeRow(index);
                          requestAnimationFrame(() => rowRefs.current[Math.max(0, index - 1)]?.focus());
                        }
                      }}
                      placeholder={index === 0 ? "Write your first step…" : "Continue your reasoning…"}
                      aria-label={`Working step ${index + 1}`}
                      className="w-full bg-transparent py-4 font-mono text-[0.92rem] text-navy outline-none placeholder:font-display placeholder:text-sm placeholder:text-muted/55"
                    />
                  </li>
                ))}
              </ol>

              <button
                type="button"
                onClick={() => addRow(steps.length - 1)}
                className="flex w-full items-center gap-2 border-t border-navy/8 px-5 py-3.5 font-display text-xs font-bold text-navy/55 transition-colors hover:bg-navy/[0.035] hover:text-navy"
              >
                <span className="grid h-5 w-5 place-items-center rounded-full border border-current">+</span>
                Add another line
              </button>
            </div>

            <div className="mt-6 flex flex-col gap-4 rounded-2xl bg-navy p-4 text-white sm:flex-row sm:items-center sm:justify-between sm:p-5">
              <div>
                <label htmlFor="final-answer" className="font-display text-[0.65rem] font-bold uppercase tracking-[0.13em] text-white/55">
                  Your final answer
                </label>
                <p className="mt-1 font-prose text-sm text-white/66">Use a fraction, decimal, expression, or plain number.</p>
              </div>
              <div className="flex items-center gap-3">
                <input
                  id="final-answer"
                  value={answer}
                  onChange={(event) => setAnswer(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") submit();
                  }}
                  placeholder="?"
                  className="h-12 w-32 rounded-xl border border-white/15 bg-white/10 px-3 text-right font-mono text-lg font-bold text-white outline-none transition focus:border-coral-light focus:bg-white/15 placeholder:text-white/35"
                />
                <button type="button" disabled={!canSubmit} onClick={submit} className="button-coral h-12">
                  {busy ? "Reading…" : "Check my thinking"}
                  {!busy && <ArrowIcon />}
                </button>
              </div>
            </div>
          </div>
        </section>

        <aside className="space-y-5">
          <div className="rounded-[1.5rem] border border-coral/15 bg-[linear-gradient(145deg,#fff7f8_0%,#ffffff_70%)] p-6 shadow-[0_20px_60px_-48px_rgba(16,44,79,0.55)]">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-coral text-white shadow-[0_10px_24px_-12px_rgba(220,52,91,0.8)]">
              <SparkIcon />
            </span>
            <h2 className="mt-5 font-display text-lg font-bold tracking-[-0.025em] text-navy">
              Why show your working?
            </h2>
            <p className="mt-3 font-prose text-[0.98rem] leading-relaxed text-slate">
              Two learners can write the same wrong answer for completely different reasons. Your steps reveal the rule underneath.
            </p>
            <ul className="mt-5 space-y-3">
              <SideFact icon="01">Finds the first turning point</SideFact>
              <SideFact icon="02">Separates a rule from a slip</SideFact>
              <SideFact icon="03">Creates your AI mirror</SideFact>
            </ul>
          </div>

          <div className="rounded-[1.5rem] border border-navy/10 bg-white/70 p-5">
            <div className="flex items-center justify-between gap-3">
              <span className="font-display text-[0.65rem] font-bold uppercase tracking-[0.12em] text-muted">Privacy</span>
              <span className="rounded-full bg-teal-soft px-2.5 py-1 font-display text-[0.58rem] font-bold uppercase tracking-wider text-teal">anonymous</span>
            </div>
            <p className="mt-3 font-prose text-sm leading-relaxed text-slate">No name, email, or account. Only a browser-local learner ID keeps your misconception map continuous.</p>
          </div>
        </aside>
      </div>
    </div>
  );
}

function SideFact({ icon, children }: { icon: string; children: React.ReactNode }) {
  return (
    <li className="flex items-center gap-3 font-display text-xs font-semibold text-slate">
      <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-navy/[0.06] font-mono text-[0.58rem] font-bold text-navy">{icon}</span>
      {children}
    </li>
  );
}
