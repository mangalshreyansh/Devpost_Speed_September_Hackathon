"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  api,
  type Candidate,
  type Problem,
  type Session,
  type TracePublic,
} from "@/lib/api";
import { Brand } from "@/components/Brand";
import { Diagnosis, NoDiagnosis } from "@/components/Diagnosis";
import { Repair } from "@/components/Repair";
import { Solve } from "@/components/Solve";
import { Transfer } from "@/components/Transfer";
import { studentId } from "@/lib/student";

type Phase = "loading" | "solve" | "diagnosis" | "clear" | "repair" | "error";

const JOURNEY = [
  { label: "Solve", detail: "Show your path" },
  { label: "Mirror", detail: "Name the rule" },
  { label: "Teach", detail: "Challenge Arjun" },
  { label: "Transfer", detail: "Prove it moved" },
];

export default function LearnPage() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [problem, setProblem] = useState<Problem | null>(null);
  const [diagnosed, setDiagnosed] = useState<Candidate | null>(null);
  const [studentTrace, setStudentTrace] = useState<TracePublic | null>(null);
  const [studentAnswer, setStudentAnswer] = useState("");
  const [studentSteps, setStudentSteps] = useState<string[]>([]);
  const [session, setSession] = useState<Session | null>(null);
  const [challenged, setChallenged] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const acceptProblem = useCallback((next: Problem) => {
    setProblem(next);
    setPhase("solve");
    requestAnimationFrame(() => window.scrollTo({ top: 0, behavior: "smooth" }));
  }, []);

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams(window.location.search);
    const malrule = params.get("malrule") ?? undefined;
    const seedRaw = params.get("seed");

    api
      .problem(malrule, seedRaw ? Number(seedRaw) : undefined)
      .then((next) => {
        if (active) {
          acceptProblem(next);
        }
      })
      .catch((cause) => {
        if (!active) return;
        setError(cause instanceof Error ? cause.message : "could not reach the DARPAN server");
        setPhase("error");
      });

    return () => {
      active = false;
    };
  }, [acceptProblem]);

  const loadProblem = useCallback(async () => {
    setPhase("loading");
    setDiagnosed(null);
    setSession(null);
    setChallenged(null);
    setStudentAnswer("");
    setStudentSteps([]);
    setError(null);
    try {
      acceptProblem(await api.problem());
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not reach the DARPAN server");
      setPhase("error");
    }
  }, [acceptProblem]);

  const submit = async (answer: string, steps: string[]) => {
    if (!problem) return;
    setBusy(true);
    setStudentAnswer(answer);
    setStudentSteps(steps);
    try {
      const result = await api.diagnose({
        malrule_id: problem.malrule_id,
        seed: problem.seed,
        answer,
        steps: steps.length ? steps : undefined,
      });

      if (result.is_correct) {
        setPhase("clear");
        return;
      }

      if (!result.diagnosed) {
        throw new Error("DARPAN could not build a reasoning hypothesis for this response");
      }

      setDiagnosed(result.diagnosed);
      setStudentTrace({
        problem_text: problem.problem_text,
        problem_hash: problem.problem_hash,
        steps,
        answer,
        divergence_index: result.diagnosed.divergence_index ?? null,
      });
      setPhase("diagnosis");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "diagnosis failed");
      setPhase("error");
    } finally {
      setBusy(false);
    }
  };

  const beginRepair = async () => {
    if (!problem) return;
    setBusy(true);
    try {
      const next = await api.startSession({
        malrule_id: problem.malrule_id,
        seed: problem.seed,
        answer: studentAnswer,
        steps: studentSteps.length ? studentSteps : undefined,
        student_id: studentId(),
        diagnosed_id: diagnosed?.malrule_id,
        diagnosis_mode: diagnosed?.match_type ?? "exact",
      });
      setSession(next);
      setPhase("repair");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not start the session");
      setPhase("error");
    } finally {
      setBusy(false);
    }
  };

  const transfer = async (answer: string) => {
    if (!session) return;
    setBusy(true);
    try {
      setSession(await api.submitTransfer(session.session_id, answer));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not check that");
    } finally {
      setBusy(false);
    }
  };

  const send = async (text: string) => {
    if (!session) return;
    setBusy(true);
    try {
      setSession(await api.sendMessage(session.session_id, text));
      setChallenged(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "message failed");
    } finally {
      setBusy(false);
    }
  };

  const activeStep = phase === "repair" ? (session?.transfer ? 3 : 2) : phase === "diagnosis" ? 1 : 0;

  return (
    <div className="learning-page flex min-h-screen flex-col">
      <LearningHeader />

      <div className="mx-auto flex w-full max-w-[1440px] flex-1 gap-8 px-4 py-6 sm:px-7 lg:px-10 lg:py-9">
        <JourneyRail active={activeStep} />

        <main className="min-w-0 flex-1">
          <MobileJourney active={activeStep} />

          {phase === "loading" && <Skeleton />}
          {phase === "error" && <ErrorPanel message={error} onRetry={() => void loadProblem()} />}
          {phase === "solve" && problem && (
            <Solve
              problem={problem}
              onSubmit={submit}
              onSkip={() => void loadProblem()}
              busy={busy}
              initialAnswer={studentAnswer}
              initialSteps={studentSteps}
            />
          )}
          {phase === "clear" && (
            <NoDiagnosis
              onNext={() => void loadProblem()}
            />
          )}
          {phase === "diagnosis" && diagnosed && studentTrace && (
            <Diagnosis
              diagnosed={diagnosed}
              trace={studentTrace}
              studentAnswer={studentAnswer}
              onContinue={() => void beginRepair()}
              busy={busy}
            />
          )}
          {phase === "repair" && session && (
            <>
              <Repair
                session={session}
                onSend={(text) => void send(text)}
                onChallengeStep={(index) => {
                  setChallenged(index);
                  void send(`step ${index + 1} is wrong`);
                }}
                challengedIndex={challenged}
                sending={busy}
              />
              {session.transfer && (
                <div className="mx-auto mt-6 w-full max-w-6xl">
                  <Transfer
                    problem={session.transfer.problem}
                    passed={session.transfer.passed}
                    onSubmit={(answer) => void transfer(answer)}
                    onNext={() => void loadProblem()}
                    busy={busy}
                  />
                </div>
              )}
            </>
          )}
        </main>
      </div>

      <footer className="border-t border-navy/10 bg-white/55 px-5 py-4">
        <div className="mx-auto flex max-w-[1360px] flex-wrap items-center justify-between gap-3 font-display text-[0.68rem] text-muted">
          <span>AI reasoning analysis · 102 executable misconception models</span>
          <span>Your working stays anonymous · no account required</span>
        </div>
      </footer>
    </div>
  );
}

function LearningHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-navy/10 bg-canvas/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-4 py-3 sm:px-7 lg:px-10">
        <Brand compact />
        <div className="hidden items-center gap-3 sm:flex">
          <span className="inline-flex items-center gap-2 rounded-full border border-teal/15 bg-teal-soft px-3 py-1.5 font-display text-[0.68rem] font-bold text-teal">
            <span className="h-1.5 w-1.5 rounded-full bg-teal shadow-[0_0_0_3px_rgba(15,118,106,0.12)]" />
            learning mirror ready
          </span>
        </div>
        <nav className="flex items-center gap-5" aria-label="Learning navigation">
          <Link href="/progress" className="nav-link">Your rules</Link>
          <Link href="/" className="nav-link hidden sm:inline">Exit</Link>
        </nav>
      </div>
    </header>
  );
}

function JourneyRail({ active }: { active: number }) {
  return (
    <aside className="hidden w-[205px] shrink-0 xl:block">
      <div className="sticky top-28 rounded-[1.4rem] border border-navy/10 bg-white/72 p-5 shadow-[0_18px_50px_-38px_rgba(16,44,79,0.48)] backdrop-blur-sm">
        <p className="eyebrow">Your session</p>
        <ol className="mt-6 space-y-1">
          {JOURNEY.map((item, index) => {
            const reached = index <= active;
            return (
              <li key={item.label} className="relative flex gap-3 pb-6 last:pb-0">
                {index < JOURNEY.length - 1 && (
                  <span className={`absolute left-[11px] top-6 h-[calc(100%-16px)] w-px ${index < active ? "bg-coral" : "bg-navy/10"}`} />
                )}
                <span className={`relative z-10 mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full border font-mono text-[0.62rem] font-bold ${reached ? "border-coral bg-coral text-white" : "border-navy/15 bg-white text-muted"}`}>
                  {index < active ? "✓" : index + 1}
                </span>
                <span>
                  <span className={`block font-display text-sm font-bold ${reached ? "text-navy" : "text-muted"}`}>{item.label}</span>
                  <span className="mt-0.5 block font-prose text-xs text-muted">{item.detail}</span>
                </span>
              </li>
            );
          })}
        </ol>
        <div className="mt-6 rounded-xl bg-navy px-4 py-4 text-white">
          <p className="font-display text-[0.63rem] font-bold uppercase tracking-[0.12em] text-coral-light">DARPAN principle</p>
          <p className="mt-2 font-prose text-sm leading-relaxed text-white/72">The answer is withheld until you can explain the rule underneath it.</p>
        </div>
      </div>
    </aside>
  );
}

function MobileJourney({ active }: { active: number }) {
  return (
    <div className="mb-5 flex items-center gap-2 xl:hidden" aria-label={`Step ${active + 1} of 4`}>
      {JOURNEY.map((item, index) => (
        <div key={item.label} className="flex min-w-0 flex-1 items-center gap-2">
          <span className={`h-1.5 flex-1 rounded-full ${index <= active ? "bg-coral" : "bg-navy/10"}`} />
          <span className={`hidden font-display text-[0.62rem] font-bold uppercase tracking-wider sm:block ${index === active ? "text-coral-deep" : "text-muted"}`}>{item.label}</span>
        </div>
      ))}
    </div>
  );
}

function Skeleton() {
  return (
    <div className="mx-auto w-full max-w-5xl animate-pulse rounded-[1.6rem] border border-navy/8 bg-white p-7">
      <div className="mb-6 h-4 w-32 rounded bg-navy/8" />
      <div className="mb-3 h-9 w-4/5 rounded bg-navy/8" />
      <div className="mb-10 h-9 w-3/5 rounded bg-navy/8" />
      <div className="h-64 rounded-2xl bg-navy/8" />
    </div>
  );
}

function ErrorPanel({ message, onRetry }: { message: string | null; onRetry: () => void }) {
  return (
    <div className="mx-auto w-full max-w-xl rounded-[1.6rem] border border-coral/20 bg-white p-8 text-center shadow-[0_24px_70px_-46px_rgba(16,44,79,0.5)]">
      <span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-coral-soft font-display text-xl font-bold text-coral">!</span>
      <h2 className="mt-5 font-display text-2xl font-bold tracking-tight text-navy">The diagnostic engine is not answering</h2>
      <p className="mx-auto mt-3 max-w-[46ch] font-prose text-base leading-relaxed text-slate">The interface is ready, but the learning service could not be reached. Retry the connection.</p>
      {message && <p className="mt-3 break-words font-mono text-[0.7rem] text-muted">{message}</p>}
      <button type="button" onClick={onRetry} className="button-primary mt-6">Try again</button>
    </div>
  );
}
