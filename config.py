import os
from dotenv import load_dotenv


load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

NOWCERTS_URL = os.getenv("NOWCERTS_URL")
NOWCERTS_USER = os.getenv("NOWCERTS_USER")
NOWCERTS_PASS = os.getenv("NOWCERTS_PASS")

FINANCE_URL = os.getenv("FINANCE_URL")
FINANCE_USER = os.getenv("FINANCE_USER")
FINANCE_PASS = os.getenv("FINANCE_PASS")

TEST_RECIPIENT = os.getenv("TEST_RECIPIENT", "Service@prestigetrucking.com")

def validate_config():
    missing = []
    for key, value in {
        "EMAIL_USER": EMAIL_USER,
        "EMAIL_PASS": EMAIL_PASS,
        "NOWCERTS_URL": NOWCERTS_URL,
        "NOWCERTS_USER": NOWCERTS_USER,
        "NOWCERTS_PASS": NOWCERTS_PASS,
        "FINANCE_URL": FINANCE_URL,
        "FINANCE_USER": FINANCE_USER,
        "FINANCE_PASS": FINANCE_PASS,
    }.items():
        if not value:
            missing.append(key)

    if missing:
        raise RuntimeError(f"Missing environment variables: {missing}")
