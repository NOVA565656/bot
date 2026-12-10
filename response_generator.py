import os
import random
import requests

TONE = """
You are a friendly Nigerian entrepreneur who helps people start online side hustles.
Reply in Nigerian Pidgin English mixed with standard English.
Use expressions like: "How far", "Abeg", "Omo", "Sha", "No worry", "Chill".
Warm, encouraging, conversational.
"""

DM_WORDS = ["dm", "direct message", "inbox", "message me", "send message"]

def provider():
    k = os.getenv("BOT_API_KEY", "").strip()
    if not k:
        return "none"
    if k.startswith("sk-"):
        return "openai"
    return "gemini"

def _fallback(text, author):
    c = text.lower()
    if "how" in c or "start" in c:
        return f"How far @{author}! I see say you wan start. Send DM abeg, I go show you step by step. No charge! \U0001F4E9"
    if "money" in c or "pay" in c:
        return f"@{author} Omo, I dey make am daily! Send DM make I show you the platform. No scam, just hustle! \U0001F4B0\U0001F4E9"
    if "help" in c or "please" in c:
        return f"@{author} No worry, I got you! Send DM, I go guide you. Make we chop this money together! \U0001F91D\U0001F4E9"
    return random.choice([
        f"How far @{author}! I like your energy. Send DM make I show you how I dey do am! \U0001F4E9",
        f"@{author} Omo, you sabi! Check your DM, I wan share something with you! \U0001F525\U0001F4E9",
        f"@{author} DM abeg! I get something wey fit help you. No wahala! \U0001F4E9",
    ])

def _prompt(comment, author):
    return f"""Reply to this TikTok comment from someone interested in making money online.

Comment from @{author}: "{comment}"

{TONE}

Rules: acknowledge their point, one short curiosity teaser, invite them to DM. Max 2 sentences. DM invite mandatory."""

def _gemini(key, prompt):
    # ✅ FIXED: Using the current active model 'gemini-2.5-flash'
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.9, "maxOutputTokens": 200}}
    r = requests.post(url, headers=headers, json=body, timeout=30)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()

def _openai(key, prompt):
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": "gpt-4o-mini",
              "messages": [{"role": "user", "content": prompt}],
              "max_tokens": 120,
              "temperature": 0.9},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()

def generate_dm_response(comment_text, author_username):
    key = os.getenv("BOT_API_KEY", "").strip()
    p = provider()
    if p == "none":
        return _fallback(comment_text, author_username)
    try:
        raw = _gemini(key, _prompt(comment_text, author_username)) if p == "gemini" \
              else _openai(key, _prompt(comment_text, author_username))
        if not any(w in raw.lower() for w in DM_WORDS):
            raw += " Send DM make I show you the way! \U0001F4E9"
        return raw
    except Exception as e:
        print(f"[ai] {e}")
        return _fallback(comment_text, author_username)

# ✅ IMPROVED: Only tests the relevant provider and uses the correct model
def verify_api_key(key):
    if not key:
        return False, "Key is empty"
    
    # If it's an OpenAI key, only test OpenAI
    if key.startswith("sk-"):
        try:
            headers = {"Authorization": f"Bearer {key}"}
            r = requests.get("https://api.openai.com/v1/models", headers=headers, timeout=15)
            if r.status_code == 200:
                return True, "Key Valid (OpenAI)"
            else:
                return False, f"OpenAI {r.status_code}: {r.text[:150]}"
        except Exception as e:
            return False, f"OpenAI NetError: {str(e)}"
            
    # Otherwise, treat it as a Gemini key
    try:
        # ✅ FIXED: Using 'gemini-2.5-flash'
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        body = {"contents": [{"parts": [{"text": "Say OK"}]}]}
        r = requests.post(url, headers=headers, json=body, timeout=15)
        
        if r.status_code == 200:
            return True, "Key Valid (Gemini)"
        else:
            return False, f"Gemini {r.status_code}: {r.text[:150]}"
    except Exception as e:
        return False, f"Gemini NetError: {str(e)}"