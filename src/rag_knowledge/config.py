from pathlib import Path
import os

from dotenv import load_dotenv


load_dotenv(Path(__file__).with_name(".env"))


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/tfm_rag_concesionario",
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DOCS_DIR = PROJECT_ROOT / "docs"

DOCS_BRONZE_DIR = DOCS_DIR / "wh_bronze"
DOCS_SILVER_DIR = DOCS_DIR / "wh_silver"
DOCS_GOLD_DIR = DOCS_DIR / "wh_gold"
