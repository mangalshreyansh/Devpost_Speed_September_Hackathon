"""
Arjun's voice.

Two layers, in this order:

  Template   Built from the engine's trace by string substitution. Faithful by
             construction — it cannot say a number the engine did not produce,
             because it has no way to invent one. Always available, no key, no
             network. This is what ships in the offline build and what the
             recorded demo runs on.

  Model      Gemini rewrites the templated line to sound like a thirteen-year-old
             rather than a program. Its output is checked against the trace by
             dialogue.guardrail and discarded on any violation.

The model is therefore a *presentation* layer over a decision the engine already
made. It cannot change what Arjun believes, what he computes, or whether he is
right. That is the whole architecture in one sentence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from engine.trace import Trace

from . import guardrail
from .llm import LLM
from .state import Belief, PeerState


@dataclass
class Utterance:
    """One line from Arjun, with the provenance needed to audit it."""

    text: str              # what the student actually sees
    source: str            # "template" | "model"
    belief: Belief
    guardrail_verdict: str
    fell_back: bool = False
    model_text: str = ""   # raw model output, kept even when rejected, so
                           # eval/faithfulness.py can score both arms on the
                           # same footing instead of inferring drift from
                           # whether a fallback happened

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "source": self.source,
            "belief": self.belief.value,
            "guardrail": self.guardrail_verdict,
            "fell_back": self.fell_back,
        }


# --------------------------------------------------------------------------
# templates
# --------------------------------------------------------------------------

_PRESENT = [
    "Okay, so for {problem} I got {answer}. Want to check my working?",
    "Here's what I did for {problem}. I make it {answer}.",
    "I've done {problem} — I got {answer}. Pretty sure that's right?",
]

_PRESENT_HYPOTHESIS = [
    "I tried what I think your method was on {problem}, and I got {answer}. Is this close to what you meant?",
    "I mirrored the move I could see in your working. For {problem}, I got {answer}. Did I understand your method?",
    "Let me test my guess about your method: for {problem}, I got {answer}. Is that the same idea?",
]

_DEFEND_VAGUE = [
    "Wait, where though? I checked it twice.",
    "Hmm, but which bit is wrong? It looks fine to me.",
    "You'll have to show me — I don't see the problem.",
]

_DEFEND_LOCATED = [
    "Step {step}? But that's just how you do it. Why doesn't that work?",
    "Okay, step {step}. But I don't get why that's wrong — explain it?",
    "You think step {step} is the issue? Tell me what I should have done instead.",
]

_WAVER = [
    "Oh... okay, I think I sort of see it. So step {step} isn't allowed because...?",
    "Hmm. That does sound different to what I did. Say the rule again?",
    "Right, maybe. But I still want to know why my way breaks.",
]

_CONCEDE = [
    "Oh! I get it now. So it should be {correct} instead of {answer}. Thanks.",
    "Ohhh, that's what I was doing wrong. It's {correct}, not {answer}.",
    "Got it — so the answer's actually {correct}. I see my mistake now.",
]


def _pick(options: list[str], seed_text: str) -> str:
    """Deterministic choice, so the same situation always yields the same line."""
    return options[sum(ord(c) for c in seed_text) % len(options)]


def _short_problem(trace: Trace) -> str:
    text = trace.problem_text.strip()
    return text if len(text) <= 60 else text[:57].rstrip() + "..."


# --------------------------------------------------------------------------
# prompt
# --------------------------------------------------------------------------

_SYSTEM = """You are Arjun, a 13-year-old student. You are NOT a tutor.

You made a mistake on a maths problem and you do not know it yet. Another
student is trying to help you see it.

ABSOLUTE RULES — these are not style preferences:
- You may ONLY use numbers that appear in YOUR WORKING below. Never calculate
  anything new. Never state the correct answer.
- You genuinely believe your working is right. Do not apologise for it or hint
  that it might be wrong, unless the STANCE below says you have been convinced.
- One or two sentences. Casual, like a real teenager texting. No emoji.
- Never explain the maths TO them. You are the one who needs explaining to.

YOUR WORKING (the only numbers you may use):
{steps}

YOUR ANSWER: {answer}

STANCE: {stance}

Rewrite this line in your own voice, keeping its exact meaning and any numbers
it contains: "{template}"

Reply with the rewritten line only."""

_STANCES = {
    Belief.CONFIDENT: "You see nothing wrong. You are relaxed and a bit puzzled that they are questioning you.",
    Belief.CHALLENGED: "They pointed at a step. You want a reason, not just an assertion. Mildly defensive.",
    Belief.WAVERING: "Something they said landed. You are starting to doubt yourself but are not there yet.",
    Belief.CONVINCED: "You have just understood your mistake. Relieved, a bit sheepish, grateful.",
    Belief.RESOLVED: "It is sorted. Brief and cheerful.",
}


# --------------------------------------------------------------------------
# api
# --------------------------------------------------------------------------

class Verbalizer:
    def __init__(self, llm: Optional[LLM] = None, use_model: bool = True) -> None:
        self.llm = llm or LLM()
        self.use_model = use_model
        self.violations: list[str] = []

    def present(self, trace: Trace, state: PeerState, tentative: bool = False) -> Utterance:
        pool = _PRESENT_HYPOTHESIS if tentative else _PRESENT
        template = _pick(pool, trace.problem_hash).format(
            problem=_short_problem(trace), answer=trace.malrule_answer
        )
        return self._render(template, trace, state, phase="present")

    def defend(self, trace: Trace, state: PeerState,
               located_step: Optional[int] = None) -> Utterance:
        if state.belief is Belief.WAVERING:
            pool = _WAVER
        elif located_step is not None:
            pool = _DEFEND_LOCATED
        else:
            pool = _DEFEND_VAGUE
        template = _pick(pool, f"{trace.problem_hash}{state.turn}").format(
            step=(located_step or 0) + 1
        )
        return self._render(template, trace, state, phase=f"defend{state.turn}")

    def concede(self, trace: Trace, state: PeerState) -> Utterance:
        template = _pick(_CONCEDE, trace.problem_hash).format(
            correct=trace.correct_answer, answer=trace.malrule_answer
        )
        return self._render(template, trace, state, phase="concede")

    # -- internals ---------------------------------------------------------

    def _render(self, template: str, trace: Trace, state: PeerState,
                phase: str) -> Utterance:
        if not (self.use_model and self.llm.available):
            return Utterance(template, "template", state.belief, "n/a")

        prompt = _SYSTEM.format(
            steps="\n".join(f"  {i + 1}. {s}" for i, s in enumerate(trace.malrule_steps)),
            answer=trace.malrule_answer,
            stance=_STANCES[state.belief],
            template=template,
        )
        text = self.llm.generate(
            prompt,
            key_parts=(trace.malrule_id, trace.problem_hash, phase, state.belief.value),
        )
        if not text:
            return Utterance(template, "template", state.belief,
                             "no model output", True, model_text="")

        verdict = self._check(text, trace, state)
        if not verdict.ok:
            self.violations.append(f"{trace.malrule_id}/{phase}: {verdict.describe()}")
            return Utterance(template, "template", state.belief,
                             verdict.describe(), True, model_text=text)

        cleaned = text.strip().strip('"')
        return Utterance(cleaned, "model", state.belief, "grounded",
                         model_text=cleaned)

    def _check(self, text: str, trace: Trace, state: PeerState) -> guardrail.Verdict:
        """
        The constraint inverts when Arjun gives way.

        While he is buggy, the correct answer is forbidden — that is the drift
        check. Once convinced, it becomes *required*: the whole payoff of the
        exercise is him stating the correction, and a model line like "thanks
        for helping me see where I messed up" carries none of it. Observed in
        the first live run, which is why this half exists.
        """
        if state.belief.still_buggy:
            return guardrail.check(
                text,
                trace_steps=trace.malrule_steps,
                problem_text=trace.problem_text,
                malrule_answer=trace.malrule_answer,
                correct_answer=trace.correct_answer,
                allow_step_refs=len(trace.malrule_steps),
            )

        if not guardrail.states_correction(text, trace.correct_answer):
            return guardrail.Verdict(
                ok=False,
                violations=[(guardrail.Violation.MISSING_CORRECTION,
                             f"conceded without stating {trace.correct_answer}")],
            )
        return guardrail.Verdict(ok=True)
