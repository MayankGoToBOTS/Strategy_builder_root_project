# frontend/utils/__init__.py
"""
Utility functions for GoToBots frontend.

This package provides environment configuration and other utility functions.
"""

from .env import get_api_base_url, get_env_var

__all__ = ["get_api_base_url", "get_env_var"]