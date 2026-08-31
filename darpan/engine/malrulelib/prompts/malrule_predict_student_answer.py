#!/usr/bin/env python3
"""
Malrule Prediction Prompt - Predict Student Answer

This prompt asks the AI to predict what a student would answer on a new problem,
given one example of their incorrect answer (exhibiting a misconception/malrule).

The AI must infer the student's misconception from seeing only the problem and
their wrong answer, then apply that same misconception to predict the answer
for a new problem.
"""

import json
from typing import List, Dict, Optional


def format_steps(steps_json: str) -> str:
    """
    Parse JSON array of steps and format as numbered list.

    Args:
        steps_json: JSON string containing list of steps

    Returns:
        Formatted string with numbered steps, or original string if parsing fails
    """
    if not steps_json:
        return ""

    try:
        steps = json.loads(steps_json)
        if isinstance(steps, list) and steps:
            # Filter out empty strings first, then number sequentially
            non_empty_steps = [s for s in steps if s and str(s).strip()]
            formatted = [f"{i}. {step}" for i, step in enumerate(non_empty_steps, 1)]
            return "\n".join(formatted)
        return steps_json
    except (json.JSONDecodeError, TypeError):
        # Return original if not valid JSON
        return steps_json


SYSTEM_PROMPT = """You are an expert in identifying and understanding student mathematical misconceptions.

Given an example of a student's incorrect answer to a math problem, your task is to:
1. Identify the systematic error or misconception the student is making
2. Apply that same misconception to predict what the student would answer for a new problem

You may reason through the problem to identify the misconception pattern.
Then provide your final predicted answer in JSON format:
{"Response": "<your predicted answer>"}"""


def build_conversation(
    source_problem: str,
    source_student_answer: str,
    target_problem: str,
    source_steps: str = None,
    **kwargs  # Accept extra kwargs for flexibility
) -> List[Dict[str, str]]:
    """
    Build a conversation asking AI to predict a student's answer.

    The AI sees:
    - A problem the student solved incorrectly
    - The student's wrong answer
    - Optionally, the student's work/steps showing their reasoning

    The AI must predict what the same student would answer for a new problem.

    Args:
        source_problem: The problem the student solved incorrectly
        source_student_answer: The student's incorrect answer (malrule answer)
        target_problem: The new problem to predict the student's answer for
        source_steps: Optional - the student's work/steps showing their reasoning

    Returns:
        Conversation list for LLM inference
    """
    # Build the source section with optional steps
    if source_steps:
        formatted_steps = format_steps(source_steps)
        source_section = f"""Problem: {source_problem}
Student's Answer: {source_student_answer}
Student's Work:
{formatted_steps}"""
    else:
        source_section = f"""Problem: {source_problem}
Student's Answer: {source_student_answer}"""

    user_content = f"""A student solved this problem incorrectly:

{source_section}

Now predict what this same student would answer for:

Problem: {target_problem}

Provide your final predicted answer in JSON format:
{{"Response": "<predicted answer>"}}"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content}
    ]
