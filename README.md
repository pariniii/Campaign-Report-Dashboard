# Campaign Report

This project contains the campaign report application and related sync utilities.

## Project Structure

- `app.py` - Streamlit or dashboard entry point
- `auto_sync.py` - Automatic sync workflow
- `database.py` - Database access logic
- `sync_google_sheet.py` - Google Sheets synchronization
- `requirements.txt` - Python dependencies

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python app.py
   ```

## Notes

- Keep credentials in the `credentials/` folder and avoid committing sensitive files.
- Review `.gitignore` before committing.
