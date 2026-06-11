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

音色克隆,`multipart/form-data` 上传参考音频或使用内置音色,返回 `audio/wav`。

**参数:**

| 字段 | 必填 | 说明 |
|---|---|---|
| `text` | ✅ | 要合成的目标文本 |
| `reference_audio` | — | 参考音频文件;留空则用 `voice` 指定的内置音色 |
| `reference_text` | — | 仅当传了 `reference_audio` 时需要,参考音频对应的台词 |
| `voice` | — | 内置音色名,留空用 `wakaba_muzu`(默认值) |
| `max_new_tokens` | — | 生成 token 上限,留空用模型默认 |

**示例 - 使用内置音色:**

```bash
# 默认(短干净片段)
curl -X POST http://127.0.0.1:8000/clone \
  -F "text=这是克隆的语音" \
  --output cloned.wav

# 选柔弱本音
curl -X POST http://127.0.0.1:8000/clone \
  -F "text=要合成的文本" \
  -F "voice=wakaba_mutsu_soft" \
  --output soft.wav

# 选沉稳 mortis
curl -X POST http://127.0.0.1:8000/clone \
  -F "text=要合成的文本" \
  -F "voice=wakaba_mortis" \
  --output mortis.wav
```

**示例 - 自定义参考音频:**

```bash
curl -X POST http://127.0.0.1:8000/clone \
  -F "text=这是克隆的语音。" \
  -F "reference_text=你的参考音频对应的文本内容" \
  -F "reference_audio=@your_reference_audio.wav" \
  --output cloned.wav
```

## 内置音色

若叶睦音色放在 `app/voices/`,成对存在 `<name>.wav` + `<name>.txt`:

| 名称 | 角色 | 长度 | 特征 |
|---|---|---|---|
| `wakaba_muzu` | mutsumi | 10s | 短干净默认 |
| `wakaba_mutsu_soft` | mutsumi | 155s | 59 条柔弱本音拼接 |
| `wakaba_mortis` | mortis | 50s | 16 条沉稳人格拼接 |

加新音色:把 wav + txt 放 `app/voices/` 后,编辑 `app/voices.py` 的 `AVAILABLE_VOICES` 列表。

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
- **多音色管理**:`app/voices.py` 中维护内置音色表,新增音色只需把 wav+txt 放入 `app/voices/` 并加入 `AVAILABLE_VOICES`。
