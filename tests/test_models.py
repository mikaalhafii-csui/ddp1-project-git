import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from analytics import buat_dataframe_kepadatan
from models import (
    SlotParkir,
    ZonaParkir,
    cari_kendaraan,
    normalisasi_plat,
    pindahkan_kendaraan,
    samarkan_plat,
)


class PlateValidationTests(unittest.TestCase):
    def test_normalizes_case_and_whitespace(self):
        self.assertEqual(normalisasi_plat("  b   1234  xyz "), "B 1234 XYZ")

    def test_rejects_invalid_plate_formats(self):
        for plate in ("", "B XYZ 1234", "B-1234-XYZ", "1234 XYZ", "B 12345 XYZ"):
            with self.subTest(plate=plate):
                with self.assertRaises(ValueError):
                    normalisasi_plat(plate)

    def test_masks_the_numeric_middle_for_public_display(self):
        self.assertEqual(samarkan_plat("b 1234 xyz"), "B 1*** XYZ")


class ParkingSlotTests(unittest.TestCase):
    def test_occupied_and_restricted_slots_are_not_available(self):
        zone = ZonaParkir("Test", "TS", 3)
        zone.slots[1].ubah_status("blocked")
        zone.slots[2].ubah_status("reserved")
        self.assertEqual(zone.hitung_kosong(), 1)

    def test_checkin_skips_blocked_and_reserved_slots(self):
        zone = ZonaParkir("Test", "TS", 3)
        zone.slots[0].ubah_status("blocked")
        zone.slots[1].ubah_status("reserved")
        success, _ = zone.kendaraan_masuk("B 1234 XYZ")
        self.assertTrue(success)
        self.assertEqual(zone.slots[2].kendaraan, "B 1234 XYZ")

    def test_duplicate_plate_is_rejected_after_normalization(self):
        zone = ZonaParkir("Test", "TS", 2)
        self.assertTrue(zone.kendaraan_masuk("b 1234 xyz")[0])
        self.assertFalse(zone.kendaraan_masuk(" B1234XYZ ")[0])
        self.assertEqual(zone.hitung_terisi(), 1)

    def test_relocation_preserves_entry_time_and_rejects_unavailable_target(self):
        source_zone = ZonaParkir("Source", "SC", 1)
        target_zone = ZonaParkir("Target", "TG", 2)
        source = source_zone.slots[0]
        source.isi_slot("B 1234 XYZ")
        source.waktu_masuk = (
            datetime.now() - timedelta(hours=2)
        ).strftime("%Y-%m-%d %H:%M:%S")
        entry_time = source.waktu_masuk
        zones = {"Source": source_zone, "Target": target_zone}

        self.assertTrue(pindahkan_kendaraan(zones, "SC-01", "TG-01"))
        self.assertEqual(target_zone.slots[0].kendaraan, "B 1234 XYZ")
        self.assertEqual(target_zone.slots[0].waktu_masuk, entry_time)
        self.assertIsNone(source.kendaraan)

    def test_relocation_rejects_a_different_vehicle_zone(self):
        source_zone = ZonaParkir("Motor Gedung Baru", "GB", 1)
        target_zone = ZonaParkir("Mobil Fasilkom", "MB", 1)
        source_zone.slots[0].isi_slot("B 1234 XYZ")
        zones = {"Motor Gedung Baru": source_zone, "Mobil Fasilkom": target_zone}

        with self.assertRaises(ValueError):
            pindahkan_kendaraan(zones, "GB-01", "MB-01")
        self.assertEqual(source_zone.slots[0].kendaraan, "B 1234 XYZ")
        self.assertIsNone(target_zone.slots[0].kendaraan)

    def test_vehicle_lookup_uses_normalized_plate(self):
        zone = ZonaParkir("Test", "TS", 1)
        zone.slots[0].isi_slot("B 1234 XYZ")
        self.assertEqual(cari_kendaraan({"Test": zone}, "b1234xyz")[0], "Test")

    def test_simulation_does_not_reuse_a_registered_plate(self):
        zone = ZonaParkir("Test", "TS", 1)
        with patch("models.random.randint", side_effect=[1234, 5678, 65]):
            with patch("models.random.choices", return_value=["X", "Y", "Z"]):
                zone.simulasi_ramai(1, ["B 1234 XYZ"])
        self.assertEqual(zone.slots[0].kendaraan, "B 5678 XYZ")

    def test_status_cannot_be_restricted_while_occupied(self):
        slot = SlotParkir("TS-01")
        slot.isi_slot("B 1234 XYZ")
        with self.assertRaises(ValueError):
            slot.ubah_status("blocked")

    def test_analytics_separates_restricted_capacity(self):
        zone = ZonaParkir("Test", "TS", 3)
        zone.slots[0].isi_slot("B 1234 XYZ")
        zone.slots[1].ubah_status("blocked")
        row = buat_dataframe_kepadatan({"Test": zone}).iloc[0]
        self.assertEqual(row["Terisi"], 1)
        self.assertEqual(row["Kosong"], 1)
        self.assertEqual(row["Blocked / VIP"], 1)
        self.assertEqual(row["Kepadatan (%)"], 50.0)


if __name__ == "__main__":
    unittest.main()
