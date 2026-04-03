import requests
import time


def call_llm(prompt, timeout=300):
    """Call Ollama LLM API."""
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "llama3:instruct", "prompt": prompt, "stream": False},
        timeout=timeout,
    )
    return response.json().get("response", "")


def call_llm_with_retry(prompt, max_retries=2, timeout=300):
    """Call LLM with retry logic and response validation."""
    for attempt in range(max_retries + 1):
        try:
            result = call_llm(prompt, timeout=timeout)

            # Validate response quality
            if result and len(result.strip()) > 20:
                return result

            # Response too short / empty — retry
            if attempt < max_retries:
                print(f"[Retry {attempt + 1}] LLM returned weak response, retrying...")
                time.sleep(1)
                continue
            else:
                return result or "[No response from model]"

        except requests.exceptions.Timeout:
            if attempt < max_retries:
                print(f"[Retry {attempt + 1}] LLM timed out, retrying...")
                time.sleep(1)
                continue
            return "[Error: Model timed out after retries]"

        except requests.exceptions.ConnectionError:
            if attempt < max_retries:
                print(f"[Retry {attempt + 1}] Cannot connect to Ollama, retrying...")
                time.sleep(2)
                continue
            return "[Error: Cannot connect to Ollama. Is it running?]"

        except Exception as e:
            if attempt < max_retries:
                print(f"[Retry {attempt + 1}] Unexpected error: {e}, retrying...")
                time.sleep(1)
                continue
            return f"[Error: {str(e)}]"

    return "[Error: Failed after all retries]"
