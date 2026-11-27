# Speed mobile automation

Pytest and Appium tests for the Android Speed app. Configure Appium, device,
app, and `LOGIN_EMAIL`/`LOGIN_PASSWORD` in the local `.env` file. Connect and
unlock the device, start Appium, then run commands from the repository root.

## Run a scenario by itself

```powershell
.\.venv\Scripts\python.exe -m utils.run_scenarios 1
.\.venv\Scripts\python.exe -m utils.run_scenarios 2
.\.venv\Scripts\python.exe -m utils.run_scenarios 3
```

Scenario 1 prepares the login screen, signs in, and verifies the dashboard.
Scenario 2 returns to the dashboard, opens Profile, logs out, and stops at
`Sesi Berakhir`. Scenario 3 opens Book In, completes blank required fields
without changing populated fields, checks at least five inspection items as
`Bagus`, fills required fields in Kelengkapan, Biaya Lain-Lain, Ringkasan, and
Photo, submits the inspection, and verifies that the lead status changes.
The photo flow reuses `tests/assets/book_in_inspection.jpg` for required photo
slots. Checklist and form controls are scanned from the current UI, and Appium
verifies progress as each action completes. If the photo service rejects an
upload, the scenario reports the failing slot and stops before Submit.

## Optional AI recovery for changing Book In screens

The Book In flow can use OpenAI to map blank or rejected required fields to
synthetic test values, choose among options currently shown by the app, and
recover from unexpected screens. It receives field labels, hints, validation
state, and visible option labels, but not entered field values, raw validation
messages, screenshots, or lead-card contents. Appium checks generated value
formats, executes the selected actions, and verifies the final lead status.

Enable it only after configuring a rotated API key in the ignored local `.env`:

```dotenv
AI_UI_ENABLED=true
OPENAI_API_KEY=your-local-key
OPENAI_MODEL=gpt-6.1-terra
OPENAI_REASONING_EFFORT=low
```

GPT-6.1 Terra uses the Responses API for UI reasoning and structured outputs.
`low` reasoning is the faster default; use `medium` if a Book In decision needs
more deliberation. AI recovery is disabled by default. Keep the key out of
source control and never paste it into chat. Unit tests mock the API and do not
send app data.

## Book In modules

The scenario entry point is `pages/book_in_page.py`. Reusable required-field
scanning and input handling live in `pages/book_in/required_form.py`; the
Seller Information and vehicle steps are separate in
`pages/book_in/seller_information.py` and `pages/book_in/vehicle_details.py`.
Checklist handling is isolated in `pages/book_in/checklist.py`, and required
photo selection is isolated in `pages/book_in/photo_upload.py`. These page
components share the same form helper and can be called from other scenario
flows without duplicating selectors or validation recovery.

## Run scenarios in a chosen order

The runner uses one Appium session for the entire sequence:

```powershell
.\.venv\Scripts\python.exe -m utils.run_scenarios 1,2
.\.venv\Scripts\python.exe -m utils.run_scenarios 2,1
.\.venv\Scripts\python.exe -m utils.run_scenarios 1,3,2
.\.venv\Scripts\python.exe -m utils.run_scenarios 3,2,1
```

The runner keeps one Appium session for the entire sequence and always runs the
requested scenarios in order.

## Run pytest modules

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_connection.py -q -s
.\.venv\Scripts\python.exe -m pytest tests\test_dashboard.py -q -s
.\.venv\Scripts\python.exe -m pytest tests\test_login.py -q -s
.\.venv\Scripts\python.exe -m pytest tests\test_logout.py -q -s
.\.venv\Scripts\python.exe -m pytest tests\test_profile.py -q -s
.\.venv\Scripts\python.exe -m pytest tests\test_inspection.py -q -s
```

The connection check verifies Appium/device connectivity only. See
[ROADMAP.md](ROADMAP.md) for scenario scope.
Use `-s` to show page-mismatch warnings as they happen during pytest runs.
