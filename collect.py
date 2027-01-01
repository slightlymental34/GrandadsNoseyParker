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

def get(path):
    req = urllib.request.Request(
        "https://api.lastasylumtracker.com/v1/" + path,
        headers={"Authorization": "Bearer " + os.environ["LAP_API_KEY"].strip(),
                 "User-Agent": "Mozilla/5.0 (alliance-tracker)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def add_squads(people, history):
    old = {}
    for day in sorted(history):
        for uid, m in history[day].items():
            if "squads" in m:  # only keep the newest squads
                old[uid] = (m.pop("squads"), m.pop("squads_day", None))
    stop = False
    today = time.strftime("%Y-%m-%d", time.gmtime())
    for uid, m in people.items():
        if uid in old and old[uid][1] == today and os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
            m["squads"], m["squads_day"] = old[uid]
            continue
        if not stop:
            try:
                m["squads"] = get(f"players/{uid}/squads").get("squads", [])
                m["squads_day"] = today
                time.sleep(0.5)
                continue
            except Exception as e:
                print("Could not get squads for", uid, e)
                stop = getattr(e, "code", None) == 429  # daily limit used up
        if uid in old:
            m["squads"], m["squads_day"] = old[uid]

def main():
    try:
        reply = get(f"alliances/{SERVER}/{TAG}")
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
    people = {str(m["uid"]): {"name": m.get("name"), "power": m.get("power"),
                                    "active": m.get("active"), "honor": m.get("daily_honor"), "tech": m.get("daily_tech"),
                                   "level": next((m[k] for k in ("lv", "level", "sanctuary_lv", "sanctuary_level") if m.get(k) is not None), None)} for m in members}
    add_squads(people, history)
    history[day] = people
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, sort_keys=True)
    print(f"Saved {len(members)} members for {day}")

main()
