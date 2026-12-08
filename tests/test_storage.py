import unittest
from unittest.mock import Mock, patch

from storage import (
    ConcurrentUpdateError,
    _serialize_state,
    init_default_zonas,
    load_data,
    save_data,
)


class SupabaseStorageTests(unittest.TestCase):
    def test_round_trip_preserves_vehicle_and_restricted_status(self):
        zones = init_default_zonas()
        zones["Motor Gedung Baru"].slots[0].isi_slot("b 1234 xyz")
        zones["Motor Gedung Baru"].slots[1].ubah_status("reserved")
        state = _serialize_state(zones, [])

        client = Mock()
        client.rpc.return_value.execute.return_value.data = None
        query = client.table.return_value.select.return_value.eq.return_value.limit.return_value
        query.execute.return_value.data = [{"state": state, "version": 4}]

        with patch("storage._supabase_client", return_value=client):
            restored_zones, restored_history, version = load_data()

        restored = restored_zones["Motor Gedung Baru"]
        self.assertEqual(restored.slots[0].kendaraan, "B 1234 XYZ")
        self.assertEqual(restored.slots[1].status, "reserved")
        self.assertEqual(restored_history, [])
        self.assertEqual(version, 4)
        client.rpc.assert_not_called()

    def test_compare_and_swap_rejects_stale_updates(self):
        zones = init_default_zonas()
        client = Mock()
        client.rpc.return_value.execute.return_value.data = {
            "saved": False,
            "version": 7,
        }

        with patch("storage._supabase_client", return_value=client):
            with self.assertRaises(ConcurrentUpdateError):
                save_data(zones, [], expected_version=6)

    def test_compare_and_swap_returns_new_version(self):
        zones = init_default_zonas()
        client = Mock()
        client.rpc.return_value.execute.return_value.data = {
            "saved": True,
            "version": 8,
        }

        with patch("storage._supabase_client", return_value=client):
            version = save_data(zones, [], expected_version=7)

        self.assertEqual(version, 8)


if __name__ == "__main__":
    unittest.main()
