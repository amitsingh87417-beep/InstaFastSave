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
GA_ID = os.environ.get("GA_MEASUREMENT_ID", "").strip()

RAPIDAPI_HOST = os.environ.get(
    "RAPIDAPI_HOST",
    "instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com"
).strip()

SEO_PAGES = {
    "/": {
        "mode": "Reels",
        "title": "InstaFastSave (2027) — Free Instagram Reels, Story, DP & Audio Downloader HD",
        "description": "InstaFastSave is the fastest free online Instagram Downloader. Download Instagram Reels, Stories, HD Profile DP, Audio MP3, Videos, Photos & Carousels in Full HD without login.",
        "keywords": "InstaFastSave, Instagram Downloader 2027, Instagram Reels Downloader, Instagram Story Saver, Instagram HD DP Downloader, Instagram Audio MP3, Free IG Video Downloader",
        "h1_top": "Instagram ",
        "h1_grad": "All-in-One",
        "h1_bottom": "Fast Downloader",
        "subtitle": "Download Instagram Reels, Stories, HD Profile DP, Audio MP3, Videos, Photos & Carousels in original quality on Mobile, PC & Laptop.",
        "priority": "1.0"
    },
    "/reels-downloader": {
        "mode": "Reels",
        "title": "Instagram Reels Downloader HD (2027) — Download IG Reels MP4 | InstaFastSave",
        "description": "Download Instagram Reels in Full HD 1080p MP4 with audio and no watermark. Fast, free Instagram Reels downloader for Android, iPhone, PC & Laptop.",
        "keywords": "Instagram Reels Downloader, Download Instagram Reels HD, IG Reels MP4 Download, Reels Downloader without watermark, Instagram reels kaise download kare",
        "h1_top": "Instagram ",
        "h1_grad": "Reels Downloader",
        "h1_bottom": "Full HD 1080p",
        "subtitle": "Save any public Instagram Reel in original MP4 HD quality with sound, completely free and without watermark.",
        "priority": "0.95"
    },
    "/story-saver": {
        "mode": "Story",
        "title": "Instagram Story Saver (2027) — Download IG Stories Anonymously | InstaFastSave",
        "description": "View and download public Instagram Stories anonymously in HD. Just enter @username or paste Story link on InstaFastSave — no login needed.",
        "keywords": "Instagram Story Saver, Download Instagram Story, IG Story Viewer Anonymous, Save Instagram Stories HD",
        "h1_top": "Instagram ",
        "h1_grad": "Story Saver",
        "h1_bottom": "Anonymous & HD",
        "subtitle": "Enter any public @username or paste a Story link to download Instagram Stories in HD without login.",
        "priority": "0.95"
    },
    "/hd-dp-downloader": {
        "mode": "DP",
        "title": "Instagram HD DP Downloader (2027) — View & Save Profile Picture | InstaFastSave",
        "description": "Download any public Instagram Profile Picture (DP) in full HD resolution. Free Instagram DP viewer and downloader without login.",
        "keywords": "Instagram HD DP Downloader, Instagram Profile Picture Downloader, IG DP Viewer Full Size, Download Insta DP HD",
        "h1_top": "Instagram ",
        "h1_grad": "HD DP Downloader",
        "h1_bottom": "Full-Size Profile Photo",
        "subtitle": "Type any public Instagram @username or profile link to view and download the Profile Picture in full HD.",
        "priority": "0.90"
    },
    "/audio-mp3": {
        "mode": "Audio",
        "title": "Instagram Reels Audio Downloader MP3 (2027) — Save IG Music | InstaFastSave",
        "description": "Extract and download trending Instagram Reels audio and music as high-quality MP3 files for free on Mobile and PC.",
        "keywords": "Instagram Reels Audio Downloader, IG to MP3, Download Instagram Audio MP3, Reels Music Downloader",
        "h1_top": "Instagram ",
        "h1_grad": "Audio MP3",
        "h1_bottom": "Reels Music Downloader",
        "subtitle": "Paste any Instagram Reel link to extract and download the audio track directly in MP3 format.",
        "priority": "0.90"
    },
    "/video-downloader": {
        "mode": "Video",
        "title": "Instagram Video Downloader HD (2027) — Save IG Videos MP4 | InstaFastSave",
        "description": "Free online Instagram Video Downloader. Save Instagram feed videos and IGTV in original HD MP4 quality on Mobile, PC & Laptop.",
        "keywords": "Instagram Video Downloader, Download IG Videos HD, Save Instagram Video MP4, Free Insta Video Saver",
        "h1_top": "Instagram ",
        "h1_grad": "Video Downloader",
        "h1_bottom": "Original MP4 Quality",
        "subtitle": "Paste any public Instagram Video or IGTV link to download directly to your gallery or computer.",
        "priority": "0.90"
    },
    "/photo-downloader": {
        "mode": "Photo",
        "title": "Instagram Photo Downloader HD (2027) — Save IG Images JPG | InstaFastSave",
        "description": "Download Instagram photos and high-resolution images in original JPG quality for free. Works on Android, iOS, and PC.",
        "keywords": "Instagram Photo Downloader, Download IG Images HD, Save Instagram Pictures, Free Insta Photo Saver",
        "h1_top": "Instagram ",
        "h1_grad": "Photo Downloader",
        "h1_bottom": "Original HD Images",
        "subtitle": "Save single Instagram photos in crisp, original resolution with one click.",
        "priority": "0.85"
    },
    "/carousel-downloader": {
        "mode": "Carousel",
        "title": "Instagram Carousel Downloader (2027) — Save All Slides HD | InstaFastSave",
        "description": "Download multi-photo and multi-video Instagram Carousel posts in HD. Save every slide at once with InstaFastSave.",
        "keywords": "Instagram Carousel Downloader, Download IG Album, Save Multiple Instagram Photos, IG Slider Downloader",
        "h1_top": "Instagram ",
        "h1_grad": "Carousel Downloader",
        "h1_bottom": "All Photos & Videos",
        "subtitle": "Paste any multi-slide Instagram Carousel post link to preview and download every photo and video.",
        "priority": "0.85"
    },
    "/highlights-downloader": {
        "mode": "Highlights",
        "title": "Instagram Highlights Downloader (2027) — Save IG Highlights HD | InstaFastSave",
        "description": "Download Instagram Story Highlights in Full HD for free without login. Works on Mobile, PC & Laptop.",
        "keywords": "Instagram Highlights Downloader, Download IG Highlights, Save Story Highlights HD",
        "h1_top": "Instagram ",
        "h1_grad": "Highlights",
        "h1_bottom": "HD Downloader",
        "subtitle": "Save public Instagram Highlights easily by pasting the link or entering @username.",
        "priority": "0.85"
    }
}

def get_base_url():
    env_url = os.environ.get("SITE_URL", "").strip().rstrip("/")
    if env_url:
        return env_url
    return request.url_root.rstrip("/")

def get_api_keys():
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

def render_seo_page(path):
    base = get_base_url()
    meta = SEO_PAGES.get(path, SEO_PAGES["/"])
    canonical = f"{base}{path}" if path != "/" else f"{base}/"
    return render_template("index.html", site_url=base, page=meta, canonical_url=canonical, current_path=path, ga_id=GA_ID)

@app.route("/")
def home():
    return render_seo_page("/")

@app.route("/reels-downloader")
def page_reels():
    return render_seo_page("/reels-downloader")

@app.route("/story-saver")
def page_story():
    return render_seo_page("/story-saver")

@app.route("/hd-dp-downloader")
def page_dp():
    return render_seo_page("/hd-dp-downloader")

@app.route("/audio-mp3")
def page_audio():
    return render_seo_page("/audio-mp3")

@app.route("/video-downloader")
def page_video():
    return render_seo_page("/video-downloader")

@app.route("/photo-downloader")
def page_photo():
    return render_seo_page("/photo-downloader")

@app.route("/carousel-downloader")
def page_carousel():
    return render_seo_page("/carousel-downloader")

@app.route("/highlights-downloader")
def page_highlights():
    return render_seo_page("/highlights-downloader")


LEGAL_PAGES = {
    "/privacy-policy": {
        "title": "Privacy Policy — InstaFastSave",
        "heading": "Privacy Policy",
        "updated": "January 2027",
        "body": """
        <p>At <strong>InstaFastSave</strong>, your privacy is our top priority. This Privacy Policy explains what information we collect and how we use it.</p>
        <h3>1. No Login or Personal Data Required</h3>
        <p>We do not require you to log in to Instagram or create an account. We do not store your downloaded videos, photos, or Instagram links on our servers.</p>
        <h3>2. Local Storage</h3>
        <p>Your "Recent Links" history is stored locally inside your own browser (LocalStorage) for your convenience and can be cleared anytime with one click.</p>
        <h3>3. Third-Party Ads &amp; Cookies</h3>
        <p>We may display third-party advertisements (such as Adsterra) to keep this tool 100% free. These ad networks may use cookies or web beacons to show relevant ads.</p>
        <h3>4. Contact Us</h3>
        <p>If you have any questions regarding this Privacy Policy, please contact us at: <strong>amitsingh87417@gmail.com</strong></p>
        """
    },
    "/terms": {
        "title": "Terms of Service — InstaFastSave",
        "heading": "Terms of Service",
        "updated": "January 2027",
        "body": """
        <p>By accessing and using <strong>InstaFastSave</strong>, you agree to the following terms:</p>
        <h3>1. Personal Use Only</h3>
        <p>InstaFastSave is a free online utility designed to help users download publicly available Instagram media for personal, non-commercial use.</p>
        <h3>2. Respect Copyright</h3>
        <p>You are solely responsible for ensuring you have the necessary rights or permission from the content owner before downloading, sharing, or reusing any media.</p>
        <h3>3. Public Content Only</h3>
        <p>Our tool only works with publicly accessible Instagram links. We do not support bypassing privacy settings or downloading private account content.</p>
        <h3>4. No Affiliation</h3>
        <p>InstaFastSave is an independent web tool and is not affiliated with, endorsed by, or connected to Instagram or Meta Platforms, Inc.</p>
        """
    },
    "/disclaimer": {
        "title": "DMCA & Disclaimer — InstaFastSave",
        "heading": "DMCA &amp; Disclaimer",
        "updated": "January 2027",
        "body": """
        <p><strong>InstaFastSave</strong> respects the intellectual property rights of creators and complies with the Digital Millennium Copyright Act (DMCA).</p>
        <h3>1. No Hosted Content</h3>
        <p>InstaFastSave does not host, store, or archive any Instagram videos, photos, stories, or audio files on its servers. All media is fetched directly from public third-party CDN servers upon user request.</p>
        <h3>2. Copyright Takedown / Contact</h3>
        <p>If you are a copyright owner and believe any link or reference on our website infringes your rights, please email us at <strong>amitsingh87417@gmail.com</strong> with details and we will respond promptly.</p>
        """
    }
}

@app.route("/privacy-policy")
def page_privacy():
    base = get_base_url()
    return render_template("legal.html", site_url=base, legal=LEGAL_PAGES["/privacy-policy"], canonical_url=f"{base}/privacy-policy")

@app.route("/terms")
def page_terms():
    base = get_base_url()
    return render_template("legal.html", site_url=base, legal=LEGAL_PAGES["/terms"], canonical_url=f"{base}/terms")

@app.route("/disclaimer")
def page_disclaimer():
    base = get_base_url()
    return render_template("legal.html", site_url=base, legal=LEGAL_PAGES["/disclaimer"], canonical_url=f"{base}/disclaimer")


BLOG_POSTS = {
    "watch-instagram-stories-anonymously": {
        "title": "How to Watch Instagram Stories Anonymously Without Being Seen (2027) — InstaFastSave",
        "heading": "How to Watch Instagram Stories Anonymously Without Being Seen",
        "date": "December 2026",
        "read_time": "3 min read",
        "tag": "Story Guide",
        "summary": "Learn the safest way to view and save public Instagram Stories in HD without appearing in the viewer list or logging into your account.",
        "body": """
        <p>When you view someone's Instagram Story inside the official app, your username is immediately added to their viewer list. If you want to browse public Stories privately—whether for content research, brand tracking, or privacy—<strong>InstaFastSave</strong> makes it effortless.</p>
        <h3>Step 1: Get the Public @Username</h3>
        <p>You don't even need to open their Story on Instagram. Just note the public account's <strong>@username</strong> (or copy their profile link).</p>
        <h3>Step 2: Use the Story Saver Tab</h3>
        <p>Open <a href="/story-saver" style="color:#ec4899;">InstaFastSave Story Saver</a>, type the username, and tap <strong>Download HD</strong>.</p>
        <h3>Step 3: View &amp; Save Before 24 Hours</h3>
        <p>Instagram Stories disappear after 24 hours. With InstaFastSave, you can view them anonymously and save any photo or video directly to your phone or PC in original HD quality.</p>
        <h3>Is It Really Anonymous?</h3>
        <p>Yes. Because you never log in to Instagram on our website, your personal account is never connected to the request and never appears in viewer stats.</p>
        """
    },
    "download-instagram-reels-without-watermark": {
        "title": "How to Download Instagram Reels in 1080p HD Without Watermark (2027) — InstaFastSave",
        "heading": "How to Download Instagram Reels in 1080p HD Without Watermark",
        "date": "December 2026",
        "read_time": "2 min read",
        "tag": "Reels Guide",
        "summary": "Save crisp 1080p MP4 Instagram Reels with original audio and zero Instagram watermark on Android, iPhone, and PC.",
        "body": """
        <p>Downloading a Reel directly from the Instagram app often adds a moving Instagram logo and username watermark, or lowers the video quality. Here is how to save clean, original-quality MP4 Reels:</p>
        <h3>1. Copy the Reel Link</h3>
        <p>Open any public Reel on Instagram, tap the <strong>Share (paper plane)</strong> icon, and select <strong>Copy Link</strong>.</p>
        <h3>2. Paste on InstaFastSave</h3>
        <p>Go to <a href="/reels-downloader" style="color:#ec4899;">InstaFastSave Reels Downloader</a>, tap <strong>Paste</strong>, and hit <strong>Download HD</strong>.</p>
        <h3>3. Save Video, Audio MP3, or Thumbnail</h3>
        <p>Within seconds, you get options to download the <strong>Full HD MP4 video</strong>, save the <strong>HD Cover Thumbnail</strong>, or switch to the <a href="/audio-mp3" style="color:#ec4899;">Audio MP3</a> tab to grab just the trending music.</p>
        """
    },
    "private-instagram-account-viewer-truth": {
        "title": "Can You View Private Instagram Accounts? The Real Truth (2027) — InstaFastSave",
        "heading": "Can You View Private Instagram Accounts? The Real Truth",
        "date": "December 2026",
        "read_time": "3 min read",
        "tag": "Privacy & Safety",
        "summary": "Find out why private Instagram viewer websites are usually scams and how to stay safe while browsing public profiles.",
        "body": """
        <p>Many websites claim they can unlock or show photos and Stories from private Instagram accounts. In reality, <strong>no legitimate online tool can bypass Instagram's privacy servers</strong>.</p>
        <h3>Why Private Account Viewers Don't Work</h3>
        <p>Instagram restricts private account media at the server level—only approved followers logged into the official app can access those files. Sites promising "private viewers" usually try to steal your login password or force endless fake surveys.</p>
        <h3>Stay Safe Online</h3>
        <ul>
          <li style="margin-left:18px; color:#cbd5e1; margin-bottom:6px;">Never enter your Instagram password on any third-party downloader website.</li>
          <li style="margin-left:18px; color:#cbd5e1; margin-bottom:6px;">Only use tools like <strong>InstaFastSave</strong> that work 100% without login for public accounts.</li>
        </ul>
        """
    }
}

@app.route("/about")
def page_about():
    base = get_base_url()
    about_data = {
        "title": "About Us — InstaFastSave",
        "heading": "About InstaFastSave",
        "updated": "December 2026",
        "body": """
        <p><strong>InstaFastSave</strong> is a fast, free, and privacy-first online utility built to help creators, students, and everyday users save publicly available Instagram Reels, Stories, HD Profile Pictures (DP), Audio MP3, Photos, Carousels, and Highlights.</p>
        <h3>Why We Built InstaFastSave</h3>
        <p>Most downloader websites are slow, cluttered with popups, or ask for Instagram logins. We built InstaFastSave to be <strong>100% login-free, mobile-friendly, and ultra-fast</strong>—working seamlessly on Android, iPhone, Windows, and macOS.</p>
        <h3>Our Other Free Platforms</h3>
        <p>We also build and maintain helpful free web platforms including <a href="https://sarkari-jobs-fast.onrender.com/" target="_blank" style="color:#ec4899;">Sarkari Jobs Fast</a> and <a href="https://growglobalsocial.vercel.app/" target="_blank" style="color:#ec4899;">Grow Global Social</a>.</p>
        """
    }
    return render_template("legal.html", site_url=base, legal=about_data, canonical_url=f"{base}/about")

@app.route("/blog/<slug>")
def page_blog_post(slug):
    base = get_base_url()
    post = BLOG_POSTS.get(slug)
    if not post:
        return render_seo_page("/")
    legal_like = {
        "title": post["title"],
        "heading": post["heading"],
        "updated": f'{post["date"]} • {post["read_time"]}',
        "body": post["body"]
    }
    return render_template("legal.html", site_url=base, legal=legal_like, canonical_url=f"{base}/blog/{slug}")

@app.route("/contact")
def page_contact():
    base = get_base_url()
    return render_template("contact.html", site_url=base, canonical_url=f"{base}/contact")

@app.route("/sw.js")
def service_worker():
    return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")

# Keep-alive endpoints for Render anti-sleep
@app.route("/ping")
@app.route("/health")
def health_check():
    return jsonify({
        "status": "ok",
        "service": "InstaFastSave",
        "keys_loaded": len(get_api_keys()),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200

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
    base = get_base_url()
    txt = f"""User-agent: *
Allow: /
Disallow: /api/

Sitemap: {base}/sitemap.xml
"""
    return Response(txt, mimetype="text/plain")


@app.route("/ads.txt")
def ads_txt():
    ads_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ads.txt")
    if os.path.exists(ads_path):
        with open(ads_path, "r", encoding="utf-8") as f:
            return Response(f.read(), mimetype="text/plain")
    txt = """Google.com, pub-5533854580432370, RESELLER, f08c47fec0942fa0
improvedigital.com, 2031, RESELLER
uis.mobfox.com, 165, RESELLER
hyperad.tech, 215, RESELLER
yandex.com, 338859587, DIRECT
betweendigital.com, 43554, RESELLER
Contextweb.com, 562899, RESELLER, 89ff185a4c4e857c
hyperad.tech, 150, RESELLER
"""
    return Response(txt, mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    base = get_base_url()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls_xml = []

    # 1. All 9 Main & Tool Pages
    for path, meta in SEO_PAGES.items():
        loc = f"{base}{path}" if path != "/" else f"{base}/"
        urls_xml.append(f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>{meta["priority"]}</priority>
  </url>""")

    # 2. All 3 Blog Guides
    for slug in BLOG_POSTS.keys():
        urls_xml.append(f"""  <url>
    <loc>{base}/blog/{slug}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.80</priority>
  </url>""")

    # 3. Info & Legal Pages (About, Contact, Privacy, Terms, Disclaimer)
    extra_pages = [
        ("/about", "0.65", "monthly"),
        ("/contact", "0.65", "monthly"),
        ("/privacy-policy", "0.50", "monthly"),
        ("/terms", "0.50", "monthly"),
        ("/disclaimer", "0.50", "monthly"),
    ]
    for path, prio, freq in extra_pages:
        urls_xml.append(f"""  <url>
    <loc>{base}{path}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>""")

    xml = '<?xml version="1.0" encoding="UTF-8"?>\n' \
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' \
          + "\n".join(urls_xml) + "\n</urlset>"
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
