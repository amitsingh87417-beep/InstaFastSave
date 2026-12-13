InstaFastSave v2 Pro - Deployment & Anti-Sleep Guide
====================================================
Website URL: https://instafastsave.onrender.com

1. GitHub Upload:
   - Is ZIP ko extract karein aur saari files (app.py, requirements.txt, static/, templates/)
     apne GitHub repository (InstaFastSave) mein upload/replace kar dein.
   - Render apne aap 1-2 minute mein deploy kar dega.

2. Render Environment Variables (Pehle se set hain):
   - RAPIDAPI_HOST = instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com
   - RAPIDAPI_KEY se RAPIDAPI_KEY_7 tak

3. Render Server Sleep Fix (24x7 Awake rakhne ke liye):
   - Free site https://uptimerobot.com ya https://cron-job.org par account banayein.
   - Monitor URL daalein: https://instafastsave.onrender.com/ping
   - Interval: Every 10 minutes (ya 14 minutes).
   - Isse aapka Render server kabhi sleep nahi hoga aur site instant khulegi!

4. Google Search Console:
   - Sitemap URL submit karein: https://instafastsave.onrender.com/sitemap.xml
