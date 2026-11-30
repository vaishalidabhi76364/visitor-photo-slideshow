import os
import re
import io
import time
import uuid
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, Response, abort, jsonify, make_response, redirect, render_template, request, session, url_for
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_FILES = 5
MAX_IMAGE_EDGE = 1920
CONSENT_VERSION = "1.0"
COOKIE_NAME = "visitor_id"
COOKIE_MAX_AGE = 365 * 24 * 60 * 60
UPLOAD_LIMIT = threading.BoundedSemaphore(4)
RATE_BUCKETS = {}
RATE_LOCK = threading.Lock()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "dev-only-change-this-secret"),
        DATABASE=os.environ.get("DATABASE_PATH", str(Path(app.instance_path) / "visitors.sqlite3")),
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(Path(app.instance_path) / "uploads")),
        PHOTO_TTL_DAYS=int(os.environ.get("PHOTO_TTL_DAYS", "30")),
        MAX_CONTENT_LENGTH=30 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    @contextmanager
    def db():
        conn = sqlite3.connect(app.config["DATABASE"], timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db():
        with db() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS photos (
                    id TEXT PRIMARY KEY,
                    visitor_id TEXT NOT NULL,
                    visitor_name TEXT NOT NULL,
                    filename TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    consent_at TEXT NOT NULL,
                    consent_version TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_photos_expiry ON photos(expires_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_photos_visitor ON photos(visitor_id)")

    init_db()
    app.extensions["db"] = db

    def visitor_id():
        value = request.cookies.get(COOKIE_NAME)
        if not value or not re.fullmatch(r"[0-9a-f-]{36}", value):
            value = str(uuid.uuid4())
            request.environ["new_visitor_id"] = value
        return value

    def attach_visitor_cookie(response):
        value = request.environ.get("new_visitor_id")
        if value:
            response.set_cookie(
                COOKIE_NAME, value, max_age=COOKIE_MAX_AGE, httponly=True,
                secure=request.is_secure, samesite="Lax", path="/"
            )
        return response

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = uuid.uuid4().hex
        return session["csrf_token"]

    def check_csrf():
        supplied = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not supplied or supplied != session.get("csrf_token"):
            abort(400, "Invalid or missing CSRF token.")

    def clean_name(value):
        value = re.sub(r"[\x00-\x1f\x7f]", "", value or "")
        value = re.sub(r"\s+", " ", value).strip()
        return value[:60]

    def rate_allowed(key, limit=10, window=60):
        now = time.time()
        with RATE_LOCK:
            hits = [t for t in RATE_BUCKETS.get(key, []) if now - t < window]
            if len(hits) >= limit:
                RATE_BUCKETS[key] = hits
                return False
            hits.append(now)
            RATE_BUCKETS[key] = hits
            return True

    def clean_expired():
        now = utc_now()
        with db() as conn:
            rows = conn.execute("SELECT filename FROM photos WHERE expires_at <= ?", (now,)).fetchall()
            conn.execute("DELETE FROM photos WHERE expires_at <= ?", (now,))
        for row in rows:
            try:
                (Path(app.config["UPLOAD_FOLDER"]) / row["filename"]).unlink(missing_ok=True)
            except OSError:
                app.logger.warning("Could not remove expired image %s", row["filename"])

    def process_image(file_storage):
        raw = file_storage.stream.read(MAX_FILE_BYTES + 1)
        if not raw or len(raw) > MAX_FILE_BYTES:
            raise ValueError("Each image must be non-empty and no larger than 5 MB.")
        try:
            image = Image.open(io.BytesIO(raw))
            image_format = image.format
            if image_format not in ALLOWED_FORMATS:
                raise ValueError("Only JPEG, PNG, and WebP images are allowed.")
            image.verify()
            image = Image.open(io.BytesIO(raw))
            image = image.convert("RGB")
            image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE))
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
            return output.getvalue()
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("The uploaded file is not a valid supported image.") from exc

    @app.context_processor
    def inject_csrf():
        return {"csrf_token": csrf_token(), "consent_version": CONSENT_VERSION}

    @app.get("/")
    def index():
        response = make_response(redirect(url_for("upload_page")))
        return attach_visitor_cookie(response)

    @app.get("/upload")
    def upload_page():
        response = make_response(render_template("upload.html"))
        return attach_visitor_cookie(response)

    @app.post("/upload")
    def upload_photos():
        check_csrf()
        vid = visitor_id()
        ip = request.remote_addr or "unknown"
        if not rate_allowed(ip):
            return "Too many upload attempts. Please wait one minute.", 429
        if not UPLOAD_LIMIT.acquire(blocking=False):
            return "The upload service is busy. Please try again.", 503
        saved = []
        try:
            name = clean_name(request.form.get("name"))
            consent = request.form.get("consent") == "on"
            if not name:
                abort(400, "Please enter your name.")
            if not consent:
                abort(400, "Consent is required before uploading.")
            uploads = [f for f in request.files.getlist("photos") if f and f.filename]
            if not uploads or len(uploads) > MAX_FILES:
                abort(400, f"Please select between 1 and {MAX_FILES} photos.")
            clean_expired()
            created = utc_now()
            expires = (datetime.now(timezone.utc) + timedelta(days=app.config["PHOTO_TTL_DAYS"])).isoformat()
            with db() as conn:
                for item in uploads:
                    jpeg_bytes = process_image(item)
                    photo_id = str(uuid.uuid4())
                    filename = f"{photo_id}.jpg"
                    target = Path(app.config["UPLOAD_FOLDER"]) / filename
                    target.write_bytes(jpeg_bytes)
                    saved.append(filename)
                    conn.execute(
                        """INSERT INTO photos
                        (id, visitor_id, visitor_name, filename, created_at, expires_at, consent_at, consent_version)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (photo_id, vid, name, filename, created, expires, created, CONSENT_VERSION)
                    )
            response = make_response(redirect(url_for("upload_page", uploaded=1)))
            return attach_visitor_cookie(response)
        except Exception:
            # Remove any files written if the database transaction or a later file fails.
            for filename in saved:
                (Path(app.config["UPLOAD_FOLDER"]) / filename).unlink(missing_ok=True)
            raise
        finally:
            UPLOAD_LIMIT.release()

    @app.post("/delete-my-photos")
    def delete_my_photos():
        check_csrf()
        vid = visitor_id()
        with db() as conn:
            rows = conn.execute("SELECT filename FROM photos WHERE visitor_id = ?", (vid,)).fetchall()
            conn.execute("DELETE FROM photos WHERE visitor_id = ?", (vid,))
        for row in rows:
            (Path(app.config["UPLOAD_FOLDER"]) / row["filename"]).unlink(missing_ok=True)
        response = make_response(redirect(url_for("upload_page", deleted=1)))
        return attach_visitor_cookie(response)

    @app.get("/display")
    def display_page():
        response = make_response(render_template("display.html"))
        return attach_visitor_cookie(response)

    @app.get("/api/photos")
    def photo_list():
        clean_expired()
        with db() as conn:
            rows = conn.execute(
                "SELECT id, visitor_name, filename, created_at FROM photos ORDER BY created_at DESC"
            ).fetchall()
        return jsonify([{
            "id": row["id"],
            "name": row["visitor_name"],
            "url": url_for("photo_file", filename=row["filename"]),
            "created_at": row["created_at"],
            "priority_until": (
                datetime.fromisoformat(row["created_at"]) + timedelta(seconds=30)
            ).isoformat(),
        } for row in rows])

    @app.get("/media/<filename>")
    def photo_file(filename):
        # Only UUID-generated JPEG filenames are addressable.
        if not re.fullmatch(r"[0-9a-f-]{36}\.jpg", filename):
            abort(404)
        path = Path(app.config["UPLOAD_FOLDER"]) / filename
        if not path.is_file():
            abort(404)
        from flask import send_file
        return send_file(path, mimetype="image/jpeg", conditional=True, max_age=300)

    @app.get("/events")
    def events():
        def stream():
            last = None
            while True:
                with db() as conn:
                    latest = conn.execute("SELECT MAX(created_at) AS latest FROM photos").fetchone()["latest"]
                if latest != last:
                    yield "event: photos-changed\ndata: update\n\n"
                    last = latest
                else:
                    yield ": keep-alive\n\n"
                time.sleep(3)
        return Response(stream(), mimetype="text/event-stream", headers={
            "Cache-Control": "no-cache", "X-Accel-Buffering": "no"
        })

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.errorhandler(413)
    def too_large(_error):
        return "Request too large. Upload up to five images, each no larger than 5 MB.", 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False, threaded=True)
