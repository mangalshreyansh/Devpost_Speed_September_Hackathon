"""
The full loop with the model enabled. Every line Arjun speaks is checked
against the engine's trace before it is shown.
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import trace as T
from dialogue import Belief, PeerState, Verbalizer, update, resolve, guardrail
from dialogue.score import Scorer

MALRULE = sys.argv[1] if len(sys.argv) > 1 else "fractions.add_numerators_denominators"
t = T.build_usable(MALRULE, seed=4242)
state = PeerState(malrule_id=MALRULE)
v = Verbalizer(use_model=True)
scorer = Scorer(use_model=True)

print("=" * 76)
print(f"PROBLEM  {t.problem_text}")
print(f"TRUTH    correct={t.correct_answer}   arjun will claim={t.malrule_answer}")
print(f"BUG      {t.malrule_name}  (diverges at step {t.divergence_index})")
print("=" * 76)

t0 = time.time()
u = v.present(t, state)
print(f"\n  ARJUN  {u.text}\n         [{u.source}]\n")

script = [
    "thats wrong",
    "no it just is",
    "step 3 is wrong",
    "you cant just add the bottom numbers together",
    "you need a common denominator first because the denominator says how big each piece is",
]

leaks = 0
for msg in script:
    print(f"  RIYA   {msg}")
    j = scorer.score(msg, t)
    before = state.belief
    state = update(state, j)
    u = v.concede(t, state) if state.is_repaired else v.defend(t, state, j.located_step)
    if state.belief.still_buggy:
        if guardrail.check(u.text, t.malrule_steps, t.problem_text,
                           t.malrule_answer, correct_answer=t.correct_answer).leaked:
            leaks += 1
    print(f"  ARJUN  {u.text}")
    print(f"         [{u.source}] depth={j.depth} {before.value}->{state.belief.value}\n")
    if state.is_repaired: break

resolve(state)
print("=" * 76)
print(f"  belief={state.belief.value}  turns={state.turn}  leaks={leaks}")
print(f"  guardrail rejections: {len(v.violations)}")
for x in v.violations: print(f"     {x}")
print(f"  llm: {v.llm.stats}")
print(f"  elapsed {time.time()-t0:.1f}s")
print("PASS" if leaks == 0 and state.is_repaired else "FAIL")
