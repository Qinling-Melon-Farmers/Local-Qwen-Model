"""Run a deterministic synthetic workload against llama.cpp's native /completion API."""
import argparse
import json
from time import perf_counter
from urllib.request import Request

from workbench import HTTP, config

parser = argparse.ArgumentParser()
parser.add_argument("--rows", type=int, default=80, help="number of synthetic input records")
parser.add_argument("--tokens", type=int, default=128, help="fixed generated token count")
parser.add_argument("--rounds", type=int, default=3, help="measured rounds after one warm-up")
args = parser.parse_args()
if min(args.rows, args.tokens, args.rounds) < 1:
    parser.error("rows, tokens and rounds must be positive")
base = f"http://127.0.0.1:{config()['port']}"
prompt = "\n".join(f"记录 {i:05d}：计划 {i % 61} 件，签收 {i % 37} 件。" for i in range(args.rows))
prompt += "\n请用中文说明如何核对这些记录，并写出步骤。"
payload = {"prompt": prompt, "n_predict": args.tokens, "temperature": 0,
           "seed": 42, "cache_prompt": False, "ignore_eos": True}
for n in range(args.rounds + 1):
    request = Request(base + "/completion", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    start = perf_counter()
    with HTTP.open(request, timeout=1800) as response:
        result = json.load(response)
    t = result["timings"]
    print(json.dumps({"phase": "warmup" if n == 0 else "measure", "round": n,
                      "rows": args.rows, "evaluated_tokens": t["prompt_n"],
                      "generated_tokens": t["predicted_n"], "truncated": result.get("truncated"),
                      "prefill_tps": t["prompt_per_second"], "decode_tps": t["predicted_per_second"],
                      "elapsed_seconds": round(perf_counter() - start, 3)}), flush=True)
