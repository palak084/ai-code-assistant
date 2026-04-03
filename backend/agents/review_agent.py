from utils.llm import call_llm_with_retry


def review_agent(code, context=""):
    prompt = f"""{context}Optimize and clean up this Python code. Improve readability, performance, and best practices. Return only the final optimized code.

Code:
{code}"""
    return call_llm_with_retry(prompt)
