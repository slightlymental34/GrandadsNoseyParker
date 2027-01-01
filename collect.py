import json, os, sys, time, urllib.request, urllib.error

SERVER = 254
TAG = "RISE"

def find_members(x):
    if isinstance(x, dict):
        if isinstance(x.get("members"), list):
            return x["members"]
        x = list(x.values())
    if isinstance(x, list):
        for item in x:
            found = find_members(item)
            if found is not None:
                return found

def age_of(x):
    if isinstance(x, dict):
        if "age_seconds" in x:
            return x["age_seconds"] or 0
        return next((a for a in map(age_of, x.values()) if a is not None), None)

def main():
    req = urllib.request.Request(
        f"https://api.lastasylumtracker.com/v1/alliances/{SERVER}/{TAG}",
        headers={"Authorization": "Bearer " + os.environ["LAP_API_KEY"].strip(),
                 "User-Agent": "Mozilla/5.0 (alliance-tracker)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            reply = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"The tracker said no: {e.code} {e.read().decode()[:300]}")

    members = find_members(reply)
    if not members:
        sys.exit("No members found in the reply: " + json.dumps(reply)[:500])

    # Date the numbers by when the game sent them, not when we asked
    day = time.strftime("%Y-%m-%d", time.gmtime(time.time() - (age_of(reply) or 0)))
    try:
        with open("data.json", encoding="utf-8") as f:
            history = json.load(f)
    except FileNotFoundError:
        history = {}
    history[day] = {str(m["uid"]): {"name": m.get("name"), "power": m.get("power"),
                                    "active": m.get("active")} for m in members}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, sort_keys=True)
    print(f"Saved {len(members)} members for {day}")

main()
