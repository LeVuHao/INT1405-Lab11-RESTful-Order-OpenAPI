"""
Export OpenAPI 3.0 Specification to YAML
Required Technical Feature #5: Export valid OpenAPI 3.0 YAML specification file.
"""

import sys
import yaml
from app.main import app


def export_openapi_yaml(output_path: str = "openapi.yaml"):
    schema = app.openapi()
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(schema, f, sort_keys=False, allow_unicode=True)
    print(f"[OK] OpenAPI 3.0 YAML specification successfully generated at: {output_path}")


if __name__ == "__main__":
    export_openapi_yaml()

