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
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!reveal || steps.length === 0) return;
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

  const visibleSteps = reveal ? shown : steps.length;

  const accent =
    tone === "correct"
      ? "text-teal-light"
      : tone === "buggy"
        ? "text-coral-light"
        : "text-white";

  return (
    <div className="overflow-hidden rounded-2xl border border-navy/10 bg-white shadow-[0_12px_36px_-32px_rgba(16,44,79,0.55)]">
      {label && (
        <div className="flex items-center justify-between gap-3 border-b border-navy/8 bg-navy/[0.035] px-4 py-3">
          <span className="font-display text-[0.68rem] font-bold uppercase tracking-[0.11em] text-navy/65">
            {label}
          </span>
          {onChallenge && (
            <span className="rounded-full bg-coral-soft px-2.5 py-1 font-display text-[0.62rem] font-bold text-coral-deep">
              click a step to question it
            </span>
          )}
        </div>
      )}

      <ol className="scroll-x divide-y divide-navy/8">
        {steps.slice(0, visibleSteps).map((step, i) => {
          const isDivergence = divergenceIndex === i;
          const isChallenged = challengedIndex === i;
          const clickable = Boolean(onChallenge);

          return (
            <li
              key={`${i}-${step}`}
              className={[
                "step-in flex items-baseline gap-3 px-4 py-3 font-mono text-[0.9rem] tnum",
                isDivergence ? "pulse-divergence" : "",
                isChallenged
                  ? "ring-2 ring-inset ring-coral bg-coral-soft"
                  : "",
                clickable
                  ? "cursor-pointer transition-colors hover:bg-navy/[0.035]"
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
              <span className="grid h-5 w-5 shrink-0 place-items-center rounded-md bg-navy/[0.055] text-[0.62rem] font-bold text-muted">
                {i + 1}
              </span>
              <span className="min-w-0 flex-1 break-words text-slate">
                {step}
              </span>
            </li>
          );
        })}

        {reveal && visibleSteps < steps.length && (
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

      {answer !== undefined && visibleSteps >= steps.length && (
        <div className="flex items-baseline justify-between gap-3 border-t border-navy/8 bg-navy px-4 py-3 text-white">
          <span className="font-display text-[0.68rem] font-bold uppercase tracking-[0.11em] text-white/55">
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
