# 使用 Strata 读取长材料

参考环境使用 VS 2022 开发者终端、Ninja、CUDA Toolkit 12.6.3 和 RTX 4060 Laptop（sm_89）。在仓库根目录执行以下 PowerShell 命令。先确认 nvcc、cl、cmake 和 ninja 均能从该终端调用。所用分支见 [Qwen4 适配 PR](https://github.com/Niko1221/Strata/pull/7774)。

```powershell
git clone https://github.com/Niko1221/Strata.git engines/Strata
git -C engines/Strata fetch origin refs/pull/7774/head
git -C engines/Strata checkout --detach ac85058cad203cbd5aa2ea726fe2156a162eb0ef
cmake -S engines/Strata/engine -B engines/strata-bin -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=89-real -DSTRATA_ENABLE_CUDA=ON -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_GEOMETRY=q4_lite -DSTRATA_BUILD_TESTS=OFF
cmake --build engines/strata-bin --target strata --parallel 4
```

在已有 Python 环境中检查此提交的转换工具依赖。准备新目录用于转换，并为主干、专家包和中间输出预留额外空间。在同一 PowerShell 窗口执行以下步骤。任一转换报错时先检查输出，修复后再继续。

```powershell
$config = Get-Content -Raw -Encoding UTF8 config.local.json | ConvertFrom-Json
$tools = 'engines/Strata/terminal/tools'
$bundle = 'weights/strata-iq4'
New-Item -ItemType Directory -Force $bundle | Out-Null
python "$tools/qwen4_split_gguf.py" --gguf $config.model --out "$bundle/trunk.gguf"
python "$tools/iq_pack.py" --gguf "$bundle/trunk.gguf" --out "$bundle/pack" --compat-bf16
python "$tools/make_profile.py" --no-base --n-layer 40 --n-expert 256 --out "$bundle/expert-profile.bin"
```

生成只留在本机的服务配置。下例沿用编译目录和原配第二分片。若实际构建产物位置不同，修改 `$exe`。使用其他版本时检查该版本的 `--help`，尤其是会话缓存选项。本机完整产品中使用过自定义扩展，下例使用适配分支的基础参数。

```powershell
$exe = (Resolve-Path engines/strata-bin/strata.exe).Path
$root = (Resolve-Path $bundle).Path
$trunk = "$root/trunk.gguf"
$shard = (Resolve-Path ($config.model -replace '00001-of-00002','00002-of-00002')).Path
$settings = @{
  exe=$exe; cwd=$root; tokenizer="$root/pack/tokenizer"
  model_name='Qwen4-35B-A3B-UD-IQ4_XS'; aliases=@('qwen4-local')
  host='127.0.0.1'; port=$config.port; parallel=1; open_browser=$false
  api_monitor=$false; thinking=$false; log="$root/strata-engine.log"
  args=@('--pack',"$root/pack",'--native',$trunk,'--native-dense-gguf',$trunk,
    '--ple-gguf',$shard,'--ple-io','mmap','--expert-profile',"$root/expert-profile.bin",
    '--expert-cache','auto','--prefill','1024','--max-context','131072',
    '--kv','int8','--spec','2','--vram-reserve-mib','768','--mmap-experts')
}
New-Item -ItemType Directory -Force settings | Out-Null
[IO.File]::WriteAllText((Join-Path $PWD 'settings/strata-128k.json'),($settings | ConvertTo-Json -Depth 5))
python workbench.py --run strata128
```

用引擎启动日志核对窗口、KV 和专家映射，再打开原生网页并运行短题。工作台通过同一份本机配置启动服务。
