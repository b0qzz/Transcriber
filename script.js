const API_ENDPOINT = "/transcribe/";

const fileInput = document.getElementById("file-input");
const transcribeBtn = document.getElementById("transcribe-btn");
const statusDiv = document.getElementById("status");
const resultBox = document.getElementById("result-box");

transcribeBtn.addEventListener("click", async () => {
    const file = fileInput.files[0];
    if (!file) {
        statusDiv.textContent = "Please select an audio file first.";
        return;
    }

    transcribeBtn.disabled = true;
    statusDiv.textContent = "Uploading and transcribing... please wait.";
    resultBox.textContent = "Processing audio...";

    const formData = new FormData();
    formData.append("file", file);

    try {
        const response = await fetch(API_ENDPOINT, {
            method: "POST",
            body: formData,
        });

        const text = await response.text();

        try {
            const data = JSON.parse(text);
            if (data.transcription && data.transcription.trim() !== "") {
                resultBox.textContent = data.transcription;
                statusDiv.textContent = "✅ Transcription complete!";
            } else {
                resultBox.textContent = "--- No speech detected ---";
                statusDiv.textContent = "Transcription finished, but no text found.";
            }
        } catch {
            console.error("Server returned non-JSON:", text);
            statusDiv.textContent = "⚠️ Server error. Check console for details.";
            resultBox.textContent = text;
        }
    } catch (err) {
        console.error("Error:", err);
        statusDiv.textContent = `Error: ${err.message}`;
        resultBox.textContent = "Failed to get transcription.";
    } finally {
        transcribeBtn.disabled = false;
    }
});
