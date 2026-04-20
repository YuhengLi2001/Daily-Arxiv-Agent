from __future__ import annotations

from pathlib import Path
import sys
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import load_settings
from app.http_utils import build_session


ZIP_URL = "https://github.com/hiyouga/LLaMA-Factory/archive/refs/heads/main.zip"


def main() -> None:
    settings = load_settings()
    target_dir = settings.third_party_dir / "LLaMA-Factory"
    if target_dir.exists() and any(target_dir.iterdir()):
        print(f"LLaMA-Factory already exists at: {target_dir}")
        return

    zip_path = settings.third_party_dir / "llamafactory-main.zip"
    session = build_session(settings)
    with session.get(ZIP_URL, timeout=180, stream=True) as response:
        response.raise_for_status()
        with zip_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 128):
                if chunk:
                    handle.write(chunk)

    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(settings.third_party_dir)

    candidates = sorted(settings.third_party_dir.glob("*Factory-main"))
    if not candidates:
        candidates = sorted(settings.third_party_dir.glob("*factory-main"))
    if not candidates:
        raise FileNotFoundError("Cannot find extracted LLaMA-Factory directory.")
    extracted_dir = candidates[0]

    if target_dir.exists():
        shutil.rmtree(target_dir)
    extracted_dir.rename(target_dir)
    zip_path.unlink(missing_ok=True)
    print(f"LLaMA-Factory downloaded to: {target_dir}")


if __name__ == "__main__":
    main()
