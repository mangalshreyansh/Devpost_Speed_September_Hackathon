"use client";

import { useState } from "react";

/*
  The check that separates understanding from agreement.

  A student can talk their way to convincing Arjun without having fixed
  anything: say enough plausible words, watch him concede, feel finished. So
  the session does not end when he concedes. It ends when the student handles
  the same bug on a problem they have not seen.

  Different numbers, different surface, same faulty rule underneath. If it
  bites again, the repair was verbal, and the tracer keeps the misconception
  alive rather than marking it fixed.
*/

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
    <div className="rise mt-4 rounded-xl border border-rule bg-surface p-5 shadow-[var(--shadow)]">
      <div className="mb-3 flex items-center gap-2.5">
        <span
          className={`h-1.5 w-1.5 rounded-full ${
            answered ? (passed ? "bg-correct" : "bg-accent") : "bg-muted"
          }`}
        />
        <span className="font-display text-[0.68rem] font-semibold uppercase tracking-[0.11em] text-muted">
          {answered ? "your turn, checked" : "now your turn"}
        </span>
      </div>

      <p className="max-w-[52ch] font-display text-[1.05rem] font-medium leading-snug">
        {problem}
      </p>

      {!answered ? (
        <>
          <p className="mt-2 max-w-[52ch] font-prose text-[0.95rem] leading-relaxed text-muted">
            Same rule underneath, different numbers. This is the bit that shows
            whether it actually stuck.
          </p>
          <div className="mt-4 flex items-center gap-2">
            <input
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && answer.trim() && !busy) {
                  onSubmit(answer.trim());
                }
              }}
              placeholder="?"
              aria-label="Your answer to the transfer problem"
              className="w-32 rounded-md border border-rule-2 bg-surface px-3 py-2 text-right font-mono text-base font-bold tnum text-ink outline-none transition-colors focus:border-accent"
            />
            <button
              type="button"
              disabled={!answer.trim() || busy}
              onClick={() => onSubmit(answer.trim())}
              className="rounded-lg bg-accent px-4 py-2.5 font-display text-[0.82rem] font-semibold text-white transition-all hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-30"
            >
              check
            </button>
          </div>
        </>
      ) : (
        <div className="mt-4">
          <p
            className={`font-display text-[1.05rem] font-semibold ${
              passed ? "text-correct" : "text-accent-ink"
            }`}
          >
            {passed ? "It stuck." : "It came back."}
          </p>
          <p className="mt-2 max-w-[54ch] font-prose text-[1rem] leading-relaxed text-ink-2">
            {passed
              ? "You fixed the rule, not just this question. That bug is marked repaired and you will not be asked about it again unless it resurfaces."
              : "The same rule caught you again on new numbers, which means the repair has not landed yet. That is normal, and worth knowing now rather than in an exam. We will come back to it."}
          </p>
          <button
            type="button"
            onClick={onNext}
            className={`mt-4 rounded-lg px-5 py-2.5 font-display text-[0.85rem] font-semibold text-white transition-all hover:brightness-110 ${
              passed ? "bg-correct" : "bg-accent"
            }`}
          >
            {passed ? "next question" : "try another"}
          </button>
        </div>
      )}
    </div>
  );
}
