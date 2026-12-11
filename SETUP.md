# Panduan Setup Otomatis (100% Jalan di GitHub Actions)

1. Buat repository publik dengan nama sama persis seperti username GitHub-mu (misal `kokong10/kokong10`).
2. Buat **Personal Access Token (Classic)** di GitHub:
   - Buka **Settings -> Developer settings -> Personal access tokens -> Tokens (classic) -> Generate new token (classic)**.
   - Centang scope: `repo` dan `read:user`.
3. Simpan token ke dalam repository profilmu:
   - Buka repo `kokong10/kokong10` -> **Settings -> Secrets and variables -> Actions -> New repository secret**.
   - Name: `METRICS_TOKEN`
   - Secret: *(paste token yang baru dibuat)*
4. Aktifkan izin tulis workflow:
   - Buka **Settings -> Actions -> General -> Workflow permissions** -> pilih **Read and write permissions** -> Save.
5. Upload isi ZIP ini (`README.md`, `.github/workflows/update-profile.yml`, `scripts/fetch_private_safe_stats.py`) ke repo profilmu.
6. Buka tab **Actions** -> pilih **Auto-Update 3D & Private-Safe Profile** -> klik **Run workflow**.

Setelah selesai, GitHub Actions akan otomatis:
- Membuat kota kontribusi **3D Isometric** (`profile-3d-contrib/*.svg`) yang mencakup aktivitas *private* tanpa membocorkan nama repo.
- Membuat animasi **Contribution Snake** (`output` branch).
- Menghitung persentase bahasa dari **seluruh repo Public + Private** lewat GraphQL API dan menuliskannya ke `README.md` tanpa menyebut satu pun nama repo *private*.
