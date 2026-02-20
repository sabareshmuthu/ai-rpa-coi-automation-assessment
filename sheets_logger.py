import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

SHEET_NAME = "COI Automation Log"
CREDENTIALS_FILE = "service_account.json"

def get_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open(SHEET_NAME).sheet1
    return sheet

def log_to_sheet(run_id, case_id, account, sender, subject, flow, decision, action, status, notes=""):
    sheet = get_sheet()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    row = [
        timestamp,
        run_id,
        case_id,
        account,
        sender,
        subject,
        flow,
        decision,
        action,
        status,
        notes
    ]

    sheet.append_row(row)