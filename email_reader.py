import logging
from imapclient import IMAPClient
import pyzmail
from config import EMAIL_HOST, EMAIL_USER, EMAIL_PASS

logger = logging.getLogger(__name__)

def fetch_latest_email():
    """
    Fetch the latest unseen email from Outlook.
    """

    if not EMAIL_HOST or not EMAIL_USER or not EMAIL_PASS:
        logger.error("Email credentials not set.")
        return None

    try:
        logger.info("Connecting to email server: %s", EMAIL_HOST)

        with IMAPClient(EMAIL_HOST, ssl=True) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            logger.info("Logged into mailbox successfully")

            server.select_folder("INBOX")
            messages = server.search(["UNSEEN"])

            if not messages:
                logger.info("No new unread emails found.")
                return None

            latest_id = messages[-1]
            raw_message = server.fetch([latest_id], ["BODY[]"])
            message = pyzmail.PyzMessage.factory(raw_message[latest_id][b"BODY[]"])

            subject = message.get_subject()
            from_addr = message.get_addresses("from")
            body = ""

            if message.text_part:
                body = message.text_part.get_payload().decode(message.text_part.charset or "utf-8")

            logger.info("Fetched one email successfully")

            return {
                "subject": subject,
                "from": from_addr,
                "body": body
            }

    except Exception as e:
        logger.exception("Failed to fetch email: %s", e)
        return None

