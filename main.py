import os
import requests

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import Response

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

app = FastAPI()


@app.get("/")
def root():
    return {"message": "DialGuru API is running"}


@app.post("/incoming-call")
async def incoming_call():

    twiml = """
<Response>
    <Say>
        Namaste. Main DialGuru hoon.
        Kripya apna sawaal boliye.
    </Say>

    <Record
        maxLength="20"
        action="/process-recording"
        method="POST"
    />
</Response>
"""

    return Response(
        content=twiml,
        media_type="application/xml"
    )


@app.post("/process-recording")
async def process_recording(request: Request):

    form_data = await request.form()

    recording_url = form_data.get("RecordingUrl")

    print("\n==========================")
    print("RECORDING URL")
    print("==========================")
    print(recording_url)

    audio_url = recording_url + ".mp3"

    response = requests.get(
        audio_url,
        auth=(
            TWILIO_ACCOUNT_SID,
            TWILIO_AUTH_TOKEN
        )
    )

    with open("recording.mp3", "wb") as f:
        f.write(response.content)

    print("\nAudio downloaded successfully")

    with open("recording.mp3", "rb") as audio_file:

        sarvam_response = requests.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={
                "api-subscription-key": SARVAM_API_KEY
            },
            files={
                "file": (
                    "recording.mp3",
                    audio_file,
                    "audio/mpeg"
                )
            },
            data={
                "model": "saaras:v3",
                "mode": "transcribe"
            }
        )

    print("\n==========================")
    print("SARVAM STATUS")
    print("==========================")
    print(sarvam_response.status_code)

    print("\n==========================")
    print("SARVAM RESPONSE")
    print("==========================")
    print(sarvam_response.text)

    sarvam_data = sarvam_response.json()

    transcript = sarvam_data["transcript"]

    print("\n==========================")
    print("TRANSCRIPT")
    print("==========================")
    print(transcript)

    chat_response = requests.post(
    "https://api.sarvam.ai/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {SARVAM_API_KEY}",
        "Content-Type": "application/json"
    },
    json={
        "model": "sarvam-105b",
        "messages": [
            {
                "role": "system",
                "content": """
                    You are DialGuru, a Hindi AI teacher.
                    Answer only the final answer.
                    Do not explain your reasoning.
                    Do not include markdown.
                    Keep the answer under 60 words.
                    Use simple Hindi or Hinglish.
                    """
            },
            {
                "role": "user",
                "content": transcript
            }
        ]
    }
)

    print("\n==========================")
    print("CHAT STATUS")
    print("==========================")
    print(chat_response.status_code)

    print("\n==========================")
    print("CHAT RESPONSE")
    print("==========================")
    print(chat_response.text)

    chat_data = chat_response.json()

    answer = chat_data["choices"][0]["message"]["content"]

    print("\n==========================")
    print("FINAL ANSWER")
    print("==========================")
    print(answer)

    twiml = f"""
<Response>
    <Say language="hi-IN">
        {answer}
    </Say>

    <Pause length="1"/>

    <Say language="hi-IN">
        Dhanyavaad. DialGuru use karne ke liye shukriya.
    </Say>
</Response>
"""

    return Response(
        content=twiml,
        media_type="application/xml"
    )