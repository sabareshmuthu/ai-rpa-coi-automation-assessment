import logging
import os
from datetime import datetime
import uuid
from playwright.sync_api import sync_playwright

from sheets_logger import log_to_sheet
from finance_rpa import check_finance_account
from nowcerts_rpa import check_cal_blanket_tag
from outlook_rpa import (
    start_outlook_and_get_page,
    open_first_message,
    detect_account_from_current_email,
    reply_to_current_email,
    forward_current_email,
    move_current_email_to_folder,
    get_current_email_subject,
    get_current_email_sender,
)

# ------------------ Logging Setup ------------------

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

log_file = os.path.join(LOG_DIR, f"coi_automation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)

# Remove any existing handlers (important)
for h in list(root_logger.handlers):
    root_logger.removeHandler(h)

file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
console_handler = logging.StreamHandler()

formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s - %(message)s")
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

root_logger.addHandler(file_handler)
root_logger.addHandler(console_handler)

logging.info(f"Logging to file: {log_file}")

# ------------------ Main Orchestrator ------------------

def main():
    RUN_ID = str(uuid.uuid4())[:8]
    logging.info(f"Starting COI Automation End-to-End. RunID={RUN_ID}")

    with sync_playwright() as p:
        browser, context, page = start_outlook_and_get_page(p)

        processed_count = 0

        while True:
            logging.info("=" * 60)
            logging.info("Opening new email from Inbox")

            opened = open_first_message(page)
            if not opened:
                logging.info("No more emails in Inbox")
                break

            try:
                processed_count += 1
                case_id = f"{RUN_ID}-{processed_count:04d}"

                subject = get_current_email_subject(page)
                sender = get_current_email_sender(page)

                logging.info(f"CaseID={case_id} Subject='{subject}' Sender='{sender}'")

                account = detect_account_from_current_email(page)

                if not account:
                    logging.warning("No account detected, moving to Manual Review")
                    move_current_email_to_folder(page, "Manual Review")

                    log_to_sheet(
                        run_id=RUN_ID,
                        case_id=case_id,
                        account="UNKNOWN",
                        sender=sender,
                        subject=subject,
                        flow="CLASSIFICATION",
                        decision="no_account_detected",
                        action="moved_to_manual_review",
                        status="manual_review",
                        notes="Could not detect account from email body/attachments"
                    )
                    continue

                logging.info(f"Detected account: {account}")

                # ------------------ NOWCERTS FLOW ------------------
                if account == "SERVICE DEPARTMENT TEST ACCOUNT 02":
                    logging.info("Routing to NOWCERTS flow")
                    has_tag = check_cal_blanket_tag(p, account)

                    page.bring_to_front()
                    page.wait_for_timeout(5000)

                    if has_tag:
                        logging.info("CAL tag found, forwarding")
                        forward_current_email(page)
                        move_current_email_to_folder(page, "Processed")

                        log_to_sheet(
                            run_id=RUN_ID,
                            case_id=case_id,
                            account=account,
                            sender=sender,
                            subject=subject,
                            flow="NOWCERTS",
                            decision="cal_tag_found",
                            action="forwarded_and_moved_processed",
                            status="success",
                            notes="CAL - Blanket AI tag present"
                        )
                    else:
                        logging.info("CAL tag not found, manual review")
                        move_current_email_to_folder(page, "Manual Review")

                        log_to_sheet(
                            run_id=RUN_ID,
                            case_id=case_id,
                            account=account,
                            sender=sender,
                            subject=subject,
                            flow="NOWCERTS",
                            decision="cal_tag_not_found",
                            action="moved_to_manual_review",
                            status="manual_review",
                            notes="CAL - Blanket AI tag not present"
                        )

                # ------------------ FINANCE FLOW ------------------
                else:
                    logging.info("Routing to FINANCE flow")
                    result = check_finance_account(p, account)

                    page.bring_to_front()
                    page.wait_for_timeout(5000)

                    decision = result["decision"]
                    status = result["status"]
                    amount_due = result["amount_due"]

                    if decision == "not_found":
                        body = f"""Hello,

We could not locate your account: {account} in our system.
Please contact support for assistance.

Thank you.
"""
                    elif decision == "good_standing":
                        body = f"""Hello,

Your account {account} is in good standing.

Status: {status}
Amount Due: {amount_due}

We have completed your request.

Thank you.
"""
                    else:
                        body = f"""Hello,

Your account {account} requires action before we can proceed.

Status: {status}
Amount Due: {amount_due}

Please make the payment to continue.

Thank you.
"""

                    reply_to_current_email(page, body)
                    move_current_email_to_folder(page, "Processed")

                    log_to_sheet(
                        run_id=RUN_ID,
                        case_id=case_id,
                        account=account,
                        sender=sender,
                        subject=subject,
                        flow="FINANCE",
                        decision=decision,
                        action="replied_and_moved_processed",
                        status="success",
                        notes=f"Status={status}, AmountDue={amount_due}, Source={result.get('source')}"
                    )

                logging.info(f"Case {case_id} processed successfully")

            except Exception as e:
                logging.exception(f"Error processing email: {e}")
                try:
                    move_current_email_to_folder(page, "Manual Review")
                except:
                    pass

                log_to_sheet(
                    run_id=RUN_ID,
                    case_id=case_id if 'case_id' in locals() else "UNKNOWN",
                    account=account if 'account' in locals() else "UNKNOWN",
                    sender=sender if 'sender' in locals() else "",
                    subject=subject if 'subject' in locals() else "",
                    flow="UNKNOWN",
                    decision="error",
                    action="moved_to_manual_review",
                    status="error",
                    notes=str(e)
                )

                logging.info("Skipping and continuing")

        logging.info("Finished processing all emails")
        input("Press ENTER to close Outlook")
        browser.close()


if __name__ == "__main__":
    main()