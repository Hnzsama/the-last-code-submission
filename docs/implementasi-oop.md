# Implementasi OOP pada Kampus Runner

Dokumen ini menjelaskan penerapan enkapsulasi, inheritance, dan polymorphism pada kode game. Diagram class lengkap tersedia di [class-diagram.mmd](./class-diagram.mmd), sedangkan potongan source code yang dapat dijadikan contoh ada di [contoh-kode-oop.md](./contoh-kode-oop.md).

## 1. Encapsulation (Enkapsulasi)

Enkapsulasi digunakan untuk membatasi akses langsung ke data internal objek dan menyediakan cara terkontrol untuk membaca atau mengubahnya.

- **`Player`** menyimpan skor pada atribut `__score`. Skor dibaca melalui `get_score()` dan ditambah melalui `add_score()`, yang mengabaikan nilai bukan-positif. Atribut `_lane` dan `_speed` menggunakan satu garis bawah sebagai penanda bahwa keduanya merupakan detail internal/protected berdasarkan konvensi Python. Nilai kecepatan efektif dibaca melalui property `speed`.
- **`Game`** menyimpan deadline dan progress pada `__remaining_time` serta `__progress`. Keduanya dibaca melalui property `remaining_time` dan `progress`; alur permainan mengubahnya saat waktu berjalan dan progress bertambah.
- **`Question`** menyimpan data soal dalam atribut internal seperti `_question_text` dan `_correct_answer`, lalu menyediakan property untuk membacanya. `is_correct(choice)` menyembunyikan detail pemeriksaan indeks jawaban dari pemanggil.
- **`QuizManager`** mengelola bank soal, pertanyaan aktif, antrean soal AI, dan timer. Class lain meminta operasi seperti `start_quiz()`, `check_answer()`, dan `update_timer()` alih-alih mengelola siklus kuis sendiri.

> Python tidak menerapkan modifier `private` dan `protected` seperti beberapa bahasa lain. Nama `__score` memakai name mangling, sedangkan awalan `_` adalah konvensi untuk menandai atribut internal, bukan pembatasan akses yang ketat.

## 2. Inheritance (Pewarisan)

Pewarisan dipakai untuk berbagi perilaku umum dan membedakan spesialisasi objek:

- **`Student`** dan **`Professor`** mewarisi **`NPC`**, sebuah abstract base class. Keduanya menggunakan kembali atribut posisi/jalur dan perilaku `update(dt)` dari `NPC`, lalu menyediakan implementasi interaksi masing-masing.
- **`SpeedBoost`** dan **`SlowDown`** mewarisi **`PowerUp`**, abstract base class untuk item yang bergerak di koridor. Keduanya menggunakan kembali data posisi dan `update(dt)`, sementara efeknya ditentukan oleh subclass.
- **`OllamaAIService`** dan **`MockAIService`** mewarisi **`BaseAIService`**. Keduanya menyediakan antarmuka layanan AI yang sama, sehingga pengelola kuis dapat memakai implementasi yang sesuai.

Method abstrak `NPC.interact()`, `PowerUp.apply_effect()`, dan operasi pada `BaseAIService` menetapkan kontrak yang perlu dipenuhi class turunan.

## 3. Polymorphism (Polimorfisme)

Polimorfisme membuat objek dari subclass yang berbeda dapat diproses lewat antarmuka dasar yang sama, tetapi menghasilkan perilaku khusus:

- **Interaksi NPC:** `Game.check_collision()` memanggil `npc.interact(self.quiz_manager)` tanpa perlu menentukan kategori kuis di lokasi pemanggilan. `Student.interact()` memulai kuis kategori `dasar`, sedangkan `Professor.interact()` memulai kategori `lanjutan`.
- **Efek power-up:** `Game.check_collision()` memanggil `p.apply_effect(self._player)`. `SpeedBoost` memberi modifier kecepatan positif sementara; `SlowDown` memberi modifier negatif sementara.
- **Layanan AI:** `QuizManager` menggunakan `BaseAIService` sebagai tipe umum. Implementasi konkret (misalnya `OllamaAIService`) menyediakan perilaku layanan, dan `MockAIService` dapat memenuhi kontrak yang sama untuk kebutuhan demonstrasi atau pengujian.

Contoh alur pemanggilan:

```python
# Objek bisa berupa Student atau Professor
npc.interact(quiz_manager)

# Objek bisa berupa SpeedBoost atau SlowDown
powerup.apply_effect(player)
```

## Ringkasan relasi

| Class induk / pemakai | Class terkait | Peran |
|---|---|---|
| `NPC` | `Student`, `Professor` | Berbagi data dan gerak NPC; interaksi memulai kategori kuis berbeda |
| `PowerUp` | `SpeedBoost`, `SlowDown` | Berbagi data dan gerak item; efek ke pemain berbeda |
| `BaseAIService` | `OllamaAIService`, `MockAIService` | Kontrak untuk penyedia layanan AI |
| `Game` | `Player`, `NPC`, `PowerUp`, `QuizManager`, views, dan services | Mengatur loop permainan dan menghubungkan komponen |
| `QuizManager` | `Question`, `BaseAIService` | Mengelola soal, timer, dan sumber soal AI opsional |
