# 제주어 ↔ 표준어 AI 번역기 (브라우저 단독 실행)

서버·API 없이 정적 파일만으로 브라우저에서 직접 추론하는 양방향 제주어 ↔ 표준어 번역기입니다.
배포 주소(GitHub Pages): <https://1hjs1118.github.io/jeju_translator/> (끝의 `/` 포함. 요청받은 `http://` 주소는 Pages가 `https://`로 자동 전환합니다.)

## 모델 출처 · 라이선스 (필수 고지)
- **모델**: [`postcn/Jeju-Standard_Korean_Translator`](https://huggingface.co/postcn/Jeju-Standard_Korean_Translator) (PCN R&S LLM Team, 2026) — **Apache-2.0**. 아키텍처 `Qwen3ForCausalLM`, 약 88.79M 파라미터.
- `model/onnx/model_quantized.onnx` 는 위 모델을 ONNX로 내보낸 뒤 8-bit 동적 양자화한 **파생물**입니다(`convert_to_onnx.py`). 원저작자·라이선스 고지 의무가 유지됩니다.
- **학습 데이터**: AI-Hub 제주어 방언 대화 데이터셋(한국지능정보사회진흥원, NIA). 이 저장소는 데이터를 포함하지 않습니다. **상업적 서비스 배포 시 AI-Hub 이용약관을 별도로 확인**하세요.
- 런타임: [Transformers.js](https://github.com/huggingface/transformers.js) 4.4.0 (Apache-2.0), ONNX Runtime Web 1.31.1 (MIT) — `vendor/` 에 동봉(CDN 미사용). 라이선스 사본: `vendor/LICENSE.transformers.js`.
- UI 하단 표기: `Powered by postcn/Jeju-Standard_Korean_Translator (Apache-2.0) · Training Data: AI-Hub 제주어 말뭉치`

## 구성
```
index.html              앱 전체 (Pages 자동 로드 + file:// 폴더 선택 겸용)
convert_to_onnx.py      원본 모델 → Q8 ONNX 변환 + 용량 검증
requirements.txt        변환 스크립트용 파이썬 패키지
model/                  config.json, generation_config.json, tokenizer.json, tokenizer_config.json,
                        special_tokens_map.json, onnx/model_quantized.onnx
vendor/                 transformers.min.js, ort-wasm-simd-threaded.{mjs,wasm}, inline-assets.js(file:// 전용), 라이선스
tools/build_inline_vendor.py   vendor/inline-assets.js 재생성
.nojekyll               Pages에서 Jekyll 처리 비활성화
```
모든 경로는 **상대 경로**라서 `/jeju_translator/` 하위 경로에서 그대로 동작합니다.

## 실제 로딩 구조와 파일 크기 (바이트 단위 검증값)
모델이 Qwen3 디코더 전용이라 분리 그래프(encoder/decoder)가 필요하지 않습니다. KV 캐시를 입출력으로 가진 **단일 그래프 `onnx/model_quantized.onnx`** 하나만 로드합니다(`dtype: 'q8'`).

| 파일 | 바이트 | MB(10^6) | MiB |
|---|---:|---:|---:|
| model/onnx/model_quantized.onnx | 90,131,532 | 90.13 | 85.96 |
| model/tokenizer.json | 1,184,065 | 1.18 | 1.13 |
| model/tokenizer_config.json | 1,927 | | |
| model/config.json | 1,170 | | |
| model/special_tokens_map.json | 645 | | |
| model/generation_config.json | 126 | | |
| **model/ 합계** | **91,319,465** | **91.32** | **87.09** |

- 단일 파일 최대 90,131,532 B → 계획의 100MB 미만(10^8 B) 및 GitHub 일반 Git 한도(100 MiB = 104,857,600 B) 모두 충족. **Git LFS 불필요**(단, 50MB 초과 시 push 때 GitHub 경고가 나옵니다 — 오류 아님).
- 원본 FP32 그래프는 약 356MB, 원본 safetensors는 177.6MB. 가중치 공유(tied embedding)를 제거하지 않으면 양자화 결과가 100.37MB로 100MB를 넘으므로, 변환 시 `accelerate` 가 필요합니다(requirements 포함).
- `vendor/` : `ort-wasm-simd-threaded.wasm` 14,848,852 B, `inline-assets.js` 약 20.5MB(file:// 전용), `transformers.min.js` 약 0.65MB. 모두 100MB 미만.
- 계획서와 다른 점: 원본 저장소에는 `tokenizer.json`이 없고 SentencePiece `tokenizer.model`만 있어, 변환 스크립트가 `transformers`로 변환해 `tokenizer.json`을 생성합니다. `config.json` 은 원본과 `is_decoder`, `transformers_version` 두 키만 다릅니다(내보내기 도구가 추가).

## 사용법
### A) GitHub Pages
배포 후 `https://1hjs1118.github.io/jeju_translator/` 접속 → `./model/` 자동 로드(최초 약 90MB 다운로드, 이후 브라우저 캐시).

### B) 로컬 오프라인 (`file://`)
1. 저장소(ZIP)를 풀고 `index.html` 더블클릭.
2. **[📂 로컬 `model` 폴더 선택하기]** → 같은 폴더의 `model` 폴더 선택(브라우저의 읽기 권한 승인).
3. 이후 네트워크 없이 번역됩니다. `file://` 에서는 모듈·fetch·WASM 로딩이 막히므로, 런타임은 `vendor/inline-assets.js`(일반 `<script>`)를 Blob URL로 변환해 사용합니다.

## 추론 규칙(모델 카드 기준)
프롬프트 `<bos><s2d>{표준어}<sep>` / `<bos><d2s>{제주어}<sep>` (ID: bos=2, d2s=4, s2d=5, sep=7, eos=3, pad=0), `max_new_tokens=96`, 샘플링 없음(greedy), `<eos>` 이전까지 `skip_special_tokens` 디코딩 후 `trim()`. 입출력 NFC 정규화, 여러 문장은 `. ? !` 기준으로 나눠 순차 번역. 모델 카드의 beam=4 점수는 greedy 보다 약간 높을 수 있으나 계획서대로 greedy 를 사용합니다.

## 변환 (모델 재생성)
```bash
pip install -r requirements.txt
python convert_to_onnx.py                     # HF 에서 받아 ./model 생성, 용량 검증(100MB 미만이면 PASS)
python convert_to_onnx.py --source <로컬 모델 디렉터리>
```

## GitHub Pages 배포 절차 (직접 수행 필요)
```bash
cd jeju_translator          # 이 폴더가 저장소 루트
git init && git branch -M main
git add . && git commit -m "Jeju translator"
git remote add origin https://github.com/1hjs1118/jeju_translator.git
git push -u origin main
```
GitHub → 저장소 **Settings → Pages → Source: Deploy from a branch → `main` / `(root)`**. 몇 분 뒤 `https://1hjs1118.github.io/jeju_translator/` 에서 열립니다. Git LFS 설정은 필요 없습니다.

## 알려진 한계
- 일상 구어체 대화로 학습되어 법률·뉴스·기술 문서 등 문어체는 품질이 떨어집니다.
- Q8 양자화로 FP32 결과와 일부 문장이 다를 수 있습니다.
- Pages 는 COOP/COEP 헤더를 줄 수 없어 WASM 단일 스레드로 동작합니다(짧은 문장 약 0.3~1.5초, 테스트 환경 기준).
