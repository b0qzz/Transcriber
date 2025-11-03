import re
import os
import uvicorn
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel

# --- Load Model ---
print("Loading 'base.en' model... Please wait, this might take a minute.")
model = WhisperModel("base.en", device="cpu", compute_type="int8")
print("Model loaded successfully!")

# --- Legal Style Cleaning Rules (CVL) ---
# A pre-compiled list of (pattern, replacement) rules
# This is more efficient as regexes are compiled only once.
CVL_RULES = [
    # --- Thinking Sounds ---
    # Omit uh, um, ah, er [cite: 284]
    (re.compile(r'\b(uh|um|ah|er)\b', re.IGNORECASE), ''),
    # Replace mm-hmm/mm-mm [cite: 223]
    (re.compile(r'\b(mm-hmm)\b', re.IGNORECASE), 'uh-huh'),
    (re.compile(r'\b(mm-mm)\b', re.IGNORECASE), 'uh-uh'),

    # --- Slang (Page 9)  ---
    (re.compile(r'\bgonna\b', re.IGNORECASE), 'going to'),
    (re.compile(r'\bwanna\b', re.IGNORECASE), 'want to'),
    (re.compile(r'\b(cuz|\'cause)\b', re.IGNORECASE), 'because'),
    (re.compile(r'\bsorta\b', re.IGNORECASE), 'sort of'),
    (re.compile(r'\bkinda\b', re.IGNORECASE), 'kind of'),
    (re.compile(r'\bgotta\b', re.IGNORECASE), 'got to'),
    (re.compile(r'\bgoin\'(?!\w)', re.IGNORECASE), 'going'), # goin'
    (re.compile(r'\bya\b', re.IGNORECASE), 'you'),
    (re.compile(r'\b(yep|yup)\b', re.IGNORECASE), 'yes'),

    # --- Contractions (Page 8 & 9) [cite: 245, 257] ---
    (re.compile(r"\b(could've|coulda)\b", re.IGNORECASE), "could have"),
    (re.compile(r"\b(should've)\b", re.IGNORECASE), "should have"),
    (re.compile(r"\b(would've)\b", re.IGNORECASE), "would have"),

    # --- Spelling (Page 5)  ---
    # Order matters: U.S.A. must be checked before U.S.
    (re.compile(r'\bU\.S\.A\.\b', re.IGNORECASE), 'USA'),
    (re.compile(r'\bU\.S\.\b', re.IGNORECASE), 'US'),
    (re.compile(r'\b(OK|Ok|\'kay)\b', re.IGNORECASE), 'okay'),
    (re.compile(r'\balright\b', re.IGNORECASE), 'all right'),
    (re.compile(r'\balot\b', re.IGNORECASE), 'a lot'),
    (re.compile(r'\betc\.\b', re.IGNORECASE), 'et cetera'),
    (re.compile(r'\be-mail\b', re.IGNORECASE), 'email'),
    (re.compile(r'\bInternet\b'), 'internet'), # Case-sensitive
    (re.compile(r'\bhealth care\b', re.IGNORECASE), 'healthcare'),
]

def apply_cvl_rules(text):
    """Applies the CVL rules to a segment of text."""
    for pattern, replacement in CVL_RULES:
        text = pattern.sub(replacement, text)
    
    # Final cleanup for extra spaces created by removals
    text = re.sub(r' +', ' ', text).strip()
    return text

# --- Initialize FastAPI App ---
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Transcription Endpoint ---
@app.post("/transcribe/")
async def transcribe_audio(file: UploadFile = File(...)):
    try:
        file_path = file.filename
        with open(file_path, "wb") as buffer:
            buffer.write(await file.read())

        print(f"Received file: {file_path}. Transcribing...")

        # Transcribe the audio
        segments, info = model.transcribe(file_path, beam_size=5)
        
        transcript_lines = []
        for segment in segments:
            # Apply CVL rules to each segment's text
            cleaned_text = apply_cvl_rules(segment.text)
            
            # Only add the line if it's not empty after cleaning
            if cleaned_text:
                transcript_lines.append(cleaned_text)

        # Join all cleaned segments into a single transcript
        final_transcript = "\n".join(transcript_lines)
        
        # Clean up the temporary file
        os.remove(file_path)

        print("✅ Transcription complete.")
        return {"transcription": final_transcript}

    except Exception as e:
        print(f"Error: {e}")
        # Clean up file on error
        if os.path.exists(file.filename):
            os.remove(file.filename)
        raise HTTPException(status_code=500, detail=str(e))

# --- Serve Frontend Files ---
@app.get("/")
def get_html():
    return FileResponse("index.html")

@app.get("/script.js")
def get_js():
    return FileResponse("script.js")

# --- Run Server ---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)