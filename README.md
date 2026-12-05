# 在 8 GiB 显卡上运行 Qwen4-35B-A3B

这份 Windows 教程从一台 RTX 4060 Laptop、32 GiB 内存的实测出发。读者可以在中文工作台启动原生推理服务，用浏览器聊天，或把本地地址接入编程 Agent。

| 你要做什么 | 先试哪个预设 | 本机表现 |
| --- | --- | --- |
| 长程 Agent、跨文件开发、长对话（默认） | llama.cpp 128K | 实输 97,647 tokens，解码 21.5 tok/s。可配置视觉投影器。 |
| 短会话、工具试调、快速识图 | llama.cpp 64K | IQ4_XS、双 Q8 KV；识图需要单独提供视觉投影器。连续生成 512 tokens，三轮解码中位数 36.6 tok/s。 |
| 文本代码交接，选用较小主干 | llama.cpp Q3 64K，双 F16 KV | IQ3_S 原配两片共 27.76 GiB。16,411-token 材料上预填充 395.3 tok/s，解码 35.0 tok/s。 |
| 在长材料中定位、核对少量信息 | Strata 128K | 同一份材料总耗时 157.7 秒，llama.cpp 为 259.2 秒。此预设用于文本。 |

## 第一次启动

长程 Agent 的窗口要容纳系统提示、工具定义、多轮历史和接下来的输出。以预留 8,192 tokens 输出为例，64K 剩 57,344 tokens 给全部输入，128K 剩 122,880。研究机上有客户端光首轮系统提示就超过 22,000 tokens。持续接手工程建议从 128K 起步；一份材料已经超过这个预算时，再考虑拆分、压缩历史或单独复测 256K。[实际输入与资源开销](docs/hardware-results.md)

想把参考机配置改成自己机器的配置，见[从干净检出到自己的预设](docs/workbench-development.md)。其中用一组固定材料比较两种线程数，把候选参数接入工作台，再核对实际引擎命令。[识图原题与三张测试图](docs/task-results.md#识图原题与原图)可在网页里直接查看，也可向本地视觉服务重放。

第一次部署可按下面五步操作。已有服务的读者可直接按问题查表。

| 想解决的问题 | 去哪里看 |
| --- | --- |
| 硬盘能放哪档？Q4 换表、Q5、Q6、Q8、NVFP4 会占多少显存和 RAM？ | [七档量化、首 token 与 64K/128K 长材料对照](docs/hardware-results.md) |
| 哪个参数先改？怎样给专家缓存留显存、开一步 MTP、验证 KV 精度和前缀复用？ | [可执行的调优步骤、参数表与回退方法](docs/tuning.md) |
| 测的是怎样的题？能读图、用工具、交付一个完整的代码修改吗？ | [任务样例、七个 Agent 和编译器交接结果](docs/task-results.md) |
| 如何编译 Strata、转换权重并启动服务？ | [Strata 编译与配置](docs/strata.md) |

1. 准备已有的 Python 3 环境。运行 `python -m tkinter` 确认能弹出窗口。命令行启动无需 Tk。原生 CUDA 引擎和权重需自行下载，见[部署与验收](docs/deployment.md)。
2. 从 b12973 的 Windows CUDA 发行包解压 llama.cpp，保留配套 DLL。下载原配 UD-IQ4_XS 两个 GGUF 分片，按发布方校验值核对。两片约 29.84 GiB，建议放在 NVMe。若需要视觉，再下载与该模型匹配的 mmproj。
3. 在仓库目录运行 `Copy-Item config.example.json config.local.json`。用编辑器填写 `llama`、`model` 和可选的 `mmproj`。支持相对仓库的路径，也可填写自己的绝对路径。Windows JSON 路径可用正斜杠。Strata 用户另见[编译与转换](docs/strata.md)。
4. 在该 Python 环境双击或执行 `Open-Workbench.cmd`，默认选中 llama.cpp 128K。启动后观察引擎控制台，加载完成后点「查询服务」「打开原生网页」，核对槽窗口为 131,072。切换前，在原引擎控制台按 Ctrl+C。终端也可直接执行 `python workbench.py --run llama128`。
5. Agent 选 OpenAI 兼容接口，默认地址为 `http://127.0.0.1:8080/v1`，模型 ID 从 `/v1/models` 读取。先用[验收任务](docs/deployment.md)验证一次真实的工具往返。Anthropic 协议客户端需选择引擎或适配器实际提供的对应端点。

界面的预设名显示将要启动的参数。「查询服务」读取当前端口。两档 llama.cpp 使用同一个模型 ID，可从 `/slots` 的 `n_ctx` 和引擎加载日志核对实际窗口。Agent 里的输入预算影响它何时截断或压缩，服务窗口在引擎启动时分配。

### 只使用 Q3

下载 UD-IQ3_S 的两个原配 GGUF 分片并放在同一目录。在 `config.local.json` 填写 `llama` 和 `model_q3`，后者指向第一分片。只运行此档时无需下载 IQ4_XS 主干。工作台选择「llama.cpp　IQ3_S　双 F16　64K」，或执行 `python workbench.py --run q3-code64`。该预设用于文本，模型 ID 为 `Qwen4-35B-A3B-UD-IQ3_S`。另有 Q3 搭配双 Q8 KV 的 256K 长材料实验，见[硬件实测](docs/hardware-results.md)。

## 调优与复测

[配置取舍与实测](docs/results.md)解释为何保留 IQ4_XS，以及 NVFP4、Q6、MTP 的实测代价。[复测方法](docs/benchmark.md)给出了长输入和连续生成的计量口径。服务就绪后可运行 `python smoke.py`，用公开合成题检查一次推理往返。

本仓库提供便携教学工作台、三个 IQ4_XS 常用预设和一个 IQ3_S 文本预设。引擎的原生网页随所用引擎发行包加载。所有命令默认在回环地址工作。
