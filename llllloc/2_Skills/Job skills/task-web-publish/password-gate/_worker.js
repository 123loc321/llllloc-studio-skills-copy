// llllloc password gate for Cloudflare Pages (4 Dec 2026).
// Copy to the top of the <WEB_Cloudflare folder> as _worker.js. Every page and file asks for one password first.
// _worker.js works with Wrangler and with a dashboard upload (a functions folder does not upload from the dashboard).
// The password is never in this file or the site: it is the Pages secret SITE_PASSWORD.
// After the right password, a cookie keeps the visitor in for 30 days.

const COOKIE = "llllloc_gate";
const MAX_AGE = 60 * 60 * 24 * 30;
const LOGIN_PATH = "/__gate";

async function token(password) {
  const data = new TextEncoder().encode("llllloc-gate:" + password);
  const hash = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function readCookie(request, name) {
  const header = request.headers.get("Cookie") || "";
  for (const part of header.split(";")) {
    const [key, ...rest] = part.trim().split("=");
    if (key === name) return rest.join("=");
  }
  return "";
}

function same(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function safeNext(value) {
  return value && value.startsWith("/") && !value.startsWith("//") ? value : "/";
}

function page(next, wrong) {
  const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>Password</title>
<style>
  *{box-sizing:border-box}html,body{height:100%;margin:0}
  body{display:grid;place-items:center;background:#0e0e10;color:#f2f2f2;
    font:16px/1.4 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif}
  form{width:min(320px,86vw);display:grid;gap:12px}
  label{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#9a9aa2}
  input{width:100%;padding:12px 14px;border:1px solid #2c2c32;border-radius:10px;
    background:#17171a;color:#fff;font-size:16px;outline:none}
  input:focus{border-color:#8a8aff}
  button{padding:12px;border:0;border-radius:10px;background:#f2f2f2;color:#0e0e10;
    font-weight:600;font-size:15px;cursor:pointer}
  p{margin:0;min-height:20px;font-size:13px;color:#ff7a7a}
</style></head><body>
<form method="POST" action="${LOGIN_PATH}">
  <label for="pw">Password</label>
  <input id="pw" name="password" type="password" autocomplete="current-password" autofocus required>
  <input type="hidden" name="next" value="${next.replace(/"/g, "&quot;")}">
  <button type="submit">Enter</button>
  <p>${wrong ? "Wrong password. Try again." : ""}</p>
</form></body></html>`;
  return new Response(html, {
    status: 401,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex, nofollow",
    },
  });
}

async function handle(request, env) {
  const url = new URL(request.url);
  const secret = env.SITE_PASSWORD;
  if (!secret) return new Response("Site password is not set.", { status: 503 });
  const good = await token(secret);

  if (url.pathname === LOGIN_PATH && request.method === "POST") {
    const form = await request.formData();
    const target = safeNext(String(form.get("next") || "/"));
    if (same(await token(String(form.get("password") || "")), good)) {
      return new Response(null, {
        status: 303,
        headers: {
          Location: target,
          "Set-Cookie": `${COOKIE}=${good}; Path=/; Max-Age=${MAX_AGE}; HttpOnly; Secure; SameSite=Lax`,
          "Cache-Control": "no-store",
        },
      });
    }
    return page(target, true);
  }

  if (same(readCookie(request, COOKIE), good)) {
    const response = await env.ASSETS.fetch(request);
    const out = new Response(response.body, response);
    out.headers.set("X-Robots-Tag", "noindex, nofollow");
    return out;
  }
  return page(url.pathname + url.search, false);
}

export default { fetch: handle };
