"""从 app/clips/ 里已切好的 mutsumi_*_*.wav 和 mortis_*_*.wav 文件,
分别拼成长参考音频,供 fish-s2-pro 音色克隆用。

按文件名字典序拼接(对应 ASS 时间顺序)。

输出:
  app/voices/wakaba_mutsu_soft.wav   - 59 条 mutsumi 拼接(柔弱本音)
  app/voices/wakaba_mortis.wav       - 16 条 mortis 拼接(沉稳人格)
"""

from __future__ import annotations

import re
from pathlib import Path

from mlx_speech.audio.io import load_audio, write_wav
import mlx.core as mx

CLIPS_DIR = Path("app/clips")
OUT_DIR = Path("app/voices")


def collect_clips_by_prefix(prefix: str) -> list[Path]:
    """按数字排序收集 prefix_*.wav 文件"""
    files = [p for p in CLIPS_DIR.glob(f"{prefix}_*.wav") if p.suffix == ".wav"]
    # 提取编号排序 (前缀_N_台词.wav)
    def key(p: Path):
        m = re.match(rf"^{re.escape(prefix)}_(\d+)_", p.name)
        return int(m.group(1)) if m else 9999
    return sorted(files, key=key)


def merge_clips(files: list[Path]) -> tuple["mx.array", int, float]:
    """加载并按顺序拼接多个 wav 文件,返回 (joined_array, sample_rate, duration_s)"""
    arrays = []
    sr = None
    for f in files:
        samples, file_sr = load_audio(str(f))
        if sr is None:
            sr = file_sr
        elif sr != file_sr:
            raise ValueError(f"sample rate mismatch: {f} ({file_sr}) vs {sr}")
        arrays.append(samples)
    joined = mx.concatenate(arrays, axis=0)
    return joined, sr, joined.shape[0] / sr


def main() -> None:
    if not CLIPS_DIR.exists():
        raise SystemExit(f"clips 目录不存在: {CLIPS_DIR}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for prefix, out_name in [("mutsumi", "wakaba_mutsu_soft"), ("mortis", "wakaba_mortis")]:
        files = collect_clips_by_prefix(prefix)
        if not files:
            print(f"⚠️ 没找到 {prefix}_*.wav,跳过")
            continue
        print(f"=== {prefix}:{len(files)} 条 ===")
        joined, sr, dur = merge_clips(files)
        out_path = OUT_DIR / f"{out_name}.wav"
        write_wav(out_path, joined, sample_rate=sr)
        print(f"  拼接时长: {dur:.1f}s")
        print(f"  -> {out_path}\n")

    print("完成。")


if __name__ == "__main__":
    main()
