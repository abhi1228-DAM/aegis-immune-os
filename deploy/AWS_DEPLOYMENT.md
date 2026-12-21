# AEGIS Immune OS — AWS Deployment Plan

**Goal:** a public live URL before the AWS Winter League deadline,
**25 Dec 2026, 11:59pm IST**, reused for ForgeHacks judging
(submissions close 27 Dec 2026, 10:30pm IST). Check ForgeHacks
cross-submission rules before submitting the same build to both.

## Architecture (chosen)

```
Judge's browser
   → Lambda Function URL (HTTPS, public, no extra charge for the URL)
   → AWS Lambda (Python 3.12, 512 MB, reserved concurrency 5)
   → Mangum adapter → FastAPI app
        GET  /            dashboard + robot twin + telemetry
        POST /check       policy / risk engine
        GET  /benchmark   50-scenario benchmark
        POST /telemetry   health scoring + heal plan
   → CloudWatch Logs (automatic)
```

Why Lambda + Function URL, not EC2/App Runner/Amplify split:
- One origin for dashboard + API, so the frontend's relative calls
  work unchanged. No CORS split, no separate static hosting.
- Lambda's always-free tier is 1M requests + 400,000 GB-seconds per
  month; a hackathon demo uses a tiny fraction, so expected cost $0.
- No server to patch or keep awake. Cold start ~1–2s on first hit;
  warm it up before judging by opening the URL once.
- Reserved concurrency = 5 caps worst-case spend from a public URL.

Files already prepared in this repo:
- `backend/app/lambda_handler.py` — Mangum handler (tested locally
  with simulated Function URL events: /health, /check, / all 200).
- `template.yaml` — AWS SAM template (function + Function URL + outputs).
- `scripts/smoke_test.py` — post-deploy verification.
- `requirements.txt` — includes `mangum`.

## Prerequisites (user account steps)

1. AWS account you control. Do not share root credentials or access
   keys in chat; sign in yourself in the browser/console.
2. Set a **billing budget alert at $1** (Billing → Budgets) before
   deploying. Expected cost is $0; the alert is the safety net.
3. Region: **ap-south-1 (Mumbai)** for lowest latency from Bengaluru.
4. AWS SAM CLI installed locally, configured with an IAM user/role
   that can deploy Lambda + IAM + CloudFormation. Never use root keys.

## Deploy (about 15 minutes)

```bash
cd aegis-immune-os
sam build
sam deploy --guided
# Stack name: aegis-immune-os
# Region: ap-south-1
# Confirm changes / IAM role creation: yes
# Save arguments to samconfig.toml: yes
```

The deploy output prints `AegisUrl` — the public live URL
(`https://<id>.lambda-url.ap-south-1.on.aws/`).

Redeploy after code changes: `sam build && sam deploy`.
Rollback: redeploy the previous Git commit, or in the Lambda console
point the function at an earlier published version.
Teardown after judging (optional): `sam delete`.

## Verify before submitting anything

```bash
python3 scripts/smoke_test.py https://<id>.lambda-url.ap-south-1.on.aws
# PASS dashboard loads / health ok / benchmark 50/50 /
# PASS attack blocked / telemetry fault safe mode
```

Then manually, in a private/incognito window:
1. Open the URL — dashboard loads, engine pill says "live /check API".
2. Attack 1 → BLOCK risk 96. Attack 2 → twin blocks before human zone.
3. Run benchmark → 50/50. Inject fault → safe mode → heal → recovered.
4. Kill switch on → actions blocked. Verify audit chain → intact.
5. Test on phone data (not just campus Wi-Fi).

## AWS Winter League submission checklist (by 25 Dec, 11:59pm IST)

- [ ] Live URL from the deploy output, smoke test passing
- [ ] Builder Center article published (outline below), article URL
- [ ] Builder Center alias noted
- [ ] Submission form: alias + live URL + article URL
- [ ] Submit hours before the deadline, not in the last hour

### Builder Center article outline
Title idea: "AEGIS Immune OS: a real-time firewall and heal layer for
autonomous AI, running serverless on AWS Lambda"
1. The problem: agents can email, run code, spend, move robots — unchecked.
2. Architecture diagram: Function URL → Lambda → Mangum → FastAPI.
3. The four systems: policy engine, digital twin, benchmark, telemetry/heal.
4. The benchmark story: 49/50 first run, the curl-pipe-to-shell miss,
   the fix, 50/50 re-run. Honest numbers.
5. Why Lambda: free tier, one origin, reserved-concurrency cost cap,
   cold-start trade-off and warm-up.
6. Live URL + GitHub repo + what's next (real ESP32/ROS 2 telemetry).

## Risks and fallbacks

- **No AWS account / card verification delays:** start account setup
  on 23 Dec at the latest. Fallback live URL: any static+API host,
  but the AWS submission needs at least one AWS service, so Lambda
  is the one to protect.
- **SAM/IAM permission errors:** deploy with an admin-capable IAM
  user for the hackathon stack only; delete the stack after.
- **Cold start in front of judges:** open the URL 2 minutes before
  the demo; dashboard also has an offline demo-engine fallback.
- **Public URL abuse:** reserved concurrency 5 + $1 budget alert;
  the API holds no secrets and no user data.
- **Cross-submission rules:** confirm ForgeHacks allows the same
  project in AWS Winter League; if not, differentiate the AWS
  submission (article + deployment focus) per the rules.
