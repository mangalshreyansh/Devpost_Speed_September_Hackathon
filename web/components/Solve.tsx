"use client";

import { useRef, useState } from "react";
import type { Problem } from "@/lib/api";

/*
  The solve screen is deliberately quiet.

  No mascot, no encouragement copy, no progress chrome. A student is about to
  make a mistake, and the whole product depends on that mistake being made
  honestly rather than performed for an audience.

  Working is entered line by line rather than as a single answer, because
  step-level input is what makes step-level diagnosis possible at all. It is
  optional: a student who shows nothing still gets diagnosed, just less
  precisely, and being nagged for working is the fastest way to make someone
  stop writing any.
*/

type Props = {
  problem: Problem;
  onSubmit: (answer: string, steps: string[]) => void;
  onSkip: () => void;
  busy?: boolean;
};

export function Solve({ problem, onSubmit, onSkip, busy }: Props) {
  const [steps, setSteps] = useState<string[]>([""]);
  const [answer, setAnswer] = useState("");
  const rowRefs = useRef<(HTMLInputElement | null)[]>([]);

  const setStep = (i: number, value: string) =>
    setSteps((prev) => prev.map((s, j) => (j === i ? value : s)));

  const addRow = (after: number) => {
    setSteps((prev) => [
      ...prev.slice(0, after + 1),
      "",
      ...prev.slice(after + 1),
    ]);
    requestAnimationFrame(() => rowRefs.current[after + 1]?.focus());
  };

  const removeRow = (i: number) =>
    setSteps((prev) => (prev.length === 1 ? [""] : prev.filter((_, j) => j !== i)));

  const canSubmit = answer.trim().length > 0 && !busy;

  return (
    <div className="rise mx-auto w-full max-w-2xl">
      <div className="mb-6 flex items-center gap-2.5">
        <span className="rounded border border-accent px-1.5 py-0.5 font-display text-[0.6rem] font-bold uppercase tracking-[0.14em] text-accent">
          {problem.category}
        </span>
        <span className="font-display text-[0.7rem] uppercase tracking-[0.08em] text-muted">
          question
        </span>
      </div>

      <h1 className="mb-8 text-balance font-display text-2xl font-semibold leading-snug tracking-tight sm:text-[1.7rem]">
        {problem.problem_text}
      </h1>

      <div className="rounded-xl border border-rule bg-surface shadow-[var(--shadow)]">
        <div className="border-b border-rule bg-surface-2 px-4 py-2.5">
          <span className="font-display text-[0.68rem] font-semibold uppercase tracking-[0.1em] text-muted">
            your working
          </span>
        </div>

        <ol className="divide-y divide-rule">
          {steps.map((step, i) => (
            <li key={i} className="flex items-center gap-3 px-4">
              <span className="w-5 shrink-0 font-mono text-[0.7rem] text-rule-2">
                {i + 1}
              </span>
              <input
                ref={(el) => {
                  rowRefs.current[i] = el;
                }}
                value={step}
                onChange={(e) => setStep(i, e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    addRow(i);
                  }
                  if (e.key === "Backspace" && step === "" && steps.length > 1) {
                    e.preventDefault();
                    removeRow(i);
                    requestAnimationFrame(() =>
                      rowRefs.current[Math.max(0, i - 1)]?.focus(),
                    );
                  }
                }}
                placeholder={i === 0 ? "show a line of working, or leave blank" : ""}
                aria-label={`Working step ${i + 1}`}
                className="w-full bg-transparent py-3 font-mono text-[0.9rem] tnum text-ink outline-none placeholder:text-rule-2"
              />
            </li>
          ))}
        </ol>

        <div className="flex items-center justify-between gap-3 border-t border-rule bg-surface-2 px-4 py-3">
          <button
            type="button"
            onClick={() => addRow(steps.length - 1)}
            className="font-display text-[0.72rem] font-medium text-muted transition-colors hover:text-accent-ink"
          >
            + add a line
          </button>
          <label className="flex items-baseline gap-3">
            <span className="font-display text-[0.68rem] font-semibold uppercase tracking-[0.1em] text-muted">
              answer
            </span>
            <input
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && canSubmit) {
                  onSubmit(answer.trim(), steps.map((s) => s.trim()).filter(Boolean));
                }
              }}
              placeholder="?"
              aria-label="Your final answer"
              className="w-28 rounded-md border border-rule-2 bg-surface px-2.5 py-1.5 text-right font-mono text-base font-bold tnum text-ink outline-none transition-colors focus:border-accent"
            />
          </label>
        </div>
      </div>

      <div className="mt-6 flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={onSkip}
          className="font-display text-[0.78rem] text-muted transition-colors hover:text-ink-2"
        >
          different question
        </button>
        <button
          type="button"
          disabled={!canSubmit}
          onClick={() =>
            onSubmit(answer.trim(), steps.map((s) => s.trim()).filter(Boolean))
          }
          className="rounded-lg bg-accent px-5 py-2.5 font-display text-[0.85rem] font-semibold text-white shadow-[var(--shadow-sm)] transition-all hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-35 disabled:hover:brightness-100"
        >
          {busy ? "checking..." : "check my answer"}
        </button>
      </div>
    </div>
  );
}
