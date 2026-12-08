# Artham (అర్థం) - AI Document Decoder

Artham helps people understand official documents such as fee receipts, notices, bills and letters. Upload a document and get a simple explanation in **Telugu or English**, with the key dates, amounts and warnings pulled out for you.

**Live demo:** https://artham-aoki.onrender.com

> The first load on the free hosting plan can take 30-60 seconds while the server wakes up.

## Problem

Official documents are often written in formal language that is hard to follow, especially when the reader is more comfortable in Telugu. Missing a due date or misreading an amount can lead to penalties or confusion. Artham explains the document in plain language so the reader knows what it says and what to do next.

## Features

- **Upload or capture**: PDF, Word (.docx), JPG, PNG, or a photo taken with the camera (up to 10 MB)
- **AI analysis**: Google Gemini reads the document and writes a simple summary
- **Key information**: important details, dates and amounts listed clearly
- **Fee receipt details**: student name, college, receipt number, total fee, paid, due, payment date and status
- **Telugu and English**: switch the language at any time
- **Ask questions**: chat with the document to ask follow-up questions
- **Warnings and next steps**: highlights risks and what the reader should do
- **Analysis history**: previous analyses are saved in the browser
- **PDF report**: download the result as a PDF, including Telugu text
- **Listen and copy**: read the summary aloud or copy it
- **Clear errors**: friendly messages for unsupported or oversized files

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| AI | Google Gemini API |
| Frontend | HTML, CSS, JavaScript (single page, mobile friendly) |
| PDF report | html2pdf.js |
| Hosting | Render |

## Project structure

```
Artham/
├── app.py              # Flask backend: /api/analyze and /api/chat
├── requirements.txt    # Python dependencies
├── .env.example        # Example environment variables
├── README.md
└── static/
    └── index.html      # User interface
```

## Run locally

1. Get a free Gemini API key from https://aistudio.google.com/apikey
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create your environment file:
   ```
   cp .env.example .env        # Windows: copy .env.example .env
   ```
   Open `.env` and add your key:
   ```
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
4. Start the server:
   ```
   python app.py
   ```
5. Open http://localhost:5000

If you see a "model not found" error, set `GEMINI_MODEL` to a current Gemini Flash model listed in Google AI Studio.

## Deploy on Render

1. Create a new **Web Service** from this repository (branch `main`).
2. Build command: `pip install -r requirements.txt`
3. Start command: `python app.py`
4. Add environment variables: `GEMINI_API_KEY` and `GEMINI_MODEL`.
5. Deploy.

## Privacy and security

- The API key stays on the server and is never sent to the browser.
- Analysis history is stored only in the user's own browser (localStorage).
- Never commit your real `.env` file. Only `.env.example` belongs in the repository.

## Limitations

- AI explanations are for guidance only. Always verify important details with the issuing office.
- Login is optional in the requirements and is not included in this version.
- The PDF report needs internet access to load html2pdf.js and the Google Fonts. If blocked, the app falls back to the browser print dialog (choose "Save as PDF").

## Demo ideas

College fee receipt, electricity bill, bank notice, rental agreement page.

## Acknowledgements

Built for the PromptWars x Narayana vibe coding hackathon.
