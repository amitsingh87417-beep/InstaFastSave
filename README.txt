InstaFlux Pro - Quick Deploy Guide
==================================

1. Extract this ZIP file (using ZArchiver on Android or any extractor on PC).
2. Upload all files (app.py, requirements.txt, templates/index.html) to a GitHub repository.
3. Deploy on Render.com or Railway:
   - Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app
4. Add Environment Variables in Render/Railway Dashboard:
   - IG_USERNAME = your_dummy_instagram_username
   - IG_PASSWORD = your_dummy_instagram_password
   (Note: Keep 2FA OFF on the dummy account)
5. Adsterra Ads:
   - Open templates/index.html and paste your Adsterra Banner, Native Banner, and Social Bar/Popunder scripts in the marked slots.
6. Google Search Console:
   - Submit https://your-site-url/sitemap.xml for fast indexing.
