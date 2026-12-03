import requests
import streamlit as st
import tweepy

st.set_page_config(page_title="Auto Social Poster", page_icon="📣")
st.title("📣 Auto Social Poster")
st.caption("Enter a topic. The app writes the post and publishes it for you.")


# ---------- Secrets (set in Streamlit Cloud > App settings > Secrets) ----------
def secret(name):
    return st.secrets.get(name, "")


# ---------- 1. Generate post (free Gemini API) ----------
def generate_post(topic: str, platform: str, tone: str, language: str) -> str:
    limit = "under 270 characters" if platform == "X (Twitter)" else "under 900 characters"
    prompt = (
        f"Write one engaging social media post for {platform} about: {topic}.\n"
        f"Tone: {tone}. Language: {language}. Keep it {limit}.\n"
        "Add 3-5 relevant hashtags at the end. Output ONLY the post text."
    )
    model = secret("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": secret("GEMINI_API_KEY")},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts).strip()


# ---------- 2. Publishers ----------
def post_facebook(text: str) -> str:
    page_id = secret("FB_PAGE_ID")
    token = secret("FB_PAGE_TOKEN")
    r = requests.post(
        f"https://graph.facebook.com/v19.0/{page_id}/feed",
        data={"message": text, "access_token": token},
        timeout=30,
    )
    r.raise_for_status()
    return f"Facebook OK (id: {r.json().get('id')})"


def post_x(text: str) -> str:
    x = tweepy.Client(
        consumer_key=secret("X_API_KEY"),
        consumer_secret=secret("X_API_SECRET"),
        access_token=secret("X_ACCESS_TOKEN"),
        access_token_secret=secret("X_ACCESS_SECRET"),
    )
    res = x.create_tweet(text=text[:280])
    return f"X OK (id: {res.data['id']})"


def post_telegram(text: str) -> str:
    r = requests.post(
        f"https://api.telegram.org/bot{secret('TELEGRAM_BOT_TOKEN')}/sendMessage",
        data={"chat_id": secret("TELEGRAM_CHAT_ID"), "text": text},
        timeout=30,
    )
    r.raise_for_status()
    return "Telegram OK"


def post_discord(text: str) -> str:
    r = requests.post(
        secret("DISCORD_WEBHOOK_URL"),
        json={"content": text[:2000]},
        timeout=30,
    )
    r.raise_for_status()
    return "Discord OK"


PUBLISHERS = {
    "Discord Channel": post_discord,
    "Facebook Page": post_facebook,
    "X (Twitter)": post_x,
    "Telegram Channel": post_telegram,
}

# ---------- 3. UI ----------
topic = st.text_input("Topic", placeholder="e.g. Benefits of drinking water in the morning")
col1, col2 = st.columns(2)
tone = col1.selectbox("Tone", ["Friendly", "Professional", "Funny", "Inspirational", "Informative"])
language = col2.selectbox("Language", ["English", "Urdu", "Roman Urdu", "Hindi", "Arabic"])
targets = st.multiselect("Post to", list(PUBLISHERS), default=["Discord Channel"])
auto = st.checkbox("Fully automatic (skip review and post immediately)")

if st.button("Generate & Post", type="primary") and topic and targets:
    try:
        with st.spinner("Writing post..."):
            base_platform = "X (Twitter)" if "X (Twitter)" in targets else targets[0]
            st.session_state["draft"] = generate_post(topic, base_platform, tone, language)
        st.session_state["targets"] = targets
        st.session_state["publish_now"] = auto
    except Exception as e:
        st.error(f"Generation failed: {e}")

if "draft" in st.session_state:
    draft = st.text_area("Post preview (editable)", st.session_state["draft"], height=200)

    def publish():
        for name in st.session_state["targets"]:
            try:
                st.success(PUBLISHERS[name](draft))
            except Exception as e:
                st.error(f"{name} failed: {e}")
        st.session_state.pop("draft", None)

    if st.session_state.get("publish_now"):
        publish()
    elif st.button("✅ Publish now"):
        publish()
