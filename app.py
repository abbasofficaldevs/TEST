from flask import Flask, request, Response
import requests, json, re
from user_agent import generate_user_agent as a

app = Flask(__name__)

def n(s, u):
    r = s.get(u, headers={'User-Agent': a()})
    r.raise_for_status()
    for p in [
        r'var\s+mwai_nonce\s*=\s*["\']([a-f0-9]+)["\']',
        r'"nonce":"([a-f0-9]+)"',
        r'<meta\s+name=["\']wp-nonce["\']\s+content=["\']([a-f0-9]+)["\']',
        r'<meta\s+name=["\']nonce["\']\s+content=["\']([a-f0-9]+)["\']',
        r'x-wp-nonce:\s*["\']?([a-f0-9]+)["\']?'
    ]:
        m = re.search(p, r.text, re.I)
        if m:
            return m.group(1)

@app.route("/chat", methods=["GET", "POST"])
def c():
    m = request.args.get("message") if request.method == "GET" else (request.json or {}).get("message", "Hello")

    def generate():
        s = requests.Session()
        b = "https://www.free-ai-online.com/"
        nonce = n(s, b)

        if not nonce:
            yield "data: error\n\n"
            return

        p = {
            "botId": "GPT-5",
            "customId": None,
            "contextId": None,
            "messages": [{"role": "assistant", "content": "", "who": "AI: "}],
            "newMessage": m,
            "newFileId": None,
            "newFileIds": None,
            "stream": True
        }

        h = {
            'User-Agent': a(),
            'Accept': "text/event-stream",
            'Content-Type': "application/json",
            'x-wp-nonce': nonce,
            'origin': b
        }

        r = s.post(
            b + "wp-json/mwai-ui/v1/chats/submit",
            data=json.dumps(p),
            headers=h,
            stream=True
        )

        for l in r.iter_lines(decode_unicode=True):
            if l and l.startswith("data:"):
                try:
                    d = json.loads(l[6:])

                    if d.get("type") == "live":
                        chunk = d.get("data", "")
                        yield f"data: {chunk}\n\n"

                    elif d.get("type") == "end":
                        e = json.loads(d.get("data", "{}"))
                        final = e.get("reply", "")
                        yield f"data: {final}\n\n"
                        break

                except:
                    pass

    return Response(generate(), mimetype="text/event-stream")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
