curl -X POST http://127.0.0.1:8000/clone \
  -F "text=[普通话]生活就像海洋，只有意志坚强的人，才能到达彼岸。" \
  -F "voice=wakaba_mutsu_soft" \
  --output soft.wav
