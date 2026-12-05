# 8 GiB 显存、32 GiB 内存能跑到哪一档

测试平台为 Windows 11、i9-13980HX、RTX 4060 Laptop 和本地 NVMe。测量日期为 2026-12-04 至 05。三项日常预设都用 IQ4_XS 主干和原配 IQ4_NL Engram。预算紧张时先下载这两片；同一套文件可以直接比较 llama.cpp 的两个窗口。

## 先算下载量，再算运行预算

[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]

Engram 是单独存放的大词表嵌入。按需映射允许 55.87 GiB 的文件组合在这台机器上运行，但首次读取会访问 SSD。换成 Q8 Engram 会改变查表精度、文件大小和访存行为；识图仍需独立的视觉投影器。Q8 Engram 也与保存会话注意力的 Q8 KV 分开计量。复用同一分片前核对发布方哈希。

## 16K 窗口下的七档量化

实际长输入 12,031 tokens。题目要求找回三个签发编号，并按勘误计算总数，排除未获批的草案。短题输入 783 tokens，连续请求两次，各输出 96 tokens。热解码取第二次；该次服务端报告的提示缓存命中为零。长题由模型自行决定输出长度。对照设定为 llama.cpp b12973、双 Q8 KV、单会话、文本模式。显存为整卡采样峰值，RAM 为系统可用物理内存最低值。

[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]

七档均取回编号且算对总数。Q5 的解释擅自给一段记录加了归属，自动判分没有捕获。Q8 能完成同题，但 RAM 最低只剩约 10 MiB，开着 IDE 长期使用很容易受到其他进程影响。表中各行输出量不同，比较交互体验同时看首 token 与整题时间。

## 读完同一份材料要等多久

测试把三次正式签发分散在长卷里，要求执行一次勘误、忽略一条草案、保留一个未知值，最后交付裸 JSON。每格一次请求，关闭提示复用。64K 和 128K 各指服务分配的窗口，表中另列实际输入。

[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]

在 97,647-token 输入上，Strata 早 101.5 秒答完，整卡峰值高 2,335 MiB。长输入、短答案适合先试它。长篇续写则更看重解码一栏。两边都找对字段，也都给 JSON 加了 Markdown 围栏。程序调用时须另验格式。

### 同机换成 NVFP4 或 Q6

下面沿用 47,647-token 长卷，双 Q8 KV、24 个解码线程、关闭视觉和神经 MTP，64K 放 35 层路由专家到 CPU，128K 放 40 层。NVFP4 搭配发布者的 FP8 表；Q6 搭配 Q8 表。

[object Object]
[object Object]
[object Object]
[object Object]
[object Object]
[object Object]

相对原配 IQ4，NVFP4 的 64K 整题慢 2.8 秒，128K 快 4.8 秒。Ada 上该构建能执行 NVFP4，并不保证所有任务提速。Q6 两档系统余量均低于 0.3 GiB。若只留一套权重，原配 IQ4 已经覆盖上面三种用法。

## 256K 和 FP16 的代价

在另一份五处取证长卷上，IQ3_S、双 Q8、40 层 CPU 专家、256K 窗口读入 252,028 tokens，七项全部通过，用时 713.4 秒，最低可用 RAM 2.53 GiB。IQ4_XS 若要在相同实输长度测双 FP16，将 GPU 层数降到 24 后也通过七项，用时 1,077.39 秒，最低可用 RAM 约 0.02 GiB。后者更适合作精度复核。256K 属于历史专项实验，桌面教学版提供 64K 和 128K 入口。

这些数字能回答特定题目、特定输入和宿主负载下的表现。换机后应先重跑相同任务，特别留意可用 RAM、分页和桌面程序的显存用量。[逐步调优方法](tuning.md)
