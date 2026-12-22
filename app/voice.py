"""Sarvam speech-to-text and text-to-speech."""
import asyncio
import json
import re
import urllib.error
import urllib.request
import uuid

from .config import env

API = "https://api.sarvam.ai"

def _send(path: str, data: bytes, content_type: str) -> dict:
    request = urllib.request.Request(API + path, data=data, headers={
        "api-subscription-key": env("SARVAM_API_KEY"), "Content-Type": content_type})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"Sarvam API returned {error.code}: {error.read().decode(errors='replace')[:500]}") from error

def _multipart(fields: dict, audio: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="question.wav"\r\n'
             "Content-Type: audio/wav\r\n\r\n").encode() + audio + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

async def transcribe(wav: bytes) -> str:
    body, content_type = _multipart(
        {"model": env("STT_MODEL", "saaras:v4"), "mode": "transcribe", "language_code": "en-IN"}, wav)
    return (await asyncio.to_thread(_send, "/speech-to-text", body, content_type))["transcript"]

def spoken_text(answer: str) -> str:
    """Don't read citations or the source list aloud."""
    text = answer.split("\n\nSources:")[0]
    text = re.sub(r"\s*\[S\d+(?:,\s*S\d+)*\]", "", text)
    return re.sub(r"\[REDACTED \w+\]", "redacted", text)[:1500]

async def synthesize(answer: str) -> str:
    """Return base64 WAV audio of the (already redacted) answer."""
    body = json.dumps({"text": spoken_text(answer), "language_code": "en-IN",
                       "model": env("TTS_MODEL", "bulbul:v3"), "speaker": env("TTS_SPEAKER", "shubh")}).encode()
    return (await asyncio.to_thread(_send, "/text-to-speech", body, "application/json"))["audios"][0]
