# Changelog Fixes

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
| Deploy | BELUM DEPLOY: belum di-merge atau dirilis, branch `feature/KUYINIT-FIX-INIT-001-brownfield-fit`. |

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
| Deploy | BELUM DEPLOY: belum di-merge atau dirilis, branch `feature/KUYINIT-FIX-INIT-001-brownfield-fit`. |
