# 部署与验收手册

本包提供配置和方法。读者需自行获取匹配版本的引擎、主干、Engram 第二分片以及可选视觉投影器，并按发布方哈希校验。优先复用已有环境；Windows 原生 llama.cpp 可直接运行。

1. 本次参考构建为 llama.cpp b12973 的 Windows CUDA 12.4 版。下载 UD-IQ4_XS 两个同版本 GGUF 分片，放在同一目录，保留原始文件名。第二分片按需映射，选择本地 NVMe。原配两片合计约 29.84 GiB，另预留引擎、视觉投影、下载和系统工作空间。
2. 在引擎目录中打开 PowerShell，把下面路径换成第一分片的实际位置。使用回环地址和单并发。若需识图，追加 `--mmproj <视觉投影器路径> --no-mmproj-offload`。
```powershell
$model = Read-Host "请输入第一分片的完整路径"
.\llama-server.exe -m $model --host 127.0.0.1 --port 8080 -np 1 -c 131072 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --fit off -ngl all --n-cpu-moe 40 -ctk q8_0 -ctv q8_0 -fa on -t 16 -tb 24 -b 512 -ub 512 --ctx-checkpoints 2 --cache-ram 0 --jinja --metrics
```
3. 打开原生网页，检查 `/health`、`/v1/models` 和 `/slots`。客户端选 OpenAI 兼容接口 `http://127.0.0.1:8080/v1`，模型 ID 取自模型列表。给一个临时文件写入随机编号，让 Agent 必须调用读取工具，再核对最终回复。工具由客户端实际执行。
4. 这套 128K 参数适用于长程工作，活动会话可复用相同前缀。短会话若常在两项任务间切换，可试 64K、35 层 CPU 专家、768 MiB 额外会话缓存。记录实际输入并给输出预留空间。
5. Strata 对照使用 Qwen4 适配分支的 q4_lite、CUDA 12.6.3、sm_89。按该分支方法把 GGUF 主干转换成原生专家包，匹配 tokenizer、专家 profile 和独立 Engram，再选择 128K、INT8 KV、映射专家、自动专家缓存和 1,024-token 预填充分块。不同版本的打包格式和支持矩阵需分别核对。
6. 先用短题测试，再用跨段长材料核对编号、勘误、未知值。分别记录实际输入、预填充与解码 tok/s、首 token 等待、整题用时、整卡显存峰值与最低系统可用 RAM。整卡 GPU 读数包括其他桌面程序。模型服务在局域网或多人环境使用前应另行配置访问控制。

## 获取来源

- [llama.cpp b12973](https://github.com/ggml-org/llama.cpp/releases/tag/b12973)
- [发布者 GGUF 文件](https://modelscope.cn/models/unsloth/Qwen4-35B-A3B-GGUF/files)
- [Strata Qwen4 适配与打包说明](https://github.com/Niko1221/Strata/pull/7774)
- [Strata 0.2.28 发布说明](https://github.com/Niko1221/Strata/releases/tag/v0.2.28)
