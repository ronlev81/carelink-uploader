"""Build cookie_jar.txt from a request copied out of a normal browser (no remote debugging needed).

Use when reseed.ps1 can't drive Chrome (e.g. security software blocks --remote-debugging-port):
  1. Log in to https://carelink.minimed.eu in a normal browser.
  2. F12 -> Network -> pick any request to carelink.minimed.eu -> right-click -> Copy -> Copy as cURL.
  3. Save it to a text file (e.g. curl.txt) - NOT in chat, it is a live session.
  4. python cookies_from_curl.py curl.txt      -> writes cookie_jar.txt (prints cookie NAMES only)
  5. .\\reseed.ps1 -CookieJar cookie_jar.txt   -> pushes it to Railway, verifies, cleans up.

Only carelink.minimed.eu cookies matter: the uploader's silent renewal is a POST to
carelink.minimed.eu/patient/sso/reauth, and requests sends just that domain's cookies.
Accepts "Copy as cURL" (bash or cmd), or a bare "cookie: a=1; b=2" header line.
"""
import base64
import json
import re
import sys
import time

import requests

DOMAIN = "carelink.minimed.eu"


def extract_cookie_header(text):
    t = text.replace("^\"", "\"").replace("^%", "%").replace("^&", "&").replace("^\\^", "^")   # cmd escaping
    t = re.sub(r"\^\s*\n", " ", t).replace("\\\n", " ")                                         # line continuations
    for rx in (r"-H\s+['\"]cookie:\s*([^'\"]+)['\"]",          # -H 'cookie: ...'
               r"(?:-b|--cookie)\s+['\"]([^'\"]+)['\"]",        # -b '...'
               r"(?im)^\s*cookie:\s*(.+)$"):                   # bare header line
        m = re.search(rx, t, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def jwt_claims(tok):
    try:
        p = tok.split(".")[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p))
    except Exception:
        return {}


def main():
    if len(sys.argv) < 2:
        print("usage: python cookies_from_curl.py <file with the copied cURL>")
        sys.exit(1)
    text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    if DOMAIN not in text:
        print(f"WARNING: the copied request is not to {DOMAIN} - copy one whose URL starts with https://{DOMAIN}/")
    header = extract_cookie_header(text)
    if not header:
        print("ERROR: no cookie header found. Copy the request with 'Copy as cURL', not 'Copy URL'.")
        sys.exit(1)

    cookies = []
    for part in header.split(";"):
        if "=" in part:
            name, value = part.strip().split("=", 1)
            if name:
                cookies.append({"name": name, "value": value, "domain": DOMAIN, "path": "/"})
    names = sorted({c["name"] for c in cookies})
    print(f"found {len(cookies)} cookies: {', '.join(names)}")

    tok = next((c["value"] for c in cookies if c["name"] == "auth_tmp_token"), None)
    if not tok:
        print("ERROR: no auth_tmp_token in the copied request - make sure you are logged in, reload the page, copy again.")
        sys.exit(1)
    exp = jwt_claims(tok).get("exp")
    if exp:
        left = int((exp - time.time()) / 60)
        print(f"auth_tmp_token: valid for {left} more min" if left > 0 else "ERROR: auth_tmp_token already expired - reload the page and copy again.")
        if left <= 0:
            sys.exit(1)

    # Harmless validity check (read-only GET with the token; does NOT call reauth / rotate the session).
    try:
        s = requests.Session()
        for c in cookies:
            s.cookies.set(c["name"], c["value"], domain=DOMAIN, path="/")
        r = s.get(f"https://{DOMAIN}/patient/users/me", headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"}, timeout=20)
        print(f"check /patient/users/me -> HTTP {r.status_code}" + ("  (session OK)" if r.status_code == 200 else "  (NOT accepted - log in again and recopy)"))
        if r.status_code != 200:
            sys.exit(1)
    except Exception as e:
        print(f"check skipped (network error: {e})")

    with open("cookie_jar.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps(cookies, separators=(",", ":")))
    print("wrote cookie_jar.txt  ->  next: .\\reseed.ps1 -CookieJar cookie_jar.txt")
    print("Then CLOSE the CareLink tab (do not log out, do not log in again) - the uploader takes over the session.")


if __name__ == "__main__":
    main()
