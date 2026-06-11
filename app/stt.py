"""用 Qwen3-ASR 提取 app/mutsumi.wav 的台词和时间戳(纯本机)。

基于 mlx-audio + mlx-community/Qwen3-ASR-0.6B-4bit,不调任何云 API。
输出带时间戳的 .srt 和 .json。

用法:
    uv run python -m app.stt                  # 默认转 app/mutsumi.wav
    uv run python -m app.stt path/to/x.wav     # 转指定文件
"""

from __future__ import annotations

import sys
from pathlib import Path

from mlx_audio.stt.utils import load_model
from mlx_audio.stt.generate import generate_transcription

MODEL = "mlx-community/Qwen3-ASR-0.6B-4bit"


def main() -> None:
    audio_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("app/mutsumi.wav")
    if not audio_path.exists():
        sys.exit(f"audio not found: {audio_path}")
    if not audio_path.suffix.lower() in (".wav", ".mp3", ".m4a", ".flac", ".ogg"):
        sys.exit(f"unsupported format: {audio_path.suffix}")

    base = audio_path.with_suffix("")  # 去掉 .wav
    srt_path = Path(f"{base}.srt")
    json_path = Path(f"{base}.json")

    print(f"model: {MODEL}")
    print(f"audio: {audio_path}")

    model = load_model(MODEL)

    # --- JSON ---
    print("transcribing -> json ...")
    result = generate_transcription(
        model=model,
        audio=str(audio_path),
        output_path=str(base),
        format="json",
        verbose=True,
    )
    print(f"  language: {result.language}")
    print(f"  segments: {len(result.segments)}")
    for seg in result.segments[:5]:
        print(f"  [{seg['start']:.1f}s - {seg['end']:.1f}s] {seg.get('text', '')}")

    # --- SRT ---
    print("transcribing -> srt ...")
    generate_transcription(
        model=model,
        audio=str(audio_path),
        output_path=str(base),
        format="srt",
        verbose=False,
    )

    print(f"\n完成:")
    print(f"  SRT:  {srt_path}")
    print(f"  JSON: {json_path}")


if __name__ == "__main__":
    main()
