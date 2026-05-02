import os
import base64
import json
from datetime import date
from flask import Flask, render_template, request, jsonify
import anthropic

app = Flask(__name__)

SYSTEM_PROMPT = """You are an expert Indian identity document OCR agent.
Analyze the image and respond ONLY with a valid JSON object — no markdown, no preamble, no explanation.

First, determine if the image is an Aadhaar card or PAN card.
- If it is NEITHER, respond: {"valid": false, "reason": "Not an Aadhaar or PAN card. Detected: <what you see>"}
- If it IS a valid card, respond with:
{
  "valid": true,
  "card_type": "AADHAAR" or "PAN",
  "name": "<full name on card or null>",
  "father_name": "<father name if present or null>",
  "dob": "<date of birth as found on card, e.g. DD/MM/YYYY or YYYY or null>",
  "dob_year_only": <true if only year is available, false otherwise>,
  "gender": "<MALE/FEMALE/OTHER or null>",
  "aadhaar_number": "<12 digit number formatted as XXXX XXXX XXXX or null>",
  "pan_number": "<10 char PAN or null>",
  "address": "<address if visible on aadhaar, null otherwise>"
}
Return ONLY the JSON. No markdown fences."""


def calculate_age(dob: str, year_only: bool) -> str | None:
    """Calculate age from DOB string."""
    today = date.today()
    try:
        if year_only:
            birth_year = int(dob.strip())
            return f"{today.year - birth_year} years (approx.)"

        # Try DD/MM/YYYY or YYYY-MM-DD
        parts = dob.replace("-", "/").split("/")
        if len(parts) == 3:
            if len(parts[0]) == 4:  # YYYY/MM/DD
                y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            else:  # DD/MM/YYYY
                d, m, y = int(parts[0]), int(parts[1]), int(parts[2])

            birth_date = date(y, m, d)
            age = today.year - birth_date.year
            if (today.month, today.day) < (birth_date.month, birth_date.day):
                age -= 1
            return f"{age} years"
        elif len(parts) == 1:
            birth_year = int(parts[0])
            return f"{today.year - birth_year} years (approx.)"
    except Exception:
        return None
    return None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        # Get API key and file from request
        api_key = request.form.get("api_key", "").strip()
        if not api_key:
            return jsonify({"error": "API key is required"}), 400

        file = request.files.get("image")
        if not file:
            return jsonify({"error": "No image uploaded"}), 400

        # Read and encode image
        image_bytes = file.read()
        if len(image_bytes) > 10 * 1024 * 1024:
            return jsonify({"error": "File too large. Max 10MB."}), 400

        image_b64 = base64.standard_b64encode(image_bytes).decode("utf-8")
        media_type = file.content_type or "image/jpeg"

        # Call Claude API
        client = anthropic.Anthropic(api_key=api_key)

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_b64,
                            },
                        },
                        {
                            "type": "text",
                            "text": "Read this identity card and extract all information in JSON format as instructed.",
                        },
                    ],
                }
            ],
        )

        raw_text = message.content[0].text.strip()
        clean_json = raw_text.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean_json)

        # If valid, calculate age server-side
        if parsed.get("valid") and parsed.get("dob"):
            parsed["age"] = calculate_age(parsed["dob"], parsed.get("dob_year_only", False))
        else:
            parsed["age"] = None

        return jsonify({"success": True, "data": parsed, "raw": clean_json})

    except anthropic.AuthenticationError:
        return jsonify({"error": "Invalid API key. Please check and try again."}), 401
    except anthropic.RateLimitError:
        return jsonify({"error": "Rate limit reached. Please wait a moment and retry."}), 429
    except json.JSONDecodeError:
        return jsonify({"error": "Could not parse AI response. Please try again."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
