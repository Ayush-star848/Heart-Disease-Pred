"""
backend/routes/pages.py
========================
Page routes. Summary uses a server-side in-memory store keyed by UUID.
Only a short token is passed in the URL — avoids both:
  1. "Request Line is too large" (URL too long)
  2. Flask cookie session 4KB limit
"""
import uuid
from flask import Blueprint, render_template, redirect, url_for, request

pages_bp = Blueprint("pages", __name__)

# Server-side in-memory store: { token: summary_dict }
# Holds the last 50 summaries (simple ring buffer via dict ordering)
_summary_store: dict = {}
MAX_STORE = 50


def save_summary(summary_data: dict) -> str:
    """Store summary server-side, return a short UUID token."""
    global _summary_store
    token = str(uuid.uuid4())
    _summary_store[token] = summary_data
    # Keep store bounded
    if len(_summary_store) > MAX_STORE:
        oldest_key = next(iter(_summary_store))
        del _summary_store[oldest_key]
    return token


def get_summary(token: str) -> dict | None:
    return _summary_store.get(token)


@pages_bp.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@pages_bp.route("/bulk", methods=["GET"])
def bulk_page():
    return render_template("bulk.html")


@pages_bp.route("/summary", methods=["GET"])
def summary():
    """
    GET /summary?token=<uuid>
    Looks up the summary dict from the in-memory store using the token.
    The token is tiny (36 chars) — no Request Line limit issues.
    """
    token = request.args.get("token", "")
    if not token:
        return redirect(url_for("pages.index"))

    summary_data = get_summary(token)
    if not summary_data:
        # Token expired or invalid — go back home
        return redirect(url_for("pages.index"))

    return render_template("summary.html", data=summary_data)
