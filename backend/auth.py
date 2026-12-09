import json
import os
from datetime import datetime, timezone
from urllib.parse import urlsplit

from authlib.integrations.flask_client import OAuth, OAuthError
from authlib.jose.errors import JoseError
from bson import ObjectId
from flask import Blueprint, jsonify, redirect, request, session
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError
from requests.exceptions import RequestException

from database.connection import get_db

PROVIDERS = {
    "google": ("https://accounts.google.com/.well-known/openid-configuration", "openid email profile"),
    "apple": ("https://appleid.apple.com/.well-known/openid-configuration", "openid name email"),
}


def save_user(provider, claims, apple_name):
    identity = {"oauth_provider": provider, "oauth_subject": claims["sub"]}
    user_id = ObjectId()
    name = claims.get("name") if provider == "google" else apple_name
    updates = {}
    if isinstance(name, str) and name.strip():
        updates["display_name"] = " ".join(name.split())[:120]
    email = claims.get("email")
    if isinstance(email, str) and email and claims.get("email_verified") in (True, "true"):
        updates["oauth_email"] = email

    picture = claims.get("picture")
    if provider == "google" and isinstance(picture, str) and picture.startswith("https://"):
        updates["avatar_url"] = picture

    changes = {"$setOnInsert": {
        "_id": user_id,
        "username": f"user-{user_id}",
        "created_at": datetime.now(timezone.utc),
    }}
    if updates:
        changes["$set"] = updates

    users = get_db().users
    try:
        return users.find_one_and_update(
            identity, changes, upsert=True, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError:
        # A concurrent sign-in can create this identity before our upsert completes.
        user = users.find_one_and_update(identity, changes, return_document=ReturnDocument.AFTER)
        if user is None:
            raise
        return user


def read_apple_name():
    try:
        info = json.loads(request.form.get("user", "{}"))
        name = info.get("name", {})
        parts = (name.get("firstName"), name.get("lastName"))
        return " ".join(part for part in parts if isinstance(part, str))
    except (ValueError, AttributeError):
        return None


def register_auth(app):
    origin = os.getenv("AUDITO_ORIGIN", "http://localhost:5173").rstrip("/")
    secure = urlsplit(origin).scheme == "https"
    secret = os.getenv("AUDITO_SESSION_SECRET")
    app.config.update(
        SECRET_KEY=secret,
        SESSION_COOKIE_NAME="audito_session",
        SESSION_COOKIE_SECURE=secure,
        SESSION_COOKIE_HTTPONLY=True,
        # Apple returns via a cross-site POST. Browsers require Secure for SameSite=None.
        SESSION_COOKIE_SAMESITE="None" if secure else "Lax",
    )

    oauth = OAuth(app)
    enabled = []
    for provider, (metadata, scope) in PROVIDERS.items():
        client_id = os.getenv(f"{provider.upper()}_CLIENT_ID")
        client_secret = os.getenv(f"{provider.upper()}_CLIENT_SECRET")
        if secret and client_id and client_secret and (provider != "apple" or secure):
            oauth.register(
                provider, client_id=client_id, client_secret=client_secret,
                server_metadata_url=metadata,
                client_kwargs={"scope": scope, "token_endpoint_auth_method": "client_secret_post"},
            )
            enabled.append(provider)

    auth = Blueprint("auth", __name__, url_prefix="/api/auth")

    @auth.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @auth.get("/session")
    def current_session():
        user = None
        if session.get("user_id"):
            try:
                record = get_db().users.find_one(ObjectId(session["user_id"]))
            except PyMongoError:
                app.logger.error("Could not load the signed-in user from MongoDB.")
                return jsonify(error="Profile is temporarily unavailable."), 503
            if record:
                user = {
                    "id": str(record["_id"]),
                    "name": record.get("display_name"),
                    "email": record.get("oauth_email"),
                    "avatarUrl": record.get("avatar_url"),
                    "provider": record["oauth_provider"],
                }
        return jsonify(user=user, providers=enabled)

    @auth.get("/<provider>/start")
    def start(provider):
        if provider not in enabled:
            return redirect("/signin?error=unavailable")
        client = oauth.create_client(provider)
        callback = f"{origin}/api/auth/{provider}/callback"
        params = {"response_mode": "form_post"} if provider == "apple" else {}
        try:
            return client.authorize_redirect(callback, **params)
        except (OAuthError, RequestException, ValueError):
            return redirect("/signin?error=unavailable")

    @auth.get("/google/callback")
    @auth.post("/apple/callback")
    def callback():
        provider = "apple" if request.method == "POST" else "google"
        if provider not in enabled:
            return redirect("/signin?error=unavailable")
        params = request.form if provider == "apple" else request.args
        if params.get("error"):
            return redirect("/signin?error=cancelled")
        try:
            token = oauth.create_client(provider).authorize_access_token()
            claims = token.get("userinfo")
            if not claims or not claims.get("sub"):
                return redirect("/signin?error=failed")
            name = read_apple_name() if provider == "apple" else None
            user = save_user(provider, claims, name)
        except (OAuthError, JoseError, RequestException, PyMongoError, ValueError) as e:
            app.logger.warning("Sign-in failed for %s: %r", provider, e)
            return redirect("/signin?error=failed")

        session.clear()
        session["user_id"] = str(user["_id"])
        return redirect("/profile", code=303)

    @auth.post("/logout")
    def logout():
        if request.headers.get("Origin") != origin:
            return jsonify(error="Invalid request origin."), 403
        session.clear()
        return "", 204

    app.register_blueprint(auth)
