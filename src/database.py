from sqlalchemy import create_engine

from .config import load_settings

_engine = None


def get_engine():
    """Restituisce sempre lo stesso engine, creato una sola volta."""
    global _engine
    if _engine is None:
        _engine = create_engine(load_settings().db_url, pool_pre_ping=True)
    return _engine