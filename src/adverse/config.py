"""Load settings from the environment (and a .env file if one exists)."""

import os

from adverse import db, seal
from adverse.service import Adverse


def load_dotenv(path=".env"):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def build_app():
    load_dotenv()
    key_seed = os.environ.get("ADVERSE_SIGNING_KEY")
    if not key_seed:
        raise SystemExit(
            "ADVERSE_SIGNING_KEY is not set. Run `python -m adverse.keygen` and put the "
            "value in your .env file (see .env.example)."
        )
    data_dir = os.environ.get("ADVERSE_DATA_DIR", "data")
    os.makedirs(data_dir, exist_ok=True)
    conn = db.connect(os.path.join(data_dir, "adverse.db"))
    return Adverse(
        conn,
        seal.load_private_key(key_seed),
        buffer_path=os.path.join(data_dir, "retry_buffer.jsonl"),
    )
