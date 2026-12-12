"""Claim, document, estimate, photo and event data access."""

from __future__ import annotations

import sqlite3

CLAIM_SELECT = """
SELECT
    c.*,
    p.policy_no AS p_policy_no,
    p.holder_first_name AS p_holder_first_name,
    p.city AS p_city,
    p.make_model AS p_make_model,
    p.reg_no AS p_reg_no,
    p.first_registration_date AS p_first_registration_date,
    p.idv_inr AS p_idv_inr,
    p.start_date AS p_start_date,
    p.end_date AS p_end_date,
    p.zero_dep_addon AS p_zero_dep_addon,
    p.ncb_percent AS p_ncb_percent,
    p.base_od_premium_inr AS p_base_od_premium_inr,
    g.name AS g_name,
    g.city AS g_city,
    g.network AS g_network,
    (SELECT COUNT(*) FROM claim_photos ph WHERE ph.claim_id = c.claim_id) AS photo_count,
    (SELECT COALESCE(SUM(e.amount_paise), 0) FROM estimate_lines e
        WHERE e.claim_id = c.claim_id) AS estimate_paise
FROM claims c
JOIN policies p ON p.policy_id = c.policy_id
LEFT JOIN garages g ON g.garage_id = c.garage_id
"""


def _like_pattern(query: str) -> str:
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def get_claim_row(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row | None:
    """Return a claim with its policy, garage and aggregate fields."""

    return connection.execute(CLAIM_SELECT + " WHERE c.claim_id = ?", (claim_id,)).fetchone()


def claim_exists(connection: sqlite3.Connection, claim_id: str) -> bool:
    """Return whether a claim ID is already taken."""

    return (
        connection.execute("SELECT 1 FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
        is not None
    )


def allocate_claim_id(connection: sqlite3.Connection) -> str:
    """Allocate the next server claim ID without colliding with imported IDs."""

    row = connection.execute("SELECT value FROM app_meta WHERE key = 'next_claim_seq'").fetchone()
    number = int(row["value"]) if row else 201
    while True:
        candidate = f"CL-{number:04d}"
        number += 1
        if not claim_exists(connection, candidate):
            break
    connection.execute(
        "INSERT INTO app_meta (key, value) VALUES ('next_claim_seq', ?) "
        "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
        (str(number),),
    )
    return candidate


def list_customer_claims(connection: sqlite3.Connection, policy_id: str) -> list[sqlite3.Row]:
    """Return a policy's claims, newest first."""

    return list(
        connection.execute(
            CLAIM_SELECT + " WHERE c.policy_id = ? ORDER BY c.created_at DESC, c.claim_id DESC",
            (policy_id,),
        )
    )


def list_ops_claims(
    connection: sqlite3.Connection,
    query: str | None,
    status: str | None,
    claim_type: str | None,
    sort: str,
) -> list[sqlite3.Row]:
    """Return queue rows filtered the way an ops person expects."""

    where: list[str] = []
    parameters: list[object] = []
    if query:
        pattern = _like_pattern(query.strip())
        where.append(
            """
            (c.claim_id LIKE ? ESCAPE '\\' OR p.policy_no LIKE ? ESCAPE '\\'
             OR p.reg_no LIKE ? ESCAPE '\\' OR p.holder_first_name LIKE ? ESCAPE '\\'
             OR p.make_model LIKE ? ESCAPE '\\')
            """
        )
        parameters.extend([pattern] * 5)
    if status:
        where.append("c.status = ?")
        parameters.append(status)
    if claim_type:
        where.append("c.claim_type = ?")
        parameters.append(claim_type)

    direction = "DESC" if sort == "newest" else "ASC"
    sql = CLAIM_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" ORDER BY c.created_at {direction}, c.claim_id {direction} LIMIT 500"
    return list(connection.execute(sql, parameters))


def counts_by_status(connection: sqlite3.Connection) -> dict[str, int]:
    """Return the number of claims in each status."""

    return {
        row["status"]: row["count"]
        for row in connection.execute(
            "SELECT status, COUNT(*) AS count FROM claims GROUP BY status"
        )
    }


def list_documents(connection: sqlite3.Connection, claim_id: str) -> list[sqlite3.Row]:
    """Return the documents recorded for a claim."""

    return list(
        connection.execute(
            "SELECT document_type, source FROM claim_documents WHERE claim_id = ?",
            (claim_id,),
        )
    )


def list_estimate_lines(connection: sqlite3.Connection, claim_id: str) -> list[sqlite3.Row]:
    """Return estimate lines in input order."""

    return list(
        connection.execute(
            "SELECT * FROM estimate_lines WHERE claim_id = ? ORDER BY line_no", (claim_id,)
        )
    )


def list_photos(connection: sqlite3.Connection, claim_id: str) -> list[sqlite3.Row]:
    """Return photo metadata without loading the image bytes."""

    return list(
        connection.execute(
            """
            SELECT photo_id, filename, media_type, size_bytes, uploaded_at
            FROM claim_photos WHERE claim_id = ?
            ORDER BY uploaded_at, photo_id
            """,
            (claim_id,),
        )
    )


def get_photo(connection: sqlite3.Connection, claim_id: str, photo_id: str) -> sqlite3.Row | None:
    """Return one photo's bytes and metadata for the given claim."""

    return connection.execute(
        "SELECT * FROM claim_photos WHERE claim_id = ? AND photo_id = ?",
        (claim_id, photo_id),
    ).fetchone()


def count_photos(connection: sqlite3.Connection, claim_id: str) -> int:
    """Return how many photos a claim already has."""

    return connection.execute(
        "SELECT COUNT(*) FROM claim_photos WHERE claim_id = ?", (claim_id,)
    ).fetchone()[0]


def delete_document_files(
    connection: sqlite3.Connection, claim_id: str, document_type: str
) -> None:
    """Drop the current file for one document type, ready for a replacement."""

    connection.execute(
        "DELETE FROM claim_document_files WHERE claim_id = ? AND document_type = ?",
        (claim_id, document_type),
    )


def insert_document_file(
    connection: sqlite3.Connection,
    file_id: str,
    claim_id: str,
    document_type: str,
    filename: str,
    media_type: str,
    content: bytes,
    uploaded_at: str,
) -> None:
    """Store one uploaded document file. Caller owns the transaction."""

    connection.execute(
        """
        INSERT INTO claim_document_files (
            file_id, claim_id, document_type, filename, media_type, size_bytes, content,
            uploaded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            file_id,
            claim_id,
            document_type,
            filename,
            media_type,
            len(content),
            content,
            uploaded_at,
        ),
    )


def list_document_files(connection: sqlite3.Connection, claim_id: str) -> list[sqlite3.Row]:
    """Return uploaded document metadata without the file bytes."""

    return list(
        connection.execute(
            """
            SELECT file_id, document_type, filename, media_type, size_bytes, uploaded_at
            FROM claim_document_files WHERE claim_id = ? ORDER BY uploaded_at, file_id
            """,
            (claim_id,),
        )
    )


def get_document_file(
    connection: sqlite3.Connection, claim_id: str, file_id: str
) -> sqlite3.Row | None:
    """Return one document file's bytes and metadata for the given claim."""

    return connection.execute(
        "SELECT * FROM claim_document_files WHERE claim_id = ? AND file_id = ?",
        (claim_id, file_id),
    ).fetchone()


def list_events(
    connection: sqlite3.Connection, claim_id: str, include_internal: bool
) -> list[sqlite3.Row]:
    """Return a claim timeline, optionally including ops-only events."""

    sql = "SELECT * FROM claim_events WHERE claim_id = ?"
    if not include_internal:
        sql += " AND public_message IS NOT NULL"
    sql += " ORDER BY occurred_at, event_id"
    return list(connection.execute(sql, (claim_id,)))


def insert_event(
    connection: sqlite3.Connection,
    claim_id: str,
    occurred_at: str,
    actor: str,
    event_type: str,
    from_status: str | None = None,
    to_status: str | None = None,
    public_message: str | None = None,
    internal_note: str | None = None,
) -> None:
    """Append one audit event. Caller owns the transaction."""

    connection.execute(
        """
        INSERT INTO claim_events (
            claim_id, occurred_at, actor, event_type, from_status, to_status,
            public_message, internal_note
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            claim_id,
            occurred_at,
            actor,
            event_type,
            from_status,
            to_status,
            public_message,
            internal_note,
        ),
    )
