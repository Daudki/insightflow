"""Run the InsightFlow Flask app from the project root."""

from app.main import app

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=app.config.get("DEBUG", False))
