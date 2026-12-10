# Feature Roadmap

Urutan implementasi dari paling mudah ke paling sulit:

- [x] **1. Fix bug tombol Main Menu hilang saat buka opsi** _(fitur #11)_
  - Target: `src/views/menu_view.py`, `src/core/game.py`
  - Tombol `New Game`, `Continue`, `Settings`, `About` tetap tampil dan bisa diklik saat membuka sub-menu (`LEVEL_SELECT`, `SETTINGS`, `ABOUT`).
- [x] **2. Perjelas font Main Menu** _(fitur #12)_
  - Target: `src/views/menu_view.py`
- [x] **3. Perbagus color palette end-scene menang & kalah** _(fitur #4)_
  - Target: `src/palette.py`, `src/core/game.py`
- [x] **4. UI soal sesuaikan dengan vibe color palette** _(fitur #8)_
  - Target: `src/views/quiz_view.py`, `src/palette.py`
- [x] **5. Memilih option memakai cursor mouse** _(fitur #3)_
  - Target: `src/views/menu_view.py`, `src/views/quiz_view.py`, `src/core/game.py`
- [x] **6. Design menu level seperti window putih (`menu.exe`)** _(fitur #2)_
  - Target: `src/views/menu_view.py`
- [x] **7. Fitur lanjutkan ke level berikutnya** _(fitur #5)_
  - Target: `src/core/game.py`, `src/services/save_manager.py`
- [x] **8. Smooth-kan animasi floor & wall (tidak nge-blink) tolong tampilannya kedua asset tersebut di buat terlihat 3d agar tidak flat** _(fitur #10)_
  - Target: `src/views/corridor_view.py`
- [x] **9. Tambah setting Fullscreen, Volume, dan Resolusi (tidak burik)** _(fitur #1)_
  - Target: `src/config.py`, `src/core/game.py`, `src/services/save_manager.py`, `src/views/menu_view.py`
- [x] **10. Setting bisa diubah pakai keybind arrow & scroll mouse** _(fitur #9)_
  - Target: `src/views/menu_view.py`, `src/core/game.py`
- [x] **11. Ubah tampilan ruang kelas (finish line) jadi lebih realistic** _(fitur #6)_
  - Target: `assets/finish1.png`, `assets/finish2.png`, `src/views/corridor_view.py`
- [x] **12. Menambahkan asset mahasiswa** _(fitur #7)_
  - Target: `assets/sprites/`, `src/models/npc.py`, `src/views/corridor_view.py`
