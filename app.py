
from flask import Flask, request, jsonify, send_from_directory
from pathlib import Path
import re
from spellchecker import SpellChecker

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent

# SPELL CHECKER
spell = SpellChecker()

CUSTOM_WORDS = {
    "bluetooth", "wifi", "wi-fi", "usb", "oled",
    "amoled", "led", "lcd", "iphone", "android",
    "laptop", "smartphone", "earbuds", "headphones",
    "cancellation", "cancelation", "wireless", "battery",
    "audio", "mah", "gb", "tb", "hd", "uhd",
    "shopify", "instagram", "amazon"
}

spell.word_frequency.load_words(CUSTOM_WORDS)

# Known corrections for common product terminology.
FIXES = {
    "cancelation": "cancellation",
    "bluetooth": "Bluetooth",
    "wirless": "wireless",
    "batterry": "battery",
    "batery": "battery",
    "headfone": "headphone",
    "headfones": "headphones",
    "noice": "noise",
    "cancellaton": "cancellation"
}


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/style.css")
def style():
    return send_from_directory(BASE_DIR, "style.css")


@app.route("/script.js")
def script():
    return send_from_directory(BASE_DIR, "script.js")


def clean_text(value):
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def correct_spelling(text):
    if not text:
        return text

    def correct_word(match):
        word = match.group(0)
        lower = word.lower()

        # Apply known product spelling corrections.
        if lower in FIXES:
            corrected = FIXES[lower]
            return corrected.capitalize() if word[0].isupper() else corrected

        if len(lower) <= 2 or lower in CUSTOM_WORDS:
            return word

        if lower in spell:
            return word

        suggestion = spell.correction(lower)

        if not suggestion:
            return word

        # Avoid uncertain corrections.
        if len(lower) - len(suggestion) > 1:
            return word

        if word[0].isupper():
            return suggestion.capitalize()

        return suggestion

    return re.sub(r"[A-Za-z]+", correct_word, text)


def extract_features(details, keywords):
    combined = []
    sources = [details]

    if isinstance(keywords, list):
        sources.extend(keywords)
    elif isinstance(keywords, str):
        sources.append(keywords)

    for source in sources:
        if not source:
            continue

        parts = re.split(r"[,;\n]+", str(source))

        for part in parts:
            feature = clean_text(part)
            feature = re.sub(r"^[\s•\-*]+", "", feature)
            feature = correct_spelling(feature)

            if feature and feature.lower() not in [
                item.lower() for item in combined
            ]:
                combined.append(feature)

    return combined[:10]


def get_category(keywords, platform):
    if keywords:
        return keywords[0]

    if platform == "Instagram":
        return "product discovery"

    return "product features"


def make_description(name, features, tone, version, platform):
    feature_text = ", ".join(features)

    openings = {
        "Professional": f"{name} brings together a practical selection of product features.",
        "Persuasive": f"Discover what makes {name} worth exploring.",
        "Creative": f"Meet {name}, a product designed around its key features.",
        "Friendly": f"Get to know {name} and explore what it offers.",
        "Luxury": f"Explore {name}, with attention to its distinctive features."
    }

    opening = openings.get(tone, openings["Professional"])

    if version == "Professional":
        description = (
            f"{opening} "
            f"Its listed features include {feature_text}. "
            f"Review the product specifications to understand "
            f"whether it meets your requirements."
        )

    elif version == "Persuasive":
        description = (
            f"{opening} "
            f"With features such as {feature_text}, "
            f"{name} offers several details worth considering. "
            f"Explore the specifications and compare your options "
            f"to find the right product for your needs."
        )

    else:
        description = (
            f"Explore {name} and learn more about its product features. "
            f"Key specifications include {feature_text}. "
            f"Review the product information and compare its features "
            f"when considering your options."
        )

    platform_notes = {
        "Amazon": "Review the listing for complete specifications.",
        "Shopify": "Explore the product information in this store.",
        "Instagram": "Discover the product and explore its features.",
        "General": ""
    }

    note = platform_notes.get(platform, "")

    if note:
        description += " " + note

    return description


def make_meta_description(name, features, version):
    selected = ", ".join(features[:3])

    if version == "Professional":
        text = (
            f"Explore {name} and its key features, including "
            f"{selected}. Review the product details."
        )

    elif version == "Persuasive":
        text = (
            f"Discover {name}, explore its {selected} features, "
            f"and see whether it suits your needs."
        )

    else:
        text = (
            f"Learn about {name}, its product features, "
            f"and key specifications such as {selected}."
        )

    return text[:160].rstrip()


def generate_results(name, details, tone, platform, keywords):
    features = extract_features(details, keywords)

    if not features:
        features = ["Product information provided by the seller"]

    category = get_category(keywords, platform)

    versions = [
        {
            "version": "Professional",
            "type": "Professional",
            "seo_title": f"{name} | Product Features",
            "meta_description": make_meta_description(
                name, features, "Professional"
            ),
            "description": make_description(
                name, features, tone, "Professional", platform
            )
        },
        {
            "version": "Persuasive",
            "type": "Persuasive",
            "seo_title": f"Discover {name} | {category}",
            "meta_description": make_meta_description(
                name, features, "Persuasive"
            ),
            "description": make_description(
                name, features, tone, "Persuasive", platform
            )
        },
        {
            "version": "SEO Optimized",
            "type": "SEO Optimized",
            "seo_title": f"{name} - Features & Benefits",
            "meta_description": make_meta_description(
                name, features, "SEO Optimized"
            ),
            "description": make_description(
                name, features, tone, "SEO Optimized", platform
            )
        }
    ]

    for result in versions:
        result["features"] = features

    return versions


@app.route("/generate", methods=["POST"])
def generate():
    try:
        data = request.get_json(silent=True) or {}

        name = clean_text(data.get("name", ""))
        details = clean_text(data.get("details", ""))
        tone = clean_text(data.get("tone", "Professional"))
        platform = clean_text(data.get("platform", "General"))
        keywords_text = clean_text(data.get("keywords", ""))

        if not name:
            return jsonify({
                "error": "Please enter a product name."
            }), 400

        allowed_tones = [
            "Professional", "Creative", "Luxury",
            "Friendly", "Persuasive"
        ]

        allowed_platforms = [
            "General", "Amazon", "Shopify", "Instagram"
        ]

        if tone not in allowed_tones:
            tone = "Professional"

        if platform not in allowed_platforms:
            platform = "General"

        keywords = [
            clean_text(item)
            for item in re.split(r"[,;\n]+", keywords_text)
            if clean_text(item)
        ]

        results = generate_results(
            name, details, tone, platform, keywords
        )

        return jsonify({"results": results})

    except Exception as error:
        print("Generation error:", repr(error))

        return jsonify({
            "error": "Something went wrong while generating content."
        }), 500


if __name__ == "__main__":
    print("NOVA AI is starting...")
    app.run(host="127.0.0.1", port=5000, debug=True)
