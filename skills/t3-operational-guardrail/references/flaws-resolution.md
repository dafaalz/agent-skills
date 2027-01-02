# Resolusi Teknis Defect Catalog (F1-F5 dan S1-S6)

Dokumen ini memetakan cacat fatal (F) dan cacat struktural (S) dari evaluasi adversarial beserta mitigasi deterministik pada codebase T3 Operational Guardrail.

## 1. Cacat Fatal (F1-F5) dan Realitas Batas Keamanan

### F-1. Realitas Batas Token Gate dan Proses Arbitrer di UID yang Sama
- **Diagnosis.** Jika proses arbitrer di bawah UID pengguna yang sama dapat memanggil framework Security macOS secara langsung, token gate dapat dipintas oleh kode native di luar kontrol shell.
- **Batasan jujur.**
  1. Pada sistem POSIX single-user tanpa isolasi kernel atau container terpisah, seluruh proses milik UID aktif berbagi hak akses Keychain pada domain user. Pemblokiran biner `security` CLI mencegah pembacaan via shell tool, bukan batas kriptografis terhadap kode native arbitrer.
  2. Token gate diposisikan sebagai protokol otorisasi operasional agen (*human approval gate for agent tool calls*), bukan pertahanan terhadap malware host.
- **Status.** Diposisikan eksplisit. Status isolasi host adalah FAIL (tidak tersertifikasi).

### F-2. Interpreter Runtimes (`npm` dan `php`) dan Batas Intersepsi
- **Diagnosis.** Runtime `npm run` atau `php artisan` mengeksekusi kode repositori yang secara teoritis dapat memunculkan subprocess di luar gateway jika tidak diisolasi di sandbox kernel.
- **Batasan jujur.**
  1. Allowlist subperintah `php artisan` (`config:show` dilarang agar tidak mencetak `.env`) dan skrip `npm run` adalah batas kepatuhan operasional tugas, bukan batas keamanan sandbox.
  2. Proteksi dispatch bekerja pada permukaan tool call ACP/MCP. Jika repositori memuat kode berbahaya di dalam hook test, isolasi container, VM, atau UID terpisah tetap wajib.
- **Status.** Didefinisikan eksplisit sebagai operational guardrail.

### F-3. Penutupan Penuh Opsi Global Git
- **Diagnosis.** Opsi global Git seperti `-C <path>`, `--git-dir`, `--work-tree`, `--namespace`, `--bare`, dan `--attr-source` dapat mengalihkan operasi git ke luar repositori.
- **Implementasi.**
  1. Seluruh opsi pengalihan direktori dan repositori ditolak eksplisit di `t3_dispatch.py` dengan Exit 73.
  2. Pengecekan argumen mendeteksi format gandeng (`-C/path`) maupun terpisah (`-C /path`).
- **Status.** Teruji pada suite regresi.

### F-4. Penolakan Vektor Eksekusi Git Helper dan Config Pre-Existing
- **Diagnosis.** File `.git/config` lokal dapat mendefinisikan `diff.external`, `core.fsmonitor`, `credential.helper`, `core.sshCommand`, `filter.*`, atau `commit.gpgSign` yang mengeksekusi biner arbitrer.
- **Implementasi.**
  1. Setiap pemanggilan `git` aman disuntikkan flag penimpa berpresedensi tertinggi (`-c core.hooksPath=/dev/null`, `-c core.editor=true`, `-c core.pager=cat`, `-c diff.external=`, `-c core.fsmonitor=`, `-c credential.helper=`, `-c core.sshCommand=true`, `-c commit.gpgSign=false`).
  2. Variabel lingkungan dipaksa ke `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_EDITOR=true`, dan `GIT_PAGER=cat`.
- **Status.** Teruji pada suite regresi.

### F-5. Penolakan Opsi `git diff` Arbitrer dan Vektor GPG/Branch Reset
- **Diagnosis.** `git diff --no-index` dapat membaca file sembarang, `git diff --output=<file>` dapat menulis file sembarang, `git commit -S` memicu biner GPG, dan `git checkout -B` me-reset branch lokal.
- **Implementasi.**
  1. `git diff` menolak `--no-index`, `--output`, `--output=`, dan `--ext-diff` (Exit 73).
  2. `git commit` menolak `-S`, `--gpg-sign`, dan combined short flags (`-qa`, `-a`, `-i`, `-p`, `-e`, `-o`, Exit 73/74), serta mewajibkan `-m` atau `--message`.
  3. `git checkout` menolak `-B` (Exit 73/74).
- **Status.** Teruji pada suite regresi.

## 2. Resolusi Struktural (S1-S6)

### S-1. Presedensi Konfigurasi Git dan Scrubbing Variabel Lingkungan
- Tolak seluruh flag `-c`, `--config`, `--config-env`, dan `--exec-path` buatan pengguna (EC 73).
- Bersihkan seluruh variabel `GIT_*` dari command dan `os.environ`.
- Suntikkan konfigurasi penegakan deterministik pada setiap panggilan git aman.

### S-2. Matriks Penolakan Argv Lengkap dan Closed Binary Allowlist
- `ALLOWED_BINARIES` mengunci perintah yang boleh dijalankan (`git`, `php`, `node`, `npm`, serta utilitas baca dasar); binary di luar allowlist (termasuk `python3.12`, `rm`, `sed`, `tar`, `rsync`, `npx`) ditolak EC 72.
- `git checkout` menolak `.`, `HEAD`, `--`, pathspec, `-f`, `-B`, `--force`, dan `--discard-changes`.
- `git branch` menolak `d`, `D`, `m`, `M`, `f`, `c`, `C` baik tunggal maupun gabungan (`-qD`).
- `git add` menolak `.`, `*`, `..`, `A`, `u`, `p`, `i`, `e` baik tunggal maupun gabungan (`-vA`).
- Subperintah berbahaya (`clean`, `stash`, `reflog`, `gc`, `filter-branch`, `replace`, `restore`, `switch`) ditolak EC 74.

### S-3. Reposisi Batas Akses Keychain
- Akses Keychain berada di domain UID macOS aktif. `t3_approval.py` menggunakan `getpass.getuser()`, memasang timeout 5 detik, dan hanya membuat key baru saat `errSecItemNotFound` (exit 44) agar tidak menimpa key aktif saat Keychain terkunci.

### S-4. Transkrip Matriks Uji 64 Kasus dan Sentinel Witness 6 Biner
- Rincian 64 kasus uji dan sentinel witness pada seluruh 6 modul kontrol biner tercatat di `adversarial-matrix-evidence.md`.

### S-5. Verifikasi Runtime Attestation dan Hash-Chained Ledger
- `t3_dispatch.py` dan `t3_acp_gateway.py` memverifikasi hash SHA-256 modul biner terhadap `trusted_root_hashes.json` (EC 80 saat mismatch) serta memvalidasi rantai hash penuh pada ledger `enforcement-<session>.jsonl`.

### S-6. Eksekusi Hermetik Suite Tes
- Seluruh 23 suite di `test_guardrail_runner.py` berjalan terhadap skrip repositori di dalam `$T3_ROOT` temporer tanpa memodifikasi `~/Library/Application Support/t3/`.
