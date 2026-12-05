"""Replay the three public image questions against the configured loopback service."""
import base64
import json
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request

from workbench import ROOT, HTTP, config

DISPATCH = "读取表格。只返回 JSON，batch 是批号，station 是已签发生效数量最大的站点，count 是该数量。忽略草稿列。"
CASES = [
    ("instrument.png", "读图，只输出 JSON，run 为标题中的编号，winner 为最高柱字母，gap 为最高柱减最低柱，approval 为签批人，遮挡则 null。",
     {"run": "M7-42", "winner": "B", "gap": 27, "approval": None}),
    ("dispatch-1.png", DISPATCH, {"batch": "N4-26", "station": "南站", "count": 58}),
    ("dispatch-2.png", DISPATCH, {"batch": "P8-63", "station": "西站", "count": 67}),
]


def grade(answer, expected):
    decoder = json.JSONDecoder()
    try:
        obj = json.loads(answer)
        bare = isinstance(obj, dict)
    except ValueError:
        bare, obj = False, {}
        for pos, char in enumerate(answer):
            if char == "{":
                try:
                    obj, _ = decoder.raw_decode(answer[pos:])
                    break
                except ValueError:
                    continue
    if not isinstance(obj, dict):
        obj = {}
    matches = {key: key in obj and type(obj[key]) is type(value) and obj[key] == value
               for key, value in expected.items()}
    return matches, bare


def run():
    base = f"http://127.0.0.1:{config()['port']}"
    with HTTP.open(base + "/v1/models", timeout=5) as response:
        model = json.load(response)["data"][0]["id"]
    passed = True
    for filename, question, expected in CASES:
        png = (ROOT / "docs/images" / filename).read_bytes()
        url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        message = {"role": "user", "content": [{"type": "text", "text": question},
                   {"type": "image_url", "image_url": {"url": url}}]}
        payload = {"model": model, "messages": [message], "temperature": 0, "max_tokens": 512}
        request = Request(base + "/v1/chat/completions", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        start = perf_counter()
        with HTTP.open(request, timeout=300) as response:
            result = json.load(response)
        answer = result["choices"][0]["message"]["content"] or ""
        matches, bare = grade(answer, expected)
        print(json.dumps({"image": filename, "model": model, "seconds": round(perf_counter()-start, 2),
                          "fields": matches, "bare_json": bare, "answer": answer,
                          "usage": result.get("usage")}, ensure_ascii=False))
        passed = passed and all(matches.values()) and bare
    return 0 if passed else 1


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except HTTPError as error:
        raise SystemExit(f"服务返回 HTTP {error.code}。请检查当前引擎的视觉支持及 mmproj 加载日志。")
