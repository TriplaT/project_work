from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    db_url: URL
    input_file: Path
    output_file: Path


def _percorso(p: str) -> Path:
    """Trasforma '/dati/input/' in <cartella progetto>/dati/input."""
    return ROOT / p.strip().lstrip("/\\")


def load_settings(file_name: str = "credentials.csv") -> Settings:
    path = ROOT / "config" / file_name
    if not path.exists():
        raise FileNotFoundError(f"File di configurazione mancante: {path}")

    riga = pd.read_csv(path, sep=None, engine="python", dtype=str).iloc[0].str.strip()

    url = make_url(riga["DB_CONNECTION_URL"]).set(
        drivername="postgresql+psycopg2",
        username=riga["DB_USER"],
        password=riga["DB_PASSWORD"],
        database=riga["DB_NAME"],
    )
    return Settings(
        db_url=url,
        input_file=_percorso(riga["INPUT_FILE_PATH"]) / riga["INPUT_FILE_NAME"],
        output_file=_percorso(riga["OUTPUT_FILE_PATH"]) / riga["OUTPUT_FILE_NAME"],
    )