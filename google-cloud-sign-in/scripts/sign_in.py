"""Signs a cloud session in to Google Cloud with the account that the user chooses in a browser.

  python3 -I sign_in.py link         prints the sign-in link for the user
  python3 -I sign_in.py code 4/...   finishes the sign-in with the code that the user pasted
  python3 -I sign_in.py out          deletes the sign-in and the SSH key from this workspace
"""
import base64, glob, hashlib, json, os, re, secrets, shutil, subprocess, sys, urllib.parse

HOME = os.path.expanduser("~")
STATE = os.path.join(HOME, ".google-sign-in.json")  # on disk, so that a workspace restart does not lose it
REDIRECT = "https://sdk.cloud.google.com/authcode.html"
SCOPES = ["openid"] + ["https://www.googleapis.com/auth/" + name for name in (
    "userinfo.email", "cloud-platform", "appengine.admin", "sqlservice.login", "compute", "accounts.reauth")]
# Some sessions set CLOUDSDK_AUTH_ACCESS_TOKEN to a stand-in, and gcloud would use it in place of the sign-in.
ENV = {key: value for key, value in os.environ.items() if key != "CLOUDSDK_AUTH_ACCESS_TOKEN"}


def gcloud(*args, **more):
    return subprocess.run(["gcloud", *args], env=ENV, capture_output=True, text=True, **more)


def client():
    """Reads the ID and the secret of gcloud's own client, which Google publishes in the SDK."""
    root = gcloud("info", "--format=value(installation.sdk_root)").stdout.strip()
    config = open(os.path.join(root, "lib/googlecloudsdk/core/config.py")).read()
    return [re.search(name + r"\s*=\s*['\"]([^'\"]+)", config).group(1)
            for name in ("CLOUDSDK_CLIENT_ID", "CLOUDSDK_CLIENT_NOTSOSECRET")]


def signed_in():
    return gcloud("auth", "list", "--format=value(account)").stdout.split()


def link():
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    with open(os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as state:
        json.dump({"verifier": verifier}, state)
    print("https://accounts.google.com/o/oauth2/auth?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client()[0], "redirect_uri": REDIRECT, "scope": " ".join(SCOPES),
        "state": secrets.token_urlsafe(24), "prompt": "select_account consent", "token_usage": "remote",
        "access_type": "offline", "code_challenge": challenge, "code_challenge_method": "S256"}))


def code(pasted):
    if not os.path.exists(STATE):
        sys.exit("FAILED: no link is waiting for a code. Run link, and send the user the new link.")
    client_id, client_secret = client()
    body = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": pasted.strip(), "redirect_uri": REDIRECT, "client_id": client_id,
        "client_secret": client_secret, "code_verifier": json.load(open(STATE))["verifier"]})
    answer = subprocess.run(["curl", "-sS", "-m", "40", "--data", "@-", "https://oauth2.googleapis.com/token"],
                            input=body, capture_output=True, text=True)
    token = json.loads(answer.stdout or "{}")
    if "refresh_token" not in token or "id_token" not in token:
        sys.exit(f"FAILED: {token.get('error') or answer.stderr.strip()}. Run link, and send the user the new link.")
    os.remove(STATE)
    # Google names the account that the user chose in the second part of the ID token.
    claims = token["id_token"].split(".")[1]
    account = json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))["email"]
    gcloud("auth", "activate-refresh-token", account, input=token["refresh_token"])
    gcloud("config", "set", "account", account)
    if gcloud("auth", "print-access-token").returncode or account not in signed_in():
        sys.exit("FAILED: gcloud did not keep the sign-in. Run link, and send the user the new link.")
    print(f"Signed in as {account}.")


def out():
    config = ENV.get("CLOUDSDK_CONFIG") or os.path.join(HOME, ".config/gcloud")
    held = [os.path.join(config, name) for name in ("credentials.db", "access_tokens.db", "legacy_credentials")]
    for path in held + [STATE] + glob.glob(HOME + "/.ssh/google_compute_*") + glob.glob(HOME + "/.ssh/*.server-id"):
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)
    if signed_in():
        sys.exit("FAILED: a sign-in is still here: " + ", ".join(signed_in()))
    print("Signed out. This workspace holds no sign-in and no SSH key.")


if __name__ == "__main__":
    step, rest = sys.argv[1:2], sys.argv[2:]
    if step == ["link"] and not rest:
        link()
    elif step == ["code"] and len(rest) == 1:
        code(rest[0])
    elif step == ["out"] and not rest:
        out()
    else:
        sys.exit(__doc__)
