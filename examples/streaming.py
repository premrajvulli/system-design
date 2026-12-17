"""Executable counterexamples for the YouTube and Spotify design notes."""

import sqlite3


def setup(db):
    db.executescript("""
    CREATE TABLE videos(id TEXT PRIMARY KEY, generation INTEGER, state TEXT);
    CREATE TABLE ready(video TEXT, generation INTEGER, quality TEXT,
                       PRIMARY KEY(video, generation, quality));
    CREATE TABLE playlists(id TEXT PRIMARY KEY, version INTEGER);
    CREATE TABLE items(list_id TEXT, pos INTEGER, track TEXT, PRIMARY KEY(list_id,pos));
    CREATE TABLE receipts(list_id TEXT, op TEXT, base INTEGER, track TEXT,
                          PRIMARY KEY(list_id,op));
    INSERT INTO videos VALUES ('v',2,'PROCESSING');
    INSERT INTO playlists VALUES ('p',7);
    """)


def complete(db, video, generation, quality):
    """Model a worker that has already verified its durable artifact."""
    if quality not in ("360p", "720p"):
        raise ValueError("Unknown profile")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT generation,state FROM videos WHERE id=?", (video,)
        ).fetchone()
        if row is None or row[0] != generation:
            return "STALE"
        if row[1] == "READY":
            return "READY"
        db.execute(
            "INSERT OR IGNORE INTO ready VALUES (?,?,?)", (video, generation, quality)
        )
        count = db.execute(
            "SELECT COUNT(*) FROM ready WHERE video=? AND generation=?",
            (video, generation),
        ).fetchone()[0]
        if count == 2:
            db.execute(
                "UPDATE videos SET state='READY' WHERE id=? AND generation=?",
                (video, generation),
            )
            return "READY"
        return "PROCESSING"


def append(db, playlist, op, base, track):
    """Return the committed version. The caller has already checked edit rights."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute(
            "SELECT base,track FROM receipts WHERE list_id=? AND op=?", (playlist, op)
        ).fetchone()
        if prior:
            if prior != (base, track):
                raise ValueError("Key reused with a different request")
            return base + 1
        changed = db.execute(
            "UPDATE playlists SET version=version+1 WHERE id=? AND version=?",
            (playlist, base),
        ).rowcount
        if not changed:
            raise ValueError("Refresh playlist")
        pos = db.execute(
            "SELECT COALESCE(MAX(pos),0)+1 FROM items WHERE list_id=?", (playlist,)
        ).fetchone()[0]
        db.execute("INSERT INTO items VALUES (?,?,?)", (playlist, pos, track))
        db.execute("INSERT INTO receipts VALUES (?,?,?,?)", (playlist, op, base, track))
        return base + 1


if __name__ == "__main__":
    conn = sqlite3.connect(":memory:")
    setup(conn)
    for g, q in [(1, "720p"), (2, "360p"), (2, "360p"), (2, "720p")]:
        print(g, q, complete(conn, "v", g, q))
    for _ in range(2):
        print("Committed version", append(conn, "p", "request-A", 7, "track-1"))
    print("Items", conn.execute("SELECT * FROM items").fetchall())
    conn.close()
