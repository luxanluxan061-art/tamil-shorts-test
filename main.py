import os
import asyncio
import requests
import edge_tts
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

# 1. API Keys பெறுதல்
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

# 2. Gemini மூலம் தமிழ் ஸ்கிரிப்ட் மற்றும் ஆங்கில Keyword உருவாக்குதல்
def generate_script():
    prompt = """
    Create a short, inspiring 30-second motivational script in Tamil for YouTube Shorts.
    Also provide ONE simple 2-word English search keyword for background video (e.g., nature sunrise, mountain clouds, ocean waves).
    Reply strictly in this exact format:
    KEYWORD: <english keyword>
    SCRIPT: <tamil script>
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    text = response.text.strip()
    keyword = "nature sunrise"
    script = text

    for line in text.splitlines():
        if line.startswith("KEYWORD:"):
            keyword = line.replace("KEYWORD:", "").strip()
        elif line.startswith("SCRIPT:"):
            script = line.replace("SCRIPT:", "").strip()

    if "SCRIPT:" in text:
        script = text.split("SCRIPT:", 1)[1].strip()

    return keyword, script

# 3. Edge-TTS மூலம் தமிழ் குரல் (Audio) உருவாக்குதல்
async def create_voiceover(text, audio_path="voice.mp3"):
    communicate = edge_tts.Communicate(text, "ta-IN-PallaviNeural")
    await communicate.save(audio_path)

# 4. Pixabay-யிலிருந்து Background வீடியோ பதிவிறக்குதல்
def download_background_video(keyword, video_path="bg.mp4"):
    url = "https://pixabay.com"
    params = {
        "key": PIXABAY_API_KEY,
        "q": keyword,
        "per_page": 5
    }
    res = requests.get(url, params=params).json()
    hits = res.get("hits", [])

    if not hits:
        params["q"] = "nature"
        res = requests.get(url, params=params).json()
        hits = res.get("hits", [])

    video_url = hits[0]["videos"]["medium"]["url"]
    video_data = requests.get(video_url).content
    with open(video_path, "wb") as f:
        f.write(video_data)

# 5. குரல் மற்றும் வீடியோவை இணைத்து Shorts (9:16) உருவாக்குதல்
def build_video(audio_path="voice.mp3", bg_path="bg.mp4", output_path="output.mp4"):
    audio = AudioFileClip(audio_path)
    video = VideoFileClip(bg_path).without_audio()

    if video.duration < audio.duration:
        loops = int(audio.duration // video.duration) + 1
        video = concatenate_videoclips([video] * loops)

    video = video.subclip(0, audio.duration)

    # 9:16 Vertical (Shorts) அளவிற்கு மாற்றுதல்
    w, h = video.size
    target_ratio = 9 / 16
    new_w = int(h * target_ratio)
    if new_w < w:
        x_center = w // 2
        video = video.crop(x1=x_center - new_w // 2, x2=x_center + new_w // 2)

    video = video.resize((1080, 1920))
    final_video = video.set_audio(audio)
    final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")

if __name__ == "__main__":
    print("Generating script...")
    keyword, script = generate_script()
    print("Keyword:", keyword)
    print("Script:", script)

    print("Generating voiceover...")
    asyncio.run(create_voiceover(script))

    print("Downloading background video...")
    download_background_video(keyword)

    print("Building final video...")
    build_video()
    print("Done! Saved as output.mp4")
