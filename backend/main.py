"""Optional FastAPI backend wrapper for running the Guess Case Study locally.

Run with:
    pip install -r backend/requirements.txt
    uvicorn backend.main:app --reload --port 8000

Uses the exact same `trace_runner.py` functions that power the integrated
Express + Python server (`server.ts`).
"""

from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.trace_runner import (
    compute_feedback,
    count_remaining_candidates,
    generate_random_secret,
    run_comparison,
    run_single_trace,
)

app = FastAPI(title="GUESS: Inside the Algorithm API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class HistoryEntry(BaseModel):
    guess: List[str]
    black: int
    white: int


class TraceRequest(BaseModel):
    algorithm: str = "backtracking"
    numColors: int = 6
    numPegs: int = 4
    allowDuplicates: bool = True
    colorOrder: Optional[List[str]] = None
    history: List[HistoryEntry] = []
    maxEvents: int = 1000
    recordEvents: bool = True


class CompareRequest(BaseModel):
    numColors: int = 6
    numPegs: int = 4
    allowDuplicates: bool = True
    colorOrder: Optional[List[str]] = None
    secret: Optional[List[str]] = None
    initialGuess: Optional[List[str]] = None


class FeedbackRequest(BaseModel):
    numColors: int = 6
    numPegs: int = 4
    allowDuplicates: bool = True
    secret: List[str]
    guess: List[str]


class RemainingRequest(BaseModel):
    numColors: int = 6
    numPegs: int = 4
    allowDuplicates: bool = True
    history: List[HistoryEntry] = []
    maxSamples: int = 8


class ConfigRequest(BaseModel):
    numColors: int = 6
    numPegs: int = 4
    allowDuplicates: bool = True


def _handle(fn, payload: Dict[str, Any]):
    try:
        return {"ok": True, "data": fn(payload)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/health")
def health():
    return {"ok": True, "service": "guess-algorithm-visualizer"}


@app.post("/api/trace")
def api_trace(req: TraceRequest):
    return _handle(run_single_trace, req.model_dump())


@app.post("/api/compare")
def api_compare(req: CompareRequest):
    return _handle(run_comparison, req.model_dump())


@app.post("/api/feedback")
def api_feedback(req: FeedbackRequest):
    return _handle(compute_feedback, req.model_dump())


@app.post("/api/remaining")
def api_remaining(req: RemainingRequest):
    return _handle(count_remaining_candidates, req.model_dump())


@app.post("/api/random-secret")
def api_random_secret(req: ConfigRequest):
    return _handle(generate_random_secret, req.model_dump())
