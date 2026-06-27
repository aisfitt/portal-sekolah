/**
 * main.js - Logika Frontend Portal Sekolah
 * ==========================================
 * File ini mengurus:
 *   - Navigasi antar halaman (login → otp → sukses)
 *   - Mengirim data ke server Flask via fetch()
 *   - Menampilkan error dan pesan ke pengguna
 *   - Timer countdown OTP
 */


// ----------------------------------------------------------
// VARIABEL GLOBAL
// Menyimpan ID interval timer agar bisa dihentikan kapanpun
// ----------------------------------------------------------
let intervalTimer = null;


// ==========================================================
// BAGIAN 1: NAVIGASI HALAMAN
// Hanya satu halaman yang tampil pada satu waktu
// ==========================================================

/**
 * Menampilkan halaman tertentu, menyembunyikan sisanya.
 * @param {string} idHalaman - ID elemen halaman yang ingin ditampilkan
 */
function tampilkanHalaman(idHalaman) {
  // Sembunyikan semua halaman dulu
  document.querySelectorAll(".page").forEach(halaman => {
    halaman.classList.add("hidden");
    halaman.classList.remove("block");
  });

  // Tampilkan hanya halaman yang dipilih
  const halamanAktif = document.getElementById(idHalaman);
  halamanAktif.classList.remove("hidden");
  halamanAktif.classList.add("block");
}


// ==========================================================
// BAGIAN 2: TAMPILKAN / SEMBUNYIKAN PESAN ERROR
// ==========================================================

/**
 * Menampilkan pesan error pada elemen tertentu.
 * @param {string} idElemen - ID kotak error
 * @param {string} pesan    - Teks error yang ditampilkan
 */
function tampilkanError(idElemen, pesan) {
  const el = document.getElementById(idElemen);
  el.textContent = pesan;
  el.classList.remove("hidden");
}

/**
 * Menyembunyikan kotak error.
 * @param {string} idElemen - ID kotak error yang ingin disembunyikan
 */
function sembunyikanError(idElemen) {
  const el = document.getElementById(idElemen);
  el.textContent = "";
  el.classList.add("hidden");
}


// ==========================================================
// BAGIAN 3: TOGGLE PASSWORD (lihat / sembunyikan)
// ==========================================================

/**
 * Mengganti tipe input password antara 'text' dan 'password'.
 * Dipanggil saat tombol 👁 diklik.
 */
function togglePassword() {
  const inputPassword = document.getElementById("password");
  inputPassword.type = inputPassword.type === "password" ? "text" : "password";
}


// ==========================================================
// BAGIAN 4: PROSES LOGIN
// Mengirim data form ke server, lalu menampilkan OTP jika valid
// ==========================================================

async function prosesLogin() {
  sembunyikanError("error-login");

  // Ambil nilai dari form
  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value.trim();
  const role     = document.getElementById("role").value;

  // Kirim data ke endpoint /login di Flask
  const response = await fetch("/login", {
    method : "POST",
    headers: { "Content-Type": "application/json" },
    body   : JSON.stringify({ username, password, role }),
  });

  const hasil = await response.json();

  if (!hasil.ok) {
    // Server menolak → tampilkan pesan error
    tampilkanError("error-login", hasil.pesan);
    return;
  }

  // Login berhasil → tampilkan OTP dan mulai timer
  document.getElementById("otp-display").textContent = hasil.otp;
  mulaiTimer();
  tampilkanHalaman("page-otp");
}


// ==========================================================
// BAGIAN 5: TIMER COUNTDOWN OTP (30 detik)
// ==========================================================

/**
 * Memulai timer 30 detik.
 * Saat 10 detik terakhir, dot berubah merah.
 * Saat habis, kode OTP disembunyikan.
 */
function mulaiTimer() {
  // Hentikan timer sebelumnya jika ada
  clearInterval(intervalTimer);

  let sisaDetik = 30;
  document.getElementById("timer-count").textContent = sisaDetik;
  document.getElementById("timer-dot").className =
    "w-2 h-2 rounded-full bg-emerald-500 animate-pulse";

  intervalTimer = setInterval(() => {
    sisaDetik--;
    document.getElementById("timer-count").textContent = sisaDetik;

    // Ubah dot ke merah saat ≤ 10 detik tersisa
    if (sisaDetik <= 10) {
      document.getElementById("timer-dot").className =
        "w-2 h-2 rounded-full bg-red-500 animate-pulse";
    }

    // Timer habis → sembunyikan kode OTP
    if (sisaDetik <= 0) {
      clearInterval(intervalTimer);
      document.getElementById("otp-display").textContent = "------";
      document.getElementById("timer-count").textContent = "0";
    }
  }, 1000); // dijalankan setiap 1000ms = 1 detik
}


// ==========================================================
// BAGIAN 6: VERIFIKASI OTP
// Mengirim kode OTP yang diketik pengguna ke server
// ==========================================================

async function verifikasiOTP() {
  sembunyikanError("error-otp");

  const otpDiketik = document.getElementById("otp-input").value.trim();

  if (!otpDiketik) {
    tampilkanError("error-otp", "Masukkan kode OTP terlebih dahulu.");
    return;
  }

  // Kirim OTP ke endpoint /verifikasi-otp di Flask
  const response = await fetch("/verifikasi-otp", {
    method : "POST",
    headers: { "Content-Type": "application/json" },
    body   : JSON.stringify({ otp: otpDiketik }),
  });

  const hasil = await response.json();

  if (!hasil.ok) {
    // OTP salah atau expired
    tampilkanError("error-otp", hasil.pesan);
    return;
  }

  // OTP benar → hentikan timer dan tampilkan data pengguna
  clearInterval(intervalTimer);

  // Isi tabel profil pengguna di halaman sukses
  document.getElementById("res-nama").textContent     = hasil.nama;
  document.getElementById("res-username").textContent = hasil.username;
  document.getElementById("res-role").textContent     =
    hasil.role.charAt(0).toUpperCase() + hasil.role.slice(1).replace("_", " ");
  document.getElementById("res-hak").textContent      = hasil.hak;

  tampilkanHalaman("page-success");
}


// ==========================================================
// BAGIAN 7: KEMBALI KE LOGIN & LOGOUT
// ==========================================================

/**
 * Kembali dari halaman OTP ke halaman Login.
 * Timer dihentikan, input OTP dibersihkan.
 */
function kembaliKeLogin() {
  clearInterval(intervalTimer);
  document.getElementById("otp-input").value = "";
  sembunyikanError("error-otp");
  tampilkanHalaman("page-login");
}

/**
 * Logout: membersihkan semua input & session, kembali ke Login.
 */
async function logout() {
  // Beritahu server untuk hapus session
  await fetch("/logout", { method: "POST" });

  // Bersihkan semua input di sisi browser
  clearInterval(intervalTimer);
  document.getElementById("username").value  = "";
  document.getElementById("password").value  = "";
  document.getElementById("role").value      = "";
  document.getElementById("otp-input").value = "";

  tampilkanHalaman("page-login");
}
