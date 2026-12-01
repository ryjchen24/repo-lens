import os
from pathlib import Path
from types import SimpleNamespace
from dotenv import load_dotenv
import yaml

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DB_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:dev@localhost:5432/repolens")

def _ns(d):
    return SimpleNamespace(**{k: _ns(v) if isinstance(v, dict) else v for k, v in d.items()})

def load_config(path=None):
    return _ns(yaml.safe_load(Path(path or ROOT / "config.yaml").read_text()))