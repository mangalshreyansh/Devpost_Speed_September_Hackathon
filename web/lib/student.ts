/*
  A stable identity for one learner, held in the browser.

  Deliberately not an account. The product's value depends on continuity of a
  misconception profile across sessions, and none of that needs a name, an
  email, or a password. Asking a 13-year-old to sign up before they can be told
  what they got wrong would lose most of them at the first screen, and it would
  mean holding children's personal data to solve a problem that a random string
  in localStorage already solves.

  If this ever needs to become a real account, the id is the only thing that
  has to be migrated.
*/

const KEY = "darpan.student";

export function studentId(): string {
  if (typeof window === "undefined") return "anon";

  try {
    const existing = window.localStorage.getItem(KEY);
    if (existing) return existing;

    const fresh = `u_${Math.random().toString(36).slice(2, 10)}${Date.now().toString(36).slice(-4)}`;
    window.localStorage.setItem(KEY, fresh);
    return fresh;
  } catch {
    // Private windows, cleared site data, or a browser set to block storage.
    // A per-visit identity is a worse experience than a persistent one, but it
    // is a working one, and it is better than a crash on the first screen.
    return "anon";
  }
}

export function resetStudent(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* nothing to clear */
  }
}
