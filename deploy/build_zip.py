"""
Makes parking-lot-manager.zip for uploading to PythonAnywhere.

Run from the project folder:
    python deploy/build_zip.py
"""

import os
import zipfile

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_PATH = os.path.join(PROJECT_DIR, "deploy", "parking-lot-manager.zip")

SKIP_DIRS = ["__pycache__", ".git", "venv", ".venv", "deploy"]
SKIP_FILES = ["data.json", "data.json.tmp", "users.json", "parking-lot-manager.zip"]


def main():
    count = 0

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder, dirs, files in os.walk(PROJECT_DIR):
            # do not go into the skipped folders
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

            for filename in files:
                if filename in SKIP_FILES:
                    continue
                if filename.endswith(".pyc"):
                    continue

                full_path = os.path.join(folder, filename)
                relative_path = os.path.relpath(full_path, PROJECT_DIR)
                archive.write(full_path, os.path.join("parking-lot-manager", relative_path))
                count += 1

    print("Created " + ZIP_PATH)
    print(str(count) + " files included")


if __name__ == "__main__":
    main()
