"""Artham - AI Document Decoder (backend)."""
import base64, json, os
from io import BytesIO
from pathlib import Path

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from docx import Document

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

app = Flask(__name__, static_folder="static")
# Gemini inline uploads must stay under ~20 MB *after* base64 (+33%), so cap files at 10 MB.
MAX_MB = 10
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

LANG_NAME = {"te": "Telugu (everyday spoken Telugu, simple words)", "en": "simple English"}

SYSTEM = """You are Artham, a kind helper who explains official documents (bills, bank notices,
loan agreements, government forms, legal letters) to people with little formal education.
Use very simple words, short sentences, no jargon. Never invent facts that are not in the document.
If something is unclear or unreadable, say so. Keep numbers, dates and names exactly as written."""

ANALYZE_PROMPT = """Read the complete uploaded document and explain it in {lang}.
Return ONLY valid JSON with exactly these keys:
{{"document_type": "", "plain_summary": "2-3 simple sentences",
"key_details": [{{"label": "", "value": ""}}],
"important_dates": [{{"label": "", "value": ""}}],
"important_amounts": [{{"label": "", "value": ""}}],
"amount_due": "", "deadline": "",
"what_to_do": ["short step"], "warnings": ["risky clause, penalty or unusual charge"],
"fee_receipt": {{"is_fee_receipt": false, "student_name": "", "college_name": "", "receipt_number": "",
  "total_fee": "", "amount_paid": "", "amount_due": "", "payment_date": "",
  "payment_status": "paid|partial|unpaid|unknown"}},
"confidence": "high|medium|low"}}
Rules:
- important_dates / important_amounts: list every date and money amount that matters, each with a short label.
- fee_receipt: set is_fee_receipt to true and fill the fields ONLY if the document is a school or college
  fee receipt or fee notice. Otherwise set is_fee_receipt to false and leave all other fee_receipt values "".
  Copy student_name, college_name, receipt_number, amounts and dates exactly as written (do not translate them).
  payment_status must be exactly one of paid, partial, unpaid, unknown (English). Use "" for a field that is not in the document.
- Use "" or [] when something is not in the document. Set confidence to "low" if the image is blurry,
  cropped or hard to read. Write every other text value in {lang} (keep confidence and payment_status in English)."""


def gemini(parts, system=SYSTEM, as_json=False):
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.3},
    }
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    r = requests.post(URL, headers={"x-goog-api-key": API_KEY}, json=body, timeout=90)
    if r.status_code != 200:
        raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:300]}")
    data = r.json()
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise RuntimeError("The AI returned no answer. Try a clearer photo.")


def parse_json(text):
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(text)


FEE_KEYS = ["student_name", "college_name", "receipt_number", "total_fee",
            "amount_paid", "amount_due", "payment_date", "payment_status"]


def normalise(d):
    """Make sure every key the UI expects exists, whatever the model returned."""
    if not isinstance(d, dict):
        raise json.JSONDecodeError("not an object", "", 0)
    for k in ("document_type", "plain_summary", "amount_due", "deadline", "confidence"):
        d[k] = d.get(k) or ""
    for k in ("key_details", "important_dates", "important_amounts", "what_to_do", "warnings"):
        if not isinstance(d.get(k), list):
            d[k] = []
    fee = d.get("fee_receipt") if isinstance(d.get("fee_receipt"), dict) else {}
    fee = {k: str(fee.get(k) or "") for k in FEE_KEYS} | {"is_fee_receipt": bool(fee.get("is_fee_receipt"))}
    if fee["payment_status"].lower() not in ("paid", "partial", "unpaid", "unknown"):
        fee["payment_status"] = "unknown" if fee["is_fee_receipt"] else ""
    else:
        fee["payment_status"] = fee["payment_status"].lower()
    d["fee_receipt"] = fee
    return d


@app.errorhandler(413)
def too_large(_e):
    return jsonify(error=f"File is too large. Please upload a file smaller than {MAX_MB} MB."), 413


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.post("/api/analyze")
def analyze():
    """Accept a complete PDF, DOCX, or a single image using multipart form data."""
    uploaded = request.files.get("file")
    lang = request.form.get("lang", "te")
    if not uploaded or not uploaded.filename:
        return jsonify(error="Please choose a PDF, Word document or image."), 400

    filename = uploaded.filename
    ext = Path(filename).suffix.lower()
    file_bytes = uploaded.read()
    if not file_bytes:
        return jsonify(error="The selected file is empty."), 400

    prompt = {"text": ANALYZE_PROMPT.format(lang=LANG_NAME.get(lang, LANG_NAME["en"]))}
    try:
        if ext == ".pdf":
            parts = [prompt, {"inline_data": {
                "mime_type": "application/pdf",
                "data": base64.b64encode(file_bytes).decode("ascii")
            }}]
        elif ext == ".docx":
            document = Document(BytesIO(file_bytes))
            text_chunks = [p.text.strip() for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        text_chunks.append(" | ".join(cells))
            extracted = "\n".join(text_chunks).strip()
            if not extracted:
                return jsonify(error="No readable text was found in this Word document."), 400
            parts = [prompt, {"text": "Complete Word document text:\n" + extracted[:100000]}]
        elif ext in {".jpg", ".jpeg", ".png", ".webp"}:
            mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".png": "image/png", ".webp": "image/webp"}[ext]
            parts = [prompt, {"inline_data": {
                "mime_type": mime,
                "data": base64.b64encode(file_bytes).decode("ascii")
            }}]
        else:
            return jsonify(error="Unsupported file type. Upload PDF, DOCX, JPG, JPEG, PNG or WEBP."), 400

        for attempt in range(2):
            try:
                return jsonify(normalise(parse_json(gemini(parts, as_json=True))))
            except json.JSONDecodeError:
                if attempt == 1:
                    raise RuntimeError("Could not read the AI answer. Please try again.")
    except Exception as e:
        return jsonify(error=str(e)), 500


@app.post("/api/chat")
def chat():
    d = request.get_json(force=True)
    lang = LANG_NAME.get(d.get("lang", "te"), LANG_NAME["en"])
    history = "\n".join(f"{m['role']}: {m['text']}" for m in d.get("history", [])[-6:])
    prompt = (f"Here is the explained document (JSON):\n{json.dumps(d.get('doc', {}), ensure_ascii=False)}\n\n"
              f"Earlier chat:\n{history}\n\nUser question: {d.get('question', '')}\n\n"
              f"Answer in {lang}, in 1-4 short sentences. Use only the document. "
              "If the document does not say, tell the user to check with the official office.")
    try:
        return jsonify(answer=gemini([{"text": prompt}]).strip())
    except Exception as e:
        return jsonify(error=str(e)), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)),
            debug=os.getenv("FLASK_DEBUG", "0") == "1")
