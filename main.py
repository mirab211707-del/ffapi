import asyncio
import re
import time
from fastapi import FastAPI, HTTPException
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
from pydantic import BaseModel
import os

# ----------------------
# CONFIG
# ----------------------
API_ID = 31915120
API_HASH = "818357628da747df8f56b255061901aa"
BOT_USERNAME = "TejaInfo_bot"  # without @
SESSION_NAME = "mysession"      # Telethon session filename

# ----------------------
# FASTAPI INIT
# ----------------------
app = FastAPI(title="UID Checker API")

# ----------------------
# TELETHON CLIENT
# ----------------------
client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

# Ensure client is started once
async def start_client():
    if not client.is_connected():
        await client.start()
        if not await client.is_user_authorized():
            raise Exception("Telethon session not authorized. Run locally to authorize first.")

# ----------------------
# API MODEL
# ----------------------
class UIDResponse(BaseModel):
    uid: str
    name: str

# ----------------------
# API ROUTE
# ----------------------
@app.get("/uid/{uid}", response_model=UIDResponse)
async def get_uid_name(uid: str):
    await start_client()

    try:
        # Send command to bot
        await client.send_message(BOT_USERNAME, f"/get {uid}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send message: {e}")

    # Wait for bot reply up to 5 seconds
    start_time = time.time()
    name_found = None

    while time.time() - start_time < 5:
        async for message in client.iter_messages(BOT_USERNAME, limit=5):
            text = message.raw_text
            text = re.sub(r'\u200b', '', text)  # remove zero-width chars

            match = re.search(r"[\|\-└┌├─]*\s*ɴᴀᴍᴇ:\s*(.+)", text, re.IGNORECASE)
            if match:
                name_found = match.group(1).strip()
                break

        if name_found:
            break
        await asyncio.sleep(0.5)

    if not name_found:
        raise HTTPException(status_code=404, detail="Bot did not reply or name not found within 5 seconds.")

    return {"uid": uid, "name": name_found}

# ----------------------
# START TELETHON CLIENT WHEN APP STARTS
# ----------------------
@app.on_event("startup")
async def startup_event():
    await start_client()

# ----------------------
# CLEANUP
# ----------------------
@app.on_event("shutdown")
async def shutdown_event():
    await client.disconnect()

# ----------------------
# RUN LOCAL (optional)
# ----------------------
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
