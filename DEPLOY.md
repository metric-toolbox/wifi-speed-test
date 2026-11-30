# WiFi Speed Test — Google Cloud Run

The public app contains WiFi and DNS tests. The optional owner dashboard at `/admin` publishes one uploaded banner with an HTTPS destination, no code changes required. The dashboard uses browser HTTP Basic authentication; close all private-browser windows when finished to clear the browser login. It is not an AdSense integration.

## Cloud Run setup
1. Extract this package in Cloud Shell. Use a Google Cloud project with billing enabled. Create a private Cloud Storage bucket for banners and a Cloud Run service account. Grant that account Storage Object User on the bucket. Do not make the bucket public.
2. In Secret Manager create `wifi-admin-password` with a unique randomly generated strong password (at least 24 characters). Grant the Cloud Run service account Secret Manager Secret Accessor on that secret. Keep the password in your password manager; never add it to source code or chat.
3. From the extracted folder, deploy the Dockerfile using `gcloud run deploy wifi-speed-test --source . --allow-unauthenticated`, selecting a region close to your users. Configure the service to use your service account, mount the private Cloud Storage bucket at `/banners` as a read/write Cloud Storage volume, and set `AD_FILE=/banners/banner.json`. Keep Cloud Run at one maximum instance if you want a single writer. The default local file is ephemeral on Cloud Run, so configure the volume before publishing banners.
4. Set `PUBLIC_URL` to the exact HTTPS origin people will use, without a path, `ADMIN_USER` to your chosen username, and map `ADMIN_PASSWORD` to your secret in Cloud Run's Variables & Secrets settings. Test `/admin` on that exact hostname. The `.run.app` URL is usable if you set it as the origin. Update `PUBLIC_URL` if moving the dashboard to a custom domain.
5. Open `/admin` privately, sign in, upload a banner (PNG, JPG, or WebP, up to 1 MiB), paste its HTTPS destination, choose WiFi or DNS placement, and Publish. Use Unpublish to remove it. Confirm it appears on the signed-out public page. After Cloud Run redeploys, verify the banner is still there.
6. In Search Console verify your public domain and submit `/sitemap.xml`. Google ranking is not guaranteed. Speed tests consume bandwidth and Cloud Run usage can cost money: configure billing alerts and monitor traffic. The result measures the path to the deployed service, not necessarily your ISP plan's speed.

## Local owner test
Start with `ADMIN_USER=owner ADMIN_PASSWORD='YOUR-LOCAL-TEST-PASSWORD' python server.py`, then visit `http://localhost:8000/admin` on the same machine. For real hosting only use HTTPS and Secret Manager. If `ADMIN_PASSWORD` is missing, the dashboard is disabled and returns 404.
