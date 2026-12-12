
import os
import re

from dotenv import load_dotenv
from flask import (
    Flask,
    request,
    jsonify,
    send_from_directory,
    redirect,
    url_for,
    session
)
from authlib.integrations.flask_client import OAuth

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    static_folder=None
)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from environment variables.")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true"
)

# --------------------------------------------------
# GOOGLE OAUTH
# --------------------------------------------------

oauth = OAuth(app)

google = oauth.register(
    name="google",
    client_id=os.environ.get("GOOGLE_CLIENT_ID"),
    client_secret=os.environ.get("GOOGLE_CLIENT_SECRET"),
    server_metadata_url=(
        "https://accounts.google.com/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid email profile"
    }
)

# --------------------------------------------------
# WEBSITE ROUTES
# --------------------------------------------------

@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/login")
def login():
    return send_from_directory(BASE_DIR, "login.html")


@app.route("/login/google")
def google_login():

    if not os.environ.get("GOOGLE_CLIENT_ID") or not os.environ.get("GOOGLE_CLIENT_SECRET"):
        return "Google sign-in is not configured.", 503

    redirect_uri = url_for(
        "google_callback",
        _external=True
    )

    return google.authorize_redirect(redirect_uri)


@app.route("/auth/google/callback")
def google_callback():

    try:
        token = google.authorize_access_token()

        user_info = token.get("userinfo")

        if not user_info:
            return "Google account information could not be verified.", 403

        if not user_info.get("email_verified"):
            return "Please use a verified Google account.", 403

        session.clear()

        session["user"] = {
            "name": user_info.get("name"),
            "email": user_info.get("email"),
            "picture": user_info.get("picture")
        }

        return redirect("/")

    except Exception as error:
        app.logger.exception("Google login failed")
        return "Google sign-in failed. Please check the OAuth configuration.", 500


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# --------------------------------------------------
# ACCOUNT API
# --------------------------------------------------

@app.route("/api/user")
def api_user():

    user = session.get("user")

    if not user:
        return jsonify({
            "logged_in": False
        })

    return jsonify({
        "logged_in": True,
        "name": user.get("name"),
        "email": user.get("email"),
        "picture": user.get("picture")
    })


# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

@app.route("/style.css")
def style_css():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def script_js():
    return send_from_directory(BASE_DIR, "script.js")


# --------------------------------------------------
# CAMPAIGN GENERATOR
# --------------------------------------------------

def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


@app.route("/generate", methods=["POST"])
def generate():

    try:
        data = request.get_json(silent=True) or request.form.to_dict()

        client = clean_text(data.get("client"))
        goal = clean_text(data.get("goal"))
        audience = clean_text(data.get("audience"))
        platform = clean_text(data.get("platform"))
        product = clean_text(data.get("product"))
        details = clean_text(data.get("details"))
        style = clean_text(data.get("style")) or "Professional"
        keywords = clean_text(data.get("keywords"))

        if not client or not product or not audience:
            return jsonify({
                "error": "Please complete the brand name, product and target audience."
            }), 400

        if not goal:
            goal = "Brand awareness"

        if not platform:
            platform = "General"

        if not details:
            details = product

        if not keywords:
            keywords = product

        seo_title = f"{product} | {client}"

        meta_description = (
            f"Discover {product} from {client}. "
            f"Explore its benefits and learn more about "
            f"our {goal.lower()} campaign."
        )

        key_features = [
            item.strip()
            for item in re.split(r"[,;\n]+", details)
            if item.strip()
        ]

        if not key_features:
            key_features = [product]

        campaign_content = (
            f"{client} presents {product}!\n\n"
            f"Created for {audience}, this campaign focuses on "
            f"{goal.lower()}.\n\n"
            f"{details}\n\n"
            f"Discover more about {product} and explore what "
            f"{client} has to offer."
        )

        social_content = (
            f"✨ Discover {product} from {client}!\n\n"
            f"Made with {audience} in mind. "
            f"Explore the benefits and discover more today.\n\n"
            f"#{re.sub(r'[^a-zA-Z0-9]', '', client)} "
            f"#{re.sub(r'[^a-zA-Z0-9]', '', product)} "
            f"#Marketing"
        )

        if style.lower() == "luxury":
            campaign_content = (
                f"Experience {product} by {client}.\n\n"
                f"Designed for {audience}, this campaign "
                f"highlights quality, value and distinction.\n\n"
                f"{details}\n\n"
                f"Discover the experience."
            )

        elif style.lower() == "friendly":
            campaign_content = (
                f"Looking for something great? Meet {product} "
                f"from {client}!\n\n"
                f"We created this campaign with {audience} in mind.\n\n"
                f"{details}\n\n"
                f"Take a look and discover more!"
            )

        elif style.lower() == "creative":
            campaign_content = (
                f"Something new is here: {product}!\n\n"
                f"{client} is bringing a fresh idea to {audience}.\n\n"
                f"{details}\n\n"
                f"Explore something different today."
            )

        elif style.lower() == "persuasive":
            campaign_content = (
                f"Discover why {product} from {client} "
                f"deserves your attention.\n\n"
                f"Created for {audience}, this campaign "
                f"highlights the value of choosing the right solution.\n\n"
                f"{details}\n\n"
                f"Find out more today."
            )

        cta = "Discover more today."

        if goal.lower() == "sales":
            cta = "Explore the product and make your next move today."
        elif goal.lower() == "lead generation":
            cta = "Get in touch to learn more."
        elif goal.lower() == "website traffic":
            cta = "Visit our website to explore more."
        elif goal.lower() == "product promotion":
            cta = "Discover the product today."

        result = {
            "client": client,
            "goal": goal,
            "audience": audience,
            "platform": platform,
            "style": style,
            "seo_title": seo_title,
            "meta_description": meta_description,
            "key_features": key_features,
            "campaign_content": campaign_content,
            "social_content": social_content,
            "cta": cta,
            "keywords": keywords
        }

        return jsonify(result)

    except Exception:
        app.logger.exception("Campaign generation failed")

        return jsonify({
            "error": "Something went wrong while generating your campaign."
        }), 500


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "app": "NOVA AI"
    })


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
