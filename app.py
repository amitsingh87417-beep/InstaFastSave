import os
import re
import shutil
import subprocess
import requests
import instaloader
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Environment Variables se dummy Instagram account details
IG_USERNAME = os.environ.get("IG_USERNAME", "")
IG_PASSWORD = os.environ.get("IG_PASSWORD", "")

# Instaloader setup
L = instaloader.Instaloader(
    download_pictures=False,
    download_videos=False,
    download_video_thumbnails=False,
    download_geotags=False,
    download_comments=False,
    save_metadata=False
)

is_logged_in = False

def ensure_login():
    """Backend dummy Instagram account ko login rakhta hai"""
    global is_logged_in
    if is_logged_in:
        return True
    if not IG_USERNAME or not IG_PASSWORD:
        return False
    try:
        L.login(IG_USERNAME, IG_PASSWORD)
        is_logged_in = True
        return True
    except Exception as e:
        print(f"Instagram Login Error: {e}")
        return False

def extract_username(text):
    """Link ya @username se clean Instagram username nikalta hai"""
    text = text.strip()
    match = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", text)
    if match:
        name = match.group(1)
        if name not in ("p", "reel", "reels", "tv", "stories", "explore"):
            return name
    clean = text.lstrip("@").split("/")[0].split("?")[0]
    if re.match(r"^[A-Za-z0-9_.]{1,30}$", clean):
        return clean
    return None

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

@app.route("/api/download", methods=["POST"])
def fetch_instagram_media():
    data = request.get_json() or {}
    user_input = data.get("url", "").strip()
    mode = data.get("type", "Reels")

    if not user_input:
        return jsonify({"success": False, "error": "Please enter an Instagram link or username."}), 400

    logged_in = ensure_login()
    media_list = []

    try:
        # 1. HD Profile DP Mode
        if mode == "DP":
            username = extract_username(user_input)
            if not username:
                return jsonify({"success": False, "error": "Sahi Instagram username ya profile link dalein."}), 400
            profile = instaloader.Profile.from_username(L.context, username)
            media_list.append({
                "url": profile.profile_pic_url,
                "thumb": profile.profile_pic_url,
                "type": "photo",
                "label": f"@{username} HD DP"
            })

        # 2. Instagram Stories Mode
        elif mode == "Story" or "instagram.com/stories/" in user_input:
            if not logged_in:
                return jsonify({
                    "success": False,
                    "error": "Stories download karne ke liye backend mein IG_USERNAME aur IG_PASSWORD set karein."
                }), 500

            story_match = re.search(r"instagram\.com/stories/([A-Za-z0-9_.]+)", user_input)
            username = story_match.group(1) if story_match else extract_username(user_input)
            if not username:
                return jsonify({"success": False, "error": "Story link ya @username sahi dalein."}), 400

            profile = instaloader.Profile.from_username(L.context, username)
            for story in L.get_stories(userids=[profile.userid]):
                for item in story.get_items():
                    media_list.append({
                        "url": item.video_url if item.is_video else item.url,
                        "thumb": item.url,
                        "type": "video" if item.is_video else "photo",
                        "label": f"Story by @{username}"
                    })

        # 3. Reels, Videos, Photos, Carousels, Audio (MP3)
        else:
            post_match = re.search(r"/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", user_input)
            if not post_match:
                return jsonify({
                    "success": False,
                    "error": "Link galat hai. Reel, Video, Photo ya Carousel ka direct link paste karein."
                }), 400

            shortcode = post_match.group(1)
            post = instaloader.Post.from_shortcode(L.context, shortcode)

            if mode == "Audio":
                if not post.is_video:
                    return jsonify({"success": False, "error": "Yeh photo post hai. Audio ke liye Reel ya Video link dalein."}), 400
                media_list.append({
                    "url": post.video_url,
                    "thumb": post.url,
                    "type": "audio",
                    "label": "Reels Audio (MP3)"
                })
            elif post.typename == "GraphSidecar":
                for idx, node in enumerate(post.get_sidecar_nodes(), 1):
                    media_list.append({
                        "url": node.video_url if node.is_video else node.display_url,
                        "thumb": node.display_url,
                        "type": "video" if node.is_video else "photo",
                        "label": f"Slide #{idx}"
                    })
            else:
                media_list.append({
                    "url": post.video_url if post.is_video else post.url,
                    "thumb": post.url,
                    "type": "video" if post.is_video else "photo",
                    "label": "HD Video" if post.is_video else "HD Photo"
                })

        if not media_list:
            return jsonify({
                "success": False,
                "error": "Koi media nahi mila. Check karein ki account Public ho aur story active ho."
            }), 404

        return jsonify({"success": True, "media": media_list})

    except instaloader.exceptions.LoginRequiredException:
        return jsonify({
            "success": False,
            "error": "Instagram ne login manga hai. Backend account check karein."
        }), 403
    except instaloader.exceptions.PrivateProfileNotFollowedException:
        return jsonify({
            "success": False,
            "error": "Yeh account Private hai. Sirf Public accounts ka media download ho sakta hai."
        }), 403
    except instaloader.exceptions.ProfileNotExistsException:
        return jsonify({"success": False, "error": "Yeh Instagram username exist nahi karta."}), 404
    except Exception as e:
        return jsonify({"success": False, "error": f"Server error: {str(e)}"}), 500

@app.route("/api/proxy-download")
def proxy_download():
    """Direct device mein file save karwane ke liye (Audio MP3 conversion support ke saath)"""
    file_url = request.args.get("url")
    media_type = request.args.get("type", "video")

    if not file_url:
        return "Missing URL", 400

    try:
        if media_type == "audio" and shutil.which("ffmpeg"):
            cmd = [
                "ffmpeg", "-i", file_url,
                "-vn", "-ab", "192k", "-f", "mp3", "pipe:1"
            ]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            return Response(
                proc.stdout,
                mimetype="audio/mpeg",
                headers={"Content-Disposition": "attachment; filename=InstaFluxPro_Audio.mp3"}
            )

        r = requests.get(file_url, stream=True, timeout=30)
        if media_type == "photo":
            ext = "jpg"
        elif media_type == "audio":
            ext = "mp3"
        else:
            ext = "mp4"

        content_type = "audio/mpeg" if media_type == "audio" else r.headers.get("Content-Type", "application/octet-stream")
        headers = {
            "Content-Disposition": f"attachment; filename=InstaFluxPro_Download.{ext}",
            "Content-Type": content_type
        }
        return Response(r.iter_content(chunk_size=8192), headers=headers)
    except Exception:
        return "Download failed. Direct link try karein.", 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
