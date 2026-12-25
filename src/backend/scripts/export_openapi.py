"""Export the live FastAPI OpenAPI 3.1.0 specification to docs/openapi.yaml and docs/openapi.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent.parent


def main() -> None:
    sys.path.insert(0, str(BACKEND_DIR))
    from app.main import create_app

    app = create_app()
    schema = app.openapi()
    docs_dir = REPO_ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "openapi.json").write_text(
        json.dumps(schema, indent=2) + "\n", encoding="utf-8"
    )
    (docs_dir / "openapi.yaml").write_text(
        yaml.safe_dump(schema, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    print(f"Exported OpenAPI {schema.get('openapi')} spec to {docs_dir / 'openapi.yaml'}")


if __name__ == "__main__":
    main()
