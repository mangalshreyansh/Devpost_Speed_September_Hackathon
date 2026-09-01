/*
  Typed client for the DARPAN API.

  Note what the Problem type deliberately does NOT carry: the correct answer or
  the correct working. The server withholds both until Arjun is repaired, so
  there is no point in the session where the answer sits one devtools panel
  away from a student. That is a product decision enforced on the server, and
  these types mirror it so a component cannot accidentally reach for a field
  that will not be there.
*/

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export type Problem = {
  malrule_id: string;
  malrule_name: string;
  category: string;
  seed: number;
  problem_text: string;
  problem_hash: string;
  step_count: number;
};

export type Candidate = {
  malrule_id: string;
  name: string;
  description: string;
  predicted_answer: string;
  answer_match: boolean;
  step_similarity: number;
  score: number;
  divergence_index: number | null;
  match_type?: "exact" | "ai_hypothesis" | "probe";
  confidence?: number;
  learner_summary?: string;
  evidence?: string;
  analysis_source?: "model" | "symbolic_fallback";
};

export type DiagnoseResult = {
  is_correct: boolean;
  candidates: Candidate[];
  diagnosed: Candidate | null;
  diagnosis_mode?: "correct" | "exact" | "ai_hypothesis" | "probe";
  explanation: string;
};

export type TracePublic = {
  problem_text: string;
  problem_hash: string;
  steps: string[];
  answer: string;
  divergence_index: number | null;
  correct_steps?: string[];
  correct_answer?: string;
};

export type Turn = {
  speaker: "student" | "arjun";
  text: string;
  belief: string;
  depth: number | null;
  source: string;
  at: string;
};

export type Belief =
  | "confident"
  | "challenged"
  | "wavering"
  | "convinced"
  | "resolved";

export type Session = {
  session_id: string;
  malrule: {
    id: string;
    name: string;
    category: string;
    description: string;
  };
  student_problem: TracePublic;
  peer_problem: TracePublic;
  diagnosis: Candidate[];
  diagnosis_mode?: "exact" | "ai_hypothesis" | "probe";
  belief: Belief;
  is_repaired: boolean;
  turn: number;
  challenges: number;
  best_depth: number;
  turns: Turn[];
  transfer: { problem: string; passed: boolean | null } | null;
};

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(
      `${res.status} ${res.statusText}${detail ? `: ${detail.slice(0, 180)}` : ""}`,
    );
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () =>
    call<{
      status: string;
      malrules: number;
      categories: number;
      model_available: boolean;
    }>("/api/health"),

  problem: (malruleId?: string, seed?: number) => {
    const qs = new URLSearchParams();
    if (malruleId) qs.set("malrule_id", malruleId);
    if (seed !== undefined) qs.set("seed", String(seed));
    const q = qs.toString();
    return call<Problem>(`/api/problem${q ? `?${q}` : ""}`);
  },

  diagnose: (body: {
    malrule_id: string;
    seed: number;
    answer: string;
    steps?: string[];
  }) =>
    call<DiagnoseResult>("/api/diagnose", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  startSession: (body: {
    malrule_id: string;
    seed: number;
    answer: string;
    steps?: string[];
    student_id?: string;
    diagnosed_id?: string;
    diagnosis_mode?: string;
  }) =>
    call<Session>("/api/session", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  sendMessage: (sessionId: string, text: string) =>
    call<Session>(`/api/session/${sessionId}/message`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),

  submitTransfer: (sessionId: string, answer: string) =>
    call<Session>(`/api/session/${sessionId}/transfer`, {
      method: "POST",
      body: JSON.stringify({ answer }),
    }),
};

/** How firmly Arjun still holds the bug, phrased for a reader. */
export const BELIEF_LABEL: Record<Belief, string> = {
  confident: "sees nothing wrong",
  challenged: "wants a reason",
  wavering: "starting to doubt",
  convinced: "understood it",
  resolved: "sorted",
};

export const BELIEF_PROGRESS: Record<Belief, number> = {
  confident: 0,
  challenged: 1,
  wavering: 2,
  convinced: 3,
  resolved: 3,
};
