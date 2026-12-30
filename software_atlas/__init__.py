"""Local, deterministic comparisons of user-supplied alternatives."""

from .model import evaluate
from .mapping import MappingPlan

__all__ = ["MappingPlan", "evaluate"]
