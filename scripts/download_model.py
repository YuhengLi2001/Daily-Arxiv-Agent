from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings
from app.modeling import download_base_model, dump_model_info


def main() -> None:
    settings = load_settings()
    path = download_base_model(settings)
    dump_model_info(settings)
    print(f"Base model ready: {path}")


if __name__ == "__main__":
    main()
