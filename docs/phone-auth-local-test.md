# MAXIMUM+ phone/password auth — isolated local test

This test runs Supabase Auth in a disposable local Docker stack. It does not connect to either hosted Supabase project, Render, the live website, CRM, or Telegram bot.

## What it verifies

- Signup using a phone number and password.
- Password login using the same phone number.
- Rejection of an incorrect password.

The test identity `+380000000000` and password in the script are synthetic test data. They are not a real customer account and must never be reused in production.

## Run locally

Requirements: Docker Desktop and the Supabase CLI 3.4.0 or newer.

From the repository root:

```powershell
supabase start
$envLines = supabase status -o env
$apiLine = $envLines | Where-Object { $_ -match '^API_URL=' }
$keyLine = $envLines | Where-Object { $_ -match '^ANON_KEY=' }
$env:SUPABASE_URL = ($apiLine -split '=', 2)[1].Trim('"')
$env:SUPABASE_ANON_KEY = ($keyLine -split '=', 2)[1].Trim('"')
node scripts/test-phone-auth.mjs
```

The GitHub Actions workflow runs the same test on this branch using a fresh local Supabase stack.

## Important limits

- The hosted MAXIMUM+ project still has Phone provider disabled. This local test does not enable it remotely.
- The current website's phone/password calls are already present in `index.html`; the hosted error is a provider configuration issue, not a phone-format workaround.
- Supabase's hosted phone provider requires an SMS provider configuration, even if fixed test OTPs are used. Placeholder SMS credentials are appropriate only in this local test stack.
- No test number, fixed OTP, placeholder provider credential, or test password may be copied into production.
- Phone/password without phone verification does not prove that the person owns the number. A production launch needs an explicit account-recovery and number-reassignment policy.
- Do not run `supabase link`, `supabase config push`, `supabase db push --remote`, or any remote command as part of this test.

## Production gate

Do not connect this flow to the live website until an isolated hosted test database is available, CRM customer linking has been reviewed, and end-to-end tests pass. The free Supabase organization currently has its two-project limit reached, so no third hosted project was created.
