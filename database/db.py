import sqlite3
from pathlib import Path

# Chemin du dossier database
BASE_DIR = Path(__file__).resolve().parent

# Chemin du fichier SQLite
DB_PATH = BASE_DIR / "agentguard.db"

# Chemin du schéma SQL
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection():
    """Ouvre une connexion à la base SQLite."""
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    """Initialise la base de données à partir de schema.sql."""

    with get_connection() as connection:

        schema = SCHEMA_PATH.read_text(encoding="utf-8")

        connection.executescript(schema)

    print("Base de données AgentGuard initialisée avec succès !")


if __name__ == "__main__":
    init_db()