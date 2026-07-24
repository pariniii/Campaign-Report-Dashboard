import gspread
import pandas as pd
from oauth2client.service_account import ServiceAccountCredentials
from sqlalchemy import create_engine

# ==========================================
# GOOGLE SHEETS AUTHENTICATION
# ==========================================

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

creds = ServiceAccountCredentials.from_json_keyfile_name(
    r"credentials/creditas-campaign-dashboard-53fdcbf38be1.json",
    scope
)

client = gspread.authorize(creds)

# ==========================================
# OPEN GOOGLE SHEET
# ==========================================

# Replace with your exact Google Sheet name
SPREADSHEET_NAME = "test_sheet"

spreadsheet = client.open(SPREADSHEET_NAME)

print(f"Connected to Google Sheet: {SPREADSHEET_NAME}")

# ==========================================
# MYSQL CONNECTION
# ==========================================

engine = create_engine(
    "mysql+pymysql://root:flower1234%24%24@localhost:3306/campaign_report"
)

print("Connected to MySQL")

# ==========================================
# SYNC ALL SHEETS TO MYSQL
# ==========================================

worksheets = spreadsheet.worksheets()

for ws in worksheets:

    sheet_name = ws.title

    print(f"\nSyncing: {sheet_name}")

    data = ws.get_all_records()

    if not data:
        print(f"Skipped empty sheet: {sheet_name}")
        continue

    df = pd.DataFrame(data)

    # Clean table name
    table_name = (
        sheet_name.lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
    )

    # Upload to MySQL
    df.to_sql(
        table_name,
        con=engine,
        if_exists="replace",
        index=False
    )

    print(f"✓ Updated table: {table_name}")

print("\n================================")
print("ALL SHEETS SYNCED SUCCESSFULLY")
print("================================")