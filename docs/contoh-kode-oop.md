# Contoh Kode OOP pada Proyek

Dokumen ini memilih potongan kode yang paling mudah dipakai untuk menjelaskan konsep OOP saat presentasi atau pembahasan source code. Setiap contoh berasal dari implementasi game; bagian yang tidak relevan dipersingkat.

## 1. Enkapsulasi: skor pemain

**Lokasi:** [Player](../src/models/player.py#L16), khususnya atribut skor dan method akses di sekitar baris 19 dan 37.

```python
class Player:
    def __init__(self, initial_lane: int = 1, base_speed: float = 300.0):
        self.__score: int = 0

    def get_score(self) -> int:
        return self.__score

    def add_score(self, amount: int) -> None:
        if amount > 0:
            self.__score += amount
```

**Mengapa cocok dijadikan contoh:** `__score` merupakan atribut internal. Pemanggil membaca skor lewat `get_score()` dan menambahnya lewat `add_score()`, yang memeriksa agar nilai yang ditambahkan positif.

Contoh enkapsulasi lain adalah deadline dan progress pada [Game](../src/core/game.py#L105). Keduanya bernama `__remaining_time` dan `__progress`, serta tersedia untuk dibaca melalui property `remaining_time` dan `progress` di sekitar baris 186 dan 190.

> Python memakai name mangling untuk nama berawalan `__`; awalan satu garis bawah seperti `_lane` adalah konvensi penanda internal/protected, bukan pembatasan akses yang ketat.

## 2. Inheritance: hierarki NPC

**Lokasi:** [NPC, Student, dan Professor](../src/models/npc.py#L13).

```python
class NPC(ABC):
    def update(self, dt: float) -> None:
        self._y += self._speed * dt

    @abstractmethod
    def interact(self, quiz_manager):
        pass


class Student(NPC):
    def __init__(self, lane: int, y: float, speed: float = 200.0):
        super().__init__(
            lane=lane,
            y=y,
            speed=speed,
            name="Teman Sekelas",
            role="Mahasiswa Informatika",
            color=(100, 180, 255),
        )
```

**Mengapa cocok dijadikan contoh:** `Student` mewarisi data dan perilaku umum dari `NPC`. Pemanggilan `super().__init__(...)` memakai constructor parent, sementara `interact()` yang abstrak menetapkan perilaku yang harus disediakan subclass. `Professor` juga mewarisi `NPC`, dan memperluas `update()` dengan animasi setelah memanggil `super().update(dt)`.

Contoh hierarki kedua terdapat pada [PowerUp, SpeedBoost, dan SlowDown](../src/models/powerup.py#L12): kedua jenis item mewarisi gerak dan data umum dari `PowerUp`.

## 3. Polimorfisme: interaksi NPC

**Lokasi pemanggilan:** [Game.check_collision()](../src/core/game.py#L841). Game menyimpan NPC sebagai daftar bertipe `NPC` dan memanggil `npc.interact(self.quiz_manager)` saat terjadi tabrakan.

Implementasi subclass:

```python
# src/models/npc.py
class Student(NPC):
    def interact(self, quiz_manager):
        self._is_active = False
        return quiz_manager.start_quiz(category="dasar")


class Professor(NPC):
    def interact(self, quiz_manager):
        self._is_active = False
        return quiz_manager.start_quiz(category="lanjutan")
```

**Mengapa cocok dijadikan contoh:** pemanggil di `Game` menggunakan nama method yang sama, tanpa memilih kategori berdasarkan class konkret. Implementasi yang dijalankan bergantung pada objeknya: `Student` memulai kuis dasar, sedangkan `Professor` memulai kuis lanjutan.

## 4. Polimorfisme tambahan: efek power-up

**Lokasi:** [PowerUp](../src/models/powerup.py#L67) dan pemanggilannya di [Game.check_collision()](../src/core/game.py#L870).

```python
class SpeedBoost(PowerUp):
    def apply_effect(self, player) -> str:
        player.activate_speed_modifier(self._boost_amount, self._duration, is_buff=True)
        return "⚡ SPEED BOOST! Kecepatan meningkat!"


class SlowDown(PowerUp):
    def apply_effect(self, player) -> str:
        player.activate_speed_modifier(self._slow_amount, self._duration, is_buff=False)
        return "🐢 SLOW DOWN! Tersandung buku, kecepatan berkurang!"
```

Game cukup memanggil `p.apply_effect(self._player)`. `SpeedBoost` dan `SlowDown` menyediakan efek berbeda melalui method yang sama.

## Urutan contoh yang disarankan

Untuk penjelasan singkat, gunakan urutan ini:

1. `Player.__score`, `get_score()`, dan `add_score()` untuk **enkapsulasi**.
2. `NPC` → `Student` / `Professor` untuk **inheritance**.
3. Pemanggilan `npc.interact(...)` di `Game` dan implementasi subclass untuk **polimorfisme**.
4. `PowerUp` → `SpeedBoost` / `SlowDown` sebagai contoh tambahan yang menggabungkan inheritance dan polimorfisme.
