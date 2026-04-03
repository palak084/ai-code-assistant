from utils.llm import call_llm_with_retry


def research_agent(query, context=""):
    prompt = f"""{context}Explain the requirements and approach for the following task. Be clear and concise.

Task: {query}"""
    return call_llm_with_retry(prompt)
