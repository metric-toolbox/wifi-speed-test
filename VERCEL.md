# GitHub → Vercel + Supabase

1. Extract the ZIP and upload its contents, including the `api` and `public` folders, to `metric-toolbox/wifi-speed-test`. Do not upload credentials. Make the first commit to `main`.
2. In Vercel, click Add New → Project → Import `metric-toolbox/wifi-speed-test`. Install or authorize the Vercel GitHub app for this repository if needed. Keep Framework Preset set to Other.
3. Set `SUPABASE_URL` to `https://sbjksqaecyzciarpnwhn.supabase.co`. In Supabase project settings create or copy a server secret key, then add it as sensitive `SUPABASE_SECRET_KEY` in Vercel only. Never put it in source or chat. The `wifi_banner` table already has row-level security and is not directly accessible by public clients.
4. Set `ADMIN_USER` (e.g. `owner`) and a long unique `ADMIN_PASSWORD` (sensitive). After Vercel assigns a production domain, set `PUBLIC_URL` to that exact HTTPS origin (no path), and redeploy. The dashboard is at `/admin` and the public page does not link to it.
5. Verify download/upload, public `/admin.html` returning 404, private `/admin` requiring login, then banner publish/unpublish. The Vercel cloud deployment has not yet been run. This is a no-code banner editor, not an AdSense integration.
