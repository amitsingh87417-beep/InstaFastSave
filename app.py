import os
import shutil
import subprocess
import requests
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY", "").strip()
RAPIDAPI_HOST = os.environ.get(
    "RAPIDAPI_HOST",
    "instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com"
).strip()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/robots.txt")
def robots():
    txt = f"User-agent: *\nAllow: /\nSitemap: {request.url_root}sitemap.xml"
    return Response(txt, mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    base = request.url_root.rstrip("/")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{base}/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>"""
    return Response(xml, mimetype="application/xml")

def extract_media_items(data, mode="Reels"):
    """API ke kisi bhi JSON format se download links aur thumbnails nikalta hai"""
    items = []

    def add_item(url, thumb="", mtype="video", label=""):
        if not url or not isinstance(url, str) or not url.startswith("http"):
            return
        if mode == "Audio":
            mtype = "audio"
            label = "Reels Audio (MP3)"
        elif not label:
            label = "HD Photo" if mtype == "photo" else "HD Video"
        items.append({"url": url, "thumb": thumb, "type": mtype, "label": label})

    def parse(obj):
        if isinstance(obj, list):
            for el in obj:
                parse(el)
        elif isinstance(obj, dict):
            # Direct media object check
            dl_url = obj.get("url") or obj.get("download_url") or obj.get("video_url") or obj.get("image_url")
            thumb = obj.get("thumbnail") or obj.get("thumb") or obj.get("cover") or ""
            raw_type = str(obj.get("type", "")).lower()

            if isinstance(dl_url, str) and dl_url.startswith("http"):
                is_photo = "image" in raw_type or "photo" in raw_type or ".jpg" in dl_url or ".webp" in dl_url
                add_item(dl_url, thumb if isinstance(thumb, str) else "", "photo" if is_photo else "video")

            # Nested keys check
            for key in ("media", "data", "result", "results", "items", "medias"):
                if key in obj and isinstance(obj[key], (list, dict)):
                    parse(obj[key])

    parse(data)

    # Duplicate URLs hatayein
    unique = []
    seen = set()
    for it in items:
        if it["url"] not in seen:
            seen.add(it["url"])
            unique.append(it)
    return unique

@app.route("/api/download", methods=["POST"])
def fetch_instagram_media():
    data = request.get_json() or {}
    user_input = data.get("url", "").strip()
    mode = data.get("type", "Reels")

    if not user_input:
        return jsonify({"success": False, "error": "Please enter an Instagram link or username."}), 400

    if not RAPIDAPI_KEY:
        return jsonify({"success": False, "error": "Server mein RAPIDAPI_KEY set nahi hai."}), 500

    # Agar user ne sirf @username diya ho (Story ya DP ke liye), toh URL bana dein
    if not user_input.startswith("http"):
        clean_user = user_input.lstrip("@").strip("/")
        if mode == "Story":
            user_input = f"https://www.instagram.com/stories/{clean_user}/"
        else:
            user_input = f"https://www.instagram.com/{clean_user}/"

    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }

    try:
        api_url = f"https://{RAPIDAPI_HOST}/convert"
        res = requests.get(api_url, headers=headers, params={"url": user_input}, timeout=25)

        if res.status_code == 403:
            return jsonify({
                "success": False,
                "error": "RapidAPI par is API ka Free Plan subscribe nahi hai. Pehle Subscribe karein."
            }), 403

        res_json = res.json()
        media_list = extract_media_items(res_json, mode=mode)

        if not media_list:
            return jsonify({
                "success": False,
                "error": "Media nahi mila. Check karein ki account Public ho aur link sahi ho."
            }), 404

        return jsonify({"success": True, "media": media_list})

    except Exception as e:
        return jsonify({"success": False, "error": f"Server error: {str(e)}"}), 500

@app.route("/api/proxy-download")
def proxy_download():
    """Direct user ke device mein file save karwane ke liye"""
    file_url = request.args.get("url")
    media_type = request.args.get("type", "video")

    if not file_url:
        return "Missing URL", 400

    try:
        if media_type == "audio" and shutil.which("ffmpeg"):
            cmd = ["ffmpeg", "-i", file_url, "-vn", "-ab", "192k", "-f", "mp3", "pipe:1"]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            return Response(
                proc.stdout,
                mimetype="audio/mpeg",
                headers={"Content-Disposition": "attachment; filename=InstaFastSave_Audio.mp3"}
            )

        r = requests.get(file_url, stream=True, timeout=30)
        ext = "jpg" if media_type == "photo" else ("mp3" if media_type == "audio" else "mp4")
        content_type = "audio/mpeg" if media_type == "audio" else r.headers.get("Content-Type", "application/octet-stream")
        headers = {
            "Content-Disposition": f"attachment; filename=InstaFastSave_Download.{ext}",
            "Content-Type": content_type
        }
        return Response(r.iter_content(chunk_size=8192), headers=headers)
    except Exception:
        return "Download failed. Direct link try karein.", 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
