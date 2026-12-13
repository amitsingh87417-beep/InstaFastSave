import os
import shutil
import subprocess
import requests
from datetime import datetime, timezone
from flask import Flask, render_template, request, jsonify, Response, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

SITE_URL = os.environ.get("SITE_URL", "https://instafastsave.onrender.com").rstrip("/")

RAPIDAPI_HOST = os.environ.get(
    "RAPIDAPI_HOST",
    "instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com"
).strip()

def get_api_keys():
    """Render Environment Variables se sabhi RapidAPI keys collect karta hai"""
    keys = []
    main_key = os.environ.get("RAPIDAPI_KEY", "").strip()
    if main_key:
        for k in main_key.split(","):
            if k.strip():
                keys.append(k.strip())

    for i in range(2, 11):
        extra = os.environ.get(f"RAPIDAPI_KEY_{i}", "").strip()
        if extra and extra not in keys:
            keys.append(extra)

    return keys

@app.route("/")
def home():
    return render_template("index.html", site_url=SITE_URL)

# Keep-alive endpoints for Render anti-sleep (UptimeRobot / Cron-job.org)
@app.route("/ping")
@app.route("/health")
def health_check():
    return jsonify({
        "status": "ok",
        "service": "InstaFastSave",
        "keys_loaded": len(get_api_keys()),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200

# Root favicon & manifest routes for Google Search & Browsers
@app.route("/favicon.ico")
def favicon_ico():
    return send_from_directory(app.static_folder, "favicon.ico", mimetype="image/vnd.microsoft.icon")

@app.route("/favicon.svg")
def favicon_svg():
    return send_from_directory(app.static_folder, "favicon.svg", mimetype="image/svg+xml")

@app.route("/favicon.png")
def favicon_png():
    return send_from_directory(app.static_folder, "favicon.png", mimetype="image/png")

@app.route("/apple-touch-icon.png")
def apple_touch_icon():
    return send_from_directory(app.static_folder, "apple-touch-icon.png", mimetype="image/png")

@app.route("/site.webmanifest")
def webmanifest():
    return send_from_directory(app.static_folder, "site.webmanifest", mimetype="application/manifest+json")

@app.route("/robots.txt")
def robots():
    txt = f"""User-agent: *
Allow: /
Disallow: /api/

Sitemap: {SITE_URL}/sitemap.xml
"""
    return Response(txt, mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>"""
    return Response(xml, mimetype="application/xml")

def extract_media_items(data, mode="Reels"):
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
            dl_url = obj.get("url") or obj.get("download_url") or obj.get("video_url") or obj.get("image_url")
            thumb = obj.get("thumbnail") or obj.get("thumb") or obj.get("cover") or ""
            raw_type = str(obj.get("type", "")).lower()

            if isinstance(dl_url, str) and dl_url.startswith("http"):
                is_photo = "image" in raw_type or "photo" in raw_type or ".jpg" in dl_url or ".webp" in dl_url
                add_item(dl_url, thumb if isinstance(thumb, str) else "", "photo" if is_photo else "video")

            for key in ("media", "data", "result", "results", "items", "medias"):
                if key in obj and isinstance(obj[key], (list, dict)):
                    parse(obj[key])

    parse(data)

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

    api_keys = get_api_keys()
    if not api_keys:
        return jsonify({"success": False, "error": "Server mein koi bhi RAPIDAPI_KEY set nahi hai."}), 500

    if not user_input.startswith("http"):
        clean_user = user_input.lstrip("@").strip("/")
        if mode == "Story":
            user_input = f"https://www.instagram.com/stories/{clean_user}/"
        else:
            user_input = f"https://www.instagram.com/{clean_user}/"

    api_url = f"https://{RAPIDAPI_HOST}/convert"
    last_error = "Media nahi mila. Check karein ki account Public ho aur link sahi ho."

    for key in api_keys:
        headers = {
            "x-rapidapi-key": key,
            "x-rapidapi-host": RAPIDAPI_HOST
        }
        try:
            res = requests.get(api_url, headers=headers, params={"url": user_input}, timeout=25)

            if res.status_code in (403, 429):
                last_error = "API key ki limit khatam ho gayi hai. Nayi key add karein."
                continue

            if res.status_code != 200:
                continue

            res_json = res.json()
            media_list = extract_media_items(res_json, mode=mode)

            if media_list:
                return jsonify({"success": True, "media": media_list})

        except Exception as e:
            last_error = f"Server error: {str(e)}"
            continue

    return jsonify({"success": False, "error": last_error}), 404

@app.route("/api/proxy-download")
def proxy_download():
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
