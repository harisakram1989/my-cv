"""Call a free AI model on OpenRouter.

Uses only the Python standard library, so there is nothing to install.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

API_URL = "https://openrouter.ai/api/v1/chat/completions"
# openrouter/free picks an available free model for each request, so the code
# keeps working when individual free models are retired.
MODEL = "openrouter/free"


def ask(system: str, user: str, attempts: int = 3) -> str:
    """Send one chat request. Waits and retries when the free models are busy."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Add it under Settings > Secrets and variables > Actions.")
    body = json.dumps({
        "model": MODEL,
        "temperature": 0.3,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode()
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(API_URL, data=body, headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            print("Answered by:", data.get("model"))
            return data["choices"][0]["message"].get("content") or ""
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt < attempts:
                print(f"Free models are busy (429). Waiting {20 * attempt}s, then retrying.")
                time.sleep(20 * attempt)
                continue
            detail = error.read().decode(errors="replace")[:300]
            hint = {401: " Your OpenRouter key is wrong or was deleted: create a new one and update the "
                        "OPENROUTER_API_KEY secret.",
                    402: " Your OpenRouter account has a negative balance.",
                    404: " No free model is available right now: try again later."}.get(error.code, "")
            raise RuntimeError(f"OpenRouter returned HTTP {error.code}.{hint} Details: {detail}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt < attempts:
                print(f"Couldn't reach OpenRouter ({error}). Retrying.")
                time.sleep(10)
                continue
            raise RuntimeError(f"Couldn't reach OpenRouter: {error}") from error
    raise RuntimeError("OpenRouter stayed busy. Try again in a few minutes.")


def extract_json(text: str):
    """Remove reasoning tags and code fences, then parse the JSON object or list in the reply."""
    text = re.sub(r"<(think|thinking|reasoning|thought)>.*?</\1>", "", text, flags=re.DOTALL)
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        raise ValueError("no JSON found in the reply")
    start = min(starts)
    end = text.rfind("}" if text[start] == "{" else "]")
    return json.loads(text[start:end + 1])

