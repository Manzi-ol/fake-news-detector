"""Flask API for the fake news detector.

Project #54 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from detector import analyze, llm_review

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    try:
        result = analyze(text)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    if data.get("use_ai"):
        result["ai_review"] = llm_review(text)
        result["ai_available"] = bool(os.environ.get("OPENAI_API_KEY"))
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", "5000")))