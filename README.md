# 🎮 Realm of PBO - Pygame & AI Service (MVC Architecture)

Proyek game 2D interaktif berbasis **Pygame** yang dirancang dengan arsitektur **Pemrograman Berorientasi Objek (PBO / OOP)** modern dan terstruktur (**MVC + State Pattern + Service Layer**), serta terintegrasi langsung dengan Local LLM (**Ollama** menggunakan model `qwen3:4b`).

---

## 🌟 Fitur Utama & Konsep PBO (OOP)

Arsitektur proyek ini dirancang agar bersih, modular, dan mudah dikembangkan:

```
┌─────────────────────────────────────────────────────────────┐
│                       GameEngine                            │
│  (Manages Pygame Loop, Display, StateMachine & Services)   │
└──────────────────────────────┬──────────────────────────────┘
                               │
       ┌───────────────────────┴───────────────────────┐
       ▼                                               ▼
┌──────────────┐                               ┌──────────────┐
│  Controller  │ ◄─────── Input & Events ────  │     User     │
│ (PlayState,  │                               └──────────────┘
│  InputCtrl)  │ ────── Updates ──────┐
└──────┬───────┘                      │
       │                              ▼
       │                     ┌─────────────────┐
       │                     │     Models      │
       │                     │ (World, Player, │
       │                     │      NPC)       │
       │                     └────────┬────────┘
       │                              │ State Data
       ▼                              ▼
┌──────────────┐             ┌─────────────────┐
│  AIService   │             │      Views      │
│ (Ollama qwen3│             │ (GameView, HUD, │
│  Background) │             │  DialogueView)  │
└──────────────┘             └─────────────────┘
```

### 1. **Penerapan 4 Pilar PBO / OOP**
- **Abstraksi (Abstraction)**:
  - `Entity` (`src/models/entity.py`): Menggunakan `abc.ABC` dan `@abstractmethod` sebagai basis semua objek fisik dalam game.
  - `BaseAIService` (`src/services/ai_service.py`): Interface standar untuk integrasi model kecerdasan buatan.
  - `State` (`src/core/state_machine.py`): Kontrak abstract untuk setiap status game (Menu, Playing, dll.).
- **Enkapsulasi (Encapsulation)**:
  - Setiap class membungkus data internalnya (`_position`, `_health`, `_speed`, `_is_loading`) dan mengeksposnya secara aman melalui `@property` dan setter dengan validasi.
- **Pewarisan (Inheritance)**:
  - `Player` dan `NPC` mewarisi class `Entity`.
  - `OllamaAIService` dan `MockAIService` mewarisi `BaseAIService`.
  - `PlayState` dan `MenuState` mewarisi `State`.
- **Polimorfisme (Polymorphism)**:
  - Method `update(dt)` dan `render(screen)` dieksekusi secara polimorfik oleh `StateMachine` dan `World` tanpa perlu mengetahui tipe spesifik objek secara rigid.

### 2. **Integrasi AI Non-Blocking (Smooth 60 FPS)**
- Terhubung ke **Ollama** di `http://localhost:11434` dengan model `qwen3:4b`.
- Menggunakan worker thread di latar belakang (`threading.Thread`), sehingga pemanggilan LLM **tidak membuat game freeze / lag**.
- Setiap NPC memiliki kepribadian & *system prompt* tersendiri (misal: *Eldrin the Sage* vs *Lyra the Rogue*).
- Pemain dapat berdialog dengan NPC menggunakan preset dialog `[1]`, `[2]`, `[3]` ataupun mengetik pertanyaan bebas `[T]`.

---

## 📁 Struktur Direktori

```
pbo_game/
├── .env                  # Konfigurasi lokal (URL Ollama, model, resolusi, FPS)
├── .env.example          # Template konfigurasi environment
├── .gitignore            # File & folder yang diabaikan Git
├── requirements.txt      # Dependensi Python (pygame, requests, python-dotenv)
├── README.md             # Dokumentasi proyek
├── main.py               # Entry point game
└── src/
    ├── config.py         # Pengaturan global & warna tema
    ├── core/             # Loop utama & State Machine
    │   ├── engine.py     # GameEngine (Orchestrator aplikasi)
    │   └── state_machine.py # State & StateMachine (State Pattern)
    ├── models/           # Logika Bisnis & Data (OOP Entity)
    │   ├── entity.py     # Abstract Base Entity
    │   ├── player.py     # Player character
    │   ├── npc.py        # NPC dengan AI Persona
    │   └── world.py      # GameWorld & kumpulan Entity
    ├── views/            # Komponen Tampilan (Rendering)
    │   ├── game_view.py  # Render grid & sprite entitas
    │   ├── hud_view.py   # Render bar status, HP, FPS, status AI
    │   └── dialogue_view.py # Render kotak dialog interaktif
    ├── controllers/      # Penanganan Input & Logika State
    │   ├── input_controller.py # Menerjemahkan input keyboard
    │   └── states/
    │       ├── menu_state.py   # Tampilan Menu Utama
    │       └── play_state.py   # State Gameplay aktif
    └── services/         # Integrasi Eksternal
        └── ai_service.py # OllamaAIService & BaseAIService (Threaded)
```

---

## 🚀 Panduan Memulai

### 1. Prasyarat
- Python 3.10+ (Direkomendasikan Python 3.12)
- [Ollama](https://ollama.com/) (Opsional tapi direkomendasikan untuk fitur AI interaktif)

### 2. Setup Virtual Environment & Dependensi

Menggunakan `uv` (sangat cepat):
```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

Atau menggunakan standar `venv`:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Konfigurasi Environment (`.env`)
Salin file `.env.example` ke `.env`:
```bash
cp .env.example .env
```
Isi konfigurasi default:
```ini
GAME_TITLE=Realm of PBO - Pygame & AI
SCREEN_WIDTH=1024
SCREEN_HEIGHT=720
FPS=60

# AI Configuration (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b
AI_TIMEOUT_SECONDS=15
AI_ENABLED=true
```

### 4. Menjalankan Ollama AI (Lokal)
Pastikan server Ollama sudah aktif dan model `qwen3:4b` telah diunduh:
```bash
# Menjalankan model di terminal terpisah
ollama run qwen3:4b
```
*(Catatan: Jika Ollama belum dijalankan, game tetap dapat berjalan secara normal dan akan menampilkan indikator offline tanpa merusak jalannya permainan).*

### 5. Menjalankan Game
```bash
python main.py
```

---

## 🎮 Kontrol Game

| Tombol | Fungsi |
|---|---|
| **W, A, S, D** / **Panah** | Menggerakkan Karakter (Hero) |
| **E** | Membuka Dialog saat berada dekat NPC / Menutup Dialog |
| **1, 2, 3** | Memilih pertanyaan preset ke NPC (Menembak prompt ke Ollama) |
| **T** | Mode Mengetik Pertanyaan Bebas ke AI |
| **ENTER** | Mengirimkan pertanyaan yang diketik ke AI |
| **ESC** | Menutup kotak dialog / Keluar dari game |
