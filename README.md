# Fish S2 Pro TTS API

基于 [mlx-speech](https://pypi.org/project/mlx-speech/) 的语音合成与音色克隆 HTTP 服务,使用 FastAPI 构建。仅支持 Apple Silicon (MLX)。

## 安装

```bash
uv sync
```

## 启动

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

首次启动会下载模型权重,较慢。启动后访问 http://localhost:8000/docs 查看交互式文档。

可用 `TTS_MODEL` 环境变量切换模型(默认 `fish-s2-pro`),其他可选:`vibevoice`、`step-audio` 等。

## 接口

### `GET /health`

健康检查,返回模型加载状态。

### `POST /tts`

纯文本合成,JSON 请求,返回 `audio/wav`。

```bash
curl -X POST http://localhost:8000/tts \
  -H "Content-Type: application/json" \
  -d '{"text": "[excited] 今天真是太棒了！"}' \
  --output out.wav
```

### `POST /clone`

音色克隆,`multipart/form-data` 上传参考音频,返回 `audio/wav`。

```bash
curl -X POST http://localhost:8000/clone \
  -F "text=这是克隆的语音。" \
  -F "reference_text=你的参考音频对应的文本内容" \
  -F "reference_audio=@your_reference_audio.wav" \
  --output cloned.wav
```

## 模型缓存

所有 MLX 模型通过 HuggingFace Hub 下载,缓存位置:

```bash
# 通用 HF 缓存 (所有模型)
~/.cache/huggingface/hub/

# 本项目的模型:
~/.cache/huggingface/hub/models--appautomaton--fishaudio-s2-pro-8bit-mlx   # TTS (~6.3G)
~/.cache/huggingface/hub/models--mlx-community--Qwen3-ASR-1.7B-8bit        # ASR (~2.5G)
```

```bash
# 查看缓存总大小
du -sh ~/.cache/huggingface/hub/

# 查看某个模型的缓存
du -sh ~/.cache/huggingface/hub/models--mlx-community--Qwen3-ASR-1.7B-8bit

# 手动下载模型 (有进度条)
hf download mlx-community/Qwen3-ASR-1.7B-8bit
```

## 设计说明

- **模型只加载一次**:通过 FastAPI lifespan 在启动时加载,全程复用,不在每次请求里加载。
- **推理串行化**:MLX 在 Apple GPU 上共享单一计算上下文,推理用一把异步锁串行化,并丢到线程池执行,避免阻塞事件循环、也避免并发推理打爆显存。

```
curl -X POST http://127.0.0.1:8000/clone \
  -F "text=这是克隆的语音" \
  --output cloned.wav
```
