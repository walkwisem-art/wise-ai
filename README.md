# WISE AI

**Release target: v0.1.0.** WISE AI is a dark-themed Python web app MVP intended for adult learners (18+) with topic explanations and spoken playback.
Learners can optionally select a learning level and subject to help tailor the explanation, examples, and knowledge checks.

## Run locally

1. Install Python 3.10 or later.
2. From this `wise-ai` folder, create an environment and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Start the app: `.\.venv\Scripts\python.exe main.py`
4. Open <http://127.0.0.1:5000>.

## Try it on your phone

WISE AI includes installable-web-app metadata and a home-screen icon. For a quick local test, connect your phone and computer to the same trusted Wi-Fi network. In PowerShell on the computer:

1. Find the computer's private IPv4 address with `ipconfig`.
2. Set `WISE_AI_HOST` to that address and clear the AI key so the test stays in demo mode:
   ```powershell
   $env:WISE_AI_HOST = "192.168.x.x"
   $env:WISE_AI_API_KEY = ""
   $env:WISE_AI_ENABLED = "0"
   .\.venv\Scripts\python.exe main.py
   ```
3. On the phone, open `http://192.168.x.x:5000`, replacing the example address with the computer's private IPv4 address.

If Windows Firewall asks, allow access on **Private networks only**. This local HTTP setup is for testing in a trusted home network; it is not an installable, secure public deployment. To install it as a PWA, host it behind HTTPS first. On iPhone, open the HTTPS site in Safari, tap Share, then “Add to Home Screen.” On Android, open it in Chrome and choose “Install app” from the menu (or use the in-page install button when available). Do not use the development server or submit personal information on a public network.

Without an API key and explicit opt-in, the app runs in **demo mode** and returns a clearly labeled English sample. WISE AI uses OpenAI's [Responses API](https://developers.openai.com/api/docs/guides/text?api-mode=responses). To test real answers locally, set `WISE_AI_API_KEY` and `WISE_AI_ENABLED=1` in PowerShell before starting the app:
```powershell
$env:WISE_AI_API_KEY = "your-key"
$env:WISE_AI_ENABLED = "1"
.\.venv\Scripts\python.exe main.py
```
The default model is `gpt-6-luna`; choose another model with `WISE_AI_MODEL` if appropriate for your OpenAI account. Keep API keys out of source control. Requests set OpenAI's `store` option to `false`, but this does not replace reviewing OpenAI's current data-use and retention terms. Topics, selected levels, subjects, and languages are sent to OpenAI when AI is enabled.

## Railway deployment preparation

The `Dockerfile` is configured for Railway's Docker builder. The app binds to Railway's `PORT`, serves through Waitress, and exposes `/healthz`. This folder is isolated so unrelated files in your Documents folder are not part of the deployment. If creating a GitHub repository, publish only the contents of this `wise-ai` folder.

To prepare a Railway project:

1. Create a GitHub repository containing only this folder's app files, then create a Railway project from that repository.
2. Add a Railway Redis service. In the app service's variables, reference that service's `REDIS_URL` as `WISE_AI_RATE_LIMIT_STORAGE_URL`; do not make Redis public.
3. Set `WISE_AI_ENV=production`, `WISE_AI_ENABLED=0`, and `WISE_AI_MODEL=gpt-6-luna`. Do not add an OpenAI API key for this first deployment; AI is intentionally disabled.
4. Set the Railway health-check path to `/healthz`, deploy, and generate an HTTPS domain. Verify the app remains in demo mode.
5. Verify the public health endpoint, homepage, manifest, and demo explanation while AI remains disabled. After those checks and the required OpenAI/privacy/safety review, add `WISE_AI_API_KEY` through Railway's secret environment-variable UI and change `WISE_AI_ENABLED=1`; that activates paid OpenAI requests.

Railway and OpenAI usage can incur charges. Set spending/usage alerts with both providers. This preparation does not deploy the site; it requires your Railway and GitHub accounts.

Voice playback uses the browser's built-in speech synthesis and the voices installed on the learner's device. Language support and pronunciation depend on the browser and operating system; the app cannot promise a voice for every language.

## Engineering safeguards in this prototype

- The app does not save lesson requests itself and explicitly discloses that AI-mode topics, selected levels, subjects, and languages go to OpenAI.
- The explanation endpoint limits clients to 10 requests per minute and 100 per day, keyed by client IP; rate-limit counters expire with their windows.
- Responses include security headers, including a nonce-based content security policy, and disable caching.
- Debug mode is off unless `WISE_AI_DEBUG=1` is set.

The local rate-limit store is in memory and resets when the process restarts. It is for local development only. A production deployment must set `WISE_AI_ENV=production` and configure `WISE_AI_RATE_LIMIT_STORAGE_URL` to shared persistent storage (for example, a managed Redis service). The app refuses to start in production mode with the in-memory store. Configure trusted proxy/client IP handling at the hosting layer so rate limits use the actual client address safely.

## Before a nationwide launch

This prototype is **not ready for a nationwide public launch**. The intended first audience is adults 18+, but the checkbox is only self-attestation; it does not verify age or prevent a minor from accessing the public site. The safeguards above are a starting point, not a complete safety or compliance program. Before launch:

1. Review OpenAI's current data-use, retention, safety, and contractual terms for this use.
2. Get qualified legal/privacy review for the intended users and regions, including applicable federal and state requirements. Determine what age checking, notices, or other controls are required; the current self-attestation is not age verification.
3. Add and test appropriate abuse/content controls, a way to report harmful or inaccurate answers, and a response process. The tutor prompt alone is not a safety filter.
4. Arrange production hosting with HTTPS, shared rate-limit storage, secret management, budget limits, uptime/error monitoring, incident response, and a tested recovery plan. Do not log prompts or answers.
5. Test accessibility with adult learners and assistive technologies, and have educators verify accuracy and suitability for the subjects you plan to support.

Do not submit personal or sensitive information during testing.
