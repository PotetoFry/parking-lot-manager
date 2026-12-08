# Deploying to PythonAnywhere (free account)

Free accounts can host one web app and cannot reach most of the internet
from code. This project needs neither, so it fits.

## 1. Upload the files

On your PC, build the zip:

```
python deploy/build_zip.py
```

That creates `deploy/parking-lot-manager.zip`.

On PythonAnywhere:

1. Open **Files**.
2. Upload `parking-lot-manager.zip` to your home folder.
3. Open a **Bash console** and run:

```
unzip parking-lot-manager.zip
cd parking-lot-manager
python3 -m venv venv
venv/bin/pip install -r requirements.txt
```

## 2. Create the web app

1. Open the **Web** tab, click **Add a new web app**.
2. Choose **Manual configuration** (not "Flask"), then pick **Python 3.10**
   or whichever 3.10+ version is offered.
3. Set **Source code** to `/home/YOURUSERNAME/parking-lot-manager`.
4. Set **Working directory** to the same folder.
5. Set **Virtualenv** to `/home/YOURUSERNAME/parking-lot-manager/venv`.

## 3. Point the WSGI file at the project

On the Web tab, click the WSGI configuration file link. Delete everything
in it and put this (replace YOURUSERNAME):

```python
import sys

path = "/home/YOURUSERNAME/parking-lot-manager"
if path not in sys.path:
    sys.path.insert(0, path)

from app import app as application
```

Save, then click the green **Reload** button.

Your site is at `https://YOURUSERNAME.pythonanywhere.com`.

## 4. Optional settings

Environment variables can be set in the WSGI file before the import:

```python
import os
os.environ["SECRET_KEY"] = "some-random-text"
os.environ["FEEDBACK_URL"] = "https://forms.gle/your-form-link"
```

`FEEDBACK_URL` makes the Feedback button appear in the menu.
Without it the button is hidden and nothing else changes.

## 5. Updating the site

Upload the new zip, then in a Bash console:

```
cd ~
unzip -o parking-lot-manager.zip
```

Then press **Reload** on the Web tab. PythonAnywhere does not reload by
itself when files change.

## Notes

- `data.json` is created in the project folder the first time the app runs.
  It stores the lots, roads and parked vehicles, so the demo survives a
  reload. Delete it to start again from the seed data.
- `users.json` stores the accounts, with hashed passwords. Delete it to go
  back to just the two demo logins (`student` / `owner`).
- Do not upload your own `data.json` if you want a clean demo.
- The free tier gives one web app per account. If you already used it,
  either replace that app or upgrade.
