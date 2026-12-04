# FRND Live ad clips

A browser tool for the FRND ad team: add a FRND Live screen recording and get 30-40 second ad clips by category.

- Everything runs in the browser tab. The video is not uploaded anywhere.
- With a Claude API key (Settings), Claude picks moments that follow the FRND brand rules. Without one, moments are picked by sound only.
- Clips stay in the tab: download the ones you need before closing it.

Built from the FRND Live ad clips board on Claude. Do not edit `index.html` by hand; it is generated.

## Open models used to read the words

- Hindi / Hinglish: [Whisper-Hindi2Hinglish-Swift](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Swift) by Oriserve, Apache-2.0 (ONNX build: Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX), loaded from Hugging Face.
- Tamil, Telugu, Kannada, Malayalam: [IndicConformer](https://huggingface.co/ai4bharat) by AI4Bharat, MIT (ONNX export by OpenVoiceOS). The files under `stt/<language>/` are that export with 8-bit MatMul weights, split into parts under 100 MB.
- English: [Whisper base](https://huggingface.co/onnx-community/whisper-base) by OpenAI, MIT.
- Meaning of the words, to file a clip under a format: [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), MIT (ONNX build: Xenova/multilingual-e5-small).
- Sound types: YAMNet through MediaPipe (Apache-2.0). Video cutting: ffmpeg.wasm.
