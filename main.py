import os
import json
import asyncio
import requests
import edge_tts
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

# 1. Gemini மூலம் தமிழ் Script மற்றும் Search Keyword உருவாக்குதல்
def generate_tamil_script():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = """
    YouTube Shorts-க்காக 30 வினாடிகளில் சொல்லக்கூடிய ஒரு சுவாரஸ்யமான பொது அறிவு அல்லது தன்னம்பிக்கைத் தகவலை எளிய தமிழில் எழுது.
    பதிலை கீழ்க்கண்ட JSON வடிவத்தில் மட்டும் கொடு:
    {
      "title": "வீடியோ தலைப்பு (தமிழில் #Shorts உடன்)",
      "script": "பேச வேண்டிய முழுத் தமிழ் உரை மட்டும் (எந்த குறியீடுகளும் இன்றி)",
      "keyword": "Pixabay-இல் வீடியோ தேட 2 ஆங்கில வார்த்தைகள் (உதாரணம்: nature sunrise)"
    }
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"}
    )
    return json.loads(response.text)

# 2. Edge-TTS மூலம் இலவச தமிழ் AI குரல் உருவாக்குதல்
async def create_voiceover(text, output_audio="voice.mp3"):
    # ஆண் குரலுக்கு: ta-IN-ValluvarNeural | பெண் குரலுக்கு: ta-IN-PallaviNeural
    communicate = edge_tts.Communicate(text, "ta-IN-ValluvarNeural")
    await communicate.save(output_audio)

# 3. Pixabay மூலம் இலவச Vertical (9:16) வீடியோ பதிவிறக்கம்
def download_background_video(keyword, output_video="bg.mp4"):
    api_key = os.environ["PIXABAY_API_KEY"]
    url = "https://pixabay.com"
params = {
    "key": PIXABAY_API_KEY,  # உங்கள் கோப்பில் API Key சேமிக்கப்பட்டுள்ள மாறியின் (variable) பெயரை இடவும்
    "q": keyword,
    "per_page": 5
}
res = requests.get(url, params=params).json()
    res = requests.get(url).json()
    hits = res.get("hits", [])
    if not hits:
        res = requests.get(f"https://pixabay.com{api_key}&q=nature&orientation=vertical&per_page=5").json()
        hits = res["hits"]
    video_url = hits[0]["videos"]["medium"]["url"]
    video_data = requests.get(video_url).content
    with open(output_video, "wb") as f:
        f.write(video_data)

# 4. குரலையும் வீடியோவையும் இணைத்து Shorts உருவாக்குதல்
def assemble_video(bg_path="bg.mp4", audio_path="voice.mp3", final_path="final_short.mp4"):
    audio = AudioFileClip(audio_path)
    clip = VideoFileClip(bg_path)
    
    # குரலின் நீளத்திற்கு ஏற்ப வீடியோவை Loop செய்தல்
    loops = int(audio.duration // clip.duration) + 1
    final_clip = concatenate_videoclips([clip] * loops).subclip(0, audio.duration)
    final_clip = final_clip.resize(height=1280)
    final_clip = final_clip.crop(x_center=final_clip.w/2, width=720, height=1280)
    final_clip = final_clip.set_audio(audio)
    
    final_clip.write_videofile(final_path, fps=24, codec="libx264", audio_codec="aac")

if __name__ == "__main__":
    data = generate_tamil_script()
    print("Title:", data["title"])
    print("Script:", data["script"])
    asyncio.run(create_voiceover(data["script"]))
    download_background_video(data["keyword"])
    assemble_video()
    print("Video successfully generated: final_short.mp4")
