from utils.llm import call_llm_with_retry


def code_agent(research, context=""):
    prompt = f"""{context}Based on the following research, write clean Python code. Only output the code.

Research:
{research}"""
    return call_llm_with_retry(prompt)
