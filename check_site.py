"""
Daily check of the Banumati website (runs on GitHub Actions, see .github/workflows/daily-check.yml).

It visits the site like a browser (including InfinityFree's "checking your browser" step) and checks:
  1. the home page loads
  2. the saree data file loads (what the shop shows)
  3. WordPress + database answer (what the admin needs)
If any check still fails after 3 tries, the run fails and GitHub emails you.

Run it yourself:  pip install -r requirements.txt   then   python check_site.py
"""
import json
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

SITE = os.environ.get("SITE_URL", "").strip().rstrip("/") or "https://banumatisareesandsilks.gt.tc"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0 Safari/537.36 BanumatiSiteCheck/1.0",
    "Accept-Language": "en-IN,en;q=0.9",
}
# InfinityFree's bot check: a page with three hex numbers; the cookie "__test" = AES-CBC decrypt(c, key=a, iv=b)
CHALLENGE = re.compile(r'toNumbers\("([0-9a-f]+)"\).*?toNumbers\("([0-9a-f]+)"\).*?toNumbers\("([0-9a-f]+)"\)', re.S)


def is_challenge(text):
    return "slowAES" in text or "/aes.js" in text


def solve_challenge(session, html):
    match = CHALLENGE.search(html)
    if not match:
        return False
    key, iv, data = (bytes.fromhex(x) for x in match.groups())
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    cookie = (decryptor.update(data) + decryptor.finalize()).hex()
    session.cookies.set("__test", cookie, domain=urlparse(SITE).hostname, path="/")
    return True


def fetch(session, path):
    url = SITE + path
    res = session.get(url, headers=HEADERS, timeout=40)
    if is_challenge(res.text) and solve_challenge(session, res.text):
        res = session.get(url + ("&" if "?" in url else "?") + "i=1", headers=HEADERS, timeout=40)
    if is_challenge(res.text):
        raise RuntimeError("stuck at the host's browser check")
    if res.status_code != 200:
        raise RuntimeError(f"HTTP {res.status_code}")
    return res


def check_home(session):
    res = fetch(session, "/")
    if "Banumati" not in res.text:
        raise RuntimeError("page loaded but does not look like the Banumati home page")
    return f"{len(res.content) // 1024} KB in {res.elapsed.total_seconds():.1f}s"


def check_data(session):
    res = fetch(session, "/cms/wp-content/uploads/banumati-data/sarees.json")
    sarees = json.loads(res.text)
    if not isinstance(sarees, list):
        raise RuntimeError("sarees.json is not a list")
    sold = sum(1 for s in sarees if s.get("stock") == "sold_out")
    return f"{len(sarees)} sarees on the website ({sold} sold out)"


def check_wordpress(session):
    res = fetch(session, "/cms/wp-json/banumati/v1/slides")
    try:
        slides = json.loads(res.text)
    except ValueError:
        if "database" in res.text.lower():
            raise RuntimeError("WordPress says: error establishing a database connection")
        raise RuntimeError("WordPress did not answer with data")
    return f"WordPress and database OK ({len(slides)} slider banners)"


def run(name, fn, session):
    last = None
    for attempt in range(1, 4):
        try:
            detail = fn(session)
            print(f"OK    {name}: {detail}")
            return True, detail
        except Exception as err:  # noqa: BLE001 - report every kind of failure
            last = err
            print(f"retry {name}: attempt {attempt} failed: {err}")
            if attempt < 3:
                time.sleep(30)
    print(f"FAIL  {name}: {last}")
    return False, str(last)


def main():
    print(f"Checking {SITE}")
    session = requests.Session()
    results = [
        ("Home page", *run("Home page", check_home, session)),
        ("Saree data", *run("Saree data", check_data, session)),
        ("WordPress + database", *run("WordPress + database", check_wordpress, session)),
    ]

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## Banumati website check\n\n{SITE}\n\n| Check | Result | Details |\n|---|---|---|\n")
            for name, ok, detail in results:
                f.write(f"| {name} | {'✅ OK' if ok else '❌ Failed'} | {detail} |\n")

    if not all(ok for _, ok, _ in results):
        print("\nSomething is down. If only 'WordPress + database' failed, the shop still works "
              "(it reads the saved data file); it is usually a short InfinityFree database outage.")
        sys.exit(1)
    print("\nAll good.")


if __name__ == "__main__":
    main()
