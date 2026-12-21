import os
import logging
from flask import Flask, request, jsonify
from google import genai

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
from backend.db import init_db
from backend.analytics import forecast_daily_sales, inventory_status

# Configure terminal logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)

logger = logging.getLogger("AgriNexa")

app = Flask(__name__)

# Initialize database
init_db()
logger.info("Agri Nexa database initialized successfully")

# Initialize Gemini client
client = None

if GEMINI_API_KEY and GEMINI_API_KEY != "YOUR_ACTUAL_API_KEY":
    client = genai.Client(api_key=GEMINI_API_KEY)
    logger.info("Gemini AI client initialized")
else:
    logger.warning("Gemini API key is missing or not configured")


@app.get("/api/health")
def health():
    logger.info("Health check requested")
    return jsonify({
        "status": "ok",
        "service": "Agri Nexa API"
    })


@app.post("/api/forecast")
def forecast():
    logger.info("Sales forecast request received")

    body = request.get_json(silent=True) or {}
    rows = body.get("sales", [])
    horizon = int(body.get("horizon", 30))

    if horizon < 1 or horizon > 90:
        logger.warning("Invalid forecast horizon")
        return jsonify({
            "error": "Forecast horizon must be between 1 and 90 days."
        }), 400

    result = forecast_daily_sales(rows, horizon)

    logger.info("Sales forecast generated successfully")
    return jsonify(result)


@app.post("/api/inventory")
def inventory():
    logger.info("Inventory analysis request received")

    body = request.get_json(silent=True) or {}

    result = inventory_status(
        float(body.get("stock", 0)),
        float(body.get("average_daily_sales", 0)),
        int(body.get("lead_days", 3)),
        float(body.get("safety_stock", 2))
    )

    logger.info("Inventory analysis completed")
    return jsonify(result)


@app.post("/api/chat")
def chat():
    logger.info("Gemini chatbot request received")

    body = request.get_json(silent=True) or {}
    message = body.get("message", "").strip()

    if not message:
        return jsonify({"error": "Please enter a question"}), 400

    if client is None:
        logger.error("Gemini client is not configured")
        return jsonify({
            "error": "Gemini API key is not configured."
        }), 503

    try:
        response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
            contents=(
                "You are Agri Nexa, a rural business advisor. "
                "Give simple, practical advice to farmers, grocery "
                "shops, dairy businesses and rural entrepreneurs. "
                "Question: " + message
            )
        )

        logger.info("Gemini response generated successfully")

        return jsonify({
            "reply": response.text
        })

    except Exception:
        logger.exception("Gemini API request failed")
        return jsonify({
            "error": "Unable to get an AI response. Please try again."
        }), 500


if __name__ == "__main__":
    logger.info("====================================")
    logger.info("       AGRI NEXA BACKEND STARTED")
    logger.info("====================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
