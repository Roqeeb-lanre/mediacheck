import json
import subprocess
import sys


def probe(path):
    """Run ffprobe and return the file's details as a dictionary."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def summarize(info):
    """Pick out the useful facts about the video and audio."""
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)

    summary = {"duration": float(info["format"]["duration"])}

    if video:
        num, den = video["r_frame_rate"].split("/")
        summary["video"] = {
            "codec": video["codec_name"],
            "width": video["width"],
            "height": video["height"],
            "fps": round(int(num) / int(den), 2),
            "pix_fmt": video.get("pix_fmt"),
        }
    if audio:
        summary["audio"] = {
            "codec": audio["codec_name"],
            "sample_rate": int(audio["sample_rate"]),
            "channels": audio["channels"],
        }
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python probe.py <file>")
        sys.exit(1)
    print(json.dumps(summarize(probe(sys.argv[1])), indent=2))