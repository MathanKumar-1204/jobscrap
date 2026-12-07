"""Job Finder API (Flask). Run locally with `python app.py`; Vercel serves `app` from this file (see vercel.json)."""
import hashlib
import json
import os
from datetime import timedelta
from functools import wraps

import jwt
from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, Response, g, jsonify, request
from flask_cors import CORS
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

from db import CACHE_TTL_SECONDS, get_db, now  # noqa: E402  (needs env loaded first)
from landing import LANDING_HTML  # noqa: E402
from scrapers import list_sources, run_search  # noqa: E402
from scrapers.base import SearchParams  # noqa: E402

app = Flask(__name__)
CORS(app, origins=os.getenv("CORS_ORIGINS", "*").split(","))
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")


# ---------------------------------------------------------------- helpers
def error(message, status=400):
    return jsonify({"error": message}), status


def make_token(user_id: str) -> str:
    return jwt.encode({"sub": user_id, "exp": now() + timedelta(days=30)}, JWT_SECRET, algorithm="HS256")


def current_user_id():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        return jwt.decode(header[7:], JWT_SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        return None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        uid = current_user_id()
        if not uid:
            return error("Please log in", 401)
        g.user_id = uid
        return fn(*args, **kwargs)

    return wrapper


def parse_params(data: dict) -> SearchParams:
    def num(v):
        try:
            return float(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None

    sources = data.get("sources") or []
    if isinstance(sources, str):
        sources = [s for s in sources.split(",") if s]
    posted = num(data.get("posted_within"))
    return SearchParams(
        role=str(data.get("role", "")).strip()[:100],
        location=str(data.get("location", "")).strip()[:100],
        country=str(data.get("country", "india")).lower(),
        job_type=str(data.get("job_type", "")).lower(),
        work_mode=str(data.get("work_mode", "")).lower(),
        min_salary=num(data.get("min_salary")),
        salary_only=str(data.get("salary_only", "")).lower() in ("1", "true", "yes"),
        posted_within=int(posted) if posted else None,
        experience=str(data.get("experience", "")).lower(),
        company=str(data.get("company", "")).strip()[:80],
        sources=[str(s).lower() for s in sources][:30],
        limit=max(5, min(int(num(data.get("limit")) or 25), 50)),
    )


# ---------------------------------------------------------------- routes
@app.get("/")
def home():
    return Response(LANDING_HTML, mimetype="text/html")


@app.get("/api")
@app.get("/api/health")
def health():
    db_ok = True
    try:
        get_db().command("ping")
    except Exception:
        db_ok = False
    return jsonify({"status": "ok", "database": db_ok})


@app.get("/api/sources")
def sources():
    return jsonify({"sources": list_sources()})


@app.route("/api/jobs/search", methods=["GET", "POST"])
def search_jobs():
    data = (request.get_json(silent=True) or {}) if request.method == "POST" else request.args.to_dict()
    p = parse_params(data)
    if not p.role and not p.company:
        return error("Enter a role or a company to search for")

    key = hashlib.sha1(json.dumps(p.__dict__, sort_keys=True, default=str).encode()).hexdigest()
    fresh = str(data.get("refresh", "")).lower() in ("1", "true")
    result, cached = None, False
    try:
        db = get_db()
        if not fresh:
            hit = db.search_cache.find_one({"key": key})
            if hit:
                result, cached = hit["result"], True
    except PyMongoError:
        db = None
    except RuntimeError:
        db = None

    if result is None:
        result = run_search(p)
        if db is not None and result["count"]:
            try:
                # A search where some source failed (rate limit, block) is only kept for ~5 minutes.
                partial = any(not s.get("ok") for s in result["sources"].values())
                created = now() - timedelta(seconds=max(0, CACHE_TTL_SECONDS - 300)) if partial else now()
                db.search_cache.replace_one({"key": key}, {"key": key, "result": result, "created_at": created},
                                            upsert=True)
            except PyMongoError:
                pass

    uid = current_user_id()
    if uid and db is not None:
        try:
            db.searches.insert_one({"user_id": uid, "params": {k: v for k, v in p.__dict__.items() if v},
                                    "count": result["count"], "created_at": now()})
        except PyMongoError:
            pass
    return jsonify({**result, "cached": cached})


@app.post("/api/auth/signup")
def signup():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    name = str(data.get("name", "")).strip()[:80]
    if "@" not in email or len(password) < 6:
        return error("Enter a valid email and a password of at least 6 characters")
    try:
        res = get_db().users.insert_one({"email": email, "name": name, "created_at": now(),
                                         "password": generate_password_hash(password)})
    except DuplicateKeyError:
        return error("An account with this email already exists", 409)
    uid = str(res.inserted_id)
    return jsonify({"token": make_token(uid), "user": {"id": uid, "email": email, "name": name}})


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    user = get_db().users.find_one({"email": email})
    if not user or not check_password_hash(user["password"], str(data.get("password", ""))):
        return error("Wrong email or password", 401)
    uid = str(user["_id"])
    return jsonify({"token": make_token(uid), "user": {"id": uid, "email": email, "name": user.get("name", "")}})


@app.get("/api/auth/me")
@login_required
def me():
    user = get_db().users.find_one({"_id": ObjectId(g.user_id)}, {"password": 0})
    if not user:
        return error("Account not found", 404)
    return jsonify({"user": {"id": g.user_id, "email": user["email"], "name": user.get("name", "")}})


@app.get("/api/saved")
@login_required
def saved_list():
    docs = get_db().saved_jobs.find({"user_id": g.user_id}).sort("saved_at", -1).limit(200)
    return jsonify({"jobs": [d["job"] for d in docs]})


@app.post("/api/saved")
@login_required
def saved_add():
    job = (request.get_json(silent=True) or {}).get("job")
    if not isinstance(job, dict) or not job.get("id") or not job.get("url"):
        return error("Missing job")
    get_db().saved_jobs.update_one({"user_id": g.user_id, "job.id": job["id"]},
                                   {"$set": {"job": job, "saved_at": now()}}, upsert=True)
    return jsonify({"ok": True})


@app.delete("/api/saved/<job_id>")
@login_required
def saved_remove(job_id):
    get_db().saved_jobs.delete_one({"user_id": g.user_id, "job.id": job_id})
    return jsonify({"ok": True})


@app.get("/api/history")
@login_required
def history():
    docs = get_db().searches.find({"user_id": g.user_id}, {"_id": 0, "user_id": 0}).sort("created_at", -1).limit(20)
    return jsonify({"searches": [{**d, "created_at": d["created_at"].isoformat()} for d in docs]})


@app.errorhandler(404)
def not_found(e):
    # Shows the path Flask actually received, which makes hosting/routing problems obvious.
    return jsonify({"error": "Not found", "path": request.path,
                    "hint": "API routes start with /api/, e.g. /api/health"}), 404


@app.errorhandler(PyMongoError)
def db_error(e):
    return error("Database is unavailable right now, please try again", 503)


@app.errorhandler(RuntimeError)
def runtime_error(e):
    return error(str(e), 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
