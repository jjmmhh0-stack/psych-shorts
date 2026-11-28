import os, re, asyncio, subprocess
from PIL import Image, ImageEnhance
import edge_tts

def clean_str(val):
    return re.sub(r'[\r\n\t\x00-\x1f\x7f]', '', str(val)).strip()

TITLE = clean_str(os.environ.get("SHORTS_TITLE", "심리학 팩트 #Shorts"))
HOOK = clean_str(os.environ.get("SHORTS_HOOK", "사람들이 당신을 만만하게 볼 때 하는 행동 3가지"))
P1 = clean_str(os.environ.get("SHORTS_P1", "1. 사소한 일에도 습관적으로 먼저 사과한다"))
P2 = clean_str(os.environ.get("SHORTS_P2", "2. 거절할 때 구구절절 긴 변명을 늘어놓는다"))
P3 = clean_str(os.environ.get("SHORTS_P3", "3. 상대방의 무례한 농담에도 억지로 웃어넘긴다"))
OUTRO = clean_str(os.environ.get("SHORTS_OUTRO", "하나만 고쳐도 주변 태도가 달라집니다"))

VOICE_KO = "ko-KR-SunHiNeural"

async def generate_tts(text, voice, raw_file, final_file, rate="+14%", end_pad=0.15):
    await edge_tts.Communicate(text, voice, rate=rate, volume="+12%").save(raw_file)
    af = f"silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse,apad=pad_dur={end_pad}"
    subprocess.run(["ffmpeg", "-y", "-i", raw_file, "-af", af, "-c:a", "libmp3lame", "-q:a", "2", final_file], check=True)

def get_duration(filename):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename]
    return float(subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout)

def split_2lines(text, max_chars=15):
    clean = " ".join(clean_str(text).split())
    words, lines, current = clean.split(" "), [], ""
    for w in words:
        if len(current) + len(w) + 1 <= max_chars:
            current = (current + " " + w).strip()
        else:
            if current: lines.append(current)
            current = w
            if len(lines) >= 2: break
    if current and len(lines) < 2: lines.append(current)
    line1 = clean_str(lines[0]) if len(lines) > 0 else ""
    line2 = clean_str(lines[1]) if len(lines) > 1 else ""
    return line1, line2

def write_line(filename, text):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(clean_str(text))

def prepare_bg(out_path="final_bg.jpg"):
    for fname in ["bg.jpg", "bg.png", "bg.jpeg"]:
        if os.path.exists(fname):
            img = Image.open(fname).convert("RGB").resize((1080, 1920), Image.LANCZOS)
            ImageEnhance.Brightness(img).enhance(0.45).save(out_path, quality=92)
            return
    Image.new("RGB", (1080, 1920), color=(15, 23, 42)).save(out_path)

async def main():
    prepare_bg("final_bg.jpg")
    await generate_tts(HOOK, VOICE_KO, "h_raw.mp3", "h.mp3", rate="+14%", end_pad=0.20)
    await generate_tts(P1, VOICE_KO, "p1_raw.mp3", "p1.mp3", rate="+14%", end_pad=0.18)
    await generate_tts(P2, VOICE_KO, "p2_raw.mp3", "p2.mp3", rate="+14%", end_pad=0.18)
    await generate_tts(P3, VOICE_KO, "p3_raw.mp3", "p3.mp3", rate="+14%", end_pad=0.20)
    await generate_tts(OUTRO, VOICE_KO, "o_raw.mp3", "o.mp3", rate="+14%", end_pad=0.30)

    d_h, d_1, d_2, d_3, d_o = get_duration("h.mp3"), get_duration("p1.mp3"), get_duration("p2.mp3"), get_duration("p3.mp3"), get_duration("o.mp3")
    t1 = d_h
    t2 = t1 + d_1
    t3 = t2 + d_2
    to = t3 + d_3
    total_dur = to + d_o

    with open("concat.txt", "w") as f:
        f.write("file 'h.mp3'\nfile 'p1.mp3'\nfile 'p2.mp3'\nfile 'p3.mp3'\nfile 'o.mp3'\n")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", "raw_audio.mp3"], check=True)
    subprocess.run(["ffmpeg", "-y", "-i", "raw_audio.mp3", "-filter:a", "loudnorm=I=-15:TP=-1.5:LRA=11", "full_audio.mp3"], check=True)

    font_ko = "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"

    h1, h2 = split_2lines(HOOK, 14)
    p1_1, p1_2 = split_2lines(P1, 16)
    p2_1, p2_2 = split_2lines(P2, 16)
    p3_1, p3_2 = split_2lines(P3, 16)
    o1, o2 = split_2lines(OUTRO, 16)

    for fn, txt in [("h1.txt", h1), ("h2.txt", h2), ("p1_1.txt", p1_1), ("p1_2.txt", p1_2), ("p2_1.txt", p2_1), ("p2_2.txt", p2_2), ("p3_1.txt", p3_1), ("p3_2.txt", p3_2), ("o1.txt", o1), ("o2.txt", o2)]:
        write_line(fn, txt)

    vf = (
        f"drawtext=fontfile={font_ko}:textfile=h1.txt:fontcolor=#FFD600:fontsize=64:borderw=7:bordercolor=black:x=(w-text_w)/2:y=200,"
        f"drawtext=fontfile={font_ko}:textfile=h2.txt:fontcolor=#FFD600:fontsize=64:borderw=7:bordercolor=black:x=(w-text_w)/2:y=282,"
        f"drawtext=fontfile={font_ko}:textfile=p1_1.txt:fontcolor=white:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=480:enable='gte(t,{t1})',"
        f"drawtext=fontfile={font_ko}:textfile=p1_2.txt:fontcolor=white:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=550:enable='gte(t,{t1})',"
        f"drawtext=fontfile={font_ko}:textfile=p2_1.txt:fontcolor=#80D8FF:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=720:enable='gte(t,{t2})',"
        f"drawtext=fontfile={font_ko}:textfile=p2_2.txt:fontcolor=#80D8FF:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=790:enable='gte(t,{t2})',"
        f"drawtext=fontfile={font_ko}:textfile=p3_1.txt:fontcolor=#00E676:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=960:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=p3_2.txt:fontcolor=#00E676:fontsize=54:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1030:enable='gte(t,{t3})',"
        f"drawtext=fontfile={font_ko}:textfile=o1.txt:fontcolor=#FF80AB:fontsize=52:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1240:enable='gte(t,{to})',"
        f"drawtext=fontfile={font_ko}:textfile=o2.txt:fontcolor=#FF80AB:fontsize=52:borderw=6:bordercolor=black:x=(w-text_w)/2:y=1310:enable='gte(t,{to})'"
    )
    subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", "final_bg.jpg", "-i", "full_audio.mp3", "-vf", vf, "-t", f"{total_dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "output.mp4"], check=True)
    print("심리학 팩트 쇼츠 완료: output.mp4", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
