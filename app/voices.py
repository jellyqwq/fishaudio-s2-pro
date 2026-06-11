"""默认克隆音色管理。

默认音色存放在 ``app/voices/`` 下,成对存在:
``<name>.wav``(参考音频) + ``<name>.txt``(对应的逐字转录文本)。
fish-s2-pro 克隆时必须同时提供参考音频和参考文本,缺一不可。

可用音色(均在 ``app/voices/`` 下):
  - wakaba_muzu       (默认,10s 干净片段)
  - wakaba_mutsu_soft (mutsumi 柔弱本音,多条拼接)
  - wakaba_mortis     (mortis 沉稳人格,多条拼接)
"""

from __future__ import annotations

from pathlib import Path

VOICES_DIR = Path(__file__).parent / "voices"
DEFAULT_VOICE = "wakaba_muzu"
# 默认音色表(fastapi 端用于生成选择提示)
AVAILABLE_VOICES = ["wakaba_muzu", "wakaba_mutsu_soft", "wakaba_mortis"]


def list_voices() -> list[str]:
    """返回所有已配置的(有 wav+txt 配对的)音色名。"""
    return [
        v for v in AVAILABLE_VOICES
        if (VOICES_DIR / f"{v}.wav").exists() and (VOICES_DIR / f"{v}.txt").exists()
    ]


def load_voice(name: str = DEFAULT_VOICE) -> tuple[Path, str] | None:
    """加载指定音色,返回 (wav_path, reference_text);未配置则 None。"""
    wav = VOICES_DIR / f"{name}.wav"
    txt = VOICES_DIR / f"{name}.txt"
    if wav.exists() and txt.exists():
        return wav, txt.read_text(encoding="utf-8").strip()
    return None


def load_default_voice() -> tuple[Path, str] | None:
    """加载默认音色(向后兼容别名)。"""
    return load_voice(DEFAULT_VOICE)
