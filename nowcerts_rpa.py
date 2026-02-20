import time
import logging
from config import NOWCERTS_URL, NOWCERTS_USER, NOWCERTS_PASS



TAG_NAME = "CAL - Blanket AI"

def check_cal_blanket_tag(p, account_name: str) -> bool:
    logging.info(f" NOWCERTS: Checking tag for account: {account_name}")

    browser = p.chromium.launch(headless=False, slow_mo=150)
    context = browser.new_context()
    page = context.new_page()

    try:
        logging.info("Opening NowCerts...")
        page.goto(NOWCERTS_URL)

        
        logging.info("Waiting for login form...")
        page.wait_for_selector('input[type="password"]', timeout=30000)

        username_input = page.locator(
            'input[type="text"], input[type="email"], input[name*="User"], input[id*="User"]'
        ).first
        password_input = page.locator('input[type="password"]').first

        logging.info("Filling username and password (1st attempt)...")
        username_input.fill(NOWCERTS_USER)
        time.sleep(0.5)
        password_input.fill(NOWCERTS_PASS)
        time.sleep(0.5)

        logging.info("Clicking Login (1st attempt)...")
        try:
            page.click('button:has-text("Login")')
        except:
            try:
                page.click('input[value="Login"]')
            except:
                page.keyboard.press("Enter")

        time.sleep(3)

        
        if page.locator('input[type="password"]').is_visible():
            logging.info(" Login not completed, re-entering password (2nd attempt)...")
            password_input = page.locator('input[type="password"]').first
            password_input.fill(NOWCERTS_PASS)
            time.sleep(0.5)
            page.keyboard.press("Enter")

        # ---- Wait for dashboard ----
        logging.info("Waiting for dashboard to load...")
        try:
            page.wait_for_url("**/Dashboard**", timeout=60000)
        except:
            pass

        page.wait_for_load_state("networkidle")
        time.sleep(3)

        logging.info("✅ Logged in successfully.")

        # ---- GLOBAL SEARCH ----
        logging.info(f"Searching account using Global Search: {account_name}")

        try:
            page.locator("text=Search").first.click()
            time.sleep(1)
        except:
            pass

        
        page.evaluate(
            """(accountName) => {
                const input = document.querySelector('#txtGlobalSearch');
                if (!input) throw new Error('Global search input not found');
                input.focus();
                input.value = accountName;
                input.dispatchEvent(new Event('input', { bubbles: true }));
                input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
            }""",
            account_name
        )

        time.sleep(3)

        
        logging.info("Waiting for search results...")
        page.wait_for_selector(f"text={account_name}", timeout=60000)
        time.sleep(1)

        logging.info("Clicking account record...")
        page.locator(f"text={account_name}").first.click()
        time.sleep(5)

        logging.info("✅ Account record opened.")

        
        logging.info("Clicking top menu OTHER...")

        try:
            other_label = page.locator("span.nav-label:has-text('OTHER'), a:has-text('OTHER')").first
            other_label.scroll_into_view_if_needed()
            time.sleep(0.5)
            other_label.click()
        except Exception:
            logging.info("Normal click failed, using JS click for OTHER...")
            page.evaluate("""
                () => {
                    const el = Array.from(document.querySelectorAll('span, a, li'))
                        .find(e => e.textContent && e.textContent.trim().toUpperCase() === 'OTHER');
                    if (!el) throw new Error('OTHER menu not found');
                    el.click();
                }
            """)

        time.sleep(1)

        # ---- Click Tags ----
        logging.info("Clicking Tags...")

        try:
            page.locator("text=Tags").first.click(force=True)
        except Exception:
            logging.info("Normal click failed, using JS click for Tags...")
            page.evaluate("""
                () => {
                    const el = Array.from(document.querySelectorAll('span, a, li'))
                        .find(e => e.textContent && e.textContent.trim() === 'Tags');
                    if (!el) throw new Error('Tags menu not found');
                    el.click();
                }
            """)

        time.sleep(3)
        logging.info("✅ Tags section opened.")

        
        logging.info("Checking for CAL - Blanket AI tag...")
        content = page.content().lower()

        if TAG_NAME.lower() in content:
            logging.info("✅ CAL - Blanket AI tag FOUND")
            return True
        else:
            logging.info("❌ CAL - Blanket AI tag NOT found")
            return False

    except Exception as e:
        logging.exception(f"❌ Error in NowCerts flow: {e}")
        logging.info("Falling back to: tag NOT found")
        return False

    finally:
        browser.close()
