import json, urllib.request
SERVICE = "DroidBench"
SYSTEM = ("Ты помощник по Android. Команды предлагай отдельными строками: 'RUN: adb ...' "
          "(adb, fastboot, heimdall, mtk, edl) или 'GUI: click X Y' / 'GUI: type ТЕКСТ'.")
def set_key(provider, key):
    import keyring; keyring.set_password(SERVICE, provider, key)
def get_key(provider):
    import keyring; return keyring.get_password(SERVICE, provider)
def request(cfg, key, prompt):
    if cfg["provider"] == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['model']}:generateContent"
        head = {"x-goog-api-key": key}
        body = {"systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": [{"parts": [{"text": prompt}]}]}
    else:
        url, head = cfg["url"].rstrip("/") + "/chat/completions", {"Authorization": f"Bearer {key}"}
        body = {"model": cfg["model"], "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    return urllib.request.Request(url, json.dumps(body).encode(), {**head, "Content-Type": "application/json"})
def ask(cfg, prompt):
    key = get_key(cfg["provider"])
    if not key: raise ValueError("Нет API-ключа")
    with urllib.request.urlopen(request(cfg, key, prompt), timeout=90) as r: d = json.load(r)
    if cfg["provider"] == "gemini":
        return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
    return d["choices"][0]["message"]["content"]
