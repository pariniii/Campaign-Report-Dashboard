import schedule
import time
import subprocess

def sync():
    print("Syncing...")
    subprocess.run(["python", "sync_google_sheet.py"])

schedule.every(5).minutes.do(sync)

print("Auto Sync Started")

while True:
    schedule.run_pending()
    time.sleep(1)