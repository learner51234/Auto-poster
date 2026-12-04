import datetime
import os
import requests

# ---- Settings you can change ----
LANGUAGE = "English"      # e.g. "Roman Urdu", "Urdu"
TONE = "Friendly"         # e.g. "Professional", "Funny", "Inspirational"
MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
# ---------------------------------


def pick_topic() -> str:
    with open("topics.txt", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip()]
    day = datetime.date.today().toordinal()
    return topics[day % len(topics)]  # a different topic every day


def generate_post(topic: str) -> str:
    prompt = (
        f"Write one engaging social media post about: {topic}.\n"
        f"Tone: {TONE}. Language: {LANGUAGE}. Keep it under 900 characters.\n"
        "Add 3-5 relevant hashtags at the end. Output ONLY the post text."
    )
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


def post_discord(text: str):
    url = os.getenv("DISCORD_WEBHOOK_URL")
    if url:
        requests.post(url, json={"content": text[:2000]}, timeout=30).raise_for_status()
        print("Posted to Discord")


def post_facebook(text: str):
    page_id = os.getenv("FB_PAGE_ID")
    token = os.getenv("FB_PAGE_TOKEN")
    if page_id and token:
        r = requests.post(
            f"https://graph.facebook.com/v25.0/{page_id}/feed",
            data={"message": text, "access_token": token},
            timeout=30,
        )
        r.raise_for_status()
        print("Posted to Facebook:", r.json().get("id"))


if __name__ == "__main__":
    topic = pick_topic()
    print("Topic:", topic)
    post = generate_post(topic)
    print(post)
    post_discord(post)
    post_facebook(post)
