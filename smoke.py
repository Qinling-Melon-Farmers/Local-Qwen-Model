"""Send a synthetic request to the configured loopback service."""
import json
from time import perf_counter
from urllib.request import Request
from workbench import config, HTTP

base = "http://127.0.0.1:" + str(config()["port"])
with HTTP.open(base + "/v1/models", timeout=5) as reply:
    model = json.load(reply)["data"][0]["id"]
payload = {"model": model, "messages": [{"role": "user", "content":
           "原记录为 12 件，正式修订为 9 件，负责人未知。请仅输出修订后的件数。"}],
           "max_tokens": 128, "temperature": 0}
request = Request(base + "/v1/chat/completions", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
start = perf_counter()
with HTTP.open(request, timeout=300) as reply:
    result = json.load(reply)
print("答案（预期为 9）：", result["choices"][0]["message"]["content"])
print("耗时（秒）：", round(perf_counter() - start, 2))
print("实际用量：", result.get("usage"))
