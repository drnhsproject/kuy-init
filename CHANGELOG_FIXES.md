# Changelog Fixes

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
