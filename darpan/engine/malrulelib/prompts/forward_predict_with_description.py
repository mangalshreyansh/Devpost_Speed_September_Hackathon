#!/usr/bin/env python3
"""
Forward MRA Prompt - Predict Student Answer Given Malrule Description

This prompt gives the AI a description of a mathematical misconception
and asks it to predict what a student with that misconception would answer.
"""

from typing import List, Dict


SYSTEM_PROMPT = """You are simulating a student who has a specific mathematical misconception.
Apply the described misconception consistently to solve the problem.
Provide your answer in JSON format: {"Response": "<your answer>"}"""


def build_conversation(
    problem: str,
    malrule_description: str,
    **kwargs  # Accept extra kwargs for flexibility
) -> List[Dict[str, str]]:
    """
    Build a conversation asking AI to apply a malrule description to a problem.

    Args:
        problem: The math problem to solve
        malrule_description: Description of the misconception to apply

    Returns:
        Conversation list for LLM inference
    """
    user_content = f"""A student has the following misconception:

{malrule_description}

Apply this misconception to solve the following problem:

{problem}

What would this student answer? Provide the answer in JSON format:
{{"Response": "<student's answer>"}}"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content}
    ]
