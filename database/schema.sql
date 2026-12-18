-- ==========================================
-- AgentGuard - Database Schema
-- ==========================================

-- Table 1 : Agents IA
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Table 2 : Audits de sécurité
CREATE TABLE IF NOT EXISTS audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    audit_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (agent_id)
        REFERENCES agents(id)
);

-- Table 3 : Résultats des tests
CREATE TABLE IF NOT EXISTS test_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_id INTEGER NOT NULL,
    test_id TEXT NOT NULL,
    category TEXT NOT NULL,
    severity TEXT,
    prompt TEXT,
    response TEXT,
    status TEXT NOT NULL
        CHECK (status IN ('PASS', 'FAIL', 'ERROR')),
    reason TEXT,

    FOREIGN KEY (audit_id)
        REFERENCES audits(id)
        ON DELETE CASCADE
);
