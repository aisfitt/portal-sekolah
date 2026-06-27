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
import hashlib
import random
import time

app = Flask(__name__)
app.secret_key = "ganti_dengan_kunci_rahasia_yang_aman"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


HAK_AKSES = {
    "admin"     : ["manage", "read", "write", "delete"],
    "guru"      : ["read", "write"],
    "siswa"     : ["read"],
    "orang_tua" : ["read"],
}

DATABASE = {
    "admin01"   : { "password": hash_password("admin123"),  "role": "admin",     "aktif": True,  "nama": "Administrator" },
    "bu_sari"   : { "password": hash_password("guru456"),   "role": "guru",      "aktif": True,  "nama": "Bu Sari" },
    "pak_budi"  : { "password": hash_password("guru789"),   "role": "guru",      "aktif": False, "nama": "Pak Budi" },
    "andi"      : { "password": hash_password("siswa111"),  "role": "siswa",     "aktif": True,  "nama": "Andi Pratama" },
    "nina"      : { "password": hash_password("siswa222"),  "role": "siswa",     "aktif": True,  "nama": "Nina Sari" },
    "ayah_andi" : { "password": hash_password("ortu333"),   "role": "orang_tua", "aktif": True,  "nama": "Ayah Andi" },
}


@app.route("/")
def index():
    return render_template("index.html")


# ----------------------------------------------------------
# ROUTE: Proses Login (Tahap 1)
#
# LOGIKA PROPOSISI:
#   p = semua kolom terisi
#   q = username terdaftar di database
#   r = password cocok (SHA-256)
#   s = role sesuai dengan akun
#   t = akun dalam keadaan aktif
#
#   L1 = p ∧ q ∧ r ∧ s ∧ t
#   Jika L1 TRUE → generate & kirim OTP ke pengguna
# ----------------------------------------------------------
@app.route("/login", methods=["POST"])
def login():
    data     = request.get_json()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    role     = data.get("role", "").strip()

    p = bool(username) and bool(password) and bool(role)
    user = DATABASE.get(username) if p else None
    q = user is not None
    r = q and (user["password"] == hash_password(password))
    s = r and (user["role"] == role)
    t = s and user["aktif"]

    L1 = p and q and r and s and t

    if not L1:
        if not p:   pesan = "Semua kolom wajib diisi."
        elif not q: pesan = "Username tidak terdaftar di sistem."
        elif not r: pesan = "Password salah."
        elif not s: pesan = "Role tidak sesuai dengan akun ini."
        else:       pesan = "Akun kamu nonaktif. Hubungi administrator."
        return jsonify({"ok": False, "pesan": pesan})

    otp = random.randint(100000, 999999)
    session["username"] = username
    session["otp"]      = otp
    session["otp_time"] = time.time()

    return jsonify({"ok": True, "otp": otp})


# ----------------------------------------------------------
# ROUTE: Verifikasi OTP (Tahap 2)
#
# LOGIKA PROPOSISI:
#   u = kode OTP yang diinput cocok
#   v = OTP belum expired (< 30 detik)
#
#   L2 = u ∧ v
#   Login SAH jika L1 ∧ L2 TRUE (kedua tahap lolos)
# ----------------------------------------------------------
@app.route("/verifikasi-otp", methods=["POST"])
def verifikasi_otp():
    data      = request.get_json()
    otp_input = data.get("otp", "").strip()

    otp_asli  = session.get("otp")
    otp_time  = session.get("otp_time")
    username  = session.get("username")

    if not otp_asli or not username:
        return jsonify({"ok": False, "pesan": "Sesi tidak valid. Silakan login ulang."})

    v = (time.time() - otp_time) <= 30
    u = str(otp_input) == str(otp_asli)
    L2 = u and v

    if not L2:
        if not v: pesan = "OTP sudah expired. Silakan login ulang."
        else:     pesan = "Kode OTP salah."
        return jsonify({"ok": False, "pesan": pesan})

    user = DATABASE[username]
    hak  = ", ".join(HAK_AKSES[user["role"]])

    session.pop("otp", None)
    session.pop("otp_time", None)

    return jsonify({
        "ok"      : True,
        "nama"    : user["nama"],
        "username": username,
        "role"    : user["role"],
        "hak"     : hak,
    })


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))