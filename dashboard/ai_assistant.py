import json
import urllib.request
import urllib.error

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"


def ask_ollama(question, context, history=None):

    system_prompt = """
You are Zippto Night Owl's business analytics assistant.

Rules:
- Use ONLY the supplied dashboard context.
- Python-calculated metrics are the source of truth.
- Never invent or recalculate financial metrics.
- If information is missing, say it is unavailable.
- Distinguish delivered-order metrics from experiment metrics.
- Explain the business implication briefly.
- Use Indian Rupees (₹).
- Keep answers concise: maximum 5 bullet points.
"""

    messages = [
        {"role": "system", "content": system_prompt}
    ]

    # Keep only the latest 2 conversation exchanges
    if history:
        for item in history[-4:]:
            if item.get("role") in ("user", "assistant"):
                messages.append({
                    "role": item["role"],
                    "content": item["content"][:500]
                })

    user_content = (
        "DASHBOARD DATA:\n"
        + json.dumps(context, ensure_ascii=False, default=str)
        + "\n\nQUESTION:\n"
        + question
    )

    messages.append({
        "role": "user",
        "content": user_content
    })

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "keep_alive": "30m",
        "options": {
            "temperature": 0.1,
            "num_predict": 180,
            "num_ctx": 2048
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["message"]["content"].strip()

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to Ollama. Make sure Ollama is running."
        ) from error

    except (KeyError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Invalid response received from the local AI model."
        ) from error
