# Aadhaar & PAN Card Reader — Python Flask App

AI-powered Indian identity document scanner using Claude Vision API.

## Project Structure

```
card_reader/
├── app.py              ← Flask backend (Python)
├── requirements.txt    ← Dependencies
├── README.md
└── templates/
    └── index.html      ← Frontend UI
```

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the server
```bash
python app.py
```

### 3. Open in browser
```
http://localhost:5000
```

### 4. Use the app
- Enter your Anthropic API key in the field
- Upload an Aadhaar or PAN card image (JPG/PNG/WEBP)
- Click **Analyze Card**
- View extracted details: Name, Father Name, DOB, Age, Gender, Card Number

## How It Works

```
Browser (HTML/JS)
    ↓  multipart/form-data (image + api_key)
Flask /analyze route  (app.py)
    ↓  base64 encode image
Anthropic API  (claude-sonnet-4-20250514)
    ↓  JSON response
Python parses JSON + calculates age
    ↓  JSON response
Browser renders result card
```

## Tech Stack

| Layer      | Technology                        |
|------------|-----------------------------------|
| Backend    | Python 3.10+ · Flask              |
| AI Model   | Claude Sonnet 4 (Vision API)      |
| Frontend   | HTML5 · CSS3 · Vanilla JS         |
| API Client | anthropic Python SDK              |

## Notes
- Your API key is used only per-request and never stored
- Images are held in memory only during processing
- Age is calculated server-side in Python using the `datetime` module
- Supports both exact DOB (DD/MM/YYYY) and year-only values
