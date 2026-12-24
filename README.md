# Practice with Margaret

Voice role-play prototype for care students. Needs Python 3.10+, a Gemini API key, and an internet connection.

## Files

- `app.py`: Streamlit interface
- `margaret.py`: Gemini role-play logic and Edge TTS voice output
- `design_note.md`: Design choices, limitations, cost per session, and next steps
- `requirements.txt`: Python dependencies

## Run locally

```powershell
pip install -r requirements.txt
```

Create a `.env` file in this folder with your API key:

```text
GEMINI_API_KEY=your_key_here
```

Start the app:

```powershell
streamlit run app.py
```

Use headphones, and do not enter real student or resident details.
