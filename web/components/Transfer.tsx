"use client";

import { useState } from "react";
import { ArrowIcon } from "./Brand";

type Props = {
  problem: string;
  passed: boolean | null;
  onSubmit: (answer: string) => void;
  onNext: () => void;
  busy?: boolean;
};

export function Transfer({ problem, passed, onSubmit, onNext, busy }: Props) {
  const [answer, setAnswer] = useState("");
  const answered = passed !== null;

  return (
    <section className="rise overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white shadow-[0_28px_80px_-52px_rgba(16,44,79,0.58)]">
      <div className="grid lg:grid-cols-[0.34fr_0.66fr]">
        <div className={`${answered ? (passed ? "bg-teal" : "bg-coral") : "bg-navy"} relative overflow-hidden p-7 text-white sm:p-9`}>
          <div className="absolute -bottom-24 -right-20 h-64 w-64 rounded-full border border-white/15" />
          <div className="absolute -bottom-14 -right-12 h-44 w-44 rounded-full border border-white/15" />
          <div className="relative">
            <span className="grid h-12 w-12 place-items-center rounded-2xl bg-white/12 font-mono text-lg font-bold ring-1 ring-white/15">
              {answered ? (passed ? "✓" : "↻") : "04"}
            </span>
            <p className="mt-7 font-display text-[0.65rem] font-bold uppercase tracking-[0.13em] text-white/60">
              {answered ? "Transfer result" : "Final evidence"}
            </p>
            <h2 className="mt-3 font-display text-3xl font-bold leading-tight tracking-[-0.035em]">
              {answered ? (passed ? "The idea travelled." : "The rule resurfaced.") : "Now remove Arjun."}
            </h2>
            <p className="mt-4 font-prose text-[1rem] leading-relaxed text-white/72">
              {answered
                ? passed
                  ? "Your reasoning held on a new surface. DARPAN records that evidence in your misconception profile."
                  : "The same pattern appeared on fresh numbers. That is useful evidence—not a failure—and the rule stays visible for another pass."
                : "Same misconception underneath, different numbers, no conversation. This separates understanding from agreement."}
            </p>
          </div>
        </div>

        <div className="p-6 sm:p-9">
          <div className="flex items-center gap-2.5">
            <span className={`h-2 w-2 rounded-full ${answered ? (passed ? "bg-teal" : "bg-coral") : "bg-navy"}`} />
            <span className="font-display text-[0.65rem] font-bold uppercase tracking-[0.12em] text-muted">
              {answered ? "checked on a fresh problem" : "your transfer problem"}
            </span>
          </div>
          <p className="mt-5 max-w-[720px] text-balance font-display text-2xl font-bold leading-snug tracking-[-0.025em] text-navy sm:text-[1.85rem]">
            {problem}
          </p>

          {!answered ? (
            <div className="mt-7 flex flex-col gap-4 rounded-2xl border border-navy/8 bg-[#f8f9fb] p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
              <div>
                <label htmlFor="transfer-answer" className="font-display text-[0.63rem] font-bold uppercase tracking-[0.12em] text-muted">Your answer</label>
                <p className="mt-1 font-prose text-sm text-slate">No working required this time. Let the transfer speak.</p>
              </div>
              <div className="flex items-center gap-3">
                <input
                  id="transfer-answer"
                  value={answer}
                  onChange={(event) => setAnswer(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && answer.trim() && !busy) onSubmit(answer.trim());
                  }}
                  placeholder="?"
                  className="h-12 w-32 rounded-xl border border-navy/12 bg-white px-3 text-right font-mono text-lg font-bold text-navy outline-none transition focus:border-coral placeholder:text-muted/45"
                />
                <button type="button" disabled={!answer.trim() || busy} onClick={() => onSubmit(answer.trim())} className="button-primary h-12">
                  {busy ? "Checking…" : "Check transfer"}
                  {!busy && <ArrowIcon />}
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-7 flex flex-wrap items-center justify-between gap-5 border-t border-navy/8 pt-6">
              <p className="max-w-[480px] font-prose text-sm leading-relaxed text-slate">
                {passed ? "One successful transfer is strong evidence. Your learner model will continue watching for whether the rule returns." : "A repair can take more than one encounter. Your profile preserves the evidence so the next challenge can target it."}
              </p>
              <button type="button" onClick={onNext} className={passed ? "button-teal" : "button-primary"}>
                {passed ? "Continue learning" : "Try another challenge"}
                <ArrowIcon />
              </button>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
