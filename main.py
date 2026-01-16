"""Simple chat agent with persistent history and stock lookup.

This module exposes a small Flask API used by the extension. It
persists conversation history to `history.json` so the agent can
remember prior messages across restarts, and it provides a helper to
fetch live stock prices using `yfinance`.
"""

import json
import os
from typing import Any, Dict, List

from dotenv import load_dotenv
import yfinance as yf

import google.generativeai as genai
from flask import Flask, request, jsonify
from flask_cors import CORS


load_dotenv()


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
HISTORY_PATH = os.path.join(os.path.dirname(__file__), "history.json")


if not GEMINI_API_KEY:
    raise ValueError("Gemini API key not found in environment")


genai.configure(api_key=GEMINI_API_KEY)


def load_history() -> List[Dict[str, Any]]:
    """Load conversation history from disk, return empty list on failure."""
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_history(history: List[Dict[str, Any]]) -> None:
    """Persist conversation history to disk (best-effort)."""
    try:
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception:
        # Don't crash the server if saving fails; history remains in memory
        pass


def get_stock_price(query: str) -> Dict[str, Any]:
    """Fetch stock data for a symbol or company name using yfinance.

    The function normalizes the query and returns a structured dict with
    `symbol`, `price`, and `currency`, or an `error` key on failure.
    """
    query = (query or "").strip().upper()
    if not query:
        return {"error": "Empty symbol provided"}

    try:
        ticker = yf.Ticker(query)
        # fast_info is lighter-weight for current price data
        fast_info = getattr(ticker, "fast_info", None) or {}

        # lastPrice is provided by yfinance.fast_info in many cases
        price = fast_info.get("lastPrice")
        currency = fast_info.get("currency") or "USD"

        # Fallback: try history if fast_info missing
        if price is None:
            hist = ticker.history(period="1d")
            if not hist.empty:
                price = float(hist['Close'].iloc[-1])

        if price is None:
            return {"error": f"Price data not available for '{query}'"}

        # Use ticker.info symbol if available; otherwise echo query
        info = getattr(ticker, "info", {}) or {}
        symbol = info.get("symbol") or query

        return {"symbol": symbol, "price": float(price), "currency": currency}
    except Exception as exc:
        return {"error": f"Could not fetch stock data for '{query}': {exc}"}


# Register tools with Gemini (function declaration only)
tools = [
    {
        "function_declarations": [
            {
                "name": "get_stock_price",
                "description": "Fetch live stock price for a given stock symbol (e.g., AAPL).",
                "parameters": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            }
        ]
    }
]


model = genai.GenerativeModel("models/gemini-2.5-flash", tools=tools)


# Load persistent history on startup
history: List[Dict[str, Any]] = load_history()


app = Flask(__name__)
CORS(app)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    user_message = data.get("message", "")
    if not user_message:
        return jsonify({"error": "No message provided"}), 400
    reply = chat_with_agent(user_message)
    return jsonify({"response": reply})


@app.route("/stock", methods=["GET"])
def stock_endpoint():
    """Simple HTTP endpoint to fetch a stock by `symbol` query param."""
    symbol = request.args.get("symbol", "")
    if not symbol:
        return jsonify({"error": "Missing 'symbol' query parameter"}), 400
    result = get_stock_price(symbol)
    return jsonify(result)


def chat_with_agent(user_message: str) -> str:
    """Send message to Gemini with tool support and maintain persistent history.

    The function appends user messages and tool exchanges to `history`, saves
    the history file, and returns the model's textual reply.
    """
    # Add user message to history in Gemini's expected shape
    history.append({"role": "user", "parts": [{"text": user_message}]})
    save_history(history)

    # Ask the model to generate content based on the conversation history
    response = model.generate_content(history)

    # Handle a potential tool call from the model
    candidate = response.candidates[0]
    part0 = candidate.content.parts[0]

    if getattr(part0, "function_call", None):
        tool_call = part0.function_call
        if tool_call.name == "get_stock_price":
            query = tool_call.args.get("query", "")
            result = get_stock_price(query)

            # Record model's function call and the function response
            history.append({"role": "model", "parts": [{"function_call": tool_call}]})
            history.append({"role": "function", "parts": [{"function_response": {"name": tool_call.name, "response": result}}]})
            save_history(history)

            # Ask the model to produce a final answer now that the function ran
            final_response = model.generate_content(history)
            # record and return final_text (use .text when available)
            text = getattr(final_response, "text", None) or getattr(final_response, "candidates", [])[0].text
            history.append({"role": "model", "parts": [{"text": text}]})
            save_history(history)
            return text

    # No tool call: use direct text reply
    text = getattr(response, "text", None) or getattr(response.candidates[0], "text", "")
    history.append({"role": "model", "parts": [{"text": text}]})
    save_history(history)
    return text


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)