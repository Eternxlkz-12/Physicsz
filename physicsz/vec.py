"""Tiny list-based vector helpers.

Nothing fancy here on purpose. The integrators only need to add and scale
lists of numbers, so we skip NumPy and keep the whole project dependency-light.
"""

from math import sqrt


def add(a, b):
    if len(a) != len(b):
        raise ValueError(f"vector size mismatch: {len(a)} vs {len(b)}")
    return [x + y for x, y in zip(a, b)]


def subtract(a, b):
    if len(a) != len(b):
        raise ValueError(f"vector size mismatch: {len(a)} vs {len(b)}")
    return [x - y for x, y in zip(a, b)]


def scale(v, k):
    return [k * x for x in v]


def dot(a, b):
    if len(a) != len(b):
        raise ValueError(f"vector size mismatch: {len(a)} vs {len(b)}")
    return sum(x * y for x, y in zip(a, b))


def magnitude(v):
    return sqrt(sum(x * x for x in v))
