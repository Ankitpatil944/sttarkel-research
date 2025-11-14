# Installation Fix Guide

## Problem
Some packages in `requirements.txt` require Rust compilation, which can cause installation issues on Windows, especially with Python 3.13.

## Solution
Removed the following unused packages that were causing issues:
- `pypandoc` - Not used (we handle markdown directly)
- `citeproc-py` - Not used (we have our own citation formatting service)
- `pyzotero` - Not used (not implemented)

## Installation Steps

### Option 1: Clean Install (Recommended)

1. **Delete existing virtual environment** (if exists):
```bash
cd backend
rmdir /s venv  # Windows
# or
rm -rf venv   # Linux/Mac
```

2. **Create new virtual environment**:
```bash
python -m venv venv
```

3. **Activate virtual environment**:
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

4. **Upgrade pip**:
```bash
python -m pip install --upgrade pip
```

5. **Install dependencies**:
```bash
pip install -r requirements.txt
```

### Option 2: Install Without Problematic Packages

If you still encounter issues with `python-jose[cryptography]`, try installing cryptography separately:

```bash
pip install cryptography
pip install -r requirements.txt
```

### Option 3: Use Pre-built Wheels

If Rust compilation is still an issue, you can install pre-built wheels:

```bash
pip install --only-binary :all: -r requirements.txt
```

## Verification

After installation, verify everything works:

```bash
python -c "import fastapi; import google.generativeai; print('All imports successful!')"
```

## Notes

- All removed packages were not being used in the codebase
- Citation formatting is handled by our custom `CitationService`
- Markdown processing uses the standard `markdown` library
- The system is fully functional without these packages

## If Issues Persist

If you still encounter issues:

1. **Check Python version**: Should be 3.8-3.12 (Python 3.13 might have compatibility issues)
   ```bash
   python --version
   ```

2. **Try installing packages individually**:
   ```bash
   pip install fastapi uvicorn google-generativeai
   # etc.
   ```

3. **Use Python 3.11 or 3.12** if on 3.13:
   - Python 3.13 is very new and some packages may not have wheels yet

4. **Install Visual C++ Build Tools** (Windows):
   - Some packages may need C++ compiler
   - Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

