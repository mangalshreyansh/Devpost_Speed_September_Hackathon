"use client";

import { useEffect, useRef, useState } from "react";
import { BELIEF_LABEL, BELIEF_PROGRESS, type Session } from "@/lib/api";
import { Trace } from "./Trace";
import { Transfer } from "./Transfer";

/*
  The repair room.

  Arjun's working on the left, the conversation on the right. The student can
  click any step to point at it, which is what turns "you're wrong" into a
  diagnosis and is the input the scorer actually rewards.

  The belief meter is the reward layer, and it is deliberately the only one.
  There is no streak, no confetti, no points. What it shows is true and earned:
  how far the student has moved another person's understanding. A counter that
  resets if you skip a day would say something quite different about what this
  product thinks learning is.
*/

const STAGES = ["confident", "challenged", "wavering", "convinced"] as const;

function BeliefMeter({ belief }: { belief: Session["belief"] }) {
  const reached = BELIEF_PROGRESS[belief];
  return (
    <div className="flex items-center gap-3">
      <div className="flex gap-1" aria-hidden>
        {STAGES.map((_, i) => (
          <span
            key={i}
            className={`h-1 w-7 rounded-full transition-colors duration-500 ${
              i <= reached ? "bg-accent" : "bg-rule"
            }`}
          />
        ))}
      </div>
      <span className="font-display text-[0.72rem] text-muted">
        {BELIEF_LABEL[belief]}
      </span>
    </div>
  );
}

type Props = {
  session: Session;
  onSend: (text: string) => void;
  onChallengeStep: (index: number) => void;
  challengedIndex: number | null;
  sending: boolean;
  onNext: () => void;
  onTransfer: (answer: string) => void;
};

export function Repair({
  session,
  onSend,
  onChallengeStep,
  challengedIndex,
  sending,
  onNext,
  onTransfer,
}: Props) {
  const [draft, setDraft] = useState("");
  const [revealed, setRevealed] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [session.turns.length, sending]);

  const peer = session.peer_problem;
  const repaired = session.is_repaired;

  const send = () => {
    const text = draft.trim();
    if (!text || sending) return;
    setDraft("");
    onSend(text);
  };

  return (
    <div className="rise mx-auto w-full max-w-6xl">
      <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2.5">
            <span className="h-1.5 w-1.5 rounded-full bg-accent" />
            <span className="font-display text-[0.7rem] font-semibold uppercase tracking-[0.11em] text-muted">
              Arjun is stuck
            </span>
          </div>
          <h1 className="max-w-[46ch] text-balance font-display text-xl font-semibold leading-snug tracking-tight sm:text-2xl">
            {peer.problem_text}
          </h1>
        </div>
        <BeliefMeter belief={session.belief} />
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
        {/* ---- his working ---- */}
        <div className="lg:sticky lg:top-6 lg:self-start">
          <Trace
            steps={peer.steps}
            answer={peer.answer}
            tone="buggy"
            label="what Arjun wrote"
            reveal={!revealed}
            onRevealDone={() => setRevealed(true)}
            onChallenge={repaired ? undefined : onChallengeStep}
            challengedIndex={challengedIndex}
          />

          {repaired && peer.correct_steps && (
            <div className="mt-4 rise">
              <Trace
                steps={peer.correct_steps}
                answer={peer.correct_answer}
                tone="correct"
                label="how it actually goes"
              />
            </div>
          )}

          {!repaired && challengedIndex !== null && (
            <p className="mt-3 font-display text-[0.75rem] text-muted">
              You pointed at step {challengedIndex + 1}. Now tell him why it is
              wrong.
            </p>
          )}
        </div>

        {/* ---- the conversation ---- */}
        <div className="flex min-h-[26rem] flex-col rounded-xl border border-rule bg-surface shadow-[var(--shadow)]">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {session.turns.map((turn, i) => (
              <div
                key={i}
                className={
                  turn.speaker === "student"
                    ? "flex justify-end"
                    : "flex justify-start"
                }
              >
                <div
                  className={[
                    "max-w-[85%] rounded-2xl px-4 py-2.5",
                    turn.speaker === "student"
                      ? "bg-accent text-white"
                      : "bg-surface-2 text-ink",
                  ].join(" ")}
                >
                  {turn.speaker === "arjun" && (
                    <span className="mb-1 block font-display text-[0.62rem] font-semibold uppercase tracking-[0.12em] text-muted">
                      Arjun
                    </span>
                  )}
                  <p className="font-prose text-[1rem] leading-relaxed">
                    {turn.text}
                  </p>
                </div>
              </div>
            ))}

            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-1.5 rounded-2xl bg-surface-2 px-4 py-3.5">
                  {[0, 1, 2].map((d) => (
                    <span
                      key={d}
                      className="dot h-1.5 w-1.5 rounded-full bg-rule-2"
                      style={{ animationDelay: `${d * 0.16}s` }}
                    />
                  ))}
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          {repaired ? (
            <div className="border-t border-rule bg-correct-soft p-5">
              <p className="font-display text-[0.7rem] font-semibold uppercase tracking-[0.11em] text-correct">
                repaired in {session.turn} turns
              </p>
              <p className="mt-2 max-w-[48ch] font-prose text-[1rem] leading-relaxed text-ink-2">
                You unpicked it yourself, without being told the answer. That is
                the same rule that was in your own working.
              </p>
              {!session.transfer && (
                <button
                  type="button"
                  onClick={onNext}
                  className="mt-4 rounded-lg bg-correct px-5 py-2.5 font-display text-[0.85rem] font-semibold text-white transition-all hover:brightness-110"
                >
                  next question
                </button>
              )}
            </div>
          ) : (
            <div className="border-t border-rule p-3">
              <div className="flex items-end gap-2">
                <textarea
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      send();
                    }
                  }}
                  rows={2}
                  placeholder="tell him what is wrong, and why"
                  aria-label="Your explanation to Arjun"
                  className="max-h-32 min-h-[3rem] w-full resize-none rounded-lg bg-surface-2 px-3.5 py-2.5 font-prose text-[1rem] leading-relaxed text-ink outline-none placeholder:text-muted"
                />
                <button
                  type="button"
                  onClick={send}
                  disabled={!draft.trim() || sending}
                  className="shrink-0 rounded-lg bg-accent px-4 py-3 font-display text-[0.8rem] font-semibold text-white transition-all hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-30"
                >
                  send
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
