import json
import os
from typing import List
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .pdf_processor import Chunk

NOT_FOUND = "I couldn't find this information in the uploaded documents."
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

SYSTEM_PROMPT = (
    "You are a document-grounded question-answering assistant.\n"
    "Answer the user's question ONLY using the supplied document excerpts.\n"
    "Do not use external knowledge or assumptions.\n"
    "If the supplied excerpts do not contain enough information to answer, "
    "respond exactly: \"I couldn't find this information in the uploaded documents.\".\n"
    "Do not infer missing values, dates, percentages or quantities.\n"
    "Cite every factual claim using the filename and page number of its supporting excerpt.\n"
    "If multiple documents support an answer, cite each relevant source.\n"
    "Never invent citations."
)


def generate_answer(question: str, chunks: List[Chunk], model: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Gemini API key is not configured. Set GEMINI_API_KEY in the backend environment."
        )
    if not chunks:
        return NOT_FOUND

    excerpt_text = "\n\n".join(
        f"[{chunk.filename}, Page {chunk.page_number}]\n{chunk.text}"
        for chunk in chunks
    )
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            f"Document excerpts:\n{excerpt_text}\n\n"
                            f"Question: {question}"
                        )
                    }
                ],
            }
        ],
        "generationConfig": {"temperature": 0},
    }
    request = Request(
        GEMINI_API_URL.format(model=model),
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        try:
            error_message = json.loads(error_body)["error"]["message"]
        except (KeyError, json.JSONDecodeError):
            error_message = error_body or exc.reason
        raise RuntimeError(
            f"Gemini API returned HTTP {exc.code}: {error_message}"
        ) from exc

    candidates = result.get("candidates", [])
    if not candidates:
        raise RuntimeError("Gemini returned no answer candidates.")
    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "\n".join(part["text"] for part in parts if "text" in part).strip()
    if not answer:
        raise RuntimeError("Gemini returned an empty answer.")
    return answer
