# Quote Generator with History

A modern, responsive web application built with **Python Flask**, **SQLite**, and **HTML/CSS/JavaScript** that fetches inspirational quotes from an external API, prevents duplicate storage, and persists the latest quote history across restarts.

## Features

- **Server-Side Quote Fetching**: Calls the external quotes API exclusively from the Flask backend using `requests` with a 5-second timeout.
- **Persistent SQLite Storage**: Automatically initializes `quotes.db` and stores each quote with `id`, `quote_text`, `author`, and `fetched_at` (UTC ISO-8601 timestamp).
- **Duplicate Prevention**: Enforces a `UNIQUE` constraint on `quote_text` in SQLite so identical quotes are never duplicated in the database.
- **Quote History**: Displays the latest 10 saved quotes in a dedicated history section that persists across application restarts.
- **Graceful Error Handling**: Displays a friendly, dismissible error banner on API timeouts, network failures, or invalid responses while keeping the current quote and saved history intact and functional.
- **Modern Responsive UI**: Glassmorphic quote spotlight card, aurora gradient backdrop, copy-to-clipboard action, loading indicators, subtle hover effects, and mobile-friendly responsive layout.

## Technology Stack

- **Backend**: Python, Flask
- **HTTP Client**: `requests`
- **Database**: SQLite (`sqlite3`)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (Fetch API)
- **External API**: [DummyJSON Random Quote API](https://dummyjson.com/quotes/random)

## Project Structure

```text
Quote Generator with History/
├── app.py                  # Flask server, API integration, and SQLite persistence
├── requirements.txt        # Python dependencies (Flask, requests)
├── quotes.db               # Auto-generated SQLite database (created on first run)
├── README.md               # Project documentation
├── screenshots/            # Application screenshots directory
├── static/
│   ├── style.css           # Inspirational gradient theme and responsive styles
│   └── script.js           # Async quote fetching, UI updates, and error handling
└── templates/
    └── index.html          # Main page template with spotlight card and history
```

## Installation

1. **Ensure Python 3.9+ is installed** on your system.
2. **Navigate to the project directory**:
   ```bash
   cd "Quote Generator with History"
   ```
3. **Create and activate a virtual environment** (recommended):
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

Start the Flask development server:

```bash
python app.py
```

Then open your browser and visit:

```text
http://127.0.0.1:5000
```

## API Details

### External API Used
- **Endpoint**: `GET https://dummyjson.com/quotes/random`
- **Timeout**: `5` seconds (configured in `app.py` via `API_TIMEOUT_SECONDS`)
- **Expected JSON Response**:
  ```json
  {
    "id": 1,
    "quote": "Your heart is the size of an ocean. Go find yourself in its hidden depths.",
    "author": "Rumi"
  }
  ```

### Internal Flask Routes
- `GET /` — Renders the main page (`templates/index.html`) with the latest saved quote and up to 10 recent quotes from SQLite.
- `POST /api/quotes/generate` — Fetches a random quote from DummyJSON via `requests`, saves it to SQLite if unique, and returns the quote, duplicate status, and updated history as JSON. Returns HTTP `502`/`503`/`504` with a friendly error message and existing history if the external API fails or times out.
- `GET /api/quotes/history` — Returns the latest 10 saved quotes and total unique quote count from SQLite as JSON.

### Database Schema (`quotes` table in `quotes.db`)

```sql
CREATE TABLE IF NOT EXISTS quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quote_text TEXT NOT NULL UNIQUE,
    author TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);
```

## Screenshot

Add your captured screenshot of the running application to `screenshots/app-preview.png` and it will render below:

![Quote Generator with History Screenshot](screenshots/app-preview.png)
