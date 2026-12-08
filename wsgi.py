"""
PythonAnywhere looks for a variable called "application" in this file.
You do not run this file directly - the web server imports it.
"""

import os
import sys

project_path = os.path.dirname(os.path.abspath(__file__))
if project_path not in sys.path:
    sys.path.insert(0, project_path)

from app import app as application
