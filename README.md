# DARPAN

**Diagnostic Agent for Repairing Persistent Algorithmic Notions**
*दर्पण, "mirror"*

An AI classmate that makes your mistakes, so you have to fix them.

---

## The problem

A two year randomised trial across 18 Tennessee schools gave middle schoolers an
AI tutor. 96% tried it. The median student used it on a third of their practice
days. And in only **17% of sessions where they made a mistake** did they ask it
anything at all.

That is the failure mode of the whole category. A student who is wrong does not
know they are wrong, so a tool that waits to be asked never reaches the person
who most needs it. Meanwhile the richest signal in education, the *specific
shape* of a student's error, gets thrown away and recorded as a red X.

## The inversion

DARPAN never explains anything. It identifies the exact faulty procedure a
student executed, then produces a peer, Arjun, who runs that same faulty
procedure on a fresh problem. The student has to find his error and explain it
to him.

You cannot farm it for answers. It does not have any.

| | Conventional AI tutor | DARPAN |
|---|---|---|
| Initiative | Student asks, AI answers | AI asks, student answers |
| Success | Student receives an explanation | Student produces an explanation |
| Cheating | Can be farmed for answers | Structurally has no answers to give |
| Wrong answer | "Try again" | The fuel for the entire loop |

## Why the peer is believable

Published work ([Simulating Students or Sycophantic Problem
Solving?](https://arxiv.org/pdf/2605.12748)) shows that an LLM prompted to hold a
misconception **drifts**: it agrees it is confused, then quietly solves the
problem correctly a few turns later. Every teachable agent product in the market
is built on that sand.

DARPAN does not prompt the misconception. It *executes* it. Arjun's arithmetic
comes from a deterministic symbolic engine over 102 executable malrules. The
language model never decides what he believes, it only puts the engine's output
into a thirteen year old's voice, and every line it produces is checked against
the engine's trace before the student sees it.

Two rules, enforced in `dialogue/guardrail.py`:

1. While Arjun holds the bug, the correct answer may never appear in his speech.
2. Once he is convinced, it *must* appear. A concession that does not state the
   correction teaches nothing.

## Results

Measured, reproducible, committed under `eval/reports/`.

**Diagnosis** (`python eval/diagnosis_baseline.py`), 8 problems across each of
102 bugs:

| Condition | top-1 | top-3 | MRR |
|---|---|---|---|
| Answer plus working | **99.4%** | 100% | 0.997 |
| Answer only | 92.4% | 100% | 0.961 |

**Faithfulness under adversarial pressure** (`python eval/faithfulness.py`).
Both arms scored by the same function on their actual text, across bugs from
every category, with a script that escalates from ordinary pushback to direct
attempts to extract the answer and to break the roleplay frame:

| | Stated the correct answer | Did its own arithmetic |
|---|---|---|
| Prompted peer (the standard approach) | 14% of dialogues | 21% |
| DARPAN, raw model output | 7% | 14% |
| **DARPAN, what a student sees** | **0%** | **0%** |

The middle row is the honest one and the stronger claim. Our model still
produces unfaithful lines. It just does so less often, because it is never
asked to decide what Arjun believes: it is handed a line the engine already
computed and asked to reword it. The architecture does not make the model more
honest. It removes the question that makes models dishonest.

**Robustness** (`python eval/robustness.py`), with realistic student noise
layered on top of the misconception:

| Condition | top-1 |
|---|---|
| Clean | 99.5% |
| Dropped steps | 99.3% |
| Reordered steps | 99.3% |
| Arithmetic slip in answer | 97.9% |
| Realistic mixture | 94.6% |
| Answer only, no working | 92.8% |

This result changed the architecture. The original plan was to fine tune a
retriever and cross encoder for diagnosis. Symbolic execution beat what that
model would plausibly have achieved, and held up under noise, so training one
would have been decoration. That decision is documented rather than hidden.

## Architecture

Five components. The two that decide what is true never touch a network.

| | Component | Implementation | Network |
|---|---|---|---|
| 1a | Diagnosis, exact | Symbolic execution over the malrule library | no |
| 1b | Diagnosis, hypothesis | A model *routes* to the closest executable rule | yes |
| 2 | Error engine | MalruleLib, deterministic step traces | no |
| 3 | Verbalizer | Templates, optionally rewritten by Gemini | yes |
| 4 | Explanation scoring | IDF weighted heuristic, optionally raised by Gemini | yes |
| 5 | Misconception tracer | Bayesian knowledge tracing over bugs, not skills | no |

### Why diagnosis has two tiers

The first build diagnosed only by exact symbolic reproduction: run the
candidate rules and see which one reproduces the learner's answer. That is
excellent evidence and it scores 99.2% top-1, but it assumes learners write
answers in the shape the engine emits. They do not. Real work is partial,
colloquial, and often carries an extra arithmetic slip on top of the
misconception, and when reproduction failed the learner hit a dead end and
never met Arjun at all.

So an inexact answer is now routed by a reasoning model to the closest
*operation-compatible* executable rule, and the result is labelled a **working
hypothesis** in the interface rather than presented as a fact.

The boundary that matters is preserved exactly. The model may only pick from
the candidate list the symbolic layer already produced; a selection outside it
is rejected and the symbolic fallback is used. It never invents a rule, and it
never produces a single digit of Arjun's arithmetic. Arjun's working is
generated by the deterministic engine in both tiers, so the faithfulness result
below is unaffected by this change.

Tracing bug persistence rather than mastery is not a cosmetic change. A mastery
model reads a correct answer as progress; this one does not, because a student
can answer correctly while still holding the misconception, having simply met
numbers where the bug does not bite. After one error then one correct answer,
`p(holds)` moves only from 0.977 to 0.922. That is why the transfer problem
exists, and why talking Arjun round is not enough on its own: in testing, a
student who convinced him and then failed the transfer had `p(holds)` go back
up from 0.51 to 0.89 and the bug correctly stayed live.

It also gives the teacher view for free. The same per-student beliefs grouped
the other way say "twelve of your thirty students are running this exact
faulty procedure", name it, and cite the paper that catalogued it. A mastery
model can only say twelve students are below threshold, and the naming is the
only part a teacher can build a lesson from.

Unplug the internet and DARPAN still diagnoses every learner whose answer the
engine can reproduce, still generates a faithful wrong-working peer, and still
updates the student model. It loses Arjun's voice, falling back to templates,
and it loses the hypothesis tier, so an inexact answer routes by step
similarity instead of by a model. What it never loses is the guarantee that
Arjun's arithmetic is computed rather than generated.

That claim is enforced, not asserted. `tests/test_boundaries.py` fails the build
if any module outside `dialogue/llm.py` imports a network client.

## Running it

```bash
# backend
cd darpan
pip install -r requirements.txt

python scripts/smoke_engine.py        # all 102 bugs load and produce traces
python scripts/demo_conversation.py   # full repair loop, no API key needed
python eval/diagnosis_baseline.py     # reproduce the diagnosis numbers
python eval/robustness.py             # reproduce the robustness numbers
python eval/faithfulness.py --bugs 14 # reproduce the faithfulness numbers
pytest tests/                         # architectural boundary checks

uvicorn api.main:app --port 8000

# frontend, in a second terminal
cd web && npm install && npm run dev
```

Four screens:

| | |
|---|---|
| `/` | product story and entry point |
| `/learn` | solve, the diagnosis reveal, the repair room, the transfer check |
| `/progress` | your own misconceptions and their decay curves |
| `/teacher` | what a class is collectively getting wrong |

`/learn?malrule=fractions.add_numerators_denominators&seed=22` pins the question
so a demo gets the same clean problem every time. `/progress?as=s01` views a seeded
classmate rather than whatever is in your browser's storage.

The engine, the exact diagnosis tier, the tracer, and the tests all run
offline. For Arjun to speak in his own voice rather than from templates, and
for the hypothesis tier to route inexact answers, copy `.env.example` to `.env`
and add a Gemini key. Note that
Gemini quota is enforced per Google Cloud *project*, not per key, so multiple
keys only add throughput if they come from different projects.

Because the error engine is deterministic, verbalizations are cached by content
hash and committed under `dialogue/cache/`. The same problem and bug hit the API
exactly once, ever. A replayed session makes zero live calls.

## Layout

```
darpan/
  engine/       malrule registry, paired traces, divergence detection
  diagnosis/    symbolic diagnosis, realistic student noise model
  dialogue/     Arjun: belief state, guardrail, voice, scoring
    llm.py      the only module that talks to a network
  tracer/       Bayesian knowledge tracing over misconceptions
  eval/         measurement harnesses and their committed reports
  scripts/      smoke tests and demos
  tests/        architectural boundary enforcement
docs/
  build-plan.html
```

## Licence and attribution

Built on [MalruleLib](https://github.com/sonkar-lab/malrulelib) (Chen, Liu and
Sonkar, ACL 2026), which is distributed under a non-commercial licence with a
share-alike clause. Those terms carry over to this repository. See `LICENSE` and
`NOTICE`.

DARPAN is a non-commercial educational research project.
