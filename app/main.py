"""FastAPI 音色克隆 / 语音合成服务。

启动:  uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
文档:  http://localhost:8000/docs
"""

from __future__ import annotations

import logging
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .engine import TTSEngine
from .voices import AVAILABLE_VOICES, DEFAULT_VOICE, list_voices, load_default_voice, load_voice

logging.basicConfig(level=logging.INFO)

MODEL_NAME = os.getenv("TTS_MODEL", "fish-s2-pro")
engine = TTSEngine(MODEL_NAME)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 模型加载较慢,启动时加载一次,全程复用
    engine.load()
    yield


app = FastAPI(
    title="Fish S2 Pro TTS API",
    description="基于 mlx-speech 的语音合成与音色克隆服务",
    version="0.1.0",
    lifespan=lifespan,
)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, description="要合成的文本,支持 [excited] 等情感标签")
    max_new_tokens: int | None = Field(None, gt=0, description="生成 token 上限,留空用模型默认")


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "loaded": engine.loaded,
        "default_voice": DEFAULT_VOICE,
        "available_voices": list_voices(),
    }


@app.post("/tts", responses={200: {"content": {"audio/wav": {}}}})
async def tts(req: TTSRequest) -> Response:
    """纯文本语音合成,返回 WAV 音频。"""
    try:
        wav = await engine.synthesize(req.text, max_new_tokens=req.max_new_tokens)
    except Exception as exc:  # 推理失败兜底
        logging.exception("tts failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return Response(content=wav, media_type="audio/wav")


@app.post("/clone", responses={200: {"content": {"audio/wav": {}}}})
async def clone(
    text: str = Form(..., description="要合成的文本"),
    reference_text: str | None = Form(None, description="参考音频对应的文本;留空则用默认音色"),
    reference_audio: UploadFile | None = File(None, description="参考音频文件;留空则用内置音色"),
    voice: str = Form(DEFAULT_VOICE, description=f"内置音色名({', '.join(AVAILABLE_VOICES)});仅当 reference_audio 留空时生效"),
    max_new_tokens: int | None = Form(None),
) -> Response:
    """音色克隆:上传参考音频用其音色合成目标文本。

    不传 reference_audio 时使用 voice 指定的内置音色。
    """
    if not text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")

    ref_path: Path | None = None
    ref_text: str | None = None
    tmp_to_cleanup: Path | None = None

    if reference_audio is not None:
        # 用户上传了参考音频,必须同时给参考文本
        if not reference_text or not reference_text.strip():
            raise HTTPException(
                status_code=422,
                detail="reference_text is required when reference_audio is provided",
            )
        suffix = Path(reference_audio.filename or "ref.wav").suffix or ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(await reference_audio.read())
            ref_path = Path(tmp.name)
            tmp_to_cleanup = ref_path
        ref_text = reference_text
    else:
        # 回退到指定的内置音色
        loaded = load_voice(voice)
        if loaded is None:
            raise HTTPException(
                status_code=400,
                detail=f"voice '{voice}' is not configured. Available: {list_voices()}",
            )
        ref_path, ref_text = loaded

    try:
        wav = await engine.synthesize(
            text,
            reference_audio=ref_path,
            reference_text=ref_text,
            max_new_tokens=max_new_tokens,
        )
    except Exception as exc:
        logging.exception("clone failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        if tmp_to_cleanup is not None:
            tmp_to_cleanup.unlink(missing_ok=True)

    return Response(content=wav, media_type="audio/wav")
