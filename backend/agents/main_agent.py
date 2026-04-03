import time
from agents.research_agent import research_agent
from agents.code_agent import code_agent
from agents.debug_agent import debug_agent
from agents.review_agent import review_agent


def _build_context(history, max_exchanges=3):
    """Build a context string from recent conversation history."""
    if not history:
        return ""

    context_parts = []
    # Take the last N exchanges
    recent = history[-(max_exchanges * 2):]

    for msg in recent:
        if msg.get("role") == "user":
            context_parts.append(f"User: {msg['content']}")
        elif msg.get("role") == "assistant":
            data = msg.get("data", {})
            # Summarize: just include the final code to save tokens
            final = data.get("final_code", "")
            if final:
                # Truncate to avoid blowing up context
                summary = final[:500]
                context_parts.append(f"Assistant (code): {summary}")

    if not context_parts:
        return ""

    return "Previous conversation:\n" + "\n".join(context_parts) + "\n---\n\n"


def main_agent(task, history=None):
    """Run all 4 agents sequentially and return results."""
    context = _build_context(history)
    results = {}

    # 1. Research
    try:
        results["research"] = research_agent(task, context)
    except Exception as e:
        results["research"] = f"[Research Agent failed: {e}]"

    # 2. Code — uses research output
    try:
        results["code"] = code_agent(results["research"], context)
    except Exception as e:
        results["code"] = f"[Code Agent failed: {e}]"

    # 3. Debug — uses code output
    try:
        debug_output = debug_agent(results["code"], context)
    except Exception as e:
        debug_output = results["code"]  # fallback: pass code through

    # 4. Review — uses debugged code
    try:
        results["final_code"] = review_agent(debug_output, context)
    except Exception as e:
        results["final_code"] = debug_output  # fallback: use debug output

    return results


def main_agent_stream(task, history=None):
    """Generator that yields results after each agent completes."""
    context = _build_context(history)

    agents = [
        ("research", "Research Agent", lambda: research_agent(task, context)),
        ("code", "Code Agent", None),      # depends on research
        ("debug", "Debug Agent", None),     # depends on code
        ("final_code", "Review Agent", None),  # depends on debug
    ]

    results = {}
    last_output = ""

    for key, name, _ in agents:
        start = time.time()
        try:
            if key == "research":
                result = research_agent(task, context)
            elif key == "code":
                result = code_agent(results.get("research", task), context)
            elif key == "debug":
                result = debug_agent(results.get("code", ""), context)
            elif key == "final_code":
                result = review_agent(results.get("debug", results.get("code", "")), context)
            else:
                result = ""

            results[key] = result
            elapsed = round(time.time() - start, 1)

            yield {
                "agent": key,
                "name": name,
                "status": "done",
                "result": result,
                "time": elapsed,
            }

        except Exception as e:
            elapsed = round(time.time() - start, 1)
            fallback = last_output or f"[{name} failed: {e}]"
            results[key] = fallback

            yield {
                "agent": key,
                "name": name,
                "status": "error",
                "result": fallback,
                "time": elapsed,
                "error": str(e),
            }

        last_output = results[key]

    # Also store debug separately for the pipeline
    if "debug" not in results:
        results["debug"] = results.get("code", "")
