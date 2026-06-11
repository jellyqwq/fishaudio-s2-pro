"""按 mutsumi_mortis.ass 字幕切分 app/mutsumi.wav,输出 角色名_台词.wav。

用法:
    uv run python -m app.slice_by_ass
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from mlx_speech.audio.io import load_audio, write_wav
import mlx.core as mx

ASS_PATH = Path("mutsumi_mortis.ass")
AUDIO_PATH = Path("app/mutsumi.wav")
OUT_DIR = Path("app/clips")


def parse_ass_timestamp(ts: str) -> float:
    """'H:MM:SS.cs' -> 秒"""  # Aegisub 用 centiseconds
    parts = ts.split(":")
    h = int(parts[0])
    m = int(parts[1])
    s_raw = parts[2]
    if "." in s_raw:
        s, cs = s_raw.split(".")
        return h * 3600 + m * 60 + int(s) + int(cs.ljust(2, "0")) / 100
    return h * 3600 + m * 60 + int(s_raw)


def safe_filename(name: str, text: str, max_len: int = 60) -> str:
    """生成安全的文件名: 角色名_台词.wav"""
    # 清理文本:去换行、去多余空格
    text = text.strip().replace("\n", "").replace("\r", "")
    # 截断过长文本
    if len(text) > max_len:
        text = text[:max_len]
    # 移除不能做文件名的字符,保留中日文、字母、数字、标点
    safe = re.sub(r'[\\/:*?"<>|]', "", f"{name}_{text}")
    return f"{safe}.wav"


def main() -> None:
    if not ASS_PATH.exists():
        raise SystemExit(f"字幕文件不存在: {ASS_PATH}")
    if not AUDIO_PATH.exists():
        raise SystemExit(f"音频文件不存在: {AUDIO_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 解析 ASS
    dialogues: list[tuple[float, float, str, str]] = []  # (start_s, end_s, name, text)
    in_events = False
    for line in ASS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("[Events]"):
            in_events = True
            continue
        if in_events and line.startswith("Dialogue:"):
            # Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
            parts = line.split(",", 9)
            if len(parts) < 10:
                continue
            start_s = parse_ass_timestamp(parts[1].strip())
            end_s = parse_ass_timestamp(parts[2].strip())
            name = parts[4].strip()
            text = parts[9].strip()
            if text:
                dialogues.append((start_s, end_s, name, text))

    print(f"解析到 {len(dialogues)} 条字幕")

    # 加载音频
    print(f"加载音频: {AUDIO_PATH}")
    samples, sr = load_audio(str(AUDIO_PATH))
    print(f"采样率={sr}, 时长={samples.shape[0]/sr:.1f}s")

    # 逐条切分
    skipped = 0
    name_counts: dict[str, int] = {}
    for start_s, end_s, name, text in dialogues:
        start_sample = int(start_s * sr)
        end_sample = int(end_s * sr)
        if start_sample >= samples.shape[0] or end_sample > samples.shape[0]:
            skipped += 1
            continue

        seg = samples[start_sample:end_sample]
        if seg.shape[0] == 0:
            skipped += 1
            continue

        # 同角色多条台词时加编号避免重名
        name_counts[name] = name_counts.get(name, 0) + 1
        idx = name_counts[name]
        fname = safe_filename(name, text)
        if idx > 1:
            fname = safe_filename(f"{name}_{idx}", text)

        out_path = OUT_DIR / fname
        write_wav(out_path, seg, sample_rate=sr)

    print(f"导出完成: {sum(name_counts.values())} 个文件 -> {OUT_DIR}")
    print(f"跳过: {skipped} 条 (超出音频范围)")
    print(f"\n角色统计:")
    for name, count in sorted(name_counts.items(), key=lambda x: -x[1]):
        print(f"  {name}: {count} 条")


if __name__ == "__main__":
    main()
