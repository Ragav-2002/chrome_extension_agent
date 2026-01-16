# AI Agent Chrome Extension

This project consists of a backend AI agent chatbot using Google's Gemini API with function calling for stock prices, and a Chrome extension UI to interact with it.

## Backend Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Set up your Gemini API key in a `.env` file:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```

3. Run the backend server:
   ```
   python main.py
   ```
   The server will run on `http://localhost:5000`.

## Chrome Extension Setup

1. Open Chrome and go to `chrome://extensions/`.

2. Enable "Developer mode" in the top right.

3. Click "Load unpacked" and select the `chrome-extension` folder.

4. The extension should now appear in your extensions list.

5. Click the extension icon in the toolbar to open the chat popup.

## Usage

- Type a message in the popup (e.g., "What's the stock price of AAPL?").
- Click Send or press Enter.
- The AI agent will respond, using function calling for stock queries.

## Features

- Conversational AI using Gemini 2.5 Flash
- Function calling for real-time stock prices
- Simple chat interface in a Chrome popup
- CORS enabled for local development

## Notes

- Ensure the backend server is running before using the extension.
- The extension communicates with `http://localhost:5000/chat`.
- For production, you would need to host the backend securely and update the fetch URL.