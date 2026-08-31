"use client";

import { useEffect, useState } from "react";

/*
  The step trace is the product's signature object: working, rendered so a
  divergence is impossible to miss.

  Everything about it is in service of one moment. Monospace so digits align.
  Row numbers so a student can say "step 3" and be understood. A single accent
  wash on the row where the buggy path departs from the correct one, and no
  other colour anywhere, so the eye has exactly one place to land.
*/

type Props = {
  steps: string[];
  divergenceIndex?: number | null;
  /** Reveal steps one at a time. This is the beat the demo is built around. */
  reveal?: boolean;
  revealDelayMs?: number;
  /** Let the student point at a step. Absent in read-only contexts. */
  onChallenge?: (index: number) => void;
  challengedIndex?: number | null;
  tone?: "buggy" | "correct" | "neutral";
  label?: string;
  answer?: string;
  onRevealDone?: () => void;
};

export function Trace({
  steps,
  divergenceIndex = null,
  reveal = false,
  revealDelayMs = 450,
  onChallenge,
  challengedIndex = null,
  tone = "neutral",
  label,
  answer,
  onRevealDone,
}: Props) {
  const [shown, setShown] = useState(reveal ? 0 : steps.length);

  useEffect(() => {
    if (!reveal) {
      setShown(steps.length);
      return;
    }
    setShown(0);
    let i = 0;
    const tick = setInterval(() => {
      i += 1;
      setShown(i);
      if (i >= steps.length) {
        clearInterval(tick);
        onRevealDone?.();
      }
    }, revealDelayMs);
    return () => clearInterval(tick);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reveal, steps.length, revealDelayMs]);

  const accent =
    tone === "correct"
      ? "text-correct"
      : tone === "buggy"
        ? "text-accent-ink"
        : "text-ink";

  return (
    <div className="rounded-xl border border-rule bg-surface overflow-hidden">
      {label && (
        <div className="flex items-center justify-between gap-3 border-b border-rule bg-surface-2 px-4 py-2.5">
          <span className="font-display text-[0.68rem] font-semibold uppercase tracking-[0.1em] text-muted">
            {label}
          </span>
          {onChallenge && (
            <span className="font-display text-[0.68rem] text-muted">
              click a step to question it
            </span>
          )}
        </div>
      )}

      <ol className="scroll-x divide-y divide-rule">
        {steps.slice(0, shown).map((step, i) => {
          const isDivergence = divergenceIndex === i;
          const isChallenged = challengedIndex === i;
          const clickable = Boolean(onChallenge);

          return (
            <li
              key={`${i}-${step}`}
              className={[
                "step-in flex items-baseline gap-3 px-4 py-2.5 font-mono text-[0.9rem] tnum",
                isDivergence ? "pulse-divergence" : "",
                isChallenged
                  ? "ring-2 ring-inset ring-accent bg-accent-soft"
                  : "",
                clickable
                  ? "cursor-pointer transition-colors hover:bg-surface-2"
                  : "",
              ].join(" ")}
              onClick={clickable ? () => onChallenge?.(i) : undefined}
              role={clickable ? "button" : undefined}
              tabIndex={clickable ? 0 : undefined}
              onKeyDown={
                clickable
                  ? (e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onChallenge?.(i);
                      }
                    }
                  : undefined
              }
              aria-label={clickable ? `Question step ${i + 1}` : undefined}
            >
              <span className="w-5 shrink-0 text-[0.7rem] text-rule-2">
                {i + 1}
              </span>
              <span className="min-w-0 flex-1 break-words text-ink-2">
                {step}
              </span>
            </li>
          );
        })}

        {reveal && shown < steps.length && (
          <li className="flex items-center gap-1.5 px-4 py-3">
            {[0, 1, 2].map((d) => (
              <span
                key={d}
                className="dot h-1.5 w-1.5 rounded-full bg-rule-2"
                style={{ animationDelay: `${d * 0.16}s` }}
              />
            ))}
          </li>
        )}
      </ol>

      {answer !== undefined && shown >= steps.length && (
        <div className="flex items-baseline justify-between gap-3 border-t border-rule bg-surface-2 px-4 py-3">
          <span className="font-display text-[0.68rem] font-semibold uppercase tracking-[0.1em] text-muted">
            answer
          </span>
          <span className={`font-mono text-base font-bold tnum ${accent}`}>
            {answer}
          </span>
        </div>
      )}
    </div>
  );
}
