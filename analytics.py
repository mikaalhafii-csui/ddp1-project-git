import pandas as pd

def buat_dataframe_kepadatan(zonas):
    data = []
    for nama, zona in zonas.items():
        total = len(zona.slots)
        terisi = zona.hitung_terisi()
        kosong = zona.hitung_kosong()
        dibatasi = sum(
            1
            for slot in zona.slots
            if slot.kendaraan is None and slot.status != "available"
        )
        # Slot yang diblokir atau dipesan tidak dihitung sebagai kapasitas parkir aktif.
        kapasitas_aktif = total - dibatasi
        persentase = round((terisi / kapasitas_aktif) * 100, 1) if kapasitas_aktif else 0
        data.append({
            "Zona Parkir": nama,
            "Terisi": terisi,
            "Kosong": kosong,
            "Blocked / VIP": dibatasi,
            "Kepadatan (%)": persentase
        })
    return pd.DataFrame(data)
