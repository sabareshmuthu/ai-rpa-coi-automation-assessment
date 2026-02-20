# AI & RPA COI Automation Assessment

## Architecture Diagram

![Architecture Diagram](docs/architecture.png)

## Overview

This project is a Python-based AI/RPA automation that simulates how an insurance service department processes **Certificate of Insurance (COI)** requests and related service emails.

The automation monitors a shared mailbox, classifies incoming emails, applies **account-specific business logic**, authenticates into test systems (NowCerts and a Finance Carrier portal), performs the required actions (reply, forward, or request action), and logs all decisions to a centralized audit log (Google Sheets).

All systems, credentials, and data used are **test-only and non-production**. Some external system behavior (e.g., finance standing) is simulated to demonstrate decision logic and error handling.

---

## High-Level Architecture

The solution is composed of the following modules:

- **main.py**  
  Orchestrates the full workflow: mailbox processing, decision logic, calling external modules, and logging.

- **config.py**  
  Loads configuration and credentials securely from environment variables and validates required settings.

- **outlook_rpa.py**  
  Uses Playwright to automate Outlook Web:
  - Login
  - Read emails
  - Detect test account
  - Reply or forward messages
  - Move processed emails

- **nowcerts_rpa.py**  
  Automates login to the NowCerts test portal and checks for the **CAL – Blanket AI** tag on an account.

- **finance_rpa.py**  
  Automates login to the Finance Carrier test portal and simulates client standing validation using predefined test data.

- **sheets_logger.py**  
  Logs each processed case to Google Sheets for audit and traceability (timestamp, account, decision, action, status, notes).

- **email_reader.py**  
  Alternative IMAP-based email reader included for extensibility (not the primary execution path).

---

## End-to-End Flow

1. Automation starts from `main.py`
2. Configuration and credentials are loaded from environment variables
3. Playwright launches and logs into Outlook Web
4. The bot reads inbound emails from the shared mailbox
5. Each email is classified and mapped to a Service Department Test Account (01–05)
6. Decision logic is applied:
   - If CAL – Blanket AI scenario → Check NowCerts
   - Otherwise → Check Finance Portal (simulated)
7. Based on the result:
   - Send confirmation email, or
   - Send action-required email, or
   - Forward the email to Service, or
   - Handle exception scenarios
8. The action and decision are logged to Google Sheets
9. The email is moved to a processed folder
10. The bot continues with the next email (errors are isolated per email)

---

## Decision Logic Per Test Account

### Service Department Test Account 01  
**Scenario:** Agency-billed policy with outside financing  
**Logic:**  
- Login to Finance Portal (test)  
- Simulate client lookup and standing check  
- If client is in good standing → Send confirmation email  
- Otherwise → Send action-required email  
- Log decision and action  

---

### Service Department Test Account 02  
**Scenario:** Insured tagged with **CAL – Blanket AI**  
**Logic:**  
- Login to NowCerts (test)  
- Search for account and check for **CAL – Blanket AI** tag  
- If tag is present → Forward email to `Service@prestigetrucking.com`  
- Log the forwarding action  

---

### Service Department Test Account 03  
**Scenario:** Agency-billed policy with outside financing  
**Logic:**  
- Same finance validation flow as Account 01  
- Authenticate to Finance Portal  
- Simulate standing check  
- Respond based on result  
- Log outcome  

---

### Service Department Test Account 04  
**Scenario:** Agency-billed policy with outside financing  
**Logic:**  
- Same finance validation flow  
- Authenticate → Validate → Respond → Log  

---

### Service Department Test Account 05  
**Scenario:** Agency-billed policy with outside financing  
**Logic:**  
- Same finance validation flow  
- Authenticate → Validate → Respond → Log  

---

## Security & Configuration

- No credentials are hardcoded in the source code
- All secrets are loaded via environment variables using `python-dotenv`
- A `.env.example` file is provided as a template
- `.env` is excluded from version control via `.gitignore`
- Sessions are closed safely using `try/finally` blocks where applicable

---

## Simulated Logic

The Finance Carrier portal does not contain real client data.  
To demonstrate decision-making, the automation uses a simulated dataset that returns:

- `CURRENT` with `amount_due = 0` → Good standing
- `NOT_FOUND` → Client not found scenario
- Other statuses → Action required

This allows the workflow, branching logic, and error handling to be demonstrated realistically.

---

## Logging & Audit Trail

Each processed email is logged to Google Sheets with:

- Timestamp
- Run ID
- Case ID
- Account
- Sender
- Subject
- Flow path (NowCerts / Finance)
- Decision
- Action taken
- Status
- Notes / Errors (if any)

This provides a clear, human-readable audit trail.

---

## Edge Cases & Error Handling

The automation handles:

- Missing or invalid credentials (validated at startup)
- Login failures to Outlook, NowCerts, or Finance Portal
- Client not found in Finance Portal
- Portal downtime or selector errors
- Unexpected email formats or missing data
- Per-email failure isolation so one error does not stop the entire run

All such cases are logged clearly for traceability.

---

## Demo Video

A demo video is included separately showing:

- Outlook mailbox processing
- Account detection
- NowCerts CAL tag check
- Finance portal simulation
- Automated replies and forwarding
- Google Sheets logging
- Email post-processing

(https://drive.google.com/file/d/19Ain8YhScW5TR908E4ywhFlMoG2dGnRC/view?usp=sharing)

---

## How to Run (High Level)

1. Clone the repository
2. Create a `.env` file based on `.env.example`
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   playwright install
