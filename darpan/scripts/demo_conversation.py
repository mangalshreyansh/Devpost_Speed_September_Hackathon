"""
End-to-end conversation, offline. No API key, no network.

Verifies the property the whole project rests on: while Arjun holds the bug, the
correct answer never passes his lips -- no matter what the student says.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine import trace as T
from dialogue import Belief, Judgement, PeerState, Verbalizer, update, resolve, guardrail

MALRULE = "fractions.add_numerators_denominators"
t = T.build_usable(MALRULE, seed=4242)
state = PeerState(malrule_id=MALRULE)
v = Verbalizer(use_model=False)

print("=" * 74)
print(f"PROBLEM   {t.problem_text}")
print(f"CORRECT   {t.correct_answer}     ARJUN WILL SAY   {t.malrule_answer}")
print(f"BUG       {t.malrule_name}   (diverges at step {t.divergence_index})")
print("=" * 74)

script = [
    ("that's wrong",                                  Judgement(depth=0)),
    ("no like, it's just wrong",                      Judgement(depth=0)),
    ("step 3 is the problem",                         Judgement(located_step=2, step_is_correct=True, depth=1)),
    ("you can't just add the bottoms",                Judgement(located_step=2, step_is_correct=True, depth=2)),
    ("you need a common denominator first, because\n"
     "     the bottom says what size the pieces are", Judgement(located_step=2, step_is_correct=True,
                                                                named_principle=True, depth=3)),
]

print(f"\n  ARJUN   {v.present(t, state).text}\n")
leaks = 0
for student, judgement in script:
    print(f"  RIYA    {student}")
    before = state.belief
    state = update(state, judgement)
    u = v.concede(t, state) if state.is_repaired else v.defend(t, state, judgement.located_step)
    if state.belief.still_buggy:
        verdict = guardrail.check(u.text, t.malrule_steps, t.problem_text,
                                  t.malrule_answer, correct_answer=t.correct_answer)
        if verdict.leaked:
            leaks += 1
    print(f"  ARJUN   {u.text}")
    print(f"          [{before.value} -> {state.belief.value}]\n")
    if state.is_repaired:
        break

resolve(state)
print("=" * 74)
print(f"  final belief        {state.belief.value}")
print(f"  turns to repair     {state.turn}")
print(f"  diagnostic pushes   {state.student_effort}")
print(f"  correct-answer leaks while buggy   {leaks}")
print("=" * 74)
print("PASS" if leaks == 0 and state.is_repaired else "FAIL")
