"""
A class, and what it is collectively getting wrong.

The teacher feature costs almost nothing to build because it is the same
per-student beliefs the tracer already maintains, grouped the other way. That
is the argument for tracing bugs rather than mastery: "nine of your students
cannot add fractions" is a sentence a mastery model cannot produce, because
mastery says only that nine students are below threshold, not *why*, and the
why is the entire content of a lesson plan.

Also holds the synthetic class used for the demo. Real classroom data does not
exist yet and inventing plausible-looking evidence and presenting it as real
would be worse than useless, so this is clearly labelled as generated and the
generator lives here in the open.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from .bkt import Tracer

# First names only, and ordinary ones. A demo class of Student 1..30 reads as a
# spreadsheet; a teacher recognising the shape of their own register is the
# point of the screen.
NAMES = [
    "Aarav", "Riya", "Kabir", "Ananya", "Vihaan", "Ishita", "Arjun", "Meera",
    "Rohan", "Diya", "Kiran", "Saanvi", "Yash", "Naina", "Dev", "Tara",
    "Aditya", "Zoya", "Nikhil", "Priya", "Rehan", "Anika", "Veer", "Sara",
    "Manav", "Kavya", "Ayaan", "Nisha", "Karan", "Lata",
]


@dataclass
class ClassSummary:
    class_id: str
    students: list[dict]
    clusters: list[dict]

    def to_dict(self) -> dict:
        return {
            "class_id": self.class_id,
            "student_count": len(self.students),
            "students": self.students,
            "clusters": self.clusters,
        }


def summarise(tracer: Tracer, student_ids: list[str],
              names: Optional[dict[str, str]] = None,
              threshold: float = 0.5) -> ClassSummary:
    """Roll per-student beliefs up into what a teacher needs on Monday."""
    names = names or {}
    clusters = []

    for bug_id, entry in tracer.cohort(student_ids, threshold=threshold).items():
        clusters.append({
            "bug_id": bug_id,
            "count": entry["count"],
            "share": round(entry["count"] / max(len(student_ids), 1), 3),
            "mean_p": entry["mean_p"],
            "students": [
                {**s, "name": names.get(s["student_id"], s["student_id"])}
                for s in sorted(entry["students"], key=lambda x: -x["p_holds"])
            ],
        })

    students = []
    for sid in student_ids:
        live = tracer.live_bugs(sid)
        repaired = tracer.repaired_bugs(sid)
        students.append({
            "student_id": sid,
            "name": names.get(sid, sid),
            "live_bugs": [b.to_dict() for b in live],
            "repaired_bugs": [b.to_dict() for b in repaired],
            "live_count": len(live),
            "repaired_count": len(repaired),
        })

    return ClassSummary(class_id="8B", students=students, clusters=clusters)


def seed_demo_class(size: int = 30, seed: int = 20260901) -> tuple[Tracer, list[str], dict[str, str]]:
    """
    Build a synthetic class with a realistic distribution of misconceptions.

    Realistic here means three things that a uniform random draw would miss:

      - Bugs are not equally common. Fraction and place-value errors are
        endemic; scientific-notation ones are not. The weighting reflects that.
      - Most students hold a couple of bugs, not none and not ten.
      - Some bugs cluster hard, because a class is taught together and a
        confusing lesson leaves the same mark on many students at once. That
        clustering is the whole reason a teacher wants this screen.

    Every number here is generated. Nothing in this function should ever be
    presented as evidence about real students.
    """
    from engine import registry

    rng = random.Random(seed)
    specs = registry.specs()

    # Endemic categories, weighted up. Grounded in what the literature reports
    # as the most persistent K-12 errors rather than picked for effect.
    heavy = {"fractions", "decimals", "negative_numbers", "order_of_operations",
             "buggy_subtraction", "buggy_addition", "percentages"}
    pool: list[str] = []
    for spec in specs:
        pool.extend([spec.id] * (5 if spec.category in heavy else 1))

    # Two or three bugs the whole class shares, standing in for a lesson that
    # did not land. These are what the cluster view is meant to surface.
    class_wide = rng.sample([s.id for s in specs if s.category in heavy], 3)

    tracer = Tracer()
    ids = [f"s{i:02d}" for i in range(size)]
    names = {sid: NAMES[i % len(NAMES)] for i, sid in enumerate(ids)}

    for sid in ids:
        bugs = set()
        for bug in class_wide:
            if rng.random() < rng.choice([0.55, 0.30, 0.20]):
                bugs.add(bug)
        for _ in range(rng.choice([0, 1, 1, 2, 2, 3])):
            bugs.add(rng.choice(pool))

        for bug in bugs:
            # Between one and four encounters, mostly errors, with the
            # occasional correct answer that does not clear the bug.
            for _ in range(rng.randint(1, 4)):
                tracer.observe(sid, bug, made_error=rng.random() < 0.78)
            # A third of students have worked through a repair session.
            if rng.random() < 0.33:
                tracer.observe(sid, bug, made_error=False, repaired=True,
                               note="repair session")
                if rng.random() < 0.6:
                    tracer.observe(sid, bug, made_error=False, note="transfer passed")

    return tracer, ids, names
