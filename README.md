# Artham - AI Document Decoder

Upload a photo of a bill, notice or form and get a simple Telugu or English explanation,
key dates and amounts, fee receipt details, risk warnings, a chat to ask follow-up questions,
saved history and a downloadable PDF report.

## Run it
1. Get a free Gemini API key from https://aistudio.google.com/apikey
2. In this folder:
   ```
   pip install -r requirements.txt
   cp .env.example .env        # Windows: copy .env.example .env
   ```
   Open `.env` and paste your key.
3. Start the server:
   ```
   python app.py
   ```
4. Open http://localhost:5000 . To test on your phone, use the same Wi-Fi and open
   `http://<your-computer-ip>:5000` (camera needs HTTPS on some phones; the gallery option always works).

If you see a "model not found" error, set `GEMINI_MODEL` in `.env` to a current Gemini Flash model
(see the model list in Google AI Studio).

## Files
- `app.py` - Flask backend (`/api/analyze`, `/api/chat`), API key stays on the server. Files up to 10 MB.
- `static/index.html` - mobile-first UI (language toggle, result cards, chat, listen, copy)

## Notes
- Accounts/login are optional in the requirements and are not included; history is stored in the browser (localStorage).
- PDF report is built in the browser (html2pdf.js from cdnjs) so Telugu text renders correctly. It needs internet access for that script and the Google Font; if it is blocked, the app falls back to the print dialog (choose "Save as PDF").
- Set `FLASK_DEBUG=1` only on your own machine; debug mode is off by default.

## Deploy (optional)
Render / Railway / Google Cloud Run: set `GEMINI_API_KEY` as an environment variable and run `python app.py`.

## Demo ideas
Electricity bill, bank SMS/notice screenshot, rental agreement page, college fee notice.
