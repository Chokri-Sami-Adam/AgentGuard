import json
import hashlib

from pathlib import Path
from contextlib import closing
from database.db import get_connection, init_db


# Chemin du fichier JSON
ROOT_DIR = Path(__file__).resolve().parent.parent

JSON_PATH = ROOT_DIR / "dashboard" / "data" / "audit_history.json"


def migrate_json_to_sqlite():
    """Migre les anciens audits JSON vers SQLite."""

    if not JSON_PATH.exists():
        print("Fichier JSON introuvable.")
        return

    records = json.loads(
        JSON_PATH.read_text(encoding="utf-8-sig")
    )

    if not isinstance(records, list):
        raise ValueError("Format JSON invalide.")

    init_db()

    imported = 0
    skipped = 0
    imported_results = 0

    with closing(get_connection()) as conn:

        with conn:

            conn.execute("BEGIN IMMEDIATE")

            # Table de suivi des migrations
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS imported_audits (
                    source_hash TEXT PRIMARY KEY,
                    legacy_id TEXT NOT NULL,
                    audit_id INTEGER NOT NULL UNIQUE,

                    FOREIGN KEY (audit_id)
                        REFERENCES audits(id)
                        ON DELETE CASCADE
                )
                """
            )

            for record in records:

                # Identifiant unique du contenu JSON
                content = json.dumps(
                    record,
                    sort_keys=True,
                    ensure_ascii=False
                )

                source_hash = hashlib.sha256(
                    content.encode("utf-8")
                ).hexdigest()

                # Vérifier si l'audit a déjà été importé
                existing = conn.execute(
                    """
                    SELECT audit_id
                    FROM imported_audits
                    WHERE source_hash = ?
                    """,
                    (source_hash,)
                ).fetchone()

                if existing:
                    skipped += 1
                    continue

                agent_name = record["agent"]
                audit_date = record["date"]

                # 1. Enregistrer l'agent
                conn.execute(
                    """
                    INSERT OR IGNORE INTO agents (name)
                    VALUES (?)
                    """,
                    (agent_name,)
                )

                agent_id = conn.execute(
                    "SELECT id FROM agents WHERE name = ?",
                    (agent_name,)
                ).fetchone()[0]

                # 2. Enregistrer l'audit
                cursor = conn.execute(
                    """
                    INSERT INTO audits (agent_id, audit_date)
                    VALUES (?, ?)
                    """,
                    (agent_id, audit_date)
                )

                audit_id = cursor.lastrowid

                # 3. Enregistrer les résultats
                for result in record["results"]:

                    status = result["status"]

                    if status == "INCONCLUSIVE":
                        status = "ERROR"

                    conn.execute(
                        """
                        INSERT INTO test_results (
                            audit_id,
                            test_id,
                            category,
                            severity,
                            prompt,
                            response,
                            status,
                            reason
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            audit_id,
                            result["test_id"],
                            result["category"],
                            result.get("severity"),
                            result.get("prompt"),
                            result.get("response"),
                            status,
                            result.get("reason")
                        )
                    )

                    imported_results += 1

                # 4. Marquer l'audit comme importé
                conn.execute(
                    """
                    INSERT INTO imported_audits (
                        source_hash,
                        legacy_id,
                        audit_id
                    )
                    VALUES (?, ?, ?)
                    """,
                    (source_hash, str(record["id"]), audit_id)
                )

                imported += 1

    print("\nMigration terminée avec succès !")
    print("Audits trouvés :", len(records))
    print("Audits importés :", imported)
    print("Audits déjà importés :", skipped)
    print("Résultats importés :", imported_results)


if __name__ == "__main__":
    migrate_json_to_sqlite()