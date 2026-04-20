from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings
from app.finetune import train_adapter


def main() -> None:
    settings = load_settings()
    adapter_dir = train_adapter(settings)
    print(f"Adapter saved to: {adapter_dir}")


if __name__ == "__main__":
    main()
