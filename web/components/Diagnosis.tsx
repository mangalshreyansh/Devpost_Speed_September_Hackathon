"use client";

import type { Candidate, TracePublic } from "@/lib/api";
import { Trace } from "./Trace";

/*
  The reveal. This is the screen the product lives or dies on.

  A student who gets something wrong expects a red cross. What they get instead
  is the name of the procedure they actually ran, and the research that
  catalogued it. Not "incorrect" but "you applied |a+b| = |a|+b, and that is a
  documented misconception with a name."

  Being named precisely is the emotional beat. It reframes the error from
  carelessness, which feels like a character flaw, into a rule, which is a
  thing that can be fixed. So the malrule name is the largest type on the
  screen and the word "wrong" appears nowhere.
*/

type Props = {
  diagnosed: Candidate;
  trace: TracePublic;
  studentAnswer: string;
  onContinue: () => void;
  busy?: boolean;
};

/** Pull the trailing citation out of MalruleLib's prose so it can be set apart. */
function splitCitation(description: string): [string, string | null] {
  const match = description.match(/\(([^()]*\d{4}[^()]*)\)\.?\s*$/);
  if (!match) return [description, null];
  return [description.slice(0, match.index).trim(), match[1]];
}

export function Diagnosis({
  diagnosed,
  trace,
  studentAnswer,
  onContinue,
  busy,
}: Props) {
  const [prose, citation] = splitCitation(diagnosed.description);

  return (
    <div className="rise mx-auto w-full max-w-2xl">
      <div className="mb-5 flex items-center gap-2.5">
        <span className="h-1.5 w-1.5 rounded-full bg-accent" />
        <span className="font-display text-[0.7rem] font-semibold uppercase tracking-[0.11em] text-muted">
          what you did
        </span>
      </div>

      <h1 className="text-balance font-display text-[1.9rem] font-bold leading-[1.1] tracking-tight text-accent-ink sm:text-4xl">
        {diagnosed.name}
      </h1>

      <p className="mt-5 max-w-[62ch] font-prose text-[1.02rem] leading-relaxed text-ink-2">
        {prose}
      </p>

      {citation && (
        <p className="mt-3 font-display text-[0.72rem] uppercase tracking-[0.07em] text-muted">
          documented in {citation}
        </p>
      )}

      <div className="my-8 h-px bg-rule" />

      <div className="mb-3 flex items-baseline justify-between gap-3">
        <span className="font-display text-[0.7rem] font-semibold uppercase tracking-[0.11em] text-muted">
          your working
        </span>
        {trace.divergence_index !== null && (
          <span className="font-display text-[0.72rem] text-accent-ink">
            it turns at step {trace.divergence_index + 1}
          </span>
        )}
      </div>

      <Trace
        steps={trace.steps}
        divergenceIndex={trace.divergence_index}
        answer={studentAnswer}
        tone="buggy"
      />

      <div className="mt-8 rounded-xl border border-rule bg-surface-2 p-5">
        <p className="max-w-[58ch] font-prose text-[1rem] leading-relaxed text-ink-2">
          This is not carelessness. It is a rule, applied consistently, that
          happens to be wrong. Which means it will happen again on every
          question like this one, until it is unpicked.
        </p>
        <p className="mt-3 max-w-[58ch] font-prose text-[1rem] leading-relaxed text-ink">
          So instead of explaining it: someone else in your class made exactly
          this mistake. See if you can find it.
        </p>

        <button
          type="button"
          onClick={onContinue}
          disabled={busy}
          className="mt-5 rounded-lg bg-accent px-5 py-2.5 font-display text-[0.85rem] font-semibold text-white shadow-[var(--shadow-sm)] transition-all hover:brightness-110 disabled:opacity-40"
        >
          {busy ? "finding them..." : "help them"}
        </button>
      </div>
    </div>
  );
}

/** Shown when the student got it right, or when no known bug explains the work. */
export function NoDiagnosis({
  correct,
  onNext,
}: {
  correct: boolean;
  onNext: () => void;
}) {
  return (
    <div className="rise mx-auto w-full max-w-2xl text-center">
      <h1
        className={`font-display text-[1.9rem] font-bold tracking-tight ${
          correct ? "text-correct" : "text-ink"
        }`}
      >
        {correct ? "That's right." : "Just a slip."}
      </h1>
      <p className="mx-auto mt-4 max-w-[52ch] font-prose text-[1.02rem] leading-relaxed text-ink-2">
        {correct
          ? "Nothing to unpick here, so there is nobody to help. Try another question and we will see what turns up."
          : "No known misconception explains this one, which usually means an arithmetic slip rather than a faulty method. Worth a second look, but there is no rule to fix."}
      </p>
      <button
        type="button"
        onClick={onNext}
        className="mt-7 rounded-lg border border-rule-2 bg-surface px-5 py-2.5 font-display text-[0.85rem] font-semibold text-ink transition-colors hover:border-accent hover:text-accent-ink"
      >
        next question
      </button>
    </div>
  );
}
