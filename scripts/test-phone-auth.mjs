import assert from "node:assert/strict";

const url = process.env.SUPABASE_URL;
const anonKey = process.env.SUPABASE_ANON_KEY;

if (!url || !anonKey) {
  throw new Error("SUPABASE_URL and SUPABASE_ANON_KEY are required from the local Supabase CLI.");
}

const phone = "+380000000000";
const password = "MaximumPlus-Local-Test-2026!";
const headers = {
  apikey: anonKey,
  "Content-Type": "application/json",
};

function normalizePhone(value) {
  return String(value ?? "").replace(/\D/g, "");
}

async function authRequest(path, body) {
  const response = await fetch(new URL(path, url), {
    method: "POST",
    headers,
    body: JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  return { response, payload };
}

// Register a synthetic test account in the ephemeral local Auth database only.
const signup = await authRequest("/auth/v1/signup", {
  phone,
  password,
  data: { full_name: "MAXIMUM+ Local Test", phone },
});
assert.equal(signup.response.status, 200, JSON.stringify(signup.payload));
assert.equal(normalizePhone(signup.payload.user?.phone), normalizePhone(phone), "Signup should create the requested phone identity.");
assert.ok(signup.payload.access_token, "Signup should return a session when local phone confirmation is disabled.");

// Verify that the same phone/password pair can sign in.
const login = await authRequest("/auth/v1/token?grant_type=password", { phone, password });
assert.equal(login.response.status, 200, JSON.stringify(login.payload));
assert.equal(normalizePhone(login.payload.user?.phone), normalizePhone(phone));
assert.ok(login.payload.access_token, "Password login should return an access token.");

// Verify that an incorrect password is rejected.
const rejected = await authRequest("/auth/v1/token?grant_type=password", {
  phone,
  password: "Definitely-Wrong-Password!",
});
assert.ok(
  rejected.response.status === 400 || rejected.response.status === 401,
  `Wrong password should be rejected; received HTTP ${rejected.response.status}.`,
);
assert.ok(!rejected.payload.access_token, "Wrong password must not create a session.");

console.log("PASS: phone signup, phone/password login, and wrong-password rejection.");
