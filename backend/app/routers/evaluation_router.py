import json
from fastapi import APIRouter, Depends, Query
from typing import Optional
from pathlib import Path

from backend.app.core.config import settings
from backend.app.core.security import get_current_user
from backend.app.models.user import User
from experiments.benchmark_runner import run_evaluation_suite

router = APIRouter(
    prefix="/evaluation",
    tags=["Research Evaluation & Benchmarks"]
)

RESULTS_JSON = settings.RESULTS_DIR / "benchmark_results.json"

@router.get("/metrics")
def get_evaluation_metrics(current_user: User = Depends(get_current_user)):
    """
    Retrieve stored empirical evaluation results comparing all 4 RAG architectures.
    """
    if not RESULTS_JSON.exists():
        # Automatically trigger benchmark if not already run
        run_evaluation_suite(test_user_role=current_user.role)

    with open(RESULTS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data

@router.post("/run")
def trigger_benchmark(
    role: str = Query("RESEARCHER"),
    current_user: User = Depends(get_current_user)
):
    """
    Execute a live benchmark run and record fresh empirical metrics.
    """
    results = run_evaluation_suite(test_user_role=role)
    return results
