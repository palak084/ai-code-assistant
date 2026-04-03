from utils.llm import call_llm_with_retry


def debug_agent(code, context=""):
    prompt = f"""{context}Review this Python code for bugs, edge cases, and errors. Fix any issues found and return the corrected code with brief explanations.

Code:
{code}"""
    return call_llm_with_retry(prompt)
