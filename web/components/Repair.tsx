"use client";

import { useEffect, useRef, useState } from "react";
import { BELIEF_LABEL, BELIEF_PROGRESS, type Session } from "@/lib/api";
import { ArrowIcon } from "./Brand";
import { Trace } from "./Trace";

const STAGES = ["confident", "challenged", "wavering", "convinced"] as const;

function BeliefMeter({ belief }: { belief: Session["belief"] }) {
  const reached = BELIEF_PROGRESS[belief];
  return (
    <div className="min-w-[230px] rounded-xl border border-navy/8 bg-white px-4 py-3 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <span className="font-display text-[0.62rem] font-bold uppercase tracking-[0.11em] text-muted">Arjun’s belief</span>
        <span className="font-display text-[0.68rem] font-bold text-coral-deep">{BELIEF_LABEL[belief]}</span>
      </div>
      <div className="mt-2.5 flex gap-1.5" aria-label={`Arjun ${BELIEF_LABEL[belief]}`}>
        {STAGES.map((stage, index) => (
          <span
            key={stage}
            className={`h-1.5 flex-1 rounded-full transition-colors duration-500 ${index <= reached ? "bg-coral" : "bg-navy/10"}`}
          />
        ))}
      </div>
    </div>
  );
}

type Props = {
  session: Session;
  onSend: (text: string) => void;
  onChallengeStep: (index: number) => void;
  challengedIndex: number | null;
  sending: boolean;
};

export function Repair({ session, onSend, onChallengeStep, challengedIndex, sending }: Props) {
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
      <header className="mb-5 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex items-center gap-4">
          <span className="relative grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-navy font-display text-lg font-bold text-white shadow-[0_12px_30px_-16px_rgba(16,44,79,0.9)]">
            A
            <span className="absolute -bottom-1 -right-1 h-3.5 w-3.5 rounded-full border-[3px] border-canvas bg-coral" />
          </span>
          <div>
            <p className="eyebrow">Teach your mirror</p>
            <h1 className="mt-1 font-display text-2xl font-bold tracking-[-0.035em] text-navy sm:text-3xl">Arjun thinks his method is right.</h1>
          </div>
        </div>
        <BeliefMeter belief={session.belief} />
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,0.94fr)_minmax(0,1.06fr)]">
        <section className="self-start overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white shadow-[0_28px_80px_-54px_rgba(16,44,79,0.58)] lg:sticky lg:top-24">
          <div className="border-b border-navy/8 bg-[linear-gradient(135deg,#f7f8fb_0%,#ffffff_100%)] px-5 py-6 sm:px-7">
            <div className="flex items-center justify-between gap-3">
              <span className="rounded-full bg-coral-soft px-3 py-1.5 font-display text-[0.62rem] font-bold uppercase tracking-[0.12em] text-coral-deep">same rule · fresh problem</span>
              <span className="font-mono text-[0.62rem] text-muted">#{peer.problem_hash}</span>
            </div>
            <h2 className="mt-5 text-balance font-display text-xl font-bold leading-snug tracking-[-0.025em] text-navy sm:text-2xl">{peer.problem_text}</h2>
          </div>

          <div className="p-5 sm:p-7">
            <Trace
              steps={peer.steps}
              answer={peer.answer}
              tone="buggy"
              label="Arjun’s working"
              reveal={!revealed}
              onRevealDone={() => setRevealed(true)}
              onChallenge={repaired ? undefined : onChallengeStep}
              challengedIndex={challengedIndex}
            />

            {!repaired && challengedIndex !== null && (
              <div className="mt-4 flex gap-3 rounded-xl border border-coral/15 bg-coral-soft p-4">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-coral font-mono text-xs font-bold text-white">{challengedIndex + 1}</span>
                <p className="font-prose text-sm leading-relaxed text-coral-deep">You located a step. Now explain why the rule behind it fails.</p>
              </div>
            )}

            {repaired && peer.correct_steps && (
              <div className="mt-5 rise">
                <div className="mb-3 flex items-center gap-2">
                  <span className="grid h-6 w-6 place-items-center rounded-full bg-teal text-xs font-bold text-white">✓</span>
                  <p className="font-display text-[0.67rem] font-bold uppercase tracking-[0.11em] text-teal">Reworked after your explanation</p>
                </div>
                <Trace steps={peer.correct_steps} answer={peer.correct_answer} tone="correct" label="How Arjun now sees it" />
              </div>
            )}
          </div>
        </section>

        <section className="flex min-h-[610px] flex-col overflow-hidden rounded-[1.7rem] border border-navy/10 bg-white shadow-[0_28px_80px_-54px_rgba(16,44,79,0.58)]">
          <div className="flex items-center justify-between border-b border-navy/8 bg-white px-5 py-4">
            <div className="flex items-center gap-3">
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-navy font-display text-sm font-bold text-white">A</span>
              <div>
                <p className="font-display text-sm font-bold text-navy">Arjun</p>
                <p className="font-prose text-xs text-muted">AI classmate · holds your diagnosed rule</p>
              </div>
            </div>
            <span className="inline-flex items-center gap-2 rounded-full bg-teal-soft px-2.5 py-1 font-display text-[0.58rem] font-bold uppercase tracking-wider text-teal">
              <span className="h-1.5 w-1.5 rounded-full bg-teal" /> live
            </span>
          </div>

          <div className="min-h-0 flex-1 space-y-4 overflow-y-auto bg-[#f8f9fb] p-5 sm:p-6">
            <div className="mx-auto mb-5 max-w-[430px] text-center">
              <span className="rounded-full border border-navy/8 bg-white px-3 py-1.5 font-display text-[0.6rem] font-semibold text-muted shadow-sm">The correct answer stays hidden while Arjun is stuck</span>
            </div>

            {session.turns.map((turn, index) => (
              <div key={`${turn.at}-${index}`} className={turn.speaker === "student" ? "flex justify-end" : "flex justify-start"}>
                <div className={`max-w-[86%] ${turn.speaker === "student" ? "order-1" : ""}`}>
                  <div className={`rounded-2xl px-4 py-3 shadow-sm ${turn.speaker === "student" ? "rounded-br-md bg-navy text-white" : "rounded-bl-md border border-navy/8 bg-white text-navy"}`}>
                    <p className="font-prose text-[1rem] leading-relaxed">{turn.text}</p>
                  </div>
                  <span className={`mt-1.5 block font-display text-[0.58rem] font-semibold uppercase tracking-wider text-muted ${turn.speaker === "student" ? "text-right" : ""}`}>
                    {turn.speaker === "student" ? "you" : `Arjun · ${BELIEF_LABEL[turn.belief as Session["belief"]] ?? "thinking"}`}
                  </span>
                </div>
              </div>
            ))}

            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-1.5 rounded-2xl rounded-bl-md border border-navy/8 bg-white px-4 py-4 shadow-sm">
                  {[0, 1, 2].map((delay) => (
                    <span key={delay} className="dot h-1.5 w-1.5 rounded-full bg-navy/35" style={{ animationDelay: `${delay * 0.16}s` }} />
                  ))}
                </div>
              </div>
            )}
            <div ref={endRef} />
          </div>

          {repaired ? (
            <div className="border-t border-teal/12 bg-teal-soft p-5 sm:p-6">
              <div className="flex gap-4">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-teal text-lg font-bold text-white">✓</span>
                <div>
                  <p className="font-display text-[0.67rem] font-bold uppercase tracking-[0.12em] text-teal">Belief repaired in {session.turn} turns</p>
                  <p className="mt-2 font-prose text-[1rem] leading-relaxed text-slate">You changed how Arjun saw the rule. A fresh transfer problem now checks whether your own reasoning changed too.</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="border-t border-navy/8 bg-white p-4">
              <label htmlFor="teach-arjun" className="mb-2 block font-display text-[0.62rem] font-bold uppercase tracking-[0.11em] text-muted">Your explanation</label>
              <div className="flex items-end gap-2.5">
                <textarea
                  id="teach-arjun"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      send();
                    }
                  }}
                  rows={2}
                  placeholder="Tell him what is wrong—and why…"
                  className="max-h-32 min-h-[3.5rem] w-full resize-none rounded-xl border border-navy/8 bg-[#f8f9fb] px-4 py-3 font-prose text-[1rem] leading-relaxed text-navy outline-none transition focus:border-coral/45 focus:bg-white placeholder:text-muted/60"
                />
                <button type="button" onClick={send} disabled={!draft.trim() || sending} className="button-coral h-14 shrink-0 px-4 sm:px-5">
                  <span className="hidden sm:inline">Send</span>
                  <ArrowIcon />
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
