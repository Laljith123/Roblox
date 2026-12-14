"""Make voice lines with Cartesia, driven by a request file in the repo.

Reads CARTESIA_API_KEY from the environment (a GitHub Actions secret) and never prints it.
Request file (JSON):
  {"out_dir": "...", "list_voices": true}                       -> writes voices.json (id, name, description, language)
  {"out_dir": "...", "model": "sonic-2", "lines": [{"id": "N1", "voice": "<voice id>", "text": "...", "speed": "fast"}]}
                                                                  -> writes N1.mp3 ... and status.json
"""
import json, os, sys, time, urllib.request, urllib.error

API = "https://api.cartesia.ai"
VERSION = "2025-04-16"
KEY = os.environ.get("CARTESIA_API_KEY", "")


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "X-API-Key": KEY, "Cartesia-Version": VERSION, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:300]
    except Exception as e:  # network error
        return 0, str(type(e).__name__).encode()


def main(req_path):
    req = json.load(open(req_path))
    out = req["out_dir"]; os.makedirs(out, exist_ok=True)
    status = {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "key_present": bool(KEY), "results": {}}
    if not KEY:
        json.dump(status, open(os.path.join(out, "status.json"), "w"), indent=1); return
    if req.get("list_voices"):
        voices, cursor = [], None
        for _ in range(20):
            q = "/voices?limit=100" + (f"&starting_after={cursor}" if cursor else "")
            code, body = call("GET", q)
            status["results"]["voices_page"] = code
            if code != 200: break
            js = json.loads(body)
            page = js["data"] if isinstance(js, dict) else js
            voices += [{k: v.get(k) for k in ("id", "name", "description", "language", "gender")} for v in page]
            if not (isinstance(js, dict) and js.get("has_more")) or not page: break
            cursor = page[-1]["id"]
        json.dump(voices, open(os.path.join(out, "voices.json"), "w"), indent=1)
        status["results"]["voices"] = len(voices)
    for ln in req.get("lines", []):
        body = {"model_id": req.get("model", "sonic-latest"), "transcript": ln["text"],
                "voice": {"mode": "id", "id": ln["voice"]}, "language": "en",
                "output_format": {"container": "mp3", "sample_rate": 44100, "bit_rate": 128000}}
        if ln.get("speed"): body["speed"] = ln["speed"]
        code, data = call("POST", "/tts/bytes", body)
        if code != 200 and "speed" in body:
            body.pop("speed"); code, data = call("POST", "/tts/bytes", body)
        if code == 200:
            open(os.path.join(out, ln["id"] + ".mp3"), "wb").write(data)
            status["results"][ln["id"]] = "ok"
        else:
            status["results"][ln["id"]] = f"error {code}: {data[:200].decode('utf-8', 'replace')}"
    json.dump(status, open(os.path.join(out, "status.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
