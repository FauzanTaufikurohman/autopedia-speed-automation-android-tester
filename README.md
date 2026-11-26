# Speed mobile login test

The end-to-end login scenario starts from an active session when available. If
the app starts on the `Sesi Berakhir` dialog, it selects `Masuk`, continues
through the welcome screen if shown, and opens the login form. If the app is
logged out, it uses `LOGIN_EMAIL` and `LOGIN_PASSWORD` to establish the
starting session, opens Profile from the bottom navigation, logs out, and
signs in with the superuser account.

Configure these values in the local, git-ignored `.env` file:

```dotenv
LOGIN_EMAIL=
LOGIN_PASSWORD=
SUPERUSER_EMAIL=
SUPERUSER_PASSWORD=
```

Keep credentials out of source files and test output. Connect and unlock the
Android device, open the Speed app, and ensure the Appium server is running.
Then run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_login.py -q
```