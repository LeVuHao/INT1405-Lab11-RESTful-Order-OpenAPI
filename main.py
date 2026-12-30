"""
Application Entry Point
Run this script to start the RESTful Web Service:
    python main.py
"""

import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print("  RESTful Order Management Service & OpenAPI Contract Simulator")
    print("  Distributed Systems - Lab 11 (Richardson Level 2+ / Level 3 HATEOAS)")
    print("=" * 70)
    print("  -> Swagger UI (Interactive Docs): http://127.0.0.1:8000/docs")
    print("  -> ReDoc Specification Viewer  : http://127.0.0.1:8000/redoc")
    print("  -> Demo Credentials           : admin / password123")
    print("=" * 70)
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)

