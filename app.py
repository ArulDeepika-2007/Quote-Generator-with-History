"""Flask application for the Quote Generator with History web app."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, render_template

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "quotes.db"
QUOTES_API_URL = "https://dummyjson.com/quotes/random"
API_TIMEOUT_SECONDS = 5
HISTORY_LIMIT = 10


def get_db_path() -> Path:
    """Return the configured SQLite database path."""
    override = os.environ.get("QUOTE_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


def get_db_connection() -> sqlite3.Connection:
    """Open a SQLite connection with row dictionary access."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize the SQLite database schema if it does not exist."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote_text TEXT NOT NULL UNIQUE,
                author TEXT NOT NULL,
                fetched_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def serialize_quote(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite row into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "quote_text": row["quote_text"],
        "author": row["author"],
        "fetched_at": row["fetched_at"],
    }


def get_latest_quotes(limit: int = HISTORY_LIMIT) -> list[dict[str, Any]]:
    """Fetch the most recent quotes from SQLite ordered newest first."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, quote_text, author, fetched_at
            FROM quotes
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [serialize_quote(row) for row in rows]


def get_total_quote_count() -> int:
    """Return total number of unique quotes stored in SQLite."""
    with get_db_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS count FROM quotes").fetchone()
    return int(row["count"]) if row else 0


def save_unique_quote(quote_text: str, author: str) -> tuple[dict[str, Any], bool]:
    """
    Save a quote to SQLite if its quote_text does not already exist.

    Returns a tuple of (quote_dict, saved_new) where saved_new is False when
    the UNIQUE constraint prevented inserting a duplicate quote.
    """
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_db_connection() as conn:
        try:
            cursor = conn.execute(
                """
                INSERT INTO quotes (quote_text, author, fetched_at)
                VALUES (?, ?, ?)
                """,
                (quote_text, author, fetched_at),
            )
            conn.commit()
            row = conn.execute(
                "SELECT id, quote_text, author, fetched_at FROM quotes WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return serialize_quote(row), True
        except sqlite3.IntegrityError:
            existing = conn.execute(
                "SELECT id, quote_text, author, fetched_at FROM quotes WHERE quote_text = ?",
                (quote_text,),
            ).fetchone()
            if existing is not None:
                return serialize_quote(existing), False
            raise


def fetch_external_quote() -> tuple[str, str]:
    """Fetch a random quote and author from the DummyJSON quotes API."""
    response = requests.get(QUOTES_API_URL, timeout=API_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()

    if not isinstance(payload, dict):
        raise ValueError("Unexpected API response format.")

    raw_quote = payload.get("quote")
    raw_author = payload.get("author")
    quote_text = raw_quote.strip() if isinstance(raw_quote, str) else ""
    author = (
        raw_author.strip()
        if isinstance(raw_author, str) and raw_author.strip()
        else "Unknown"
    )

    if not quote_text:
        raise ValueError("Received an empty quote from the API.")

    return quote_text, author


def create_app() -> Flask:
    """Application factory for the Quote Generator Flask app."""
    app = Flask(__name__)
    init_db()

    @app.route("/")
    def index():
        """Render the main Quote Generator page with persistent history."""
        init_db()
        history = get_latest_quotes(HISTORY_LIMIT)
        total_count = get_total_quote_count()
        current_quote = history[0] if history else None
        return render_template(
            "index.html",
            current_quote=current_quote,
            history=history,
            total_count=total_count,
        )

    @app.route("/api/quotes/history", methods=["GET"])
    def quotes_history():
        """Return the latest 10 saved quotes from SQLite."""
        init_db()
        return jsonify(
            {
                "history": get_latest_quotes(HISTORY_LIMIT),
                "total_count": get_total_quote_count(),
            }
        )

    @app.route("/api/quotes/generate", methods=["POST"])
    def generate_quote():
        """Fetch a quote from the external API, persist if unique, and return JSON."""
        init_db()
        try:
            quote_text, author = fetch_external_quote()
        except requests.exceptions.Timeout:
            return (
                jsonify(
                    {
                        "error": (
                            "The quote service took too long to respond. "
                            "Please try again in a moment."
                        ),
                        "history": get_latest_quotes(HISTORY_LIMIT),
                        "total_count": get_total_quote_count(),
                    }
                ),
                504,
            )
        except requests.exceptions.ConnectionError:
            return (
                jsonify(
                    {
                        "error": (
                            "Could not connect to the quote service right now. "
                            "Your saved quote history remains available below."
                        ),
                        "history": get_latest_quotes(HISTORY_LIMIT),
                        "total_count": get_total_quote_count(),
                    }
                ),
                503,
            )
        except (requests.exceptions.RequestException, ValueError):
            return (
                jsonify(
                    {
                        "error": (
                            "The quote service is temporarily unavailable or returned "
                            "an invalid response. Please try again shortly."
                        ),
                        "history": get_latest_quotes(HISTORY_LIMIT),
                        "total_count": get_total_quote_count(),
                    }
                ),
                502,
            )

        try:
            saved_quote, saved_new = save_unique_quote(quote_text, author)
        except sqlite3.Error:
            return (
                jsonify(
                    {
                        "error": "Unable to save the quote to the local database.",
                        "history": get_latest_quotes(HISTORY_LIMIT),
                        "total_count": get_total_quote_count(),
                    }
                ),
                500,
            )

        return (
            jsonify(
                {
                    "quote": saved_quote,
                    "saved": saved_new,
                    "duplicate": not saved_new,
                    "history": get_latest_quotes(HISTORY_LIMIT),
                    "total_count": get_total_quote_count(),
                }
            ),
            200,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
