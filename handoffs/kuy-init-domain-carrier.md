# kuy-init domain carrier (KUYINIT-FEAT-CARRIER-001)
Status: DITUNDA · Service: skills/kuy-init · Diperbarui: 2026-12-16 15:51

## Sedang dikerjakan
Tidak ada. Menunggu satu pengecekan owner.

## Status terakhir
- T1–T3 selesai di branch `feature/KUYINIT-FEAT-CARRIER-001-domain-carrier`. Belum di-push, belum dirilis.
- Review dan QA selesai, 45 test lulus, 0 temuan terbuka (Fix #4 dan #5 di CHANGELOG_FIXES.md).
- Plan lokal (tidak di git): `.agents/plans/2026/12/16/2026-12-16-KUYINIT-FEAT-CARRIER-001-domain-carrier.md`, masih IN PROGRESS.

## Keputusan penting
- Carrier hanya ditulis bila diminta, dan hanya diisi dari ucapan user.
- Template hanya boleh menimpa carrier buatannya sendiri (manifest `carriers`).

## Langkah berikutnya
- [ ] KUYINIT-FEAT-CARRIER-001-T2 OWNER-VERIFY: jalankan `/kuy-init --domain=demo` di project coba, lalu baca carrier. Salinan skill terpasang mungkin belum diperbarui.
- [ ] Sesudah itu: tutup plan (DONE), push dan buka PR.
- [ ] Sesudah merge dan rilis: isi baris Deploy di Fix #4 dan #5, lalu hapus file ini.

## Jangan lakukan
- Jangan anggap OWNER-VERIFY lulus tanpa laporan user.
- Jangan ikutkan `.gitignore` (perubahan lama, di luar pekerjaan ini).
