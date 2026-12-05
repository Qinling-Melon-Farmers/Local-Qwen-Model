# 从干净检出到自己的预设

本仓库提供 Windows 桌面启动器、原生引擎接入代码、合成测试与参考机数据。读者自行准备引擎、模型和匹配的投影器。下面以「日常 64K，在开着 IDE 的情况下试 8 个解码线程」为例。全程使用同一个模型。

## 1. 先把原始配置跑通

在仓库根目录用现有 Conda 环境执行 `python --version` 和 `python -m tkinter`。依照[部署手册](deployment.md)准备文件；首次使用时复制 `config.example.json` 为 `config.local.json`，填写本机路径。启动器、测速、识图重放都使用同一个端口。机器上若有其他任务，选空闲端口，评估显存和内存余量后再加载。

```powershell
python workbench.py --print-args llama64
python workbench.py --run llama64
```

第一条只检查文件、打印参数，第二条才加载模型。在另一个终端运行 `python smoke.py`，确认服务实际可生成。用工作台「查询服务」读取服务模型和槽窗口。视觉还需在加载日志核对投影器，再用[三张原图](task-results.md#识图原题与原图)测试。

## 2. 测一次基线，改动后再用同一题测一次

```powershell
python bench_llama.py --rows 80 --tokens 128 --rounds 3 | Tee-Object baseline.jsonl
```

脚本调用 llama.cpp 的原生 `/completion`，用固定算法生成同一份中文材料，温度为 0、禁用请求级提示缓存、忽略 EOS 以固定解码工作量。它先预热一次，再记录三轮。比较时排除 `phase=warmup`；检查实际生成数等于预算、`truncated` 无截断，记录实际预填充 tokens 和引擎报告的预填充、解码速率。若两组实际读入量不同，先检查窗口和缓存。固定输出长度适合测吞吐，回答质量另用 Agent 任务或视觉题考核。这里的整题耗时是同步请求的墙钟时间。Strata 使用其原生监控记录同类指标。

## 3. 把候选配置接入桌面工作台

先在自己启动的服务控制台按 Ctrl+C。在 `llama-presets.json` 中复制整个 `llama64` 对象，作为新的同级项，键改用 `llama64-t8`。JSON 的相邻项需要逗号。保留原项以便回退。新项改三处：

| 字段 | 示例值 | 用途 |
| --- | --- | --- |
| `threads` | `8` | 唯一改变的引擎参数，对应 `-t`。批处理线程 `-tb` 仍为 24。 |
| `title` | `日常开发，8 个线程` | 在窗口中区分试验档。 |
| `measurement` | `本机待测` | 记录这项自己的测量条件和结果。换了参数后清掉旧数据。 |

重新打开工作台即可看到新项，CLI 也会接受新键。先检查候选命令中的 `-t 8`，然后启动和测量：

```powershell
python workbench.py --print-args llama64-t8
python workbench.py --run llama64-t8
# 另一个终端
python bench_llama.py --rows 80 --tokens 128 --rounds 3 | Tee-Object trial.jsonl
```

分别取每组三轮解码速度中位数。保持电源模式、后台负载和引擎版本相同，另记整卡显存峰值、最低可用 RAM、IDE 响应是否受影响。若 8 个线程更适合自己的工作负载，把条件和测量结果写回 `measurement`。回退时停止自己启动的服务并选择原 `llama64`。

同一个 JSON 也支持试 `context`（token 数，最多 262144）、`cpu_experts`（0–40）、`key_type` 和 `value_type`（例如 q8_0、f16）、`cache_mib`、`vision`。换 KV 前查当前引擎构建支持的类型；换窗口后重新测量显存预算。主干 `quant` 支持 IQ3_S 和 IQ4_XS，分别读取配置里的 `model_q3` 和 `model`。Strata 使用独立的服务配置与转换后的专家包，详见[Strata 配置](strata.md)。

## 4. 若要改工作台代码

| 入口 | 职责 | 修改后怎样验收 |
| --- | --- | --- |
| `llama-presets.json` | llama.cpp 预设参数与实测说明 | 重开工作台，核对选项、说明和 `--print-args`。 |
| `workbench.py` 的 `command()` | 检查权重、构造原生参数；Strata 分支检查外部配置 | 比较改动前后的参数数组，然后看真实加载日志。 |
| `start()` | 检查端口占用，以参数数组启动选定引擎 | 已占用端口应提示冲突，原有服务应继续响应。 |
| `panel()` | Tk 桌面按钮、模型列表与槽状态 | 分别测试服务未启动、加载中、就绪后的查询；切换选项时，区分待启动配置与实际服务。 |

查状态用回环服务的 `/v1/models` 和可用时的 `/slots`。如果增加轮询监控，将耗时 HTTP 操作移出 Tk 主线程，通过 `after()` 更新界面。服务离线时显示查询失败，并保留用户所选预设。修改引擎原生聊天网页则需要对应的上游源码、前端构建环境和版本匹配的翻译资源。仓库内可独立修改的是桌面启动器；研究机上的私有 Agent 路由和完整 Web 管理服务未随教学版发布。
