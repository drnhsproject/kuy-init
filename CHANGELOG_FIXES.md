# Changelog Fixes

### Fix #19 — Snyk E004 Critical: rule 02 menyuruh agent menghapus komentar (PENDING verifikasi audit Snyk)

| | |
|---|---|
| Tanggal | 2026-12-23 |
| File | `assets/rules/02-coding-standards.md`, `test_install.py` |
| Masalah | Audit skills.sh: Snyk CRITICAL, 3 isu; E004 "prompt injection" (skor 0.30). |
| Akar | Rule bawaan menyuruh menghapus komentar di kode yang disentuh tanpa diminta. |
| Fix | Larangan komentar hanya untuk kode baru/berubah; komentar lama dibiarkan kecuali diminta. |
| Verifikasi | 87 test lulus. Audit ulang Snyk BELUM ada. W011 dan W013 sengaja dibiarkan. |
| Pelajaran | Rule bawaan yang menghapus isi milik user dibaca scanner sebagai instruksi berbahaya. |
| Log Keyword | E004, Snyk, comments |
| Deploy | ✅ LIVE 2026-12-23: rilis 0.8.0 (tag `v0.8.0`), 87 test lulus. Audit ulang Snyk masih ditunggu. |

### Fix #18 — `--check` meloloskan link putus

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `wikilinks.py`, rule 14 |
| Masalah | `[[rules/does-not-exist]]` tetap exit 0. |
| Akar | Hanya kesegaran hub yang diperiksa, bukan tujuan link. |
| Fix | Link di dokumen dan `AGENTS.md` diperiksa; yang ditulis sebagai kode dilewati. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 82 test lulus. |
| Pelajaran | Janji di rule harus punya pemeriksaannya. |
| Log Keyword | dangling_links, --check |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.4.0 (tag `v0.4.0`), 82 test lulus. |

### Fix #17 — Stack monorepo tidak terdeteksi

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `kuy-init.py` |
| Masalah | React di `apps/web/package.json` menghasilkan `stack` kosong. |
| Akar | `detect_stack` hanya membaca manifest di root. |
| Fix | Manifest dicari sampai 3 tingkat; folder contoh dan fixture dilewati. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 82 test lulus. |
| Pelajaran | Deteksi perlu diuji dengan tata letak monorepo. |
| Log Keyword | detect_stack, manifest_folders, monorepo |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.4.0 (tag `v0.4.0`), 82 test lulus. |

### Fix #16 — `--only` dengan nomor yang tidak ada diterima diam-diam

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `kuy-init.py` |
| Masalah | `--only 8` tidak memasang rule apa pun, tanpa error. |
| Akar | Nilai `--only` tidak divalidasi. |
| Fix | Nomor yang tidak ada di source ditolak sebelum menulis. `--only ,` tetap seperti tanpa `--only`. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 74 test lulus, di lokal dan CI (Linux, macOS; Python 3.9 dan 3.13). |
| Pelajaran | Perilaku lama yang dikunci test dipertahankan. |
| Log Keyword | --only |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.5 (tag `v0.3.5`), 74 test lulus. |

### Fix #15 — File Python bersyntax error atau ber-BOM hilang dari indeks

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `code-index.py` |
| Masalah | File tidak diindeks tanpa catatan. |
| Akar | `SyntaxError` dikembalikan sebagai daftar kosong; BOM tidak dibuang. |
| Fix | File gagal dicatat di `INDEX.md`; baca dengan `utf-8-sig`. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 74 test lulus, di lokal dan CI (Linux, macOS; Python 3.9 dan 3.13). |
| Pelajaran | Kegagalan parse harus terlihat, bukan jadi hasil kosong. |
| Log Keyword | SyntaxError, BOM, Not parsed |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.5 (tag `v0.3.5`), 74 test lulus. |

### Fix #14 — Definisi Python di dalam `try` atau `if` tidak diindeks

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `code-index.py` |
| Masalah | Fungsi di dalam blok tidak masuk indeks. |
| Akar | `walk` hanya menelusuri anak langsung modul dan class. |
| Fix | Telusuri `body`, `handlers`, `orelse`, `finalbody`, `cases`; `LAYOUT` naik agar semua file dibaca ulang. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 74 test lulus, di lokal dan CI (Linux, macOS; Python 3.9 dan 3.13). |
| Pelajaran | Perubahan parser harus membatalkan cache, bukan hanya render ulang. |
| Log Keyword | py_symbols, walk, LAYOUT |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.5 (tag `v0.3.5`), 74 test lulus. |

### Fix #13 — Manifest tertulis di luar project bila folder `.agents` berupa symlink (celah tersisa dari Fix #6)

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `kuy-init.py`, `evals/test_install.py` |
| Masalah | `.kuy-init.json` ditulis ke luar project; `.agents` berupa link putus memunculkan traceback. Berasal dari temuan audit Socket di skills.sh. |
| Akar | `save_manifest` memakai `refuse_link`, yang hanya melihat komponen path terakhir. |
| Fix | Pakai `inside_root` (path di-resolve utuh) sebelum menulis manifest. |
| Verifikasi | 2 test baru gagal sebelum perbaikan; sesudahnya 68 test lulus. |
| Pelajaran | Cek symlink harus me-resolve seluruh path, bukan hanya file tujuannya. |
| Log Keyword | Socket, symlink, save_manifest, refuse_link |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.4 (tag `v0.3.4`), 68 test lulus. |

### Fix #12 — Link ke rule putus bila nama file rule berbeda

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `kuy-init.py`, `code-index.py` |
| Masalah | `AGENTS.md` dan rule bawaan menunjuk nama tetap seperti `rules/09-exceptions-override`. |
| Akar | Draft boleh memakai suffix apa pun, tetapi link ditulis mati. |
| Fix | `relink` mengarahkan link ke file bernomor sama; rule yang tidak ada tidak di-link. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 66 test lulus. |
| Pelajaran | `wikilinks.py --check` tidak memeriksa link putus; test harus memeriksanya sendiri. |
| Log Keyword | relink, managed_block, dangling |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.3 (tag `v0.3.3`), 66 test lulus. |

### Fix #11 — Folder bertanda `-` dibaca sebagai dua folder di indeks

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `code-index.py` |
| Masalah | `my-app/` tampil sebagai `my/app/` dan subfoldernya tidak dipecah. |
| Akar | `-` dipakai sebagai pemisah kedalaman sekaligus bagian nama folder. |
| Fix | Kunci grup memakai `/`; nama file bentrok diberi `~2`; cache diberi versi `layout`. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 66 test lulus. |
| Pelajaran | Jangan memakai karakter yang sah di nama sebagai pemisah. |
| Log Keyword | group_key, depth, layout |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.3 (tag `v0.3.3`), 66 test lulus. |

### Fix #10 — Folder kode bernama `storage`, `build`, `bin` hilang dari indeks

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `code-index.py`, `kuy-init.py` |
| Masalah | `src/storage/` dan sejenisnya tidak diindeks, tanpa pemberitahuan. |
| Akar | Nama folder output dilewati di kedalaman mana pun. |
| Fix | Pada project git, aturan ignore yang menentukan; tanpa git hanya dilewati di root. `dist`, `vendor`, `obj` tetap dilewati. |
| Verifikasi | Test baru gagal sebelum perbaikan; sesudahnya 66 test lulus. |
| Pelajaran | Daftar skip berdasarkan nama mudah menelan modul bisnis. |
| Log Keyword | SKIP_DIRS, ROOT_OUTPUT_DIRS |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.3 (tag `v0.3.3`), 66 test lulus. |

### Fix #9 — Hub `README.md` kehilangan isi bloknya di setiap run kedua

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `skills/kuy-init/scripts/wikilinks.py`, `evals/test_install.py` |
| Masalah | Link di blok hub yang sudah ada hilang pada run berikutnya, lalu muncul lagi. |
| Akar | Link di blok hasil generate ikut dihitung sebagai link buatan user. |
| Fix | Blok dibuang dulu sebelum menghitung link milik user. |
| Verifikasi | Test gagal sebelum perbaikan; sesudahnya 59 test lulus. |
| Pelajaran | Generator idempoten harus diuji minimal dua kali run. |
| Log Keyword | already, block_lines, idempotent |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.2 (tag `v0.3.2`), 59 test lulus. |

### Fix #8 — Folder skill di `.agents/` ikut diubah

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `skills/kuy-init/scripts/wikilinks.py`, rule 14, `SKILL.md`, `README.md` |
| Masalah | `README.md` di skill project ditambahi blok, dan `00-*.md` dibuat di folder skill. |
| Akar | `all_docs` memindai semua `.md` di `.agents/` tanpa melihat pemiliknya (kerabat Fix #3). |
| Fix | `skills/` dan folder ber-`SKILL.md` dilewati. Sisa blok dari versi lama tidak dihapus otomatis. |
| Verifikasi | Test gagal sebelum perbaikan; sesudahnya 59 test lulus. |
| Pelajaran | Fix #3 hanya menjaga ignore; penulisan juga harus dijaga. |
| Log Keyword | skills, SKILL.md, in_skill |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.2 (tag `v0.3.2`), 59 test lulus. |

### Fix #7 — Teks `AGENTS.md` terhapus bila menyebut marker blok

| | |
|---|---|
| Tanggal | 2026-12-21 |
| File | `skills/kuy-init/scripts/wikilinks.py`, `kuy-init.py`, `evals/test_install.py` |
| Masalah | Marker yang hanya disebut dalam kalimat atau code fence dianggap batas blok; teks user tertimpa. |
| Akar | `str.find` mencocokkan marker di posisi mana pun. Terjadi pada marker `wikilink-index` dan `kuy-init`. |
| Fix | `find_block`: marker harus satu baris sendiri di luar fence; marker rusak dibiarkan dan dilaporkan. |
| Verifikasi | Test gagal sebelum perbaikan; sesudahnya 59 test lulus. |
| Pelajaran | Marker blok harus dicocokkan per baris, bukan per substring. |
| Log Keyword | wikilink-index, kuy-init:start, find_block |
| Deploy | ✅ LIVE 2026-12-21: rilis 0.3.2 (tag `v0.3.2`), 59 test lulus. |

### Fix #6 — Installer menjalankan script milik project dan menulis lewat symlink ke luar project

| | |
|---|---|
| Tanggal | 2026-12-16 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `SKILL.md`, rules 13/14, `README.md`, `evals/test_install.py` |
| Masalah | Repo yang tidak dipercaya bisa menjalankan Python saat `install`, dan menimpa file di luar project lewat symlink. Ditemukan audit Socket di skills.sh. |
| Akar | `put` mempertahankan file yang sudah ada, lalu `run_helpers` tetap menjalankannya. Cek symlink hanya ada di `put` dan `agents_md`. |
| Fix | Hanya salinan yang sama dengan bawaan skill yang dijalankan, dengan `-I`. Target tulis berupa symlink ke luar project dilewati. |
| Verifikasi | 7 test baru gagal sebelum perbaikan, lalu 52 test lulus. 4 reproduksi: sebelum True, sesudah False. |
| Pelajaran | "Dipertahankan karena bukan milik kita" berarti juga "tidak boleh dijalankan". |
| Log Keyword | Socket, gptSecurity, symlink, run_helpers |
| Deploy | ✅ LIVE 2026-12-16: rilis 0.3.1 (tag `v0.3.1`), 52 test lulus. |

### Fix #5 — `--domain` panjang memunculkan traceback; carrier tanpa prefix memblokir jalan ulang

| | |
|---|---|
| Tanggal | 2026-12-16 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `evals/test_install.py` |
| Masalah | `--domain` 300 karakter berakhir `OSError: File name too long`. Carrier editan tanpa prefix membuat jalan ulang ditolak bila `BC` dipakai file lain. |
| Akar | Panjang nama tidak dicek. Cek prefix tetap jalan walau carrier akan dipertahankan. |
| Fix | Batas 64 karakter. File yang sudah ada tanpa prefix tidak ikut cek prefix. |
| Verifikasi | Test gagal sebelum perbaikan, lalu 45 test lulus. Diverifikasi ulang QA; belum dirilis. |
| Pelajaran | Validasi karakter tidak cukup untuk nama file. |
| Log Keyword | KUYINIT-FEAT-CARRIER-001, QA-1, QA-2 |
| Deploy | ✅ LIVE 2026-12-16: rilis 0.3.0 (tag `v0.3.0`), 45 test lulus. |

### Fix #4 — `--domain` menimpa rule buatan user: manifest tidak membedakan asal file

| | |
|---|---|
| Tanggal | 2026-12-16 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `evals/test_install.py` |
| Masalah | `domain-<name>.md` yang dipasang lewat `--source` ditimpa template kosong. File ber-BOM menyembunyikan prefix yang sudah dipakai. Folder `*.md` memunculkan traceback. |
| Akar | `Installer.put` menganggap semua file di manifest boleh diperbarui, termasuk rule buatan user (kembaran Fix #1). |
| Fix | Manifest mencatat `carriers`; template hanya boleh menimpa carrier buatannya sendiri. Baca dengan `utf-8-sig`, lewati yang bukan file. |
| Verifikasi | 5 test baru: gagal sebelum perbaikan, lalu 44 test lulus. Belum dirilis. |
| Pelajaran | "Ada di manifest" tidak sama dengan "berasal dari template". |
| Log Keyword | KUYINIT-FEAT-CARRIER-001, carrier, kept_user_edited, kuy-init-domain-carrier |
| Deploy | ✅ LIVE 2026-12-16: rilis 0.3.0 (tag `v0.3.0`), 45 test lulus. |

### Fix #3 — Skill bawaan project ikut di-ignore

| | |
|---|---|
| Tanggal | 2026-12-14 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `evals/test_install.py` |
| Masalah | `.agents/` berisi skill project, dan `AGENTS.md` milik project, ditambahkan ke `.gitignore` pada project yang belum berupa repo git. |
| Akar | Pengecualian hanya melihat file yang sudah di-track git, bukan file yang sudah ada di disk. |
| Fix | Hitung file di `.agents/` yang bukan buatan kuy-init sebelum menulis; jika ada, `.agents/` tidak di-ignore. `AGENTS.md` hanya di-ignore jika dibuat kuy-init (dicatat di manifest). |
| Verifikasi | Test baru gagal sebelum perbaikan, lalu seluruh test lulus. Dicoba pada salinan project Laravel-Rust berisi 7 skill. |
| Pelajaran | "Belum di-track git" tidak sama dengan "milik kita". |
| Log Keyword | gitignore, .agents, skills, project_owned |
| Deploy | ✅ LIVE 2026-12-14: rilis 0.2.1 (tag `v0.2.1`), 31 test lulus. |

### Fix #2 — Project berisi kode dianggap greenfield (regresi saat definisi baru dibuat)

| | |
|---|---|
| Tanggal | 2026-12-14 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `evals/test_install.py` |
| Masalah | Folder yang di-ignore repo induk, atau file kode bernama seperti lisensi (`LicenseManager.dart`), terdeteksi greenfield. |
| Akar | Jumlah commit tidak lagi dihitung, sehingga daftar file kosong dari git berarti "baru". Cek lisensi memakai awalan nama. |
| Fix | Telusuri folder jika daftar git kosong di dalam repo lain. Nama dasar lisensi harus cocok utuh, dengan akhiran dokumen atau lisensi. |
| Verifikasi | Test baru gagal sebelum perbaikan. Sesudahnya 23 test lulus. |
| Pelajaran | Melonggarkan satu sinyal deteksi perlu test untuk kasus yang dulu diselamatkan sinyal itu. |
| Log Keyword | greenfield, is_project_content, ignored, LICENSE, KUYINIT-FIX-INIT-001 |
| Deploy | ✅ LIVE 2026-12-14: rilis 0.2.0 (tag `v0.2.0`), 25 test lulus. |

### Fix #1 — Standar user tertimpa standar bawaan saat nama file rule sama

| | |
|---|---|
| Tanggal | 2026-12-14 |
| File | `skills/kuy-init/scripts/kuy-init.py`, `evals/test_install.py` |
| Masalah | Rule draf bernama sama dengan template (mis. `02-coding-standards.md`) diganti oleh `install --source bundled` berikutnya. |
| Akar | `Installer.put` menganggap file yang hash-nya sama dengan manifest boleh diperbarui. Manifest tidak mencatat asal file, dan cek bentrok hanya melihat nama yang berbeda. |
| Fix | Manifest mencatat daftar `bundled`. Template hanya memperbarui rule yang diketahui ditulisnya sendiri. |
| Verifikasi | Sebelum: 2 test baru gagal dari 12. Sesudah: 12 test lulus. |
| Pelajaran | "Belum diedit user" tidak sama dengan "berasal dari template". |
| Log Keyword | kept_user_edited, bundled, overwrite, KUYINIT-FIX-INIT-001 |
| Deploy | ✅ LIVE 2026-12-14: rilis 0.2.0 (tag `v0.2.0`), 25 test lulus. |
