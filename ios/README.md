# Serein iPhone app

The iOS app now loads the current Serein interface using a persistent WKWebView,
so required onboarding, 30-day memory, RAG sources, shopping comparisons,
spelling handling, consent-based photos and expandable retailer images stay in
sync with the web release. This is an online app; it does not bundle an LLM.

The app automatically opens https://serein-beauty-agent.vercel.app on both
iPhone and simulator. No laptop or connection setup is required. Internet is
required. Previous local-only connection preferences are retired by this update.
The public main deployment includes the integrated saksham product.
For optional local development, change the address in Connection settings.
Alternatively run `python serve_web.py --host 0.0.0.0` on a trusted private Wi-Fi
and use http://YOUR_MAC_WIFI_IP:8502. This exposes the rehearsal service to that
network; stop it after rehearsal. No public tunnels are required.

Camera capture requires HTTPS or a trustworthy localhost origin. For an HTTP
Wi-Fi rehearsal, choose an existing photo through Add photo instead. Face/label
submission still requires consent and label transcription still requires review.
Camera hardware behaviour must be tested on the actual iPhone.

Open Serein.xcodeproj, retain the existing bundle identifier and select your
signing team/device. Build and Run. No new app identifier is needed for this
update. Physical device signing/provisioning is separate from the simulator build.

Saved memory belongs to this app and website origin, not Safari or other devices.
Changing the Connection address does not transfer previous conversations.
Image thumbnails are retailer-supplied and can be unavailable. Missing images
show a fallback. Tapping an image opens a larger view, with Close and Escape.
API keys remain on the backend; never embed Gemini credentials in this app.
