import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
UPLOAD_DIR = PROJECT_ROOT / "storage" / "uploads"


def save_file(file_content: bytes, original_filename: str) -> str:
    extension = Path(original_filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{extension}"

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    file_path = UPLOAD_DIR / unique_filename
    file_path.write_bytes(file_content)

    return file_path.relative_to(PROJECT_ROOT).as_posix()



def delete_file(storage_path: str) -> None:
    file_path = PROJECT_ROOT / storage_path
    file_path.unlink(missing_ok=True)