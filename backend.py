"""
🎙️ Voice Clone — сервер для клонирования голоса и озвучки на разных языках
Основан на XTTS v2 (Coqui TTS) + FastAPI
"""

import os
import sys
import uuid
import json
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# --- Конфигурация ---
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
OUTPUT_DIR = BASE_DIR / "output"
SAMPLE_PATH = BASE_DIR / "voice_sample.wav"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# --- Переменные для TTS (инициализируем после старта) ---
tts_engine = None
MODEL_LOADED = False

app = FastAPI(title="Voice Clone")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем статику (чтобы отдавать index.html)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# --- Поддерживаемые языки XTTS v2 ---
LANGUAGES = {
    "ru": "Русский",
    "en": "English",
    "de": "Deutsch",
    "fr": "Français",
    "es": "Español",
    "it": "Italiano",
    "pt": "Português",
    "pl": "Polski",
    "nl": "Nederlands",
    "tr": "Türkçe",
    "ja": "日本語",
    "ko": "한국어",
    "zh": "中文",
    "ar": "العربية",
    "cs": "Čeština",
    "hu": "Magyar",
    "hi": "हिन्दी",
}

# ============================
# ЗАГРУЗКА МОДЕЛИ (ленивая)
# ============================
def load_model():
    global tts_engine, MODEL_LOADED
    if MODEL_LOADED:
        return True
    try:
        # Принимаем лицензию Coqui (некоммерческое использование)
        os.environ["COQUI_TOS_AGREED"] = "1"

        # Кэш моделей на D: (не забивает C:)
        cache_dir = (BASE_DIR / "hf_cache").as_posix()
        hub_dir = (BASE_DIR / "hf_cache" / "hub").as_posix()
        os.environ["HF_HOME"] = cache_dir
        os.environ["TRANSFORMERS_CACHE"] = hub_dir

        # Фикс PyTorch 2.6+: torch.load() теперь weights_only=True по умолчанию,
        # что ломает загрузку старых моделей TTS. Отключаем для совместимости.
        import torch
        original_load = torch.load
        def _patched_load(f, *args, **kwargs):
            kwargs.setdefault("weights_only", False)
            return original_load(f, *args, **kwargs)
        torch.load = _patched_load

        from TTS.api import TTS
        print("[TTS] Loading XTTS v2... This may take 30-60 seconds...")
        tts_engine = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
        MODEL_LOADED = True
        print("[OK] Model loaded!")
        return True
    except Exception as e:
        print(f"[FAIL] Model load error: {e}")
        return False


# ============================
# API ЭНДПОИНТЫ
# ============================

@app.get("/api/status")
def get_status():
    """Проверка статуса и списка языков"""
    has_sample = SAMPLE_PATH.exists()
    return {
        "model_loaded": MODEL_LOADED,
        "has_voice_sample": has_sample,
        "languages": LANGUAGES,
    }


@app.post("/api/upload-sample")
async def upload_sample(file: UploadFile = File(...)):
    """Загрузка образца голоса (WAV/MP3, 30-60 сек)"""
    if not file.filename.lower().endswith((".wav", ".mp3", ".m4a", ".ogg", ".webm", ".mp4")):
        raise HTTPException(400, "Поддерживаются только: WAV, MP3, M4A, OGG, WebM, MP4")

    contents = await file.read()
    if len(contents) < 1024:  # меньше 1KB — слишком маленький файл
        raise HTTPException(400, "Файл слишком маленький. Запишите минимум 10-30 секунд голоса.")

    # Сохраняем временный файл как есть
    temp_path = BASE_DIR / "_temp_upload"
    with open(temp_path, "wb") as f:
        f.write(contents)

    try:
        # Конвертируем в WAV через librosa (поддерживает почти все форматы)
        import librosa
        import soundfile as sf
        audio, sr = librosa.load(str(temp_path), sr=22050, mono=True)
        sf.write(str(SAMPLE_PATH), audio, sr)
        print(f"[UPLOAD] Converted to WAV: {len(contents)} bytes -> {os.path.getsize(SAMPLE_PATH)} bytes")
        return {"status": "ok", "message": "Образец голоса загружен!", "size_kb": round(len(contents) / 1024)}
    except Exception as e:
        # Если конвертация не удалась, пробуем скопировать как есть
        print(f"[UPLOAD] Convert failed ({e}), saving raw...")
        with open(SAMPLE_PATH, "wb") as f:
            f.write(contents)
        return {"status": "ok", "message": "Образец голоса загружен (без конвертации)", "size_kb": round(len(contents) / 1024)}
    finally:
        if temp_path.exists():
            temp_path.unlink()


@app.post("/api/generate")
async def generate_voice(
    text: str = Form(...),
    language: str = Form("ru"),
):
    """Генерация речи клонированным голосом на выбранном языке"""
    if not text.strip():
        raise HTTPException(400, "Текст не может быть пустым")
    if not SAMPLE_PATH.exists():
        raise HTTPException(400, "Сначала загрузите образец голоса")
    if language not in LANGUAGES:
        raise HTTPException(400, f"Язык не поддерживается. Доступны: {', '.join(LANGUAGES.keys())}")

    # Грузим модель если ещё не загружена
    if not MODEL_LOADED:
        ok = load_model()
        if not ok:
            raise HTTPException(500, "Не удалось загрузить модель TTS. Проверьте установку.")

    # Генерируем
    output_filename = f"voice_{uuid.uuid4().hex[:8]}.wav"
    output_path = OUTPUT_DIR / output_filename

    try:
        print(f"[GEN] Generating: '{text[:50]}' in {language}...")
        tts_engine.tts_to_file(
            text=text,
            file_path=str(output_path),
            speaker_wav=str(SAMPLE_PATH),
            language=language,
        )
        print(f"[OK] Done: {output_filename}")
        return {
            "status": "ok",
            "file": f"/audio/{output_filename}",
            "message": "✅ Аудио сгенерировано!",
        }
    except Exception as e:
        raise HTTPException(500, f"Ошибка генерации: {str(e)}")


# Отдаём index.html как главную страницу
@app.get("/")
def serve_index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>Главная страница не найдена</h1>", status_code=404)
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


# Раздаём сгенерированные файлы (через отдельный маршрут, не через статику)
@app.get("/audio/{filename}")
def serve_audio(filename: str):
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(404, "Файл не найден")
    return FileResponse(str(file_path), media_type="audio/wav")


# ============================
# ЗАПУСК
# ============================
if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    print("=" * 46)
    print("  Voice Clone - Server is running")
    print("  http://localhost:8000")
    print("  [1] Upload voice sample (30-60 sec)")
    print("  [2] Select language")
    print("  [3] Enter text -> Get voiceover")
    print("=" * 46)
    uvicorn.run(app, host="0.0.0.0", port=8000)
