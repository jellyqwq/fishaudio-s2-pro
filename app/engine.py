"""TTS 推理引擎:加载一次模型,串行化推理。

MLX 在 Apple GPU 上共享单一计算上下文,推理是阻塞调用。这里用一把锁把
推理串行化,并通过线程池执行,避免阻塞 asyncio 事件循环。
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import mlx_speech
from mlx_speech.audio.io import write_wav

logger = logging.getLogger("tts")


class TTSEngine:
    def __init__(self, model_name: str = "fish-s2-pro") -> None:
        self.model_name = model_name
        self._model = None
        # MLX 单上下文:同一时刻只允许一个推理在跑
        self._lock = asyncio.Lock()

    def load(self) -> None:
        """同步加载模型。首次会下载权重,较慢。"""
        logger.info("loading model %r ...", self.model_name)
        self._model = mlx_speech.tts.load(self.model_name)
        logger.info("model %r loaded", self.model_name)

    @property
    def loaded(self) -> bool:
        return self._model is not None

    async def synthesize(
        self,
        text: str,
        *,
        reference_audio: Path | None = None,
        reference_text: str | None = None,
        max_new_tokens: int | None = None,
    ) -> bytes:
        """合成语音,返回 WAV 字节。串行执行,跑在线程池里。"""
        if self._model is None:
            raise RuntimeError("model not loaded")

        async with self._lock:
            return await asyncio.to_thread(
                self._synthesize_blocking,
                text,
                reference_audio,
                reference_text,
                max_new_tokens,
            )

    def _synthesize_blocking(
        self,
        text: str,
        reference_audio: Path | None,
        reference_text: str | None,
        max_new_tokens: int | None,
    ) -> bytes:
        kwargs: dict = {}
        if reference_audio is not None:
            kwargs["reference_audio"] = str(reference_audio)
        if reference_text is not None:
            kwargs["reference_text"] = reference_text
        if max_new_tokens is not None:
            kwargs["max_new_tokens"] = max_new_tokens

        result = self._model.generate(text, **kwargs)

        # write_wav 需要落盘路径;用临时文件再读回字节,避免重复造轮子
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            write_wav(tmp_path, result.waveform, sample_rate=result.sample_rate)
            return tmp_path.read_bytes()
        finally:
            tmp_path.unlink(missing_ok=True)
