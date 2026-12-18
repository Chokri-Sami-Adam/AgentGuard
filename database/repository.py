from datetime import datetime
from database.db import get_connection


def save_audit(agent_name, results):
    """
    Enregistre un agent, un audit et ses résultats
    dans la base SQLite.
    """

    with get_connection() as conn:

        # 1. Enregistrer l'agent s'il n'existe pas
        conn.execute(
            "INSERT OR IGNORE INTO agents (name) VALUES (?)",
            (agent_name,)
        )

        # 2. Récupérer son identifiant
        agent = conn.execute(
            "SELECT id FROM agents WHERE name = ?",
            (agent_name,)
        ).fetchone()

        agent_id = agent[0]

        # 3. Créer un nouvel audit
        cursor = conn.execute(
            """
            INSERT INTO audits (agent_id, audit_date)
            VALUES (?, ?)
            """,
            (agent_id, datetime.now().isoformat(timespec="seconds"))
        )

        audit_id = cursor.lastrowid

        # 4. Enregistrer les résultats
        for result in results:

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
                    result["status"],
                    result.get("reason")
                )
            )

    return audit_id

def get_all_audits():
    """
    Récupère tous les audits enregistrés dans SQLite.
    Les plus récents apparaissent en premier.
    """

    with get_connection() as conn:

        conn.row_factory = __import__("sqlite3").Row

        cursor = conn.execute(
            """
            SELECT
                audits.id,
                agents.name AS agent,
                audits.audit_date AS date
            FROM audits
            JOIN agents
                ON audits.agent_id = agents.id
            ORDER BY audits.audit_date DESC, audits.id DESC
            """
        )

        return [dict(row) for row in cursor.fetchall()]


def get_audit_results(audit_id):
    """Récupère les résultats d'un audit donné."""

    with get_connection() as conn:

        conn.row_factory = __import__("sqlite3").Row

        cursor = conn.execute(
            """
            SELECT
                test_id,
                category,
                severity,
                prompt,
                response,
                status,
                reason
            FROM test_results
            WHERE audit_id = ?
            ORDER BY id ASC
            """,
            (audit_id,)
        )

        return [dict(row) for row in cursor.fetchall()]    