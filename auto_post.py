import datetime
import os
from urllib.parse import quote

import requests

# ---- Settings you can change ----
LANGUAGE = "English"      # e.g. "Roman Urdu", "Urdu"
TONE = "Friendly"         # e.g. "Professional", "Funny", "Inspirational"
WITH_IMAGE = True         # set False to post text only
MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
# ---------------------------------


def gemini(prompt: str) -> str:
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


def pick_topic() -> str:
    with open("topics.txt", encoding="utf-8") as f:
        topics = [line.strip() for line in f if line.strip()]
    return topics[datetime.date.today().toordinal() % len(topics)]


def generate_post(topic: str) -> str:
    return gemini(
        f"Write one engaging social media post about: {topic}.\n"
        f"Tone: {TONE}. Language: {LANGUAGE}. Keep it under 900 characters.\n"
        "Add 3-5 relevant hashtags at the end. Output ONLY the post text."
    )


def generate_image(topic: str):
    """Returns image bytes, or None if anything fails (post then goes out as text only)."""
    try:
        desc = gemini(
            f"Describe in one English sentence (max 25 words) a beautiful, realistic, "
            f"text-free photo that illustrates this topic: {topic}. Output ONLY the sentence."
        )
        url = (
            f"https://image.pollinations.ai/prompt/{quote(desc)}"
            "?width=1080&height=1080&nologo=true&model=flux"
        )
        r = requests.get(url, timeout=120)
        if r.ok and r.headers.get("content-type", "").startswith("image/"):
            return r.content
        print("Image service returned no image:", r.status_code)
    except Exception as e:
        print("Image generation failed:", e)
    return None


def post_discord(text: str, img):
    url = os.getenv("DISCORD_WEBHOOK_URL")
    if not url:
        return
    if img:
        r = requests.post(url, data={"content": text[:2000]},
                          files={"file": ("post.jpg", img, "image/jpeg")}, timeout=60)
    else:
        r = requests.post(url, json={"content": text[:2000]}, timeout=30)
    r.raise_for_status()
    print("Posted to Discord")


def post_facebook(text: str, img):
    page_id, token = os.getenv("FB_PAGE_ID"), os.getenv("FB_PAGE_TOKEN")
    if not (page_id and token):
        return
    base = f"https://graph.facebook.com/v25.0/{page_id}"
    if img:
        r = requests.post(f"{base}/photos", data={"caption": text, "access_token": token},
                          files={"source": ("post.jpg", img, "image/jpeg")}, timeout=60)
    else:
        r = requests.post(f"{base}/feed", data={"message": text, "access_token": token}, timeout=30)
    r.raise_for_status()
    print("Posted to Facebook:", r.json().get("id"))


if __name__ == "__main__":
    topic = pick_topic()
    print("Topic:", topic)
    post = generate_post(topic)
    print(post)
    image = generate_image(topic) if WITH_IMAGE else None
    post_discord(post, image)
    post_facebook(post, image)
