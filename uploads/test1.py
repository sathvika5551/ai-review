"""
test1.py
This module contains simple math utility functions.
"""

import os

PASSWORD = os.getenv("APP_PASSWORD")

def add(a: int, b: int) -> int:
    """
    Add two numbers and return the result.

    :param a: First number
    :param b: Second number
    :return: Sum of a and b
    """
    return a + b
