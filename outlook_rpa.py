import os
import time
import shutil
import logging
import pdfplumber
import pytesseract
from PIL import Image
from config import EMAIL_USER, EMAIL_PASS, TEST_RECIPIENT

OUTLOOK_URL = "https://outlook.office.com/mail/"
DOWNLOAD_DIR = "./downloads"
SCREENSHOT_PATH = "./downloads/preview.png"

TEST_ACCOUNTS = [
    "SERVICE DEPARTMENT TEST ACCOUNT 01",
    "SERVICE DEPARTMENT TEST ACCOUNT 02",
    "SERVICE DEPARTMENT TEST ACCOUNT 03",
    "SERVICE DEPARTMENT TEST ACCOUNT 04",
    "SERVICE DEPARTMENT TEST ACCOUNT 05",
]

# ------------------ Helpers ------------------

def ensure_download_dir():
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)

def detect_account(text: str):
    if not text:
        return None
    text_upper = text.upper()
    for acc in TEST_ACCOUNTS:
        if acc in text_upper:
            return acc
    return None

# ------------------ Outlook Session ------------------

def start_outlook_and_get_page(playwright):
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()

    logging.info("Opening Outlook Web...")
    page.goto(OUTLOOK_URL)

    page.wait_for_selector('input[type="email"]', timeout=30000)
    page.fill('input[type="email"]', EMAIL_USER)
    page.click('input[type="submit"]')

    page.wait_for_selector('input[type="password"]', timeout=30000)
    page.fill('input[type="password"]', EMAIL_PASS)
    page.click('input[type="submit"]')

    try:
        page.wait_for_selector("text=Yes", timeout=10000)
        page.click("text=Yes")
    except:
        pass

    logging.info("⚠️ If OTP is required, complete it manually.")
    page.wait_for_selector("div[data-convid]", timeout=180000)
    time.sleep(5)

    return browser, context, page

# ------------------ Inbox Navigation ------------------

def open_first_message(page):
    page.bring_to_front()
    page.wait_for_timeout(3000)

    messages = page.locator("div[data-convid]")
    if messages.count() == 0:
        return False

    messages.first.click()
    page.wait_for_timeout(5000)
    return True

def detect_account_from_current_email(page):
    try:
        body = page.locator('div[role="document"]').inner_text()
    except:
        body = ""

    return detect_account(body)

# ------------------ Metadata Extractors ------------------

def get_current_email_subject(page):
    try:
        candidates = page.locator(
            "h1, div[role='heading'], div[aria-label*='Subject'], span[aria-label*='Subject']"
        )

        if candidates.count() > 0:
            text = candidates.first.inner_text().strip()
            if text:
                return text

        title = page.title()
        if title:
            return title.replace(" - Outlook", "").strip()

        logging.warning("⚠️ Subject not found, returning empty.")
        return ""

    except Exception as e:
        logging.warning(f"⚠️ Could not read email subject: {e}")
        return ""

def get_current_email_sender(page):
    try:
        sender = page.locator(
            "span[aria-label^='From'], div[aria-label^='From'], span[title^='From'], div[title^='From']"
        ).first.inner_text()
        return sender.strip()
    except Exception as e:
        logging.warning(f"⚠️ Could not read email sender: {e}")
        return ""

# ------------------ Actions ------------------

def _focus_reading_pane(page):
    try:
        page.locator("div[role='main']").click(timeout=5000)
    except:
        pass
    page.wait_for_timeout(1500)

def reply_to_current_email(page, body: str):
    logging.info(" Replying (keyboard-only, no clicks)...")

    page.bring_to_front()
    page.wait_for_timeout(2000)

    page.keyboard.press("r")
    page.wait_for_timeout(3000)

    logging.info(" Typing reply body...")
    page.keyboard.type(body, delay=20)

    page.wait_for_timeout(1000)

    logging.info("📤 Sending reply...")
    page.keyboard.press("Meta+Enter")

    page.wait_for_timeout(8000)
    logging.info("✅ Reply sent.")

def forward_current_email(page):
    logging.info(" Forwarding via Cmd+Shift+F (keyboard-only, controlled fields)...")

    page.bring_to_front()
    page.wait_for_timeout(2000)

    # Open Forward
    page.keyboard.press("Meta+Shift+F")

    # Wait for forward compose to open
    page.wait_for_timeout(4000)

    logging.info(" Typing recipient in To field...")

    # 1) Type recipient email in TO field
    recipient = TEST_RECIPIENT
    page.keyboard.type(recipient, delay=20)

    page.wait_for_timeout(1000)

    # 2) Press TAB to move from TO -> CC -> Subject -> Body
    page.keyboard.press("Tab")   # TO -> CC
    page.wait_for_timeout(300)
    page.keyboard.press("Tab")   # CC -> Subject
    page.wait_for_timeout(300)
    page.keyboard.press("Tab")   # Subject -> Body
    page.wait_for_timeout(500)

    logging.info(" Typing forward message in body...")

    forward_body = (
        "Identified the CAL – Blanket AI tag in NowCerts.\n"
        "Review required. See the forwarded email below.\n\n"
    )

    page.keyboard.type(forward_body, delay=20)

    page.wait_for_timeout(1000)

    logging.info(" Sending forward...")
    page.keyboard.press("Meta+Enter")

    page.wait_for_timeout(8000)
    logging.info("✅ Forward sent.")

def move_current_email_to_folder(page, folder_name: str):
    logging.info(f"📁 Moving email to: {folder_name} (keyboard-only)")

    page.bring_to_front()
    page.wait_for_timeout(2000)

    page.keyboard.press("v")
    page.wait_for_timeout(3000)

    page.keyboard.type(folder_name, delay=120)
    page.wait_for_timeout(1000)

    page.keyboard.press("Enter")
    page.wait_for_timeout(5000)

    logging.info("✅ Email moved.")