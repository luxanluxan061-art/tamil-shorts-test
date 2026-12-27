import os
import json
import asyncio
import requests
import edge_tts
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeAudioClip, concatenate_videoclips

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

# 1. Gemini மூலம் 45-55 வினாடி காமெடி கார்ட்டூன் கதை & பல காட்சிகளுக்கான Keywords உருவாக்குதல்
def generate_comedy_script():
    prompt = """
    Write a hilarious, fast-paced, family-friendly comedy story script in Tamil for a 45 to 55-second YouTube Short that appeals to both kids and adults.
    Use natural, lively spoken Tamil (colloquial style) with funny twists and punchlines.
    Also provide 5 different simple 2-word English keywords for cartoon/animation background clips matching the scenes (e.g., funny cartoon, cute cat animation, cartoon running, funny dog, cartoon surprise).
    
    Reply strictly in valid JSON format like this:
    {
      "keywords": ["funny cartoon", "cartoon animal", "cartoon running", "funny character", "cartoon laugh"],
      "script": "Your full Tamil comedy story here..."
    }
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    raw_text = response.text.strip()
    if raw_text.startswith("```json"):
        raw_text = raw_text.replace("```json", "").replace("```", "").strip()
    elif raw_text.startswith("```"):
        raw_text = raw_text.replace("```", "").strip()
        
    data = json.loads(raw_text)
    return data["keywords"], data["script"]

# 2. Edge-TTS மூலம் உற்சாகமான ஆண் குரல் (Male Voice) உருவாக்குதல்
async def create_voiceover(text, audio_path="voice.mp3"):
    # ஆண் குரல் (Valluvar) மற்றும் சற்று வேகமான பேச்சு (+12% rate)
    communicate = edge_tts.Communicate(text, "ta-IN-ValluvarNeural", rate="+12%")
    await communicate.save(audio_path)

# 3. Pixabay-யிலிருந்து 5 வெவ்வேறு கார்ட்டூன்/அனிமேஷன் கிளிப்களைப் பதிவிறக்குதல்
def download_cartoon_clips(keywords):
    url = "https://pixabay.com" + "/api/videos/"
    downloaded_files = []
    
    for idx, kw in enumerate(keywords):
        params = {
            "key": PIXABAY_API_KEY,
            "q": kw,
            "video_type": "animation",
            "per_page": 5
        }
        res = requests.get(url, params=params).json()
        hits = res.get("hits", [])
        
        # கார்ட்டூன் கிடைக்காவிட்டால் பொதுவான அனிமேஷன் தேடுதல்
        if not hits:
            params["q"] = "cartoon"
            res = requests.get(url, params=params).json()
            hits = res.get("hits", [])
            
        if hits:
            # ஒவ்வொரு காட்சிக்கும் வெவ்வேறு வீடியோவைத் தேர்ந்தெடுத்தல்
            chosen_hit = hits[idx % len(hits)]
            video_url = chosen_hit["videos"]["medium"]["url"]
            video_data = requests.get(video_url).content
            filename = f"clip_{idx}.mp4"
            with open(filename, "wb") as f:
                f.write(video_data)
            downloaded_files.append(filename)
            
    return downloaded_files

# 4. கிளிப்புகள், குரல் மற்றும் காமெடி பின்னணி இசையை (BGM) இணைத்தல்
def build_comedy_video(clip_files, audio_path="voice.mp3", output_path="final_short.mp4"):
    voice = AudioFileClip(audio_path)
    total_duration = voice.duration
    
    # ஒவ்வொரு காட்சியும் எத்தனை வினாடிகள் ஓட வேண்டும் எனப் பிரித்தல்
    clip_duration = total_duration / len(clip_files)
    processed_clips = []
    
    for file in clip_files:
        clip = VideoFileClip(file).without_audio()
        if clip.duration < clip_duration:
            loops = int(clip_duration // clip.duration) + 1
            clip = concatenate_videoclips([clip] * loops)
        clip = clip.subclip(0, clip_duration)
        
        # 9:16 Vertical (Shorts) அளவிற்கு மாற்றுதல்
        w, h = clip.size
        target_ratio = 9 / 16
        new_w = int(h * target_ratio)
        if new_w < w:
            x_center = w // 2
            clip = clip.crop(x1=x_center - new_w // 2, x2=x_center + new_w // 2)
        clip = clip.resize((1080, 1920))
        processed_clips.append(clip)
        
    final_video = concatenate_videoclips(processed_clips, method="compose")
    
    # பின்னணி இசை (bgm.mp3) இருந்தால் 15% ஒலியளவில் (Volume) இணைத்தல்
    if os.path.exists("bgm.mp3"):
        bgm = AudioFileClip("bgm.mp3").volumex(0.15)
        if bgm.duration < total_duration:
            bgm_loops = int(total_duration // bgm.duration) + 1
            bgm = concatenate_videoclips([bgm] * bgm_loops)
        bgm = bgm.subclip(0, total_duration)
        final_audio = CompositeAudioClip([voice, bgm])
    else:
        final_audio = voice
        
    final_video = final_video.set_audio(final_audio)
    final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")

if __name__ == "__main__":
    print("Generating trending comedy cartoon script...")
    keywords, script = generate_comedy_script()
    print("Keywords:", keywords)
    print("Script:", script)
    
    print("Generating energetic male voiceover...")
    asyncio.run(create_voiceover(script))
    
    print("Downloading cartoon clips...")
    clips = download_cartoon_clips(keywords)
    
    print("Building final comedy short...")
    build_comedy_video(clips)
    print("Done! Saved as final_short.mp4")
