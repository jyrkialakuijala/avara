"""Finds avara's rng.py, the only random number generator, from this folder"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rng import Rng  # noqa: E402,F401
