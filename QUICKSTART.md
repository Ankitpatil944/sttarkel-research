# Quick Start Guide

Get your Research Assistant up and running in minutes!

## Prerequisites Check

- ✅ Python 3.8+ installed
- ✅ Node.js 16+ installed
- ✅ Gemini API Key ([Get it here](https://makersuite.google.com/app/apikey))

## Step 1: Backend Setup (5 minutes)

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
# Copy the example below and add your Gemini API key
```

Create `backend/.env`:
```env
GEMINI_API_KEY=your_actual_api_key_here
HOST=0.0.0.0
PORT=8000
DEBUG=True
```

```bash
# Start the backend server
python main.py
```

✅ Backend should be running at `http://localhost:8000`

## Step 2: Frontend Setup (3 minutes)

Open a **new terminal window**:

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start the frontend
npm run dev
```

✅ Frontend should be running at `http://localhost:3000`

## Step 3: Start Using!

1. Open `http://localhost:3000` in your browser
2. Upload a document (PDF, TXT, MD, or DOCX)
3. Select documents to use as context
4. Start chatting or use research tools!

## Troubleshooting

### Backend won't start
- Check if port 8000 is already in use
- Verify your `.env` file has the correct API key
- Make sure all dependencies are installed

### Frontend won't start
- Check if port 3000 is already in use
- Try deleting `node_modules` and running `npm install` again

### API errors
- Verify your Gemini API key is correct
- Check that the backend is running
- Look at the backend terminal for error messages

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore all the features in the Research Tools section
- Try uploading multiple documents and comparing them

Happy researching! 🔬

