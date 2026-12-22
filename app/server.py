"""Web app: text and voice endpoints plus a one-page UI.

The 'signed in as' dropdown stands in for real authentication (SSO) in this demo.
"""
import logging
from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from . import agent, voice

INDEX = Path(__file__).parent / "static" / "index.html"
MAX_AUDIO_BYTES = 2_000_000

async def index(request):
    return FileResponse(INDEX)

async def chat(request):
    if not request.headers.get("content-type", "").startswith("application/json"):
        return JSONResponse({"error": "Send JSON."}, 415)
    try:
        body = await request.json()
        question, user_id = str(body["question"]), str(body["user_id"])
        return JSONResponse(await agent.ask(question, user_id))
    except (KeyError, TypeError, ValueError):
        return JSONResponse({"error": "Send question and user_id."}, 400)
    except Exception:
        logging.exception("chat failed")
        return JSONResponse({"error": "Something went wrong. Check the server log."}, 500)

async def talk(request):
    form = await request.form()
    try:
        audio = await form["audio"].read()
        user_id = str(form["user_id"])
    except (KeyError, AttributeError):
        return JSONResponse({"error": "Send audio and user_id."}, 400)
    if len(audio) > MAX_AUDIO_BYTES:
        return JSONResponse({"error": "Recording too long (30 seconds maximum)."}, 413)
    try:
        transcript = await voice.transcribe(audio)
        if not transcript.strip():
            return JSONResponse({"error": "I didn't catch that."}, 422)
        result = await agent.ask(transcript, user_id)
        result["audio"] = await voice.synthesize(result["answer"])
        return JSONResponse(result)
    except Exception:
        logging.exception("voice failed")
        return JSONResponse({"error": "Voice request failed. Check the server log."}, 500)

app = Starlette(routes=[
    Route("/", index),
    Route("/chat", chat, methods=["POST"]),
    Route("/voice", talk, methods=["POST"]),
])
