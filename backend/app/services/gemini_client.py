"""Google Gemini client — chat via OpenAI-compat SDK, embeddings + transcription via native REST."""
import json
import httpx
import sys
from openai import AsyncOpenAI
from app.core.config import settings

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"

_EMBED_MODEL_CANDIDATES = [
    "gemini-embedding-001",
    "text-embedding-005",
    "text-embedding-004",
]
_resolved_embed_model: str | None = None


def _get_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.GEMINI_API_KEY,
        base_url=settings.GEMINI_BASE_URL,
    )


async def chat_completion(
    messages: list[dict],
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
    stream: bool = False,
):
    client = _get_client()
    response = await client.chat.completions.create(
        model=model or settings.GEMINI_CHAT_MODEL,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=stream,
    )
    return response


async def _find_working_embed_model() -> str:
    global _resolved_embed_model
    if _resolved_embed_model:
        return _resolved_embed_model

    headers = {"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=30) as http:
        for model_name in _EMBED_MODEL_CANDIDATES:
            url = f"{GEMINI_API_BASE}/models/{model_name}:batchEmbedContents"
            payload = {"requests": [{"model": f"models/{model_name}", "content": {"parts": [{"text": "test"}]}}]}
            try:
                resp = await http.post(url, headers=headers, json=payload)
                if resp.status_code == 200:
                    _resolved_embed_model = model_name
                    print(f"[DocuAI] Using embedding model: {model_name}", file=sys.stderr)
                    return model_name
            except Exception:
                continue

    _resolved_embed_model = _EMBED_MODEL_CANDIDATES[0]
    return _resolved_embed_model


async def get_embeddings(texts: list[str]) -> list[list[float]]:
    global _resolved_embed_model
    headers = {"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"}
    embed_model = await _find_working_embed_model()
    url = f"{GEMINI_API_BASE}/models/{embed_model}:batchEmbedContents"
    requests_payload = [
        {"model": f"models/{embed_model}", "content": {"parts": [{"text": t}]}}
        for t in texts
    ]
    async with httpx.AsyncClient(timeout=60) as http:
        response = await http.post(url, headers=headers, json={"requests": requests_payload})
        if response.status_code != 200:
            _resolved_embed_model = None
            print(f"[DocuAI] Embedding error: {response.text[:300]}", file=sys.stderr)
            response.raise_for_status()
        return [item["values"] for item in response.json()["embeddings"]]


async def transcribe_with_gemini(
    file_bytes: bytes,
    filename: str,
    media_type: str,
) -> dict:
    mime_map = {
        "mp3": "audio/mpeg", "wav": "audio/wav", "m4a": "audio/mp4",
        "ogg": "audio/ogg", "webm": "audio/webm",
        "mp4": "video/mp4", "mov": "video/quicktime",
    }
    ext = filename.rsplit(".", 1)[-1].lower()
    mime_type = mime_map.get(ext, "audio/mpeg")
    api_key = settings.GEMINI_API_KEY

    print(f"[DocuAI] Uploading {filename} ({len(file_bytes)} bytes, {mime_type})", file=sys.stderr)

    # Step 1: Upload file using raw protocol (most reliable)
    upload_url = "https://generativelanguage.googleapis.com/upload/v1beta/files"
    async with httpx.AsyncClient(timeout=300) as http:
        upload_resp = await http.post(
            upload_url,
            headers={
                "x-goog-api-key": api_key,
                "X-Goog-Upload-Protocol": "raw",
                "X-Goog-Upload-Header-Content-Type": mime_type,
                "Content-Type": mime_type,
            },
            content=file_bytes,
        )
        print(f"[DocuAI] Upload status: {upload_resp.status_code}", file=sys.stderr)
        if upload_resp.status_code not in (200, 201):
            print(f"[DocuAI] Upload error: {upload_resp.text[:500]}", file=sys.stderr)
            upload_resp.raise_for_status()

        file_uri = upload_resp.json()["file"]["uri"]
        file_name_api = upload_resp.json()["file"]["name"]
        print(f"[DocuAI] File URI: {file_uri}", file=sys.stderr)

    # Step 2: Wait for file to be ACTIVE (required before generateContent)
    async with httpx.AsyncClient(timeout=60) as http:
        for _ in range(10):
            state_resp = await http.get(
                f"https://generativelanguage.googleapis.com/v1beta/{file_name_api}",
                headers={"x-goog-api-key": api_key},
            )
            state = state_resp.json().get("state", "UNKNOWN")
            print(f"[DocuAI] File state: {state}", file=sys.stderr)
            if state == "ACTIVE":
                break
            elif state == "FAILED":
                raise ValueError(f"File processing failed: {state_resp.json()}")
            import asyncio
            await asyncio.sleep(3)

    # Step 3: Generate transcript
    prompt = (
        "Transcribe this media file completely. "
        "Return ONLY valid JSON with keys: "
        '"transcript" (string), "timestamps" (array of {start_seconds, end_seconds, text, topic}), '
        '"duration_seconds" (float). No markdown fences.'
    )

    payload = {
        "contents": [{
            "parts": [
                {"file_data": {"mime_type": mime_type, "file_uri": file_uri}},
                {"text": prompt},
            ]
        }],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 8192},
    }

    generate_url = f"{GEMINI_API_BASE}/models/gemini-2.5-flash:generateContent"
    async with httpx.AsyncClient(timeout=300) as http:
        gen_resp = await http.post(
            generate_url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
        )
        print(f"[DocuAI] Generate status: {gen_resp.status_code}", file=sys.stderr)
        if gen_resp.status_code != 200:
            print(f"[DocuAI] Generate error: {gen_resp.text[:1000]}", file=sys.stderr)
            gen_resp.raise_for_status()

        raw = gen_resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"transcript": raw, "timestamps": [], "duration_seconds": 0.0}