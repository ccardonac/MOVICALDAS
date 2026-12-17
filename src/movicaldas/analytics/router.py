"""Adaptador HTTP para indicadores y validación académica."""

from fastapi import APIRouter

from .metrics import evaluate_model, summary

router = APIRouter(prefix="/api/v1/analytics", tags=["Análisis sintético"])


@router.get("/summary")
def read_summary() -> dict[str, object]:
    """Consulta indicadores del histórico generado por el simulador."""
    return summary()


@router.get("/model")
def read_model() -> dict[str, object]:
    """Consulta la evaluación del modelo sobre observaciones sintéticas."""
    return evaluate_model()
