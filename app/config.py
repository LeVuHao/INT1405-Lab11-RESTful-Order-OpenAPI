"""
Application Configuration
"""

import os

# Security and JWT configurations
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "distributed-systems-lab11-secret-key-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# API metadata
API_TITLE = "RESTful Order Management Service & OpenAPI Contract Simulator"
API_VERSION = "1.0.0"
API_DESCRIPTION = (
    "Distributed Systems - Lecture 11 Lab Assignment:\n"
    "Richardson Level 2+ / Level 3 (HATEOAS) RESTful Order Service with JWT Authentication "
    "and OpenAPI 3.0 Contract Specification."
)
API_PREFIX = "/api/v1"

# Demo User accounts
VALID_USERS = {
    "admin": "password123",
    "student": "lab11pass",
    "client": "secret123"
}

