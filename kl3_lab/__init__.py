"""KL3 morphology experiments. Independent of the KL1/KL2 packet readers."""

from .language import KL3, ROLES, verbs
from .morphology import analyse, paradigm
from .productive import ProductiveKL3

__all__ = ["KL3", "ProductiveKL3", "ROLES", "analyse", "paradigm", "verbs"]
