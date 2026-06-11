"""用 Qwen3-ASR-1.7B + repeat-VAD 本地提取 mutsumi.wav 台词和时间戳。

使用 MeteorsLiu/mlx-audio fork,支持重复检测防幻觉。
纯本机,不要 API key,uv 直接跑。

用法:
    uv run python -m app.stt2                     # 默认 app/mutsumi.wav
    uv run python -m app.stt2 path/to/audio.wav    # 指定文件
"""

from __future__ import annotations

import sys
from pathlib import Path

from mlx_audio.stt.utils import load_model
from mlx_audio.stt.generate import generate_transcription

MODEL = "mlx-community/Qwen3-ASR-1.7B-8bit"
# silero_vad.onnx 路径(在 fork 目录下)
VAD_MODEL = Path(__file__).resolve().parent.parent / "mlx-audio-fork" / "silero_vad.onnx"


def main() -> None:
    audio_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("app/mutsumi.wav")
    if not audio_path.exists():
        sys.exit(f"audio not found: {audio_path}")

    base = audio_path.with_suffix("")
    srt_path = Path(f"{base}.srt")
    json_path = Path(f"{base}.json")

    if not VAD_MODEL.exists():
        sys.exit(f"silero_vad.onnx not found at: {VAD_MODEL}")

    print(f"model:   {MODEL}")
    print(f"audio:   {audio_path}")
    print(f"vad:     {VAD_MODEL}")

    model = load_model(MODEL)

    # --- JSON(含时间戳 segments) ---
    print("transcribing -> json ...")
    result = generate_transcription(
        model=model,
        audio=str(audio_path),
        output_path=str(base),
        format="json",
        verbose=True,
        language="ja",
        retry_on_repeat=True,
        repeat_vad_model=str(VAD_MODEL),
        repeat_vad_threshold=0.35,
        repeat_vad_min_silence_ms=700,
        repeat_vad_speech_pad_ms=450,
        repeat_vad_merge_gap=1.0,
        repeat_vad_max_depth=3,
        repeat_vad_min_duration=1.0,
        repeat_vad_min_shrink=0.15,
        repeat_vad_min_window_duration=0.2,
    )
    print(f"  language: {result.language}")
    print(f"  segments: {len(result.segments)}")

    # --- SRT ---
    print("transcribing -> srt ...")
    generate_transcription(
        model=model,
        audio=str(audio_path),
        output_path=str(base),
        format="srt",
        language="ja",
        retry_on_repeat=True,
        repeat_vad_model=str(VAD_MODEL),
        repeat_vad_threshold=0.35,
        repeat_vad_min_silence_ms=700,
        repeat_vad_speech_pad_ms=450,
        repeat_vad_merge_gap=1.0,
        repeat_vad_max_depth=3,
        repeat_vad_min_duration=1.0,
        repeat_vad_min_shrink=0.15,
        repeat_vad_min_window_duration=0.2,
    )

    print(f"\n完成:")
    print(f"  SRT:  {srt_path}")
    print(f"  JSON: {json_path}")

    # 预览前几句
    print("\n预览:")
    for seg in result.segments[:8]:
        print(f"  [{seg['start']:.1f}s - {seg['end']:.1f}s] {seg.get('text', '')}")


if __name__ == "__main__":
    main()
