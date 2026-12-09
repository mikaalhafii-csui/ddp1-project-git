import json
import os
from datetime import datetime

import streamlit as st

from models import SlotParkir, ZonaParkir

DATA_FILE = "parking_data.json"


class StorageConfigurationError(RuntimeError):
    pass


class ConcurrentUpdateError(RuntimeError):
    pass


def init_default_zonas():
    return {
        "Motor Gedung Baru": ZonaParkir(
            "Motor Gedung Baru", "GB", 20, tarif_per_jam=2000
        ),
        "Motor Gedung Lama": ZonaParkir(
            "Motor Gedung Lama", "GL", 15, tarif_per_jam=2000
        ),
        "Mobil Fasilkom": ZonaParkir(
            "Mobil Fasilkom", "MB", 10, tarif_per_jam=3000
        ),
    }


@st.cache_resource
def _supabase_client():
    try:
        settings = st.secrets["supabase"]
        url = settings["url"]
        key = settings["service_role_key"]
    except (KeyError, FileNotFoundError) as exc:
        raise StorageConfigurationError(
            "Supabase belum dikonfigurasi. Tambahkan [supabase] url dan "
            "service_role_key di Streamlit Secrets; lihat README."
        ) from exc

    if not url or not key:
        raise StorageConfigurationError(
            "Supabase url dan service_role_key tidak boleh kosong."
        )

    from supabase import create_client

    return create_client(url, key)


def _serialize_state(zonas, riwayat):
    # Simpan data dalam format JSON, bukan sebagai objek model Python.
    return {
        "zonas": {
            nama: {
                "prefix": zona.prefix,
                "tarif_per_jam": zona.tarif_per_jam,
                "slots": [slot.to_dict() for slot in zona.slots],
            }
            for nama, zona in zonas.items()
        },
        "riwayat": riwayat,
    }


def _deserialize_state(state):
    # Bentuk kembali objek model dari salinan data bersama di database.
    zonas = {}
    for nama, zona_data in state["zonas"].items():
        tarif = zona_data.get("tarif_per_jam", 3000 if "Mobil" in nama else 2000)
        zona = ZonaParkir(nama, zona_data["prefix"], 0, tarif_per_jam=tarif)
        zona.slots = [
            SlotParkir(
                item["kode_slot"],
                item.get("kendaraan"),
                item.get("waktu_masuk"),
                item.get("status", "available"),
            )
            for item in zona_data["slots"]
        ]
        zonas[nama] = zona
    return zonas, state.get("riwayat", [])


def _initial_state():
    if not os.path.exists(DATA_FILE):
        return _serialize_state(init_default_zonas(), [])
    with open(DATA_FILE, "r", encoding="utf-8") as data_file:
        return json.load(data_file)


def load_data():
    client = _supabase_client()
    response = _load_state_row(client)
    if not response.data:
        client.rpc(
            "initialize_parking_state",
            {"p_state": _initial_state()},
        ).execute()
        response = _load_state_row(client)
    if not response.data:
        raise RuntimeError(
            "State parkir belum tersedia. Pastikan supabase/schema.sql sudah dijalankan."
        )

    row = response.data[0]
    zonas, riwayat = _deserialize_state(row["state"])
    return zonas, riwayat, int(row["version"])


def _load_state_row(client):
    return (
        client.table("parking_state")
        .select("state, version")
        .eq("id", 1)
        .limit(1)
        .execute()
    )


def save_data(zonas, riwayat, expected_version):
    # RPC database membandingkan versi dan menyimpan data secara atomik.
    response = _supabase_client().rpc(
        "save_parking_state",
        {
            "p_expected_version": expected_version,
            "p_state": _serialize_state(zonas, riwayat),
        },
    ).execute()
    result = response.data
    if not isinstance(result, dict):
        raise RuntimeError("Supabase mengembalikan respons state yang tidak valid.")
    if not result.get("saved"):
        raise ConcurrentUpdateError(
            "Data parkir berubah di sesi lain. Data terbaru sudah dimuat; "
            "ulangi tindakan setelah memeriksa kondisi slot."
        )
    return int(result["version"])


def submit_report(kategori, lokasi, deskripsi):
    response = _supabase_client().table("parking_reports").insert(
        {
            "category": kategori,
            "location": lokasi,
            "description": deskripsi,
            "status": "new",
        }
    ).execute()
    return response.data


def load_reports():
    response = (
        _supabase_client()
        .table("parking_reports")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data


def update_report(report_id, status, admin_note):
    response = (
        _supabase_client()
        .table("parking_reports")
        .update(
            {
                "status": status,
                "admin_note": admin_note,
                "updated_at": datetime.now().astimezone().isoformat(),
            }
        )
        .eq("id", report_id)
        .select("id")
        .execute()
    )
    if not response.data:
        raise ValueError("Laporan tidak ditemukan atau gagal diperbarui.")
