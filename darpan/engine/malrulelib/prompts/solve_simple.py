#!/usr/bin/env python3
"""
Simple Math Problem Solver Prompt

This prompt asks the AI to solve a math problem correctly and return
the answer in JSON format.
"""

from typing import List, Dict


SYSTEM_PROMPT = """You are a math problem solver. Solve problems correctly and provide your final answer in JSON format: {"Response": "<your answer>"}"""


def build_conversation(
    problem: str,
    **kwargs  # Accept extra kwargs for flexibility
) -> List[Dict[str, str]]:
    """
    Build a conversation asking AI to solve a math problem.

    Args:
        problem: The math problem to solve

    Returns:
        Conversation list for LLM inference
    """
    user_content = f"""Solve this math problem:

{problem}

Provide your final answer in JSON format:
{{"Response": "<your answer>"}}"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content}
    ]
