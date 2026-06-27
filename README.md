# Student Face Recognition Attendance Management System

A desktop attendance application built with Python and CustomTkinter. It includes:

- Role-based login for `Admin` and `Teacher`
- Student registration with profile data and multiple face images
- Real-time attendance scanning from webcam
- SQLite-backed session and attendance tracking
- Dashboard statistics and lightweight charts
- CSV, Excel, and PDF attendance exports
- Settings for school profile, camera, theme, and recognition threshold

## Project Structure

```text
app/
assets/
database/
logs/
reports/
sample_data/
services/
ui/
utils/
scanner.py
requirements.txt
```

## Default Login

- `admin` / `admin123`
- `teacher` / `teacher123`

Change these after first use.

## Setup

Recommended Python version:

- Python `3.11` or `3.12` for the smoothest InsightFace setup
- Python `3.13` can still run the app, but the built-in OpenCV fallback recognizer may be used instead

Install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the app:

```powershell
python scanner.py
```

## Face Recognition Engine

The app tries to use `InsightFace` first. If it is not installed or fails to initialize, the app falls back to an OpenCV-based recognizer so the UI and attendance workflow still operate.

For best recognition quality:

- Register at least `5` face images per student
- Use good lighting
- Keep face images sharp and front-facing

## Database

The SQLite database is created automatically at:

```text
database/attendance.db
```

Schema file:

```text
database/schema.sql
```

## Features Implemented

### Authentication

- Secure PBKDF2 password hashing
- Role-aware navigation

### Students

- Add, edit, search, delete students
- Auto-generate student IDs
- Upload profile photo
- Upload multiple face images
- Capture face images from webcam
- Duplicate-face checks during registration

### Attendance Scanner

- Start and end attendance sessions
- Select class and subject
- Real-time webcam preview
- Multi-face detection
- Automatic present/late marking
- Unknown-face alerts
- Automatic absent marking on session close

### Dashboard

- Student, present, late, absent, and class summary cards
- Daily, class, major, and monthly charts
- Recent attendance activity
- Recent session list

### Reports

- Filter by date, range, class, major, student, and subject
- Export to CSV, Excel, and PDF

### Settings

- School name and logo
- Attendance start and late cutoff times
- Camera selection
- Confidence threshold
- Theme mode
- Database backup and restore

## Executable Build

Example with PyInstaller:

```powershell
pip install pyinstaller
pyinstaller --noconfirm --windowed --name AttendanceManager scanner.py
```

If you package the app, make sure the `assets`, `database/schema.sql`, and any model files you depend on are included with the build.

## Notes

- This repository now contains a full modular starter application rather than the earlier OpenCV demo script.
- Email reports, QR backup attendance, and text-to-speech are not wired yet, but the service structure is ready for those additions.
