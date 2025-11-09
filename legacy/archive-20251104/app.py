from flask import Flask, render_template, request, redirect, url_for, send_from_directory, jsonify
import os
from datetime import datetime
from modules import db as dbmod
from modules import ocr as ocrmod
import os

# Cloud integration toggles (set to '1' to enable)
"""
This file was archived into the `legacy/` folder. The original Flask-based
application and supporting modules have been moved to `legacy/` to avoid
confusion while the project transitions to a FastAPI + React architecture.

If you need to run the legacy Flask app for reference or migration, run:

  python legacy/app.py

or open the files under `legacy/` in this repository.

This stub replaces the previous app to make it clear the canonical location
is now `legacy/`.
"""

raise RuntimeError("This app has been archived to legacy/; see legacy/app.py")



