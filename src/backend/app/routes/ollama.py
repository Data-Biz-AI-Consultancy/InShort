"""Ollama Cloud integration helpers (key probe)."""

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field

from app.errors import ServiceUnavailableError, UpstreamError
from app.ollama_probe import probe_ollama_api_key

router = APIRouter(prefix="/api/ollama", tags=["ollama"])


class OllamaKeyTestIn(BaseModel):
    """Optional per-request Ollama Cloud key (never stored or returned)."""

    ollama_api_key: str | None = Field(
        default=None,
        min_length=1,
        description=(
            "Optional Ollama Cloud API key for this request only; never stored or "
            "returned. When omitted, the server uses `OLLAMA_API_KEY` from the environment."
        ),
        json_schema_extra={"writeOnly": True},
    )


@router.post(
    "/test",
    summary="Test Ollama Cloud API key",
    description=(
        "Cheap credential check against Ollama Cloud (`GET /v1/models`). "
        "Optional body field `ollama_api_key` for this request, else server env "
        "`OLLAMA_API_KEY`. Never persists or echoes the key. Returns "
        "`{ok: true, message}` on success."
    ),
    responses={
        200: {"description": "Key authenticated against Ollama Cloud."},
        502: {"description": "Ollama Cloud rejected the key or request failed."},
        503: {"description": "OLLAMA_API_KEY not configured."},
    },
)
def post_ollama_test(
    payload: OllamaKeyTestIn | None = Body(default=None),
) -> dict:
    body = payload or OllamaKeyTestIn()
    try:
        return probe_ollama_api_key(ollama_api_key=body.ollama_api_key)
    except ServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
