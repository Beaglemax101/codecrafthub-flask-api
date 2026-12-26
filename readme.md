# CodeCraftHub Learning Management System (API)

A lightweight REST API built with Python and Flask that lets developers track courses they plan to learn. Data is stored locally in a JSON file (`courses.json`) with no database, authentication, or user management required.

## Features
- Full CRUD endpoints for courses under `/api/courses`
- Automatic creation and atomic JSON persistence in `courses.json`
- Input validation for required fields, `YYYY-MM-DD` target dates, and allowed statuses (`Not Started`, `In Progress`, `Completed`)
- Clear JSON error responses (`400`, `404`, `500`)
- Optional summary endpoint at `GET /api/courses/stats`

## Project Structure
```text
codecrafthub/
├── app.py              # Flask REST API and validation logic
├── requirements.txt    # Pinned Python dependencies
├── README.md           # Project documentation
├── .gitignore          # Ignored local/virtual-env files
└── courses.json        # Auto-created on first run (stores course records)
```

## Installation
1. Open the `codecrafthub` folder in VS Code and open the integrated terminal.
2. Create and activate a virtual environment (Windows PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install the dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

## Running the Application
Start the Flask server with the virtual environment active:
```powershell
python app.py
```
The API listens on `http://localhost:5000` and creates `courses.json` in the project folder if it does not exist yet.

## API Endpoints
Each course record includes `id` (auto-incrementing integer starting at `1`), `name`, `description`, `target_date` (`YYYY-MM-DD`), `status`, and `created_at` (UTC ISO-8601 timestamp).

- `POST /api/courses` — Create a course (`201 Created`)
- `GET /api/courses` — List all courses and total count (`200 OK`)
- `GET /api/courses/<id>` — Fetch a single course by ID (`200 OK` or `404 Not Found`)
- `PUT /api/courses/<id>` — Update `name`, `description`, `target_date`, or `status` (`200 OK` or `404 Not Found`)
- `DELETE /api/courses/<id>` — Delete a course by ID (`200 OK` or `404 Not Found`)
- `GET /api/courses/stats` — Return total courses and counts grouped by status (`200 OK`)

## Testing Examples
Keep `python app.py` running in one terminal, then run these in a second terminal (on Windows PowerShell, use `curl.exe` rather than the `curl` alias):

```powershell
# Create a course
curl.exe -X POST http://localhost:5000/api/courses -H "Content-Type: application/json" -d "{\"name\":\"Python Basics\",\"description\":\"Learn Python fundamentals\",\"target_date\":\"2026-12-31\",\"status\":\"Not Started\"}"

# List all courses
curl.exe http://localhost:5000/api/courses

# Get one course
curl.exe http://localhost:5000/api/courses/1

# Update status
curl.exe -X PUT http://localhost:5000/api/courses/1 -H "Content-Type: application/json" -d "{\"status\":\"In Progress\"}"

# Check statistics
curl.exe http://localhost:5000/api/courses/stats

# Delete a course
curl.exe -X DELETE http://localhost:5000/api/courses/1
```

Test error handling by sending a missing field or invalid `status` (expect `400`), requesting `/api/courses/999` (expect `404`), and restarting `python app.py` to confirm `courses.json` persists data.

## Troubleshooting
- **`Activate.ps1` blocked in PowerShell:** Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal session, then re-run `.\.venv\Scripts\Activate.ps1`.
- **Port 5000 already in use:** Stop any other Flask/dev process using port 5000, or change the port in `app.py`.
- **Corrupted `courses.json`:** Fix the JSON syntax manually or back up and remove the file so `app.py` recreates an empty `[]` list.