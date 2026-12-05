"""Sends one tiny real request to Gemini and says whether the connection works."""
import app  # loads .env and gemini.env
from services import gemini
from services.common import ServiceError

HINTS = {"bad_key": "The key was refused. Create a new one in Google AI Studio.",
         "not_allowed": "This key or project is not allowed to use the model.",
         "rejected": "The request was rejected. Check GEMINI_MODEL.",
         "rate_limited": "Rate limit reached. Wait a minute and try again.",
         "quota": "Quota used up. Check your plan in Google AI Studio.",
         "unreachable": "No connection to Google. Check your internet.",
         "timeout": "Google took too long to answer."}

if not gemini.key():
    print("No GEMINI_API_KEY found in .env or gemini.env")
else:
    print("Testing model:", gemini.model())
    try:
        print("Gemini answered:", gemini.ask("Answer briefly.", "Say hello in Arabic.")[:200])
        print("CONNECTION OK")
    except ServiceError as error:
        print("FAILED:", error, "-", HINTS.get(error.code, "Try again, or send this line for help."))
