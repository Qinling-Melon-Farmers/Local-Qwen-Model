"""Chinese desktop launcher for the native Qwen inference servers."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys
from urllib.request import build_opener, ProxyHandler
import webbrowser

ROOT = Path(__file__).resolve().parent
LLAMA = json.loads((ROOT / "llama-presets.json").read_text(encoding="utf-8-sig"))
PRESETS = {}
DETAILS = {}
for name, p in LLAMA.items():
    if name == "strata128" or p["quant"] not in ("IQ3_S", "IQ4_XS"):
        raise ValueError(f"不支持的 llama.cpp 预设：{name}")
    if not (0 < p["context"] <= 262144 and 0 <= p["cpu_experts"] <= 40 and p["threads"] > 0 and p["cache_mib"] >= 0):
        raise ValueError(f"请核对窗口、线程、专家层数和缓存预算：{name}")
    PRESETS[name] = f"{p['title']}　llama.cpp　{p['quant']}　K {p['key_type']} / V {p['value_type']}　{p['context']:,}"
    vision = "识图需配置 mmproj" if p["vision"] else "文本模式"
    DETAILS[name] = (f"{p['title']}｜{p['context']:,} tokens\n{p['cpu_experts']} 层 CPU 路由专家，"
                     f"{p['threads']} 个解码线程，会话缓存 {p['cache_mib']} MiB。{vision}。\n{p['measurement']}")
PRESETS["strata128"] = "Strata　IQ4_XS　双 INT8　128K"
HTTP = build_opener(ProxyHandler({}))
DETAILS["strata128"] = "长材料检索｜131,072 tokens\n教程配置使用映射专家、自动专家缓存、1,024-token 分块和文本模式。\n实输 97,647 tokens：首 token 152.5 秒，解码 12.3 tok/s。"


def config():
    file = ROOT / "config.local.json"
    if not file.is_file():
        raise ValueError("请复制 config.example.json 为 config.local.json，并填写本机文件位置。")
    data = json.loads(file.read_text(encoding="utf-8-sig"))
    if type(data["port"]) is not int or not 1 <= data["port"] <= 65535:
        raise ValueError("端口须在 1 至 65535 之间。")
    return data


def file(data, key):
    path = (ROOT / data[key]).resolve()
    if not path.is_file():
        raise ValueError(f"找不到 {key}，请检查 config.local.json。")
    return str(path)


def command(key, data):
    port = str(data["port"])
    if key == "strata128":
        path = file(data, "strata_config")
        settings = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        args = settings["args"]
        for name, value in [("--max-context", "131072"), ("--kv", "int8")]:
            if args.count(name) != 1 or args[args.index(name) + 1:args.index(name) + 2] != [value]:
                raise ValueError(f"Strata 预设要求 {name} {value}")
        if settings.get("model_name") != "Qwen4-35B-A3B-UD-IQ4_XS":
            raise ValueError("请检查 Strata 配置的 model_name 和原配 IQ4_XS 专家包。")
        return [sys.executable, file(data, "strata"), "--engine", "strata", "--config", path,
                "--host", "127.0.0.1", "--port", port]
    preset = LLAMA[key]
    quant = preset["quant"]
    q3 = quant == "IQ3_S"
    if q3 and not data.get("model_q3"):
        raise ValueError("请在 config.local.json 中填写 model_q3，指向 UD-IQ3_S 第一分片。")
    model = file(data, "model_q3" if q3 else "model")
    filename = Path(model).name
    if quant not in filename or not filename.endswith("00001-of-00002.gguf"):
        raise ValueError(f"请选择原配 {quant} 第一分片。")
    if not Path(model).with_name(filename.replace("00001-of", "00002-of")).is_file():
        raise ValueError("同目录下缺少第二分片。")
    args = [file(data, "llama"), "-m", model, "--alias", f"Qwen4-35B-A3B-UD-{quant}",
            "--host", "127.0.0.1", "--port", port, "-np", "1", "-c", str(preset["context"]),
            "--load-mode", "mmap", "--lazy-mode", "on", "-ot", "per_layer_token_embd=CPU",
            "--fit", "off", "-ngl", "all", "--n-cpu-moe", str(preset["cpu_experts"]),
            "-ctk", preset["key_type"], "-ctv", preset["value_type"], "-fa", "on",
            "-t", str(preset["threads"]), "-tb", "24",
            "-b", "512", "-ub", "512", "--ctx-checkpoints", "2",
            "--cache-ram", str(preset["cache_mib"]), "--jinja", "--ui", "--metrics"]
    if preset["vision"] and data.get("mmproj"):
        args.extend(["--mmproj", file(data, "mmproj"), "--no-mmproj-offload"])
    return args


def start(key, data, separate=False):
    args = command(key, data)
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", data["port"])) == 0:
            raise ValueError("端口已有服务。请在原服务控制台按 Ctrl+C，或修改本机端口。")
    flags = subprocess.CREATE_NEW_CONSOLE if separate and sys.platform == "win32" else 0
    return subprocess.Popen(args, cwd=ROOT, creationflags=flags)


def panel():
    import tkinter as tk
    from tkinter import ttk, messagebox
    root = tk.Tk()
    root.title("Qwen 本地工作台")
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    selected = tk.StringVar(value="llama128")
    status = tk.StringVar(value="点击「查询服务」查看当前端口的模型。")
    ttk.Label(frame, text="待启动预设").pack(anchor="w")
    for key, label in PRESETS.items():
        ttk.Radiobutton(frame, text=label, variable=selected, value=key).pack(anchor="w")
    detail = tk.StringVar(value=DETAILS[selected.get()])
    selected.trace_add("write", lambda *_: detail.set(DETAILS[selected.get()]))
    box = ttk.LabelFrame(frame, text="预设说明与参考机实测", padding=8)
    box.pack(fill="x", pady=6)
    ttk.Label(box, textvariable=detail, wraplength=440, justify="left").pack(anchor="w")

    def action(which):
        try:
            data = config()
            base = f"http://127.0.0.1:{data['port']}"
            if which == "start":
                child = start(selected.get(), data, separate=True)
                status.set(f"引擎已启动（PID {child.pid}），请在加载结束后查询服务。")
            elif which == "open":
                webbrowser.open(base)
            else:
                with HTTP.open(base + "/v1/models", timeout=2) as response:
                    models = json.load(response)["data"]
                lines = ["服务报告的模型：" + "、".join(m["id"] for m in models)]
                try:
                    with HTTP.open(base + "/slots", timeout=2) as response:
                        slots = json.load(response)
                    for slot in slots:
                        window = slot.get("n_ctx")
                        if window:
                            busy = "生成中" if slot.get("is_processing") else "空闲"
                            lines.append(f"会话槽 {slot.get('id', 0)}：{window:,} tokens，{busy}")
                except (OSError, ValueError, AttributeError):
                    lines.append("会话槽信息请在引擎原生监控或控制台查看。")
                status.set("\n".join(lines))
        except (OSError, ValueError, KeyError) as exc:
            status.set("操作未完成")
            messagebox.showerror("检查配置或服务", str(exc))

    for label, which in [("启动所选预设", "start"), ("查询服务", "query"), ("打开原生网页", "open")]:
        ttk.Button(frame, text=label, command=lambda w=which: action(w)).pack(fill="x", pady=2)
    ttk.Label(frame, textvariable=status, wraplength=440).pack(anchor="w", pady=6)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--run", choices=PRESETS)
    actions.add_argument("--print-args", choices=PRESETS, help="输出本机启动参数 JSON，供复核或单项调优")
    options = parser.parse_args()
    choice = options.run or options.print_args
    if choice:
        try:
            if options.print_args:
                print(json.dumps(command(choice, config())))
                sys.exit(0)
            sys.exit(start(choice, config()).wait())
        except (OSError, ValueError, KeyError) as exc:
            sys.exit(str(exc))
    panel()
