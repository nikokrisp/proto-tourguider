# Tourguider

Tourguider adalah prototipe sistem rekomendasi destinasi wisata berbasis **Case-Based Reasoning (CBR)**. Sistem menggunakan catatan kunjungan wisata terdahulu untuk membantu memilih satu destinasi berdasarkan wilayah, tipe rombongan, dan minat perjalanan. Setiap hasil menyertakan alasan, jumlah pengulas yang mendukung, contoh kasus, skor, tautan peta, dan informasi akses yang tersedia.

Proyek ini dibuat sebagai implementasi dan bahan evaluasi akademik untuk mata kuliah Sistem Berbasis Pengetahuan. README ini menjelaskan tujuan sistem, sumber dan pengolahan data, cara kerja CBR, fitur Revise & Retain, instalasi, API, pengujian, batasan, dan cara mendemonstrasikan aplikasi.

## Daftar isi

- [Tujuan dan ruang lingkup](#tujuan-dan-ruang-lingkup)
- [Fitur aplikasi](#fitur-aplikasi)
- [Cara kerja CBR](#cara-kerja-cbr)
- [Data dan basis kasus](#data-dan-basis-kasus)
- [Revise dan Retain](#revise-dan-retain)
- [Menjalankan aplikasi](#menjalankan-aplikasi)
- [API lokal](#api-lokal)
- [Struktur proyek](#struktur-proyek)
- [Pengujian dan evaluasi](#pengujian-dan-evaluasi)
- [Demo yang disarankan](#demo-yang-disarankan)
- [Keterbatasan dan pertimbangan penggunaan](#keterbatasan-dan-pertimbangan-penggunaan)
- [Dokumentasi terkait](#dokumentasi-terkait)

## Tujuan dan ruang lingkup

### Tujuan

Tourguider menunjukkan bagaimana sistem berbasis pengetahuan dapat menggunakan pengalaman terdahulu untuk menyusun rekomendasi yang dapat ditelusuri. Pengguna memilih tiga hal:

1. **Wilayah**: Bali, Yogyakarta, atau Malang.
2. **Tipe rombongan**: Bisnis, Pasangan, Keluarga, Teman, atau Sendiri.
3. **Minat**: semua jenis wisata, alam, air terjun, budaya dan sejarah, rekreasi, atau gunung dan vulkanologi.

Sistem menyaring katalog sesuai wilayah dan minat, memeriksa dukungan kasus dari tipe rombongan yang sama, lalu memberi peringkat pada kandidat yang memenuhi ambang pengulas. Jika tidak ada kandidat yang cukup didukung, aplikasi menjelaskan keterbatasannya dan dapat menawarkan perubahan pilihan.

### Ruang lingkup

Prototipe ini berfokus pada rekomendasi berdasarkan rating kunjungan historis. Sistem tidak menggunakan profil identitas, lokasi langsung, cuaca, harga, ketersediaan transportasi, preferensi yang dipelajari dari akun, maupun kondisi operasional destinasi secara waktu nyata. Durasi, aksesibilitas, anggaran, dan kebutuhan khusus belum menjadi atribut pencarian aktif.

Hasilnya adalah dukungan keputusan awal, bukan penilaian keselamatan atau jaminan bahwa suatu tempat cocok untuk setiap pengguna. Informasi peta dan akses membantu pengguna melakukan pemeriksaan lanjutan.

## Fitur aplikasi

- Konsultasi bertahap dengan tiga pertanyaan utama dan ketersediaan pilihan yang mengikuti dukungan data.
- Rekomendasi satu destinasi dengan penjelasan pilihan, skor, jumlah pengulas, dan contoh kasus terdahulu.
- Katalog tempat aktif dengan pencarian nama, filter wilayah dan kategori, rating historis, serta jumlah pengulas per tipe rombongan.
- Halaman evaluasi untuk melihat sebaran data, proses pembersihan, konfigurasi, coverage, dan metrik prediksi.
- Halaman **Alur CBR** yang menjelaskan Retrieve, Similarity, Reuse, Revise, dan Retain.
- Halaman **Riwayat** yang menyimpan konsultasi yang menghasilkan rekomendasi dan menyediakan form feedback pascakunjungan.
- Kartu dampak feedback yang membandingkan skor, jumlah pengulas, dan peringkat sebelum serta sesudah feedback.
- Catatan Revise dari pengguna sebelumnya untuk destinasi dan tipe rombongan yang sama.

## Cara kerja CBR

Siklus CBR secara umum terdiri dari Retrieve, Reuse, Revise, dan Retain. Di Tourguider, Similarity menjelaskan bagaimana kedekatan kasus ditentukan di dalam proses Retrieve.

### 1. Retrieve: menyaring kandidat

Wilayah dan minat menyaring katalog destinasi. Pilihan **Alam** juga mencakup tempat dengan kategori air terjun. Pilihan yang tidak memiliki kandidat dengan dukungan cukup dapat dinonaktifkan pada konsultasi.

### 2. Similarity: menentukan kasus serupa

Data historis tidak menyimpan preferensi sebelum perjalanan. Karena itu, atribut yang dapat dibandingkan secara langsung adalah tipe rombongan:

- Tipe rombongan sama mendapat kemiripan **1**.
- Tipe rombongan berbeda mendapat kemiripan **0**.

Sistem tidak mengasumsikan, misalnya, bahwa keluarga lebih mirip dengan pasangan daripada perjalanan solo; dataset tidak menyediakan dasar untuk menetapkan bobot semacam itu.

### 3. Reuse: menghitung skor kandidat

Satu pengulas dapat memiliki beberapa kunjungan ke tempat yang sama. Rating kunjungan orang tersebut dirata-ratakan lebih dulu sehingga setiap pengulas hanya menyumbang satu suara pada satu kelompok tempat dan tipe rombongan. Skor kandidat menggunakan rumus:

```text
skor = (n × rata-rata rating rombongan serupa + k × rata-rata historis tempat) / (n + k)
```

`n` adalah jumlah pengulas unik pada kelompok tempat dan tipe rombongan yang sama. `k` adalah bobot penyeimbang prior historis. Prior historis merata-ratakan rating per pengulas lintas tipe rombongan. Kandidat diurutkan menurut skor tertinggi, lalu jumlah pengulas serupa terbanyak, kemudian ID destinasi terkecil sebagai pemutus seri.

Konfigurasi ambang bergantung pada basis kasus yang sedang berjalan:

| Basis yang aktif | Ambang minimum | Bobot prior (`k`) | Catatan |
|---|---:|---:|---|
| Ringkasan agregat `artifacts/cbr.json` | 10 pengulas | 10 | Basis ini disertakan agar aplikasi dapat langsung berjalan dari clone repo. |
| Kasus individual v4 `artifacts/cbr-cases-v4.json` | Nilai pada artefak (saat ini 5) | Nilai pada artefak (saat ini 10) | Artefak lokal dibangun dari dataset sumber dan tidak disertakan di Git. |

Status basis aktif ditampilkan oleh `GET /api/health`. Pada checkout saat ini, artefak v4 tidak disertakan, jadi aplikasi memakai ringkasan agregat.

### 4. Revise: menggunakan pengalaman setelah kunjungan

Pengguna dapat memberi rating keseluruhan dan menilai tiga aspek: akses, kecocokan dengan rombongan, dan kesesuaian dengan harapan. Aspek dengan nilai 1 atau 2 menjadi sinyal Revise. Ringkasan aspek rendah dan catatan opsional ditampilkan kepada pengguna berikutnya yang memilih destinasi serta tipe rombongan yang sama.

### 5. Retain: menyimpan kasus baru

Feedback yang valid disimpan bersama konsultasi di SQLite lokal. Setiap feedback dihitung sebagai satu pengulas baru pada kelompok tempat dan tipe rombongan yang sama, lalu ikut memengaruhi skor dan peringkat konsultasi berikutnya. Rata-rata historis Mendeley tidak diubah. Karena jumlah kasus baru dapat melewati ambang minimum, tempat yang sebelumnya belum dapat direkomendasikan berpotensi menjadi kandidat.

Penjelasan tahapan ini juga tersedia pada halaman **Alur CBR**.

## Data dan basis kasus

### Sumber utama

Sumber rating historis adalah [Tourism Dataset Mendeley v1](https://data.mendeley.com/datasets/h58s544674/1) oleh **Choirul Huda**, yang diterbitkan dengan lisensi CC BY 4.0. Dataset sumber memuat tabel transaksi, tempat, pengguna, kota, tipe rombongan, dan kategori destinasi. Atribusi rinci dan catatan pembersihan terdapat di [AUDIT.md](AUDIT.md) dan [METODOLOGI.md](docs/METODOLOGI.md).

Pada versi data yang dipakai proyek:

- Dataset transaksi awal: **52.930** baris.
- Duplikat yang dikeluarkan: **3.722**.
- Baris konflik rating untuk kunci kunjungan yang sama: **2.052**.
- Kasus bersih sebelum pengecualian kebijakan: **47.156**.
- Kunjungan aktif untuk rekomendasi: **46.989** dari **32.915 pengulas** pada **27 tempat** di Bali, Yogyakarta, dan Malang.

Tiga destinasi dikecualikan dari rekomendasi aktif berdasarkan kebijakan proyek, meskipun kasus sumbernya tetap menjadi bagian dari catatan audit. Tanggal rating historis berada pada 2013–2022 dan mayoritas berasal dari 2013–2019; kondisi tersebut tidak menggambarkan keadaan operasional sekarang.

### Katalog kurasi

Katalog kurasi destinasi yang dibahas pada audit merupakan arsip hasil pemeriksaan sumber resmi dan kurasi manual. Katalog tersebut berbeda dari basis rating Mendeley. Rekomendasi aktif pada aplikasi ini memakai basis Mendeley, bukan menjalankan scraper terhadap situs pariwisata. Lihat [AUDIT.md](AUDIT.md) untuk riwayat sumber kurasi dan [METODOLOGI.md](docs/METODOLOGI.md) untuk batas penggunaannya.

### Dua bentuk basis kasus

- **Ringkasan agregat** menyimpan jumlah pengulas, rata-rata rating kelompok, contoh rating, dan prior historis untuk setiap tempat. Bentuk ini cukup untuk menjalankan aplikasi dan melakukan perhitungan, tetapi jejak bukti individualnya terbatas.
- **Artefak kasus individual v4** menyimpan kasus kunjungan yang sudah dibersihkan serta metadata evaluasi. Aplikasi dapat menampilkan jejak yang lebih rinci dan menghitung pengulas dari catatan individual. Artefak ini tidak disertakan di repo karena berisi referensi internal untuk menghubungkan kunjungan dari sumber yang sama.

Saat artefak individual tersedia, aplikasi memilihnya. Jika artefak tersebut tidak ditemukan atau tidak valid, aplikasi mencoba ringkasan agregat. Status pilihan aktual dapat diperiksa melalui `GET /api/health`; jangan menyimpulkan basis yang sedang aktif hanya dari keberadaan kode v4.

## Revise dan Retain

### Alur pengguna

1. Pengguna menyelesaikan konsultasi dan memperoleh rekomendasi.
2. Konsultasi beserta preferensinya disimpan di SQLite lokal dan muncul di menu **Riwayat**.
3. Setelah menyatakan sudah berkunjung, pengguna dapat mengirim satu feedback untuk konsultasi tersebut.
4. Sistem memvalidasi rating dan aspek, menyimpan hasil, menghitung ulang dampak, dan menunjukkan perbandingan sebelum/sesudah.
5. Feedback menjadi satu pengulas tambahan bagi kombinasi tempat dan tipe rombongan tersebut.
6. Aspek bernilai 1 atau 2 muncul sebagai catatan pada konsultasi selanjutnya untuk kombinasi yang sama.

### Form dan aturan penyimpanan

- Rating keseluruhan: bilangan bulat **1–5**.
- Akses: **1–5**.
- Kecocokan dengan rombongan: **1–5**.
- Kesesuaian dengan harapan: **1–5**.
- Catatan: opsional, maksimal **280 karakter**.
- Satu feedback per konsultasi yang tersimpan.
- Feedback hanya dapat diberikan pada konsultasi yang menghasilkan rekomendasi.
- Data disimpan secara lokal pada `data/feedback.db`, menggunakan SQLite bawaan Python.
- Lokasi database dapat dialihkan dengan environment variable `TOURGUIDER_DB`.
- Database lokal diabaikan oleh Git. Tombol reset pada Riwayat menghapus seluruh konsultasi dan feedback pada database yang sedang digunakan setelah konfirmasi.

### Makna angka dampak

Skor dan peringkat pada kartu dampak dihitung untuk preferensi konsultasi yang menyimpan feedback, dengan basis yang tersedia saat ini. Peringkat adalah posisi destinasi di antara kandidat yang memenuhi ambang untuk preferensi tersebut. Feedback tidak mengubah rata-rata prior historis; ia mengubah jumlah dan rata-rata kelompok tipe rombongan yang sama.

Dalam basis individual, ID konsultasi menjadi identitas pengulas sintetis tersendiri, misalnya `tg:<consultation_id>`. Dalam basis agregat, nilai feedback digabungkan ke jumlah dan rata-rata grup karena daftar pengulas sumber tidak tersedia pada ringkasan.

## Menjalankan aplikasi

### Persyaratan

- Python **3.11 atau lebih baru**.
- `pip` dan `venv` untuk lingkungan lokal.
- Koneksi internet hanya diperlukan saat memasang dependensi atau mengambil dataset sumber untuk membangun ulang artefak.

### macOS

Jalankan skrip proyek dari folder repo:

```sh
./run.command
```

Skrip menyiapkan `.venv` dan memasang dependensi runtime jika diperlukan, lalu menjalankan server pada `127.0.0.1:8765`.

### Linux atau menjalankan manual

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

Buka [http://127.0.0.1:8765](http://127.0.0.1:8765). Hentikan server dengan `Ctrl+C` pada terminal tempat server berjalan. Host `127.0.0.1` membatasi akses ke mesin lokal.

### Database feedback

Saat endpoint riwayat pertama kali dipakai, aplikasi membuat `data/feedback.db` secara otomatis. Untuk menggunakan database lain, tentukan path sebelum menjalankan server:

```sh
TOURGUIDER_DB=/path/ke/feedback.db python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

PowerShell:

```powershell
$env:TOURGUIDER_DB = "C:\path\ke\feedback.db"
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

Jangan menggunakan file database yang sama untuk tes dan data demo. Tes memakai file SQLite sementara agar tidak mencampur data.

### Membangun basis kasus individual v4

Dataset sumber dan artefak individual tidak disertakan di repo. Unduh dataset Mendeley v1 secara terpisah dan ekstrak tabel Excel yang dibutuhkan (`Transaction.xlsx`, `Item.xlsx`, `User.xlsx`, `City.xlsx`, `Mode.xlsx`, dan `Type.xlsx`) ke satu folder. Pasang dependensi pengembangan, lalu jalankan:

```sh
python -m pip install -r requirements-dev.txt
python -m backend.evaluate_cbr \
  --source /lokasi/folder/dataset \
  --output docs/cbr-evaluation.json \
  --artifact artifacts/cbr-cases-v4.json
```

Ganti path contoh dengan lokasi folder hasil ekstraksi. Proses ini memvalidasi skema sumber, membersihkan kasus, membangun artefak individual, dan menghitung evaluasi. Setelah artefak tersedia, mulai ulang server dan periksa `GET /api/health`. File artefak individual diabaikan Git karena berisi referensi pengulas internal. Jangan commit atau membagikan artefak tersebut.

## API lokal

Semua endpoint berjalan pada server lokal. API konsultasi menerima pilihan yang sudah diberikan sebagai array berisi satu kode jawaban. Contoh konsultasi lengkap:

```sh
curl -X POST http://127.0.0.1:8765/api/consultations/answer \
  -H 'Content-Type: application/json' \
  -d '{"answers":{"region":["malang"],"mode":["friends"],"category":["waterfall"]}}'
```

### Endpoint utama

| Metode dan path | Kegunaan |
|---|---|
| `POST /api/consultations/start` | Memulai konsultasi dan memperoleh pertanyaan pertama. |
| `POST /api/consultations/answer` | Mengirim jawaban parsial atau seluruh preferensi; mengembalikan pertanyaan berikutnya atau rekomendasi. |
| `GET /api/history` | Mengambil riwayat konsultasi, feedback, aspek yang tersedia, dan jumlah kasus Retain. |
| `POST /api/feedback` | Menyimpan satu feedback valid untuk konsultasi dan mengembalikan dampak skor/peringkat. |
| `DELETE /api/feedback` | Menghapus seluruh konsultasi dan feedback dari database lokal aktif. |
| `GET /api/health` | Memeriksa kesiapan aplikasi, versi basis, jenis bukti aktif, dan jumlah Retain. |
| `GET /api/project` | Mengambil metadata basis, wilayah, dan evaluasi yang tersedia. |
| `GET /api/catalog` | Mengambil katalog, dukungan pengulas, dan jumlah feedback Retain per rombongan. |
| `GET /api/overview` | Mengambil ringkasan data dan metrik untuk halaman evaluasi. |

Contoh permintaan feedback:

```json
{
  "consultation_id": "uuid-dari-hasil-konsultasi",
  "rating": 4,
  "access": 3,
  "group_fit": 5,
  "expectation": 4,
  "note": "Tempatnya menyenangkan untuk dikunjungi bersama teman."
}
```

API mengembalikan `404` jika konsultasi tidak ditemukan, `409` jika sudah pernah dinilai, dan `422` jika payload tidak valid. Endpoint reset bersifat destruktif terhadap data lokal; antarmuka meminta konfirmasi sebelum memanggilnya.

Halaman web disajikan pada `/`, `/basis-kasus`, `/evaluasi`, `/alur-cbr`, dan `/riwayat`.

## Struktur proyek

```text
backend/
  app.py                 Aplikasi FastAPI, endpoint, dan pemilihan basis kasus
  cases.py               Indeks kasus individual dan penelusuran bukti
  engine.py              Mesin rekomendasi ringkasan agregat dan rumus skor
  feedback.py            Penyimpanan konsultasi dan feedback dalam SQLite
  domain.py              Label pilihan, ambang, dan bobot default
  train.py               Pembersihan serta pembentukan ringkasan agregat
  evaluate_cbr.py        Pembentukan artefak individual dan evaluasi
frontend/
  index.html             Kerangka HTML dan navigasi
  assets/app.js          Konsultasi, hasil, Riwayat, dan halaman data
  assets/style.css       Gaya antarmuka responsif
artifacts/
  cbr.json               Ringkasan agregat bawaan
docs/
  METODOLOGI.md          Metode, hasil evaluasi, dan batas interpretasi
  PANDUAN-DEMO.md        Urutan demo dan contoh penjelasan
tests/                   Tes API, perhitungan, dan konsistensi basis kasus
```

Artefak individual v4 bersifat lokal dan tidak termasuk di pohon proyek hasil clone.

## Pengujian dan evaluasi

### Menjalankan tes

Pasang dependensi pengembangan jika belum tersedia, lalu jalankan dari root repo:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tes feedback menggunakan database sementara dan mencakup persistensi riwayat, validasi rating/aspek/catatan, pengiriman ganda termasuk permintaan serentak, perhitungan dampak skor, catatan Revise, ambang dukungan, reset, serta identitas feedback pada mesin individual. Tes yang membutuhkan artefak v4 lokal akan dilewati bila artefaknya belum dibuat.

### Cara membaca hasil evaluasi

Metrik MAE dan RMSE pada laporan mengukur seberapa dekat prediksi rating terhadap rating historis yang tersedia untuk tempat yang pernah dikunjungi. Metrik tersebut tidak membuktikan bahwa destinasi yang direkomendasikan relevan bagi pengguna baru atau bahwa pengalaman wisata akan memuaskan.

Rangkuman angka, konfigurasi, cakupan, prosedur holdout, stabilitas, dan interpretasi tersedia di [docs/METODOLOGI.md](docs/METODOLOGI.md). Audit sumber dan versi dataset tersedia di [AUDIT.md](AUDIT.md). Angka pada halaman evaluasi mengikuti artefak aktif; pastikan jenis basis di `/api/health` sebelum membandingkan hasil antarversi.

## Demo yang disarankan

Untuk mengikuti alur demo lengkap, lihat [docs/PANDUAN-DEMO.md](docs/PANDUAN-DEMO.md). Skenario ringkas:

1. Pilih **Malang → Teman → Air terjun**. Hasil yang diharapkan adalah **Air Terjun Coban Rondo**.
2. Buka **Alur CBR** dan jelaskan dukungan 21 pengulas Teman, contoh rating, prior historis, dan rumus skor sesuai basis yang aktif.
3. Buka **Riwayat**, lalu pada konsultasi Coban Rondo beri rating keseluruhan 1, nilai Akses 1, isi dua aspek lain, dan kirim.
4. Perlihatkan kartu dampak sebelum/sesudah. Nilai pastinya bergantung pada isi database lokal; satu rating rendah umumnya menurunkan skor kelompok tersebut.
5. Jalankan konsultasi yang sama lagi. Catatan Revise akses rendah akan muncul dan jumlah pengulas bertambah satu.
6. Gunakan tombol **Reset data feedback** setelah demo jika ingin menghapus seluruh data lokal dan mengembalikan hasil ke basis historis saja.

Untuk memeriksa demo secara bersih, jalankan server menggunakan database kosong atau reset database yang memang dipakai untuk demo. Jangan reset database yang berisi data lokal yang ingin dipertahankan.

## Keterbatasan dan pertimbangan penggunaan

- **Kunjungan tidak diverifikasi.** Prototipe meminta pengguna menyatakan sendiri bahwa ia sudah berkunjung. Sistem tidak memeriksa tiket, lokasi, atau bukti perjalanan.
- **Bias feedback.** Feedback terutama berasal dari orang yang memperoleh rekomendasi dan memilih memberi penilaian. Data itu bukan sampel acak dari seluruh pengunjung.
- **Data historis tidak mencerminkan kondisi terkini.** Sebagian besar rating berasal dari 2013–2019. Jam buka, akses, harga, keselamatan, dan status tempat harus diperiksa kepada pengelola.
- **Pilihan atribut terbatas.** Preferensi perjalanan yang tercatat hanya wilayah, tipe rombongan, dan kategori minat. Dataset historis tidak mencatat preferensi sebelum kunjungan.
- **Skala Retain relatif kecil.** Feedback demo jauh lebih sedikit dibanding puluhan ribu kunjungan Mendeley. Dampaknya dapat terasa lebih cepat pada tempat atau tipe rombongan dengan dukungan sedikit.
- **Tidak ada akun atau pemisahan pengguna.** Database SQLite dibagi oleh semua sesi yang mengakses server lokal yang sama. Riwayat bukan profil individual dan sebaiknya tidak dipakai untuk menyimpan informasi pribadi.
- **Bukan evaluasi online terkontrol.** Rating Retain tidak digabung ke holdout MAE/RMSE dan tidak membuktikan peningkatan mutu rekomendasi.
- **Prior historis tidak berubah.** Feedback hanya mengubah komponen rating untuk tipe rombongan yang sama. Hal ini menjaga prior dari dataset sumber tetap konsisten dan menghindari klaim bahwa ringkasan historis dapat diperbarui dari agregat yang tidak memiliki total pengulas per tempat.

## Dokumentasi terkait

- [Metodologi dan evaluasi](docs/METODOLOGI.md)
- [Panduan demo](docs/PANDUAN-DEMO.md)
- [Audit sumber dan data](AUDIT.md)
- [Tourism Dataset Mendeley v1](https://data.mendeley.com/datasets/h58s544674/1)

## Teknologi

- Python, FastAPI, dan Uvicorn untuk API dan penyajian aplikasi.
- HTML, CSS, dan JavaScript untuk antarmuka tanpa bundler.
- SQLite untuk riwayat konsultasi serta feedback lokal.
- Pandas dan OpenPyXL untuk pembersihan dataset dan pembentukan artefak.
- Pytest dan HTTPX untuk pengujian API serta mesin rekomendasi.
