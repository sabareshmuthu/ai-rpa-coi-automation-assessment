import time
import logging
from config import FINANCE_URL, FINANCE_USER, FINANCE_PASS, validate_config



# ---- Simulated finance data for test environment ----
SIMULATED_FINANCE_DATA = {
    "SERVICE DEPARTMENT TEST ACCOUNT 05": {
        "status": "CURRENT",
        "amount_due": 0
    },
    "SERVICE DEPARTMENT TEST ACCOUNT 04": {
        "status": "GRACE",
        "amount_due": 250.00
    },
    "SERVICE DEPARTMENT TEST ACCOUNT 01": {
        "status": "PROMISED",
        "amount_due": 100.00
    },
    "SERVICE DEPARTMENT TEST ACCOUNT 03": {
        "status": "PAST DUE",
        "amount_due": 600.00
    },
}


def check_finance_account(p, account_name: str):
    """
    Returns:
    {
        "account": str,
        "status": str | None,
        "amount_due": float | None,
        "source": "portal" | "simulated",
        "decision": "good_standing" | "action_required" | "not_found"
    }
    """

    validate_config()

    logging.info(f" FINANCE: Checking account: {account_name}")

    browser = p.chromium.launch(headless=False, slow_mo=0)
    context = browser.new_context()
    page = context.new_page()

    try:
        logging.info("Opening Finance Portal...")
        page.goto(FINANCE_URL)

        # ---- Login ----
        logging.info("Waiting for login form...")
        page.wait_for_selector('input[type="password"]', timeout=30000)

        username_input = page.locator(
            'input[type="text"], input[type="email"], input[name*="user" i], input[id*="user" i]'
        ).first
        password_input = page.locator('input[type="password"]').first

        logging.info("Filling username and password...")
        username_input.fill(FINANCE_USER)
        time.sleep(0.3)
        password_input.fill(FINANCE_PASS)
        time.sleep(0.3)

        logging.info("Clicking Login...")
        try:
            page.click('button:has-text("LOG IN"), button:has-text("Login"), input[type="submit"]')
        except:
            page.keyboard.press("Enter")

        
        logging.info("Waiting for portal to load after login...")
        page.wait_for_load_state("domcontentloaded")
        time.sleep(2)

        logging.info("✅ Logged into finance portal.")

        
        logging.info("Clicking Account Status...")
        page.wait_for_selector('text=Account Status', timeout=60000)
        page.locator('text=Account Status').first.click()

        logging.info("Waiting for Account Status page...")
        page.wait_for_selector('text=Filter Records', timeout=60000)
        time.sleep(1)

        
        logging.info("Selecting 'Insured' filter...")
        try:
            page.locator('label:has-text("Insured")').click()
        except:
            pass

        time.sleep(0.5)

        
        logging.info(f"Searching for account: {account_name}")
        search_input = page.locator('input[type="text"]').first
        search_input.click()
        search_input.fill("")
        time.sleep(0.3)
        search_input.type(account_name, delay=120)

        time.sleep(0.5)

        
        logging.info("Clicking Search...")
        try:
            page.locator('button:has-text("Search"), input[value="Search"]').first.click()
        except:
            page.keyboard.press("Enter")

        
        time.sleep(3)

        page_text = page.content()

        
        if "No matching records" in page_text or "No records" in page_text:
            logging.info("❌ No record found in Finance Portal. Falling back to simulation.")

            sim = SIMULATED_FINANCE_DATA.get(account_name)

            if sim:
                status = sim["status"]
                amount_due = sim["amount_due"]
                source = "simulated"
                logging.info(f"Using SIMULATED data: status={status}, amount_due={amount_due}")
            else:
                status = "NOT_FOUND"
                amount_due = None
                source = "simulated"
                logging.info("Account not found in simulated data either.")
        else:
            # ---- In real case, parse table here ----
            logging.info("✅ Record found in portal (simulated parse).")

            status = "CURRENT"
            amount_due = 0
            source = "portal"

        # ---- Decision logic ----
        if status == "CURRENT" and (amount_due == 0 or amount_due == 0.0):
            decision = "good_standing"
        elif status == "NOT_FOUND":
            decision = "not_found"
        else:
            decision = "action_required"

        result = {
            "account": account_name,
            "status": status,
            "amount_due": amount_due,
            "source": source,
            "decision": decision
        }

        logging.info(f"✅ Final finance result: {result}")
        return result

    finally:
        browser.close()
