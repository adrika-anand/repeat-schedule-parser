
from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime

from parser import parse_schedule
from generator import generate_dates


app = Flask(__name__, static_folder="static")


# -----------------------------------------
# HOME PAGE
# -----------------------------------------

@app.route("/")
def home():

    return send_from_directory(
        app.static_folder,
        "index.html"
    )


# -----------------------------------------
# SCHEDULE API
# -----------------------------------------

@app.route("/api/parse", methods=["POST"])
def api_parse():

    try:

        # Receive frontend data
        data = request.get_json(silent=True) or {}

        text = data.get("text", "").strip()

        n = int(data.get("n", 5))

        # Validate input
        if not text:

            return jsonify({
                "ok": False,
                "message": "Please enter a schedule."
            }), 400

        if not 1 <= n <= 100:

            return jsonify({
                "ok": False,
                "message": "Enter between 1 and 100 occurrences."
            }), 400

        # Get current date and time
        now = datetime.now()

        # ---------------------------------
        # STEP 1: PARSER
        # ---------------------------------

        rule = parse_schedule(text, now.date())

        # ---------------------------------
        # STEP 2: GENERATOR
        # ---------------------------------

        dates, message = generate_dates(
            rule,
            now,
            n
        )

        # ---------------------------------
        # STEP 3: PREPARE RESPONSE
        # ---------------------------------

        formatted_dates = []

        for d in dates:

            formatted_dates.append(
                d.strftime("%A, %d %B %Y - %I:%M %p")
            )

        return jsonify({

            "ok": True,

            "understood": rule,

            "dates": formatted_dates,

            "warnings": rule["warnings"],

            "message": message

        })

    except ValueError as e:

        return jsonify({

            "ok": False,

            "message": str(e)

        }), 400

    except Exception:

        app.logger.exception("Unexpected application error")

        return jsonify({

            "ok": False,

            "message": "Something went wrong. Please try again."

        }), 500


# -----------------------------------------
# RUN SERVER
# -----------------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
