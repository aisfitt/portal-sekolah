"""
app.py - Backend Flask untuk Sistem Login Portal Sekolah
========================================================
File ini mengurus:
  - Routing (halaman apa yang tampil)
  - Database pengguna (sementara disimpan di memori)
  - Hashing password (SHA-256)
  - Generate & validasi OTP
  - Hak akses per role
"""

import os

from flask import Flask, render_template, request, jsonify, session
import hashlib       # untuk hashing password
import random        # untuk generate kode OTP
import time          # untuk cek apakah OTP sudah expired

# ----------------------------------------------------------
# INISIALISASI FLASK
# ----------------------------------------------------------
app = Flask(__name__)
app.secret_key = "ganti_dengan_kunci_rahasia_yang_aman"  # wajib untuk session


# ----------------------------------------------------------
# FUNGSI HELPER: HASH PASSWORD
# menggunakan SHA-256 agar password tidak tersimpan polos
# ----------------------------------------------------------
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ----------------------------------------------------------
# DATA HAK AKSES PER ROLE
# menentukan apa saja yang bisa dilakukan tiap role
# ----------------------------------------------------------
HAK_AKSES = {
    "admin"     : ["manage", "read", "write", "delete"],
    "guru"      : ["read", "write"],
    "siswa"     : ["read"],
    "orang_tua" : ["read"],
}


# ----------------------------------------------------------
# DATABASE PENGGUNA (sementara disimpan di memori)
# Di proyek nyata, ini sebaiknya pakai database seperti SQLite/MySQL
# Format: username -> { password (hash), role, aktif, nama }
# ----------------------------------------------------------
DATABASE = {
    "admin01"   : { "password": hash_password("admin123"),  "role": "admin",     "aktif": True,  "nama": "Administrator" },
    "bu_sari"   : { "password": hash_password("guru456"),   "role": "guru",      "aktif": True,  "nama": "Bu Sari" },
    "pak_budi"  : { "password": hash_password("guru789"),   "role": "guru",      "aktif": False, "nama": "Pak Budi" },
    "andi"      : { "password": hash_password("siswa111"),  "role": "siswa",     "aktif": True,  "nama": "Andi Pratama" },
    "nina"      : { "password": hash_password("siswa222"),  "role": "siswa",     "aktif": True,  "nama": "Nina Sari" },
    "ayah_andi" : { "password": hash_password("ortu333"),   "role": "orang_tua", "aktif": True,  "nama": "Ayah Andi" },
}


# ----------------------------------------------------------
# ROUTE: Halaman Utama
# Menampilkan file templates/index.html
# ----------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# ----------------------------------------------------------
# ROUTE: Proses Login
# Menerima username, password, dan role dari form
#
# LOGIKA PROPOSISI (Aljabar Boolean):
#   p = semua kolom sudah diisi
#   t = username terdaftar di database
#   q = password yang diinput cocok (sesuai hash)   <- dicek PERTAMA
#   r = role yang dipilih sesuai dengan akun         <- dicek KEDUA
#   s = akun dalam keadaan aktif
#
#   L = p ∧ t ∧ q ∧ r ∧ s
#   Login HANYA berhasil jika L bernilai TRUE
#   (artinya kelima proposisi harus benar semua)
# ----------------------------------------------------------
@app.route("/login", methods=["POST"])
def login():
    data     = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    role     = data.get("role", "").strip()

    # --- Proposisi p: semua kolom terisi ---
    p = bool(username) and bool(password) and bool(role)

    # --- Proposisi t: username terdaftar di database ---
    # (hanya dicek jika p True, supaya tidak ada error lookup data kosong)
    user = DATABASE.get(username) if p else None
    q = user is not None

    # --- Proposisi q: password cocok dengan hash di database ---
    r = q and (user["password"] == hash_password(password))

    # --- Proposisi r: role sesuai dengan akun ---
    s = q and r and (user["role"] == role)

    # --- Proposisi s: akun dalam keadaan aktif ---
    t = q and r and s and user["aktif"]

    # ----------------------------------------------------------
    # KONJUNGSI UTAMA: L = p ∧ t ∧ q ∧ r ∧ s
    # ----------------------------------------------------------
    L = p and q and r and s and t

    if not L:
        # L bernilai False -> tentukan proposisi mana yang gagal
        # untuk memberi pesan error yang spesifik ke pengguna
        if not p:
            pesan = "Semua kolom wajib diisi."
        elif not q:
            pesan = "Username tidak terdaftar di sistem."
        elif not r:
            pesan = "Password salah."
        elif not s:
            pesan = "Role tidak sesuai dengan akun ini."
        else:  # not s
            pesan = "Akun kamu nonaktif. Hubungi administrator."

        return jsonify({"ok": False, "pesan": pesan})

    # ----------------------------------------------------------
    # L bernilai TRUE -> semua validasi lolos, buat kode OTP 6 digit
    # ----------------------------------------------------------
    otp = random.randint(100000, 999999)

    # Simpan OTP dan waktu pembuatan ke session (aman di server)
    session["username"] = username
    session["otp"]      = otp
    session["otp_time"] = time.time()  # waktu saat ini dalam detik

    return jsonify({"ok": True, "otp": otp})


# ----------------------------------------------------------
# ROUTE: Verifikasi OTP
# Menerima kode OTP yang diketik pengguna
# Mengembalikan data profil jika OTP benar dan belum expired
# ----------------------------------------------------------
@app.route("/verifikasi-otp", methods=["POST"])
def verifikasi_otp():
    data      = request.get_json()
    otp_input = data.get("otp", "").strip()

    # Ambil data OTP dari session
    otp_asli  = session.get("otp")
    otp_time  = session.get("otp_time")
    username  = session.get("username")

    # Pastikan session masih ada (belum logout / expired)
    if not otp_asli or not username:
        return jsonify({"ok": False, "pesan": "Sesi tidak valid. Silakan login ulang."})

    # Cek apakah OTP sudah lewat 30 detik
    if time.time() - otp_time > 30:
        return jsonify({"ok": False, "pesan": "OTP sudah expired. Silakan login ulang."})

    # Cek kecocokan OTP
    if str(otp_input) != str(otp_asli):
        return jsonify({"ok": False, "pesan": "Kode OTP salah."})

    # OTP benar -> ambil data pengguna untuk ditampilkan
    user = DATABASE[username]
    hak  = ", ".join(HAK_AKSES[user["role"]])

    # Bersihkan OTP dari session setelah berhasil
    session.pop("otp", None)
    session.pop("otp_time", None)

    return jsonify({
        "ok"      : True,
        "nama"    : user["nama"],
        "username": username,
        "role"    : user["role"],
        "hak"     : hak,
    })


# ----------------------------------------------------------
# ROUTE: Logout
# Menghapus semua data session pengguna
# ----------------------------------------------------------
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


# ----------------------------------------------------------
# JALANKAN SERVER
# debug=True -> error ditampilkan di browser (khusus development)
# ----------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))