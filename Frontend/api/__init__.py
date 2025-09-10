# frontend/api/__init__.py
"""
API client package for GoToBots frontend.

This package provides a simple HTTP client for communicating with the 
FastAPI backend and utilities for working with OpenAPI specifications.
"""

from .client import APIClient

__all__ = ["APIClient"]