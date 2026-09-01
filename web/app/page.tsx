"use client";

import { useCallback, useEffect, useState } from "react";
import {
  api,
  type Candidate,
  type Problem,
  type Session,
  type TracePublic,
} from "@/lib/api";
import { Diagnosis, NoDiagnosis } from "@/components/Diagnosis";
import { Repair } from "@/components/Repair";
import { Solve } from "@/components/Solve";
import { Transfer } from "@/components/Transfer";
import { studentId } from "@/lib/student";

type Phase = "loading" | "solve" | "diagnosis" | "clear" | "repair" | "error";

export default function Home() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [problem, setProblem] = useState<Problem | null>(null);
  const [diagnosed, setDiagnosed] = useState<Candidate | null>(null);
  const [studentTrace, setStudentTrace] = useState<TracePublic | null>(null);
  const [studentAnswer, setStudentAnswer] = useState("");
  const [studentSteps, setStudentSteps] = useState<string[]>([]);
  const [wasCorrect, setWasCorrect] = useState(false);
  const [session, setSession] = useState<Session | null>(null);
  const [challenged, setChallenged] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadProblem = useCallback(async (pinned = false) => {
    setPhase("loading");
    setDiagnosed(null);
    setSession(null);
    setChallenged(null);
    setStudentAnswer("");
    setStudentSteps([]);
    setError(null);
    try {
      // ?malrule=...&seed=... pins the question. The recorded demo needs the
      // same problem every take, and it makes a bug report reproducible.
      const params = pinned
        ? new URLSearchParams(window.location.search)
        : new URLSearchParams();
      const malrule = params.get("malrule") ?? undefined;
      const seedRaw = params.get("seed");
      setProblem(
        await api.problem(malrule, seedRaw ? Number(seedRaw) : undefined),
      );
      setPhase("solve");
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "could not reach the DARPAN server",
      );
      setPhase("error");
    }
  }, []);

  useEffect(() => {
    void loadProblem(true);
  }, [loadProblem]);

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

      if (result.is_correct || !result.diagnosed) {
        setWasCorrect(result.is_correct);
        setPhase("clear");
        return;
      }

      // Show them their own working with the divergence marked. The steps they
      // typed are theirs; where they have shown none we fall back to what the
      // diagnosed rule predicts they did, which is the same procedure.
      setDiagnosed(result.diagnosed);
      setStudentTrace({
        problem_text: problem.problem_text,
        problem_hash: problem.problem_hash,
        steps: steps.length ? steps : [],
        answer,
        divergence_index: null,
      });
      setPhase("diagnosis");
    } catch (e) {
      setError(e instanceof Error ? e.message : "diagnosis failed");
      setPhase("error");
    } finally {
      setBusy(false);
    }
  };

  const beginRepair = async () => {
    if (!problem) return;
    setBusy(true);
    try {
      const s = await api.startSession({
        malrule_id: problem.malrule_id,
        seed: problem.seed,
        answer: studentAnswer,
        steps: studentSteps.length ? studentSteps : undefined,
        student_id: studentId(),
      });
      setSession(s);
      setPhase("repair");
    } catch (e) {
      setError(e instanceof Error ? e.message : "could not start the session");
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
    } catch (e) {
      setError(e instanceof Error ? e.message : "could not check that");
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
    } catch (e) {
      setError(e instanceof Error ? e.message : "message failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-full flex-1 flex-col">
      <Header />

      <main className="flex-1 px-5 pb-24 pt-10 sm:px-8">
        {phase === "loading" && <Skeleton />}

        {phase === "error" && (
          <ErrorPanel message={error} onRetry={() => void loadProblem()} />
        )}

        {phase === "solve" && problem && (
          <Solve
            problem={problem}
            onSubmit={submit}
            onSkip={() => void loadProblem()}
            busy={busy}
          />
        )}

        {phase === "clear" && (
          <NoDiagnosis correct={wasCorrect} onNext={() => void loadProblem()} />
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
          <Repair
            session={session}
            onSend={(t) => void send(t)}
            onChallengeStep={(i) => {
              setChallenged(i);
              void send(`step ${i + 1} is wrong`);
            }}
            challengedIndex={challenged}
            sending={busy}
            onNext={() => void loadProblem()}
            onTransfer={(a) => void transfer(a)}
          />
        )}

        {phase === "repair" && session?.transfer && (
          <div className="mx-auto w-full max-w-6xl">
            <Transfer
              problem={session.transfer.problem}
              passed={session.transfer.passed}
              onSubmit={(a) => void transfer(a)}
              onNext={() => void loadProblem()}
              busy={busy}
            />
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}

function Header() {
  return (
    <header className="sticky top-0 z-10 border-b border-rule bg-paper/85 backdrop-blur-sm">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
        <div className="flex items-baseline gap-2.5">
          <span className="rounded border-[1.5px] border-accent px-1.5 py-0.5 font-display text-[0.62rem] font-bold uppercase tracking-[0.16em] text-accent">
            DARPAN
          </span>
          <span className="hidden font-display text-[0.7rem] uppercase tracking-[0.07em] text-muted sm:inline">
            दर्पण &middot; mirror
          </span>
        </div>
        <div className="flex items-center gap-5">
          <span className="hidden font-display text-[0.72rem] text-muted md:inline">
            the AI that refuses to know the answer
          </span>
          <a
            href="/progress"
            className="font-display text-[0.72rem] text-muted transition-colors hover:text-accent-ink"
          >
            your rules
          </a>
        </div>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="border-t border-rule px-5 py-5 sm:px-8">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
        <span className="font-display text-[0.7rem] text-muted">
          102 executable misconceptions &middot; diagnosis runs locally
        </span>
        <a
          href="https://github.com/sonkar-lab/malrulelib"
          target="_blank"
          rel="noreferrer noopener"
          className="font-display text-[0.7rem] text-muted underline-offset-2 transition-colors hover:text-accent-ink hover:underline"
        >
          built on MalruleLib
        </a>
      </div>
    </footer>
  );
}

function Skeleton() {
  return (
    <div className="mx-auto w-full max-w-2xl animate-pulse">
      <div className="mb-6 h-4 w-28 rounded bg-rule" />
      <div className="mb-3 h-8 w-full rounded bg-rule" />
      <div className="mb-9 h-8 w-3/5 rounded bg-rule" />
      <div className="h-52 rounded-xl bg-rule" />
    </div>
  );
}

function ErrorPanel({
  message,
  onRetry,
}: {
  message: string | null;
  onRetry: () => void;
}) {
  return (
    <div className="mx-auto w-full max-w-lg rounded-xl border border-rule bg-surface p-6 text-center shadow-[var(--shadow)]">
      <h2 className="font-display text-lg font-semibold">
        The DARPAN server is not answering
      </h2>
      <p className="mx-auto mt-3 max-w-[46ch] font-prose text-[1rem] leading-relaxed text-ink-2">
        Start it from the project root with{" "}
        <code className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-[0.85em]">
          uvicorn api.main:app --port 8000
        </code>
        , then try again.
      </p>
      {message && (
        <p className="mt-3 font-mono text-[0.75rem] text-muted">{message}</p>
      )}
      <button
        type="button"
        onClick={onRetry}
        className="mt-5 rounded-lg bg-accent px-5 py-2.5 font-display text-[0.85rem] font-semibold text-white transition-all hover:brightness-110"
      >
        try again
      </button>
    </div>
  );
}
