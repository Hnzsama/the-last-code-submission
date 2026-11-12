# 🏃 Kampus Runner: Deadline Tugas Dosen (2D Forward Perspective Runner)

Game edukasi berbasis **2D Forward Perspective Runner** yang dikembangkan menggunakan **Python** dan **Pygame** dengan menerapkan konsep murni **Object-Oriented Programming (OOP / PBO)** serta integrasi **Ollama AI (qwen3:4b)** sebagai generator soal dan evaluator kuis Informatika secara *real-time*.

---

## 📖 Latar Belakang Cerita Game
Seorang mahasiswa Informatika sedang berlari kencang melewati koridor kampus menuju **Ruang Dosen** untuk mengumpulkan tugas sebelum batas waktu (*deadline timer*) berakhir. 

Di sepanjang lorong koridor terdapat:
- **Speed Boost (⚡)**: Meningkatkan kecepatan lari sementara.
- **Slow Down (🐢)**: Mengurangi kecepatan lari sementara.
- **Mahasiswa**: Menabrak mahasiswa akan memicu kuis kategori **Dasar** (Algoritma, Teori OOP, Struktur Data).
- **Dosen (Prof. Budi)**: Menabrak dosen akan memicu kuis kategori **Lanjutan / Literally Ngoding** (Code Tracing, OOP Overriding, SQL, Logika Kode).

Pemain harus menjawab pertanyaan dengan benar agar dapat melanjutkan lari. Jika jawaban salah atau waktu kuis habis, permainan berakhir (*Game Over*). Permainan dimenangkan (*WIN*) jika pemain berhasil mencapai Ruang Dosen (Progress 100%) sebelum deadline berakhir.

---

## 🏛️ Penerapan Konsep PBO (Sesuai Diagram & Spesifikasi)

### 1. **Encapsulation (Enkapsulasi)**
Mengatur hak akses atribut dan metode menggunakan *private* (`__`), *protected* (`_`), dan *public*:
- `Player`:
  - `-int __score` (*private*, dibaca lewat `get_score()`, ditambah via `add_score()`)
  - `#int _lane` (*protected*, jalur lari 0=Kiri, 1=Tengah, 2=Kanan)
  - `#float _speed` (*protected*, diubah via `set_speed()`)
- `Game`:
  - `-float __remaining_time` (*private*, deadline countdown)
  - `-float __progress` (*private*, persentase jarak 0 - 100%)

### 2. **Inheritance (Pewarisan)**
Menerapkan hierarki class parent-child yang rapi:
- `NPC` (Parent) ➡️ `Student` dan `Professor`
  - Mewarisi `_lane`, `_y`, `_speed`, `update(dt)`, dan `interact(quiz_manager)`.
- `PowerUp` (Parent) ➡️ `SpeedBoost` dan `SlowDown`
  - Mewarisi `_lane`, `_y`, `_speed`, `update(dt)`, dan `apply_effect(player)`.

### 3. **Polymorphism (Polimorfisme)**
Mengimplementasikan method dengan nama sama namun perilaku berbeda pada class turunan (*Method Overriding*):
- `interact(quiz_manager)` pada `NPC`:
  - `Student`: Memulai kuis kategori **Dasar**.
  - `Professor`: Memulai kuis kategori **Lanjutan**.
- `apply_effect(player)` pada `PowerUp`:
  - `SpeedBoost`: Menambah kecepatan pemain (`+180 px/s`).
  - `SlowDown`: Mengurangi kecepatan pemain (`-140 px/s`).

### 4. **AI Integration (Ollama qwen3:4b)**
- Terhubung ke `http://localhost:11434/api/chat` dengan model `qwen3:4b`.
- Menggunakan parameter performa tinggi ultra-cepat:
  ```json
  {
    "model": "qwen3:4b",
    "think": false,
    "stream": false,
    "format": "json"
  }
  ```
- Mendukung 3 jenis soal Informatika:
  1. **Pilihan Ganda**: Soal konsep dengan 4 pilihan.
  2. **Pemahaman**: Pertanyaan konseptual analisis logika.
  3. **Literally Ngoding**: Potongan kode Python langsung pada kotak terminal syntax untuk ditebak output atau dilengkapi.
- **Background Pre-fetching**: Soal di-*prefetch* secara asinkron di latar belakang saat pemain sedang berlari, sehingga saat menabrak NPC, soal muncul secara **0-ms INSTAN** tanpa jeda loading!
- **Offline Fallback**: Menyediakan bank soal bawaan jika server Ollama offline.

---

## 📁 Struktur File & Arsitektur Direktori

```
pbo_game/
├── .env                  # Konfigurasi lokal (URL Ollama, Model, Window Size, FPS)
├── .env.example          # Template konfigurasi environment
├── .gitignore            # File & cache yang diabaikan Git
├── requirements.txt      # pygame>=2.6.0, requests>=2.31.0, python-dotenv>=1.0.0
├── README.md             # Dokumentasi lengkap proyek
├── main.py               # Entry point permainan
└── src/
    ├── config.py         # Pengaturan global & konstanta tema
    ├── core/
    │   ├── game.py       # Class Game (Orchestrator utama sesuai UML Diagram)
    │   └── game_state.py # Enum GameState (MENU, PLAYING, QUIZ, PAUSE, HOW_TO_PLAY, WIN, GAME_OVER)
    ├── models/
    │   ├── player.py     # Class Player (Mahasiswa)
    │   ├── npc.py        # Class NPC, Student, Professor (Hierarki NPC)
    │   ├── powerup.py    # Class PowerUp, SpeedBoost, SlowDown (Hierarki PowerUp)
    │   └── quiz.py       # Class Question & QuizManager
    ├── views/
    │   ├── corridor_view.py # Render lorong perspektif 3 jalur & pintu ruang dosen
    │   ├── quiz_view.py     # Render modal kuis interaktif & terminal kode
    │   └── hud_view.py      # Render status deadline, skor, progress bar, speed buff
    └── services/
        └── ai_service.py    # Integrasi Ollama (qwen3:4b) via /api/chat format JSON
```

---

## 🚀 Panduan Instalasi & Menjalankan

### 1. Aktivasi Environment
```bash
source .venv/bin/activate
# atau jika install ulang dependensi:
pip install -r requirements.txt
```

### 2. Jalankan Ollama (Model `qwen3:4b`)
Di terminal terpisah:
```bash
ollama run qwen3:4b
```

### 3. Mulai Game
```bash
python main.py
```

---

## 🎮 Kontrol Permainan

| Tombol | Fungsi |
|---|---|
| **A** atau **◀ Panah Kiri** | Pindah ke jalur kiri |
| **D** atau **▶ Panah Kanan** | Pindah ke jalur kanan |
| **1, 2, 3, 4** | Memilih jawaban kuis saat menghadapi NPC |
| **P** | Pause / Lanjutkan permainan |
| **H** | Membuka panduan "How to Play" (di Menu) |
| **SPACE / ENTER** | Memulai permainan dari Menu |
| **R** | Main lagi (setelah Game Over atau Menang) |
| **ESC** | Keluar permainan |
