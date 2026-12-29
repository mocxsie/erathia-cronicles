from __future__ import annotations

import httpx


def detect_ollama_models(base_url: str) -> list[str]:
    url = base_url.rstrip("/")
    if url.endswith("/v1"):
        url = url[:-3]
    response = httpx.get(url + "/api/tags", timeout=5)
    response.raise_for_status()
    return [item["name"] for item in response.json().get("models", [])]


def generate_openai_compatible(base_url: str, model: str, prompt: str, api_key: str = "", stream: bool = False) -> str:
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    response = httpx.post(url, headers=headers, json={
        "model": model,
        "messages": [{"role": "system", "content": "Escribe una crónica de fantasía medieval coherente, en español."},
                     {"role": "user", "content": prompt}],
        "stream": False,
    }, timeout=180)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
