# 涂鸦 demo

访客在页面上画几笔，选一个风格，这台机器上的 AMD Radeon 在本地把涂鸦变成图。页面没有登录。

日志里出现 `ready` 之后，用这台机器的 IP 打开，例如 `http://<机器IP>:7860`。程序打印的 `http://0.0.0.0:7860` 表示在所有网卡上监听，不是给别人访问的地址。

## 仓库里有什么

| 路径 | 作用 |
|---|---|
| `run.sh` | 启动服务。缓存目录、显卡和监听地址都在这里设置。 |
| `server.py` | 网页接口：页面、出图、显卡读数。 |
| `engine.py` | 出图。风格提示词和线条约束在这里。 |
| `labels.py` | 涂鸦主题词表。 |
| `gpu.py` | 读取这一张显卡的占用、显存、功耗。 |
| `static/index.html` | 摊位页面。 |
| `download_models.py` | 把权重下载到本地 `models/`。 |
| `requirements.txt` | Python 依赖。不含 PyTorch。 |

`models/`、`.venv/`、`cache/` 不进仓库。克隆之后在本机准备。

## 本机需要先有的环境

- 同代 ROCm，包括显卡驱动、`/opt/rocm`，以及系统里的 `amdsmi`。
- `/usr/bin/python3.12`。
- 能在这张 Radeon 上运行的 PyTorch。这份 demo 使用的是 `torch 2.12.1+rocm7.1`。

多卡机器上用 `HIP_VISIBLE_DEVICES` 指定一张显存够用的卡，不要同时设置 `HSA_VISIBLE_DEVICES`。显卡编号以启动日志里的显卡名字和 `pci bus` 为准。

## 部署

```bash
git clone git@github.com:chejh-amd/demos.git
cd demos/doodle
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
# 先装好 ROCm 版 PyTorch，再装其余依赖，避免 pip 换上默认的 PyTorch。
.venv/bin/pip install -r requirements.txt
.venv/bin/python download_models.py
./run.sh
```

`download_models.py` 会下载这些文件到 `models/`：

- `ByteDance/SDXL-Lightning` 的 `sdxl_lightning_4step_unet.safetensors`
- `xinsir/controlnet-scribble-sdxl-1.0`
- `madebyollin/sdxl-vae-fp16-fix`
- `openai/clip-vit-large-patch14`
- `stabilityai/stable-diffusion-xl-base-1.0` 的文本编码器、分词器和配置

SDXL 底模里那份不参与出图的 UNet 权重不会下载。


端口被占用时：

```bash
PORT=7861 ./run.sh
```

## 一次出图怎么走

浏览器把画布交给 `POST /api/generate`。`server.py` 接收图片，`engine.py` 用 4 步 UNet 和涂鸦 ControlNet 出图，`gpu.py` 读显卡状态。CLIP 只猜画的是什么，不参与出图。
