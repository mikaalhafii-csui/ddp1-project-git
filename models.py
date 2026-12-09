import math
import random
import re
from datetime import datetime, timedelta


STATUS_SLOT = {"available", "blocked", "reserved"}
PLATE_PATTERN = re.compile(r"^([A-Z]{1,2})(\d{1,4})([A-Z]{1,3})$")


def normalisasi_plat(plat_nomor):
    # Format baku membuat plat dapat dibandingkan secara konsisten di seluruh alur.
    normalized = re.sub(r"\s+", "", plat_nomor or "").upper()
    match = PLATE_PATTERN.fullmatch(normalized)
    if match is None:
        raise ValueError("Format plat tidak valid. Gunakan format seperti B 1234 XYZ.")
    return f"{match.group(1)} {match.group(2)} {match.group(3)}"


def samarkan_plat(plat_nomor):
    plat = normalisasi_plat(plat_nomor)
    wilayah, angka, akhiran = plat.split()
    return f"{wilayah} {angka[0]}*** {akhiran}"


def cari_kendaraan(zonas, plat_nomor):
    normalized = normalisasi_plat(plat_nomor)
    return next(
        (
            (nama_zona, slot)
            for nama_zona, zona in zonas.items()
            for slot in zona.slots
            if slot.kendaraan == normalized
        ),
        None,
    )


def pindahkan_kendaraan(zonas, kode_sumber, kode_tujuan):
    slots = {
        slot.kode_slot: (nama_zona, slot)
        for nama_zona, zona in zonas.items()
        for slot in zona.slots
    }
    source_entry = slots.get(kode_sumber)
    target_entry = slots.get(kode_tujuan)
    if source_entry is None or target_entry is None:
        raise ValueError("Slot sumber atau tujuan tidak ditemukan.")
    source_zone, source = source_entry
    target_zone, target = target_entry
    if source is target:
        return False
    if source.kendaraan is None:
        raise ValueError("Slot sumber tidak berisi kendaraan.")
    if target.kendaraan is not None or target.status != "available":
        raise ValueError("Slot tujuan harus kosong dan berstatus tersedia.")
    if ("Mobil" in source_zone) != ("Mobil" in target_zone):
        raise ValueError("Kendaraan hanya dapat dipindahkan ke zona dengan jenis kendaraan yang sama.")

    # Waktu masuk ikut dipindahkan agar relokasi tidak memulai ulang hitungan biaya.
    target.kendaraan = source.kendaraan
    target.waktu_masuk = source.waktu_masuk
    source.kendaraan = None
    source.waktu_masuk = None
    return True


class SlotParkir:
    def __init__(self, kode_slot, kendaraan=None, waktu_masuk=None, status="available"):
        if status not in STATUS_SLOT:
            raise ValueError(f"Status slot tidak dikenal: {status}")
        self.kode_slot = kode_slot
        self.kendaraan = normalisasi_plat(kendaraan) if kendaraan else None
        self.waktu_masuk = waktu_masuk
        self.status = status
        if self.kendaraan is not None:
            self.status = "available"

    def isi_slot(self, plat_nomor):
        if self.status != "available":
            raise ValueError("Kendaraan hanya dapat ditempatkan pada slot tersedia.")
        if self.kendaraan is not None:
            raise ValueError("Slot sudah terisi.")
        self.kendaraan = normalisasi_plat(plat_nomor)
        self.waktu_masuk = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def kosongkan_slot(self):
        plat_keluar = self.kendaraan
        waktu_awal = self.waktu_masuk
        self.kendaraan = None
        self.waktu_masuk = None
        return plat_keluar, waktu_awal

    def ubah_status(self, status):
        if status not in STATUS_SLOT:
            raise ValueError("Pilih status slot yang valid.")
        if self.kendaraan is not None and status != "available":
            raise ValueError("Keluarkan kendaraan sebelum memblokir atau mereservasi slot.")
        self.status = status

    def hitung_biaya(self, tarif_per_jam):
        if self.waktu_masuk is None:
            return 0, 0
        waktu_awal = datetime.strptime(self.waktu_masuk, "%Y-%m-%d %H:%M:%S")
        selisih_detik = (datetime.now() - waktu_awal).total_seconds()
        durasi_jam = max(1, math.ceil(selisih_detik / 3600))
        total_biaya = durasi_jam * tarif_per_jam
        return durasi_jam, total_biaya

    def hitung_durasi_detik(self):
        if self.waktu_masuk is None:
            return 0
        waktu_awal = datetime.strptime(self.waktu_masuk, "%Y-%m-%d %H:%M:%S")
        return max(0, int((datetime.now() - waktu_awal).total_seconds()))

    def format_durasi_timer(self):
        total_detik = self.hitung_durasi_detik()
        jam = total_detik // 3600
        sisa_detik = total_detik % 3600
        menit = sisa_detik // 60
        detik = sisa_detik % 60
        return f"{jam:02d}j {menit:02d}m {detik:02d}d"

    def to_dict(self):
        return {
            "kode_slot": self.kode_slot,
            "kendaraan": self.kendaraan,
            "waktu_masuk": self.waktu_masuk,
            "status": self.status,
        }


class ZonaParkir:
    def __init__(self, nama_zona, prefix, kapasitas, tarif_per_jam=2000):
        self.nama_zona = nama_zona
        self.prefix = prefix
        self.tarif_per_jam = tarif_per_jam
        self.slots = [SlotParkir(f"{prefix}-{i:02d}") for i in range(1, kapasitas + 1)]

    def hitung_kosong(self):
        return sum(
            1 for slot in self.slots
            if slot.kendaraan is None and slot.status == "available"
        )

    def hitung_terisi(self):
        return sum(1 for slot in self.slots if slot.kendaraan is not None)

    def kendaraan_masuk(self, plat_nomor):
        try:
            plat_nomor = normalisasi_plat(plat_nomor)
        except ValueError as exc:
            return False, str(exc)
        for slot in self.slots:
            if slot.kendaraan == plat_nomor:
                return False, f"Kendaraan {plat_nomor} sudah terparkir di slot {slot.kode_slot}!"

        for slot in self.slots:
            if slot.kendaraan is None and slot.status == "available":
                slot.isi_slot(plat_nomor)
                return True, f"Berhasil masuk ke {self.nama_zona} (Slot {slot.kode_slot})"

        return False, f"{self.nama_zona} tidak memiliki slot tersedia."

    def kendaraan_keluar(self, plat_nomor):
        try:
            plat_nomor = normalisasi_plat(plat_nomor)
        except ValueError as exc:
            return False, str(exc)

        for slot in self.slots:
            if slot.kendaraan == plat_nomor:
                _, total_biaya = slot.hitung_biaya(self.tarif_per_jam)
                plat, waktu_masuk = slot.kosongkan_slot()
                waktu_keluar_dt = datetime.now()
                waktu_keluar = waktu_keluar_dt.strftime("%Y-%m-%d %H:%M:%S")
                waktu_awal_dt = datetime.strptime(waktu_masuk, "%Y-%m-%d %H:%M:%S")
                total_detik = max(
                    0, int((waktu_keluar_dt - waktu_awal_dt).total_seconds())
                )
                jam_aktual = total_detik // 3600
                menit_aktual = (total_detik % 3600) // 60
                durasi_aktual_teks = f"{jam_aktual} jam {menit_aktual} menit"
                return True, {
                    "Plat Nomor": plat,
                    "Zona": self.nama_zona,
                    "Slot": slot.kode_slot,
                    "Waktu Masuk": waktu_masuk,
                    "Durasi": durasi_aktual_teks,
                    "Waktu Keluar": waktu_keluar,
                    "Biaya": f"Rp{total_biaya:,}".replace(",", "."),
                }
        return False, f"Kendaraan {plat_nomor} tidak ditemukan di {self.nama_zona}."

    def simulasi_ramai(self, jumlah_kendaraan, plat_terdaftar=()):
        slot_kosong = [
            slot for slot in self.slots
            if slot.kendaraan is None and slot.status == "available"
        ]
        jumlah_isi = min(jumlah_kendaraan, len(slot_kosong))
        huruf = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        used_plates = set(plat_terdaftar)
        used_plates.update(
            slot.kendaraan
            for slot in self.slots
            if slot.kendaraan is not None
        )

        for slot in random.sample(slot_kosong, jumlah_isi):
            while True:
                angka = random.randint(1000, 9999)
                kode_belakang = "".join(random.choices(huruf, k=3))
                plat_acak = f"B {angka} {kode_belakang}"
                if plat_acak not in used_plates:
                    used_plates.add(plat_acak)
                    break
            slot.isi_slot(plat_acak)
            menit_mundur = random.randint(65, 250)
            waktu_simulasi = datetime.now() - timedelta(minutes=menit_mundur)
            slot.waktu_masuk = waktu_simulasi.strftime("%Y-%m-%d %H:%M:%S")
        return jumlah_isi
