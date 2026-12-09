# BAGIAN 1: LIBRARY, KONFIGURASI, DAN KONSTANTA APLIKASI
import base64
import hmac
import io
import os
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
from PIL import Image
from streamlit_sortables import sort_items

from analytics import buat_dataframe_kepadatan
from models import (
    cari_kendaraan,
    normalisasi_plat,
    pindahkan_kendaraan,
    samarkan_plat,
)
from storage import init_default_zonas
from storage import (
    ConcurrentUpdateError,
    StorageConfigurationError,
    load_data,
    load_reports,
    save_data,
    submit_report,
    update_report,
)


st.set_page_config(
    page_title="Smart Parking Monitor - Fasilkom UI",
    page_icon="P",
    layout="wide",
)

OVERSTAY_SECONDS = 12 * 60 * 60
REPORT_CATEGORIES = [
    "Parkir menghalangi jalan",
    "Data status slot tidak sesuai",
    "Fasilitas parkir rusak",
    "Lainnya",
]
REPORT_STATUSES = {
    "new": "Baru",
    "reviewing": "Sedang ditangani",
    "resolved": "Selesai",
}


# BAGIAN 2: PERSIAPAN ASET GAMBAR DAN TAMPILAN
@st.cache_data
def image_base64(path):
    if not os.path.exists(path):
        return ""
    image = Image.open(path).convert("RGBA")
    bounds = image.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError(f"Gambar tidak memiliki piksel terlihat: {path}")
    left, top, right, bottom = bounds
    bounds = (
        max(0, left - 2),
        max(0, top - 2),
        min(image.width, right + 2),
        min(image.height, bottom + 2),
    )
    buffer = io.BytesIO()
    image.crop(bounds).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


@st.cache_data
def transparent_image_base64(path):
    if not os.path.exists(path):
        return ""
    image = Image.open(path).convert("RGBA")
    pixels = []
    source_pixels = (
        image.get_flattened_data()
        if hasattr(image, "get_flattened_data")
        else image.getdata()
    )
    pixels = []
    for red, green, blue, alpha in source_pixels:
        if red > 235 and green > 235 and blue > 235:
            pixels.append((255, 255, 255, 0))
        else:
            pixels.append((red, green, blue, alpha))
    image.putdata(pixels)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


NAV_ICONS = {
    "Home": image_base64("assets/home.png"),
    "Parking Slot": image_base64("assets/parking.png"),
    "Parking History": image_base64("assets/history.png"),
    "Data & Analytics": image_base64("assets/analytics.png"),
    "Report Problem": image_base64("assets/megaphone.png"),
}
VEHICLE_ICONS = {
    "motor": transparent_image_base64("assets/motor.png"),
    "mobil": transparent_image_base64("assets/mobil.png"),
}


st.markdown(
    """
<style>
.stApp { background: #F8FAFC; }
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F1F5F9 0%, #FFFFFF 65%);
    border-right: 1px solid #E2E8F0;
}
section[data-testid="stSidebar"] img[alt="Logo"] {
    height: 44px !important; width: auto !important; max-width: 120px;
    object-fit: contain;
}
header[data-testid="stHeader"]::before {
    content: "Smart Parking Monitor - Fasilkom UI";
    position: absolute; top: 50%; left: 10rem;
    transform: translateY(-50%); max-width: calc(100vw - 310px);
    overflow: hidden; color: #0F172A; font-size: 1rem; font-weight: 700;
    text-overflow: ellipsis; white-space: nowrap; pointer-events: none;
}
body:has(button[aria-label="Collapse sidebar"]) header[data-testid="stHeader"]::before {
    left: 1.25rem; max-width: calc(100vw - 470px);
}
@media (max-width: 760px) {
    body:has(button[aria-label="Collapse sidebar"]) header[data-testid="stHeader"]::before {
        display: none;
    }
}
section[data-testid="stSidebar"][data-collapsed="true"] {
    position: fixed !important; top: 60px !important; left: 0 !important;
    width: 68px !important; min-width: 68px !important;
    height: calc(100vh - 60px) !important; transform: translateX(0) !important;
    overflow: hidden !important; z-index: 1000;
    box-shadow: 2px 0 12px rgba(15, 23, 42, 0.12);
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stSidebarContent"] {
    box-sizing: border-box; width: 68px !important; min-width: 68px !important;
    height: calc(100vh - 60px) !important; padding: 0 6px !important;
    overflow: hidden !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stSidebarHeader"],
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stExpander"],
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stDivider"],
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stAlert"] {
    display: none !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stSidebarUserContent"] {
    box-sizing: border-box; width: 56px !important; padding: 8px 0 !important;
    overflow: hidden !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:not(:has(> div[data-testid="stRadio"])) {
    display: none !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stElementContainer"]:has(> div[data-testid="stRadio"]),
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stRadio"],
section[data-testid="stSidebar"][data-collapsed="true"] [role="radiogroup"] {
    box-sizing: border-box; width: 56px !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [role="radiogroup"] {
    align-items: center; gap: 8px;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {
    display: flex; flex-direction: column; align-items: stretch;
    gap: 7px; width: 100%; list-style: none; padding: 0; margin: 0;
}
section[data-testid="stSidebar"][data-collapsed="true"] [role="radiogroup"] {
    align-items: center; gap: 7px; transform: translateX(-10px);
}
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(> div[data-testid="stRadio"]) {
    width: 100%;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"] {
    box-sizing: border-box; display: flex; align-items: center; width: 100%;
    height: 48px; min-height: 48px; flex: 0 0 48px;
    background: #FFFFFF; border: 1px solid #E2E8F0;
    border-radius: 12px; padding: 9px 12px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, .04);
    transition: background-color .18s ease, border-color .18s ease,
        transform .18s ease, box-shadow .18s ease;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {
    background: #F1F5F9; border-color: #94A3B8; transform: translateX(3px);
    box-shadow: 0 4px 10px rgba(15, 23, 42, .08);
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:focus-within {
    outline: 2px solid #60A5FA; outline-offset: 2px;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:checked) {
    background: #DBEAFE; border-color: #93C5FD;
    box-shadow: inset 3px 0 0 #2563EB, 0 3px 10px rgba(37, 99, 235, .08);
    color: #1D4ED8; font-weight: 700;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] input[type="radio"] {
    accent-color: #2563EB;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]::before {
    content: ""; flex: 0 0 26px; width: 26px; height: 26px;
    margin-right: 12px; background-position: center; background-repeat: no-repeat;
    background-size: 22px 22px;
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="0"])::before {
    background-image: url("data:image/png;base64,{{home_icon}}");
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="1"])::before {
    background-image: url("data:image/png;base64,{{parking_icon}}");
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="2"])::before {
    background-image: url("data:image/png;base64,{{history_icon}}");
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="3"])::before {
    background-image: url("data:image/png;base64,{{analytics_icon}}");
}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="4"])::before {
    content: ""; background-image: url("data:image/png;base64,{{report_icon}}");
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stRadioOption"] {
    width: 48px !important; min-width: 48px !important; justify-content: center;
    height: 48px !important; min-height: 48px !important; flex: 0 0 48px;
    padding: 10px !important;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stRadioOption"]::before {
    margin-right: 0; background-size: 22px 22px;
}
section[data-testid="stSidebar"][data-collapsed="true"] [data-testid="stRadioOption"] > div > [data-testid="stMarkdownContainer"] {
    position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0;
    overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap;
}
body:has(section[data-testid="stSidebar"][data-collapsed="true"]) main[data-testid="stMain"] {
    box-sizing: border-box; left: 68px !important; width: calc(100% - 68px);
}
.parking-hero {
    padding: 1.4rem 1.6rem; border-radius: 18px; color: white;
    background: linear-gradient(120deg, #1D4ED8 0%, #0F766E 100%);
    box-shadow: 0 10px 24px rgba(30, 64, 175, .18);
}
.parking-hero h2 { color: white; margin: 0; }
.parking-hero p { color: #E0F2FE; margin: .35rem 0 0; }
.parking-lot {
    background: #334155; border-radius: 18px; padding: 20px;
    border: 4px solid #CBD5E1; box-shadow: 0 8px 20px rgba(15, 23, 42, .12);
    margin-top: 8px;
}
.parking-bay-card {
    height: 205px; background: #475569;
    border-left: 3px solid #F8FAFC; border-right: 3px solid #F8FAFC;
    border-radius: 8px; padding: 10px 8px; display: flex;
    flex-direction: column; justify-content: space-between; align-items: center;
    color: #F8FAFC; box-sizing: border-box;
    transition: transform .18s ease, background-color .18s ease, box-shadow .18s ease;
}
.parking-bay-card.bay-top { border-top: 3px solid #F8FAFC; }
.parking-bay-card.bay-bottom { border-bottom: 3px solid #F8FAFC; }
.parking-bay-card.overstay { outline: 4px solid #F97316; outline-offset: 1px; }
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .parking-bay-card) {
    position: relative;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .parking-bay-card) > div[data-testid="stElementContainer"]:has(button) {
    position: absolute; inset: 0; width: 100%; height: 205px; z-index: 10;
    margin: 0 !important;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .parking-bay-card) > div[data-testid="stElementContainer"]:has(button) button {
    width: 100% !important; height: 205px !important; opacity: 0 !important;
    cursor: pointer !important; padding: 0 !important; margin: 0 !important;
    border: none !important;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .parking-bay-card):hover .parking-bay-card {
    background: #52637A; transform: translateY(-3px);
    box-shadow: 0 8px 16px rgba(0, 0, 0, .35);
}
.wheel-stopper {
    width: 72%; height: 7px; background: #CBD5E1; border-radius: 4px;
    box-shadow: 0 2px 4px rgba(0, 0, 0, .45); flex-shrink: 0;
}
.road-edge-label {
    width: 100%; display: flex; justify-content: space-between;
    align-items: center; padding: 3px 8px; background: rgba(15, 23, 42, .55);
    border-radius: 5px; border: 1px solid rgba(248, 250, 252, .2);
    flex-shrink: 0;
}
.slot-code {
    color: #F8FAFC; font-weight: 800; font-size: .82rem; letter-spacing: .6px;
}
.led-indicator { width: 10px; height: 10px; border-radius: 50%; }
.led-free { background: #10B981; box-shadow: 0 0 8px #10B981; }
.led-busy { background: #EF4444; box-shadow: 0 0 8px #EF4444; }
.led-blocked { background: #94A3B8; box-shadow: 0 0 8px #94A3B8; }
.led-reserved { background: #F59E0B; box-shadow: 0 0 8px #F59E0B; }
.bay-body {
    flex: 1; width: 100%; display: flex; flex-direction: column;
    justify-content: center; align-items: center; gap: 4px;
}
.vehicle-area { height: 76px; display: flex; align-items: center; justify-content: center; }
.vehicle-img {
    height: 74px; width: auto; object-fit: contain;
    filter: drop-shadow(0 5px 6px rgba(0, 0, 0, .55));
}
.rotate-down { transform: rotate(180deg); }
.rotate-up { transform: rotate(0deg); }
.plat-badge {
    background: #0F172A; color: #FFFFFF; font-weight: 800; font-size: .8rem;
    padding: 2px 8px; border-radius: 4px; letter-spacing: .5px;
    border: 1px solid #94A3B8;
}
.timer-pill {
    font-family: monospace; font-size: .72rem; color: #FDE047;
    background: rgba(15, 23, 42, .75); padding: 2px 6px; border-radius: 4px;
}
.empty-mark {
    font-size: 1.7rem; font-weight: 800; color: rgba(248, 250, 252, .16);
    border: 2px dashed rgba(248, 250, 252, .2); width: 44px; height: 44px;
    border-radius: 50%; display: flex; align-items: center; justify-content: center;
}
.empty-text {
    color: #86EFAC; font-weight: 700; font-size: .8rem; letter-spacing: .5px;
}
.empty-text.restricted { color: #FDE68A; }
.empty-sub { color: #CBD5E1; font-size: .68rem; opacity: .75; }
.asphalt-road {
    background: #1E293B; height: 36px; border-radius: 8px;
    margin: 12px 0; display: flex; align-items: center; padding: 0 24px;
}
.road-dashed-line { width: 100%; border-top: 3px dashed #FACC15; opacity: .85; }
.sortable-component {
    display: grid !important; grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px; width: 100%;
}
.sortable-container {
    min-width: 0; border: 1px solid #CBD5E1; border-radius: 10px;
    padding: 4px; background: #F1F5F9;
}
.sortable-container-header {
    font-weight: 800; font-size: .72rem; color: #0F172A; text-align: center;
}
.sortable-container-body { min-height: 48px; }
.sortable-item {
    font-size: .68rem; padding: 6px !important; background: #DBEAFE !important;
    color: #0F172A !important; border-radius: 8px;
}
@media (max-width: 760px) {
    .sortable-component { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 1100px) {
    div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] .parking-bay-card) {
        flex-wrap: wrap !important; row-gap: 24px;
    }
    div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] .parking-bay-card) > div[data-testid="stColumn"] {
        flex: 1 1 180px !important; min-width: 180px !important;
    }
}
@media (prefers-reduced-motion: reduce) {
    section[data-testid="stSidebar"] [data-testid="stRadioOption"] { transition: none; }
}
</style>
""".replace(
        "{{home_icon}}", NAV_ICONS["Home"]
    )
    .replace("{{parking_icon}}", NAV_ICONS["Parking Slot"])
    .replace("{{history_icon}}", NAV_ICONS["Parking History"])
    .replace("{{analytics_icon}}", NAV_ICONS["Data & Analytics"])
    .replace("{{report_icon}}", NAV_ICONS["Report Problem"]),
    unsafe_allow_html=True,
)

st.logo("assets/fasilkom.png", size="large")


# BAGIAN 3: FUNGSI BANTUAN DAN KOMPONEN VISUAL SLOT
def admin_credentials():
    try:
        config = st.secrets["admin"]
        return str(config["username"]), str(config["password"])
    except (KeyError, FileNotFoundError):
        return None


def save_current_state(zonas, riwayat, version):
    # Supabase menolak versi lama agar sesi lain tidak menimpa data parkir yang lebih baru.
    try:
        return save_data(zonas, riwayat, version)
    except ConcurrentUpdateError as exc:
        st.error(str(exc))
        st.rerun()


def currency(amount):
    return f"Rp{amount:,}".replace(",", ".")


def is_overstay(slot):
    return slot.hitung_durasi_detik() > OVERSTAY_SECONDS


def live_timer_script():
    st.html(
        """
        <script>
        (() => {
            const updateTimers = () => {
                const now = Date.now();
                document.querySelectorAll('.running-cost-timer[data-elapsed-seconds]')
                    .forEach((el) => {
                        if (el.dataset.timerStartedAt === undefined) {
                            el.dataset.timerStartedAt = String(now);
                        }
                        const base = Number(el.dataset.elapsedSeconds);
                        const elapsed = Math.floor(
                            (now - Number(el.dataset.timerStartedAt)) / 1000
                        );
                        const seconds = Math.max(0, base + elapsed);
                        const hours = String(Math.floor(seconds / 3600)).padStart(2, '0');
                        const minutes = String(Math.floor((seconds % 3600) / 60)).padStart(2, '0');
                        const secs = String(seconds % 60).padStart(2, '0');
                        const rate = Number(el.dataset.tariff);
                        const cost = Math.max(1, Math.ceil(seconds / 3600)) * rate;
                        el.textContent = `⏱ ${hours}j ${minutes}m ${secs}d • Rp${cost.toLocaleString('id-ID')}`;
                    });
            };
            if (window.parkingCostTimer) clearInterval(window.parkingCostTimer);
            window.parkingCostTimer = setInterval(updateTimers, 1000);
            updateTimers();
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


def slot_card_html(slot, zona, is_admin, is_top_row):
    vehicle_rotation = "rotate-down" if is_top_row else "rotate-up"
    stopper = '<div class="wheel-stopper"></div>'
    if slot.kendaraan:
        plate = slot.kendaraan if is_admin else samarkan_plat(slot.kendaraan)
        elapsed = slot.hitung_durasi_detik()
        overstay = is_admin and is_overstay(slot)
        vehicle_kind = "mobil" if "Mobil" in zona.nama_zona else "motor"
        image = VEHICLE_ICONS[vehicle_kind]
        vehicle_image = (
            f'<img src="data:image/png;base64,{image}" class="vehicle-img {vehicle_rotation}" alt="">'
            if image
            else f'<div style="font-size:2rem;">{"🚗" if vehicle_kind == "mobil" else "🏍️"}</div>'
        )
        initial_cost = currency(slot.hitung_biaya(zona.tarif_per_jam)[1])
        body = (
            f'<div class="bay-body"><div class="vehicle-area">{vehicle_image}</div>'
            f'<div class="plat-badge">{plate}</div>'
            f'<div class="timer-pill running-cost-timer" data-elapsed-seconds="{elapsed}" '
            f'data-tariff="{zona.tarif_per_jam}">⏱ {slot.format_durasi_timer()} • {initial_cost}</div>'
            '</div>'
        )
        led_class = "led-busy"
        overstay_class = " overstay" if overstay else ""
    else:
        overstay_class = ""
        if slot.status == "blocked":
            led_class, mark, label = "led-blocked", "×", "BLOCKED / MAINTENANCE"
            subtitle = "Tidak tersedia"
        elif slot.status == "reserved":
            led_class, mark, label = "led-reserved", "VIP", "RESERVED / VIP"
            subtitle = "Tidak tersedia"
        else:
            led_class, mark, label = "led-free", "P", "KOSONG"
            subtitle = "Klik petak untuk isi" if is_admin else "Slot tersedia"
        restricted_class = " restricted" if slot.status != "available" else ""
        body = (
            f'<div class="bay-body"><div class="vehicle-area">'
            f'<span class="empty-mark">{mark}</span></div>'
            f'<div class="empty-text{restricted_class}">{label}</div>'
            f'<div class="empty-sub">{subtitle}</div></div>'
        )

    edge = (
        f'<div class="road-edge-label"><span class="slot-code">{slot.kode_slot}</span>'
        f'<span class="led-indicator {led_class}"></span></div>'
    )
    inner = f"{stopper}{body}{edge}" if is_top_row else f"{edge}{body}{stopper}"
    bay_class = "bay-top" if is_top_row else "bay-bottom"
    return f'<div class="parking-bay-card {bay_class}{overstay_class}">{inner}</div>'


# BAGIAN 4: AKSI ADMIN UNTUK CHECK-IN, CHECK-OUT, DAN STATUS SLOT
@st.dialog("Kelola Petak Parkir")
def manage_slot_dialog(nama_zona, kode_slot):
    try:
        zonas, riwayat, version = load_data()
    except StorageConfigurationError as exc:
        st.error(str(exc))
        return
    zona = zonas[nama_zona]
    slot = next((item for item in zona.slots if item.kode_slot == kode_slot), None)
    if slot is None:
        st.error("Petak tidak ditemukan.")
        return

    st.markdown(f"### {slot.kode_slot} · {nama_zona}")
    if slot.kendaraan:
        st.write(f"Plat: **{slot.kendaraan}**")
        st.write(f"Masuk: {slot.waktu_masuk}")
        st.metric("Durasi berjalan", slot.format_durasi_timer())
        st.metric(
            "Estimasi biaya berjalan",
            currency(slot.hitung_biaya(zona.tarif_per_jam)[1]),
        )
        if is_overstay(slot):
            st.error("Peringatan overstay: kendaraan telah parkir lebih dari 12 jam.")
        if st.button("Check-out kendaraan", type="primary", key=f"checkout_{kode_slot}"):
            berhasil, hasil = zona.kendaraan_keluar(slot.kendaraan)
            if berhasil:
                riwayat.insert(0, hasil)
                save_current_state(zonas, riwayat, version)
                st.success(f"Kendaraan keluar. Biaya: {hasil['Biaya']}.")
                st.rerun()
        return

    if slot.status == "available":
        with st.form(f"checkin_form_{kode_slot}"):
            plate_input = st.text_input(
                "Nomor plat",
                placeholder="Contoh: B 1234 XYZ",
                max_chars=24,
            )
            checkin = st.form_submit_button("Check-in kendaraan", type="primary")
        if checkin:
            try:
                plate = normalisasi_plat(plate_input)
            except ValueError as exc:
                st.error(str(exc))
            else:
                existing = cari_kendaraan(zonas, plate)
                if existing:
                    st.error(
                        f"{plate} sudah terdaftar di {existing[0]}, slot "
                        f"{existing[1].kode_slot}."
                    )
                elif slot.kendaraan is not None or slot.status != "available":
                    st.error("Slot telah berubah. Periksa kembali statusnya.")
                else:
                    slot.isi_slot(plate)
                    save_current_state(zonas, riwayat, version)
                    st.success(f"{plate} berhasil check-in ke {slot.kode_slot}.")
                    st.rerun()

    status_labels = {
        "available": "Tersedia",
        "blocked": "Blocked / Maintenance",
        "reserved": "Reserved / VIP",
    }
    with st.form(f"slot_status_form_{kode_slot}"):
        new_status = st.selectbox(
            "Status slot",
            list(status_labels),
            index=list(status_labels).index(slot.status),
            format_func=lambda value: status_labels[value],
        )
        update_status = st.form_submit_button("Simpan status slot")
    if update_status:
        try:
            slot.ubah_status(new_status)
        except ValueError as exc:
            st.error(str(exc))
        else:
            save_current_state(zonas, riwayat, version)
            st.success(f"Status {slot.kode_slot} diperbarui.")
            st.rerun()


# BAGIAN 5: HALAMAN HOME DAN PETA PARKIR
def render_home(zonas, riwayat, is_admin):
    total_slots = sum(len(zona.slots) for zona in zonas.values())
    occupied = sum(zona.hitung_terisi() for zona in zonas.values())
    available = sum(zona.hitung_kosong() for zona in zonas.values())
    restricted = total_slots - occupied - available
    st.markdown(
        '<div class="parking-hero"><h2>Parkir lebih mudah, sebelum tiba.</h2>'
        '<p>Pantau ketersediaan area dan estimasi biaya secara langsung.</p></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    metrics = st.columns(4)
    for column, label, value, help_text in zip(
        metrics,
        ["Slot tersedia", "Kendaraan parkir", "Blocked / VIP", "Keterisian"],
        [
            available,
            occupied,
            restricted,
            f"{round(occupied / total_slots * 100)}%" if total_slots else "0%",
        ],
        [
            "Dapat digunakan",
            "Nomor plat disamarkan pada tampilan publik",
            "Tidak dihitung sebagai slot kosong",
            "Dari seluruh kapasitas",
        ],
    ):
        column.metric(label, value, help=help_text)

    st.subheader("Pilih area parkir")
    columns = st.columns(len(zonas))
    for column, zona in zip(columns, zonas.values()):
        total = len(zona.slots)
        busy = zona.hitung_terisi()
        free = zona.hitung_kosong()
        percent = round(busy / total * 100) if total else 0
        with column:
            with st.container(border=True):
                st.markdown(f"#### {zona.nama_zona}")
                st.metric("Slot tersedia", free, f"{busy} terisi")
                st.progress(percent, text=f"{percent}% terisi")
                st.caption(f"Tarif: {currency(zona.tarif_per_jam)} per jam")

    best_zone = max(zonas.values(), key=lambda zona: zona.hitung_kosong(), default=None)
    if best_zone is not None and best_zone.hitung_kosong():
        st.success(
            f"Rekomendasi area tersedia terbanyak: **{best_zone.nama_zona}** "
            f"({best_zone.hitung_kosong()} slot)."
        )
    elif total_slots:
        st.warning("Saat ini tidak ada slot yang tersedia.")

    if is_admin:
        occupied_slots = [
            (zona, slot)
            for zona in zonas.values()
            for slot in zona.slots
            if slot.kendaraan
        ]
        if occupied_slots:
            st.subheader("Biaya berjalan pada kendaraan terparkir")
            st.caption(
                "Estimasi dihitung per jam dan dibulatkan ke atas. Plat ditampilkan "
                "tersamar untuk menjaga privasi."
            )
            columns = st.columns(min(3, len(occupied_slots)))
            for index, (zona, slot) in enumerate(occupied_slots):
                with columns[index % len(columns)]:
                    with st.container(border=True):
                        st.markdown(f"**{slot.kode_slot} · {zona.nama_zona}**")
                        st.write(samarkan_plat(slot.kendaraan))
                        st.metric(
                            "Biaya berjalan",
                            currency(slot.hitung_biaya(zona.tarif_per_jam)[1]),
                            slot.format_durasi_timer(),
                        )
    else:
        st.subheader("Biaya berjalan kendaraan Anda")
        st.caption(
            "Masukkan nomor plat untuk melihat lokasi, lama parkir, dan estimasi biaya kendaraan Anda."
        )
        with st.form("public_vehicle_lookup_form"):
            input_column, button_column = st.columns([3, 1])
            with input_column:
                plate_input = st.text_input(
                    "Nomor plat kendaraan",
                    placeholder="Contoh: B 1234 XYZ",
                    key="public_vehicle_plate_input",
                )
            with button_column:
                submitted = st.form_submit_button(
                    "Cari kendaraan",
                    type="primary",
                    width="stretch",
                )

        if submitted:
            try:
                st.session_state["public_vehicle_lookup_plate"] = normalisasi_plat(
                    plate_input
                )
            except ValueError as exc:
                st.session_state["public_vehicle_lookup_plate"] = None
                st.session_state["public_vehicle_lookup_error"] = str(exc)
            else:
                st.session_state.pop("public_vehicle_lookup_error", None)

        lookup_error = st.session_state.get("public_vehicle_lookup_error")
        lookup_plate = st.session_state.get("public_vehicle_lookup_plate")
        if lookup_error:
            st.error(lookup_error)
        elif lookup_plate:
            found = cari_kendaraan(zonas, lookup_plate)
            if found is None:
                st.info("Kendaraan tersebut tidak sedang terparkir atau tidak ditemukan.")
            else:
                zone_name, slot = found
                with st.container(border=True):
                    st.markdown("#### Kendaraan Anda")
                    st.caption(f"Plat: {samarkan_plat(lookup_plate)}")
                    location_column, cost_column, duration_column = st.columns(3)
                    location_column.metric(
                        "Lokasi parkir",
                        slot.kode_slot,
                        zone_name,
                    )
                    cost_column.metric(
                        "Biaya berjalan",
                        currency(slot.hitung_biaya(zonas[zone_name].tarif_per_jam)[1]),
                    )
                    duration_column.metric(
                        "Lama parkir",
                        slot.format_durasi_timer(),
                    )
        else:
            st.info("Masukkan nomor plat kendaraan yang sedang Anda parkir.")
    if is_admin:
        overdue = [
            slot
            for zona in zonas.values()
            for slot in zona.slots
            if slot.kendaraan and is_overstay(slot)
        ]
        if overdue:
            st.warning(f"Ada {len(overdue)} kendaraan yang melewati batas 12 jam.")
        st.subheader("Aktivitas check-out terbaru")
        if riwayat:
            st.dataframe(pd.DataFrame(riwayat[:5]), hide_index=True, width="stretch")
        else:
            st.info("Belum ada kendaraan yang check-out.")

    st.info("Buka **Parking Slot** untuk melihat denah dan status setiap petak.")


def render_parking_map(zonas, is_admin):
    total = sum(len(zona.slots) for zona in zonas.values())
    occupied = sum(zona.hitung_terisi() for zona in zonas.values())
    available = sum(zona.hitung_kosong() for zona in zonas.values())
    blocked = sum(
        1 for zona in zonas.values() for slot in zona.slots
        if slot.status == "blocked" and slot.kendaraan is None
    )
    reserved = sum(
        1 for zona in zonas.values() for slot in zona.slots
        if slot.status == "reserved" and slot.kendaraan is None
    )
    metrics = st.columns(5 if is_admin else 4)
    metric_data = [
        ("Total kapasitas", total),
        ("Tersedia", available),
        ("Terisi", occupied),
        ("Blocked", blocked),
        ("Reserved / VIP", reserved),
    ]
    for column, (label, value) in zip(metrics, metric_data if is_admin else metric_data[:4]):
        column.metric(label, value)
    st.caption(
        "Hijau: tersedia · Merah: terisi · Abu-abu: maintenance · "
        "Kuning: reserved / VIP"
    )

    filter_labels = {
        "Semua petak": None,
        "Slot tersedia": "available",
        "Slot terisi": "occupied",
        "Blocked / Maintenance": "blocked",
        "Reserved / VIP": "reserved",
    }
    search_value = ""
    if is_admin:
        search_column, filter_column = st.columns([1.5, 1])
        with search_column:
            search_value = st.text_input(
                "Cari lokasi kendaraan",
                placeholder="Masukkan plat nomor, contoh: B 1234 XYZ",
                key="admin_vehicle_search",
            )
        with filter_column:
            selected_filter = st.selectbox(
                "Filter slot",
                list(filter_labels),
                key="admin_slot_filter",
            )
    else:
        selected_filter = st.selectbox(
            "Filter petak",
            ["Semua petak", "Slot tersedia", "Slot terisi", "Blocked / Maintenance", "Reserved / VIP"],
            key="public_slot_filter",
        )

    filter_value = filter_labels[selected_filter]
    if is_admin and search_value.strip():
        try:
            found = cari_kendaraan(zonas, search_value)
        except ValueError as exc:
            st.warning(str(exc))
        else:
            if found:
                zona_name, found_slot = found
                zona = zonas[zona_name]
                st.success(
                    f"{found_slot.kendaraan} berada di **{zona_name}**, slot "
                    f"**{found_slot.kode_slot}** · durasi "
                    f"{found_slot.format_durasi_timer()} · estimasi "
                    f"{currency(found_slot.hitung_biaya(zona.tarif_per_jam)[1])}."
                )
            else:
                st.info("Plat tersebut tidak ditemukan di area parkir.")

    for tab, (nama_zona, zona) in zip(st.tabs(list(zonas)), zonas.items()):
        with tab:
            is_car = "Mobil" in nama_zona
            filtered_slots = [
                slot for slot in zona.slots
                if filter_value is None
                or ("occupied" if slot.kendaraan else slot.status) == filter_value
            ]
            st.markdown(
                '<div style="background:#334155; border-radius:18px; padding:20px; '
                'border:4px solid #CBD5E1;">',
                unsafe_allow_html=True,
            )
            if not filtered_slots:
                st.info("Tidak ada petak yang cocok dengan filter di zona ini.")
            for start in range(0, len(filtered_slots), 5):
                is_top_row = (start // 5) % 2 == 0
                columns = st.columns(5)
                for column, slot in zip(columns, filtered_slots[start:start + 5]):
                    with column:
                        st.markdown(
                            slot_card_html(slot, zona, is_admin, is_top_row),
                            unsafe_allow_html=True,
                        )
                        if is_admin and st.button(
                            f"Kelola petak {slot.kode_slot}",
                            key=f"manage_{nama_zona}_{slot.kode_slot}",
                        ):
                            manage_slot_dialog(nama_zona, slot.kode_slot)
                if is_top_row and start + 5 < len(filtered_slots):
                    st.markdown(
                        '<div class="asphalt-road"><div class="road-dashed-line"></div></div>',
                        unsafe_allow_html=True,
                    )
            st.markdown("</div>", unsafe_allow_html=True)
            if is_car:
                st.caption("Tarif mobil: " + currency(zona.tarif_per_jam) + " per jam.")
    live_timer_script()


# BAGIAN 6: RELOKASI KENDARAAN DENGAN DRAG-AND-DROP
SORTABLE_STYLE = """
.sortable-component {
    display: grid !important;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px;
    width: 100%;
}
.sortable-container {
    min-width: 0;
    min-height: 78px;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 4px;
    background: #F1F5F9;
}
.sortable-container-header {
    color: #0F172A;
    font-size: 12px;
    font-weight: 800;
    text-align: center;
}
.sortable-container-body { min-height: 42px; }
.sortable-item {
    padding: 6px !important;
    color: #0F172A !important;
    background: #DBEAFE !important;
    border-radius: 8px;
    font-size: 10px;
}
@media (max-width: 760px) {
    .sortable-component { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
"""


def render_relocation(zonas, riwayat, version):
    st.subheader("Relokasi kendaraan")
    st.caption(
        "Seret kendaraan dari slot terisi ke slot kosong. Waktu masuk dan biaya "
        "berjalan tetap dipertahankan."
    )
    slot_by_code = {
        slot.kode_slot: slot
        for zona in zonas.values()
        for slot in zona.slots
    }
    zone_by_code = {
        slot.kode_slot: zona.nama_zona
        for zona in zonas.values()
        for slot in zona.slots
    }
    original_by_token = {}
    containers = []
    for zona in zonas.values():
        for slot in zona.slots:
            if slot.kendaraan is not None:
                cost = currency(slot.hitung_biaya(zona.tarif_per_jam)[1])
                token = f"{slot.kode_slot}::{slot.kendaraan}"
                original_by_token[token] = slot
                label = (
                    f"{token} | {slot.kendaraan} | "
                    f"{slot.format_durasi_timer()} | {cost}"
                )
                items = [label]
            elif slot.status == "available":
                items = []
            else:
                continue
            containers.append({"header": slot.kode_slot, "items": items})

    if not original_by_token:
        st.info("Belum ada kendaraan untuk direlokasi.")
        return

    result = sort_items(
        containers,
        multi_containers=True,
        direction="vertical",
        custom_style=SORTABLE_STYLE,
        key=f"relocation_board_{version}",
    )
    if not result:
        return

    # Validasi seluruh hasil drag-and-drop sebelum mengubah data parkir di memori.
    destination_by_token = {}
    malformed = False
    for container in result:
        target_code = container.get("header")
        items = container.get("items", [])
        if target_code not in slot_by_code or len(items) > 1:
            malformed = True
            break
        for item in items:
            token = item.partition(" | ")[0]
            if token not in original_by_token or token in destination_by_token:
                malformed = True
                break
            destination_by_token[token] = target_code
        if malformed:
            break

    if malformed or set(destination_by_token) != set(original_by_token):
        st.warning("Perubahan ditolak: setiap petak hanya boleh menampung satu kendaraan.")
        return

    moves = {
        token: destination
        for token, destination in destination_by_token.items()
        if destination != original_by_token[token].kode_slot
    }
    if not moves:
        return
    targets = list(moves.values())
    if len(targets) != len(set(targets)):
        st.warning("Perubahan ditolak: satu slot tujuan dipilih lebih dari sekali.")
        return
    for destination in targets:
        target = slot_by_code[destination]
        if target.kendaraan is not None or target.status != "available":
            st.warning(f"Slot {destination} tidak tersedia untuk relokasi.")
            return
    for token, destination in moves.items():
        source = original_by_token[token]
        if ("Mobil" in zone_by_code[source.kode_slot]) != (
            "Mobil" in zone_by_code[destination]
        ):
            st.warning("Pindahkan kendaraan hanya ke zona dengan jenis kendaraan yang sama.")
            return

    for token, destination in moves.items():
        source = original_by_token[token]
        pindahkan_kendaraan(
            zonas,
            source.kode_slot,
            destination,
        )
    save_current_state(zonas, riwayat, version)
    st.success("Relokasi tersimpan; waktu masuk kendaraan tetap.")
    st.rerun()


# BAGIAN 7: PELAPORAN MASALAH DAN TINDAK LANJUT ADMIN
def render_quick_report(zonas):
    st.markdown(
        '<div class="parking-hero"><h2>Ada kendala di area parkir?</h2>'
        '<p>Laporan Anda akan langsung masuk ke antrean notifikasi Admin Satpam.</p></div>',
        unsafe_allow_html=True,
    )
    with st.form("quick_report_form", clear_on_submit=True):
        category = st.selectbox("Jenis kendala", REPORT_CATEGORIES)
        location = st.selectbox("Lokasi", ["Area umum", *zonas.keys()])
        description = st.text_area(
            "Jelaskan kendala",
            placeholder="Tuliskan informasi singkat agar petugas mudah menindaklanjuti.",
            max_chars=500,
        )
        submitted = st.form_submit_button("Kirim laporan", type="primary")
    if submitted:
        detail = description.strip()
        if not detail:
            st.error("Deskripsi kendala wajib diisi.")
        elif len(detail) < 8:
            st.error("Deskripsi terlalu singkat; tambahkan detail lokasi atau kendala.")
        else:
            submit_report(category, location, detail)
            st.success("Laporan terkirim. Terima kasih sudah membantu.")


def render_admin_reports():
    st.subheader("Laporan kendala masuk")
    reports = load_reports()
    new_count = sum(report["status"] == "new" for report in reports)
    st.metric("Laporan baru", new_count)
    if not reports:
        st.info("Belum ada laporan dari pengguna.")
        return

    for report in reports:
        with st.container(border=True):
            st.markdown(f"**{report['category']} · {report['location']}**")
            st.caption(f"Diterima: {report['created_at']}")
            st.write(report["description"])
            with st.form(f"report_update_{report['id']}"):
                new_status = st.selectbox(
                    "Status tindak lanjut",
                    list(REPORT_STATUSES),
                    index=list(REPORT_STATUSES).index(report["status"]),
                    format_func=lambda value: REPORT_STATUSES[value],
                    key=f"report_status_{report['id']}",
                )
                admin_note = st.text_input(
                    "Catatan petugas",
                    value=report.get("admin_note", ""),
                    max_chars=250,
                    key=f"report_note_{report['id']}",
                )
                updated = st.form_submit_button("Simpan tindak lanjut")
            if updated:
                update_report(report["id"], new_status, admin_note.strip())
                st.success("Tindak lanjut laporan diperbarui.")
                st.rerun()


# BAGIAN 8: ANALITIK, RIWAYAT, DAN ALAT DEMO ADMIN
def render_analytics(zonas, riwayat):
    df_kepadatan = buat_dataframe_kepadatan(zonas)
    total_keluar = len(riwayat)
    total_pendapatan = sum(
        int(item.get("Biaya", "Rp0").replace("Rp", "").replace(".", "").replace(",", "").strip() or 0)
        for item in riwayat
    )
    durations = [
        max(
            0,
            (
                datetime.strptime(item["Waktu Keluar"], "%Y-%m-%d %H:%M:%S")
                - datetime.strptime(item["Waktu Masuk"], "%Y-%m-%d %H:%M:%S")
            ).total_seconds(),
        )
        for item in riwayat
        if item.get("Waktu Keluar") and item.get("Waktu Masuk")
    ]
    average_seconds = int(sum(durations) / len(durations)) if durations else 0
    average_duration = f"{average_seconds // 3600}j {(average_seconds % 3600) // 60}m"
    total_slots = sum(len(zona.slots) for zona in zonas.values())
    occupancy = round(
        sum(zona.hitung_terisi() for zona in zonas.values()) / total_slots * 100
    ) if total_slots else 0

    st.subheader("Ringkasan performa")
    metrics = st.columns(4)
    metrics[0].metric("Keterisian saat ini", f"{occupancy}%")
    metrics[1].metric("Kendaraan keluar", total_keluar)
    metrics[2].metric("Pendapatan tercatat", currency(total_pendapatan))
    metrics[3].metric("Rata-rata durasi parkir", average_duration)

    density_column, income_column = st.columns(2)
    with density_column:
        st.subheader("Kepadatan per zona")
        st.bar_chart(df_kepadatan.set_index("Zona Parkir")[["Terisi", "Kosong"]])
    with income_column:
        st.subheader("Pendapatan harian")
        if riwayat:
            df_history = pd.DataFrame(riwayat)
            df_history["Tanggal"] = pd.to_datetime(
                df_history["Waktu Keluar"]
            ).dt.strftime("%Y-%m-%d")
            df_history["Pendapatan"] = df_history["Biaya"].map(
                lambda value: int(
                    value.replace("Rp", "").replace(".", "").replace(",", "").strip() or 0
                )
            )
            daily_income = (
                df_history.groupby("Tanggal", as_index=False)["Pendapatan"]
                .sum()
                .sort_values("Tanggal")
                .set_index("Tanggal")
            )
            st.bar_chart(daily_income)
        else:
            st.info("Grafik pendapatan akan muncul setelah kendaraan keluar tercatat.")

    st.subheader("Rincian kapasitas")
    st.dataframe(df_kepadatan, hide_index=True, width="stretch")


def render_history(riwayat):
    st.subheader("Riwayat kendaraan keluar")
    zones = sorted({item.get("Zona", "") for item in riwayat if item.get("Zona")})
    search_column, zone_column, period_column = st.columns([1.4, 1, 1])
    with search_column:
        search = st.text_input("Cari plat nomor", placeholder="Contoh: B 1234 XYZ")
    with zone_column:
        selected_zone = st.selectbox("Filter zona", ["Semua zona", *zones])
    with period_column:
        period = st.selectbox(
            "Rentang waktu",
            ["Semua waktu", "Hari ini", "7 hari terakhir", "30 hari terakhir"],
        )
    date_limits = {
        "Hari ini": datetime.now().date(),
        "7 hari terakhir": datetime.now().date() - timedelta(days=6),
        "30 hari terakhir": datetime.now().date() - timedelta(days=29),
    }
    start_date = date_limits.get(period)
    normalized_search = search.upper().strip()
    filtered = []
    for item in riwayat:
        if normalized_search and normalized_search not in item.get("Plat Nomor", "").upper():
            continue
        if selected_zone != "Semua zona" and item.get("Zona") != selected_zone:
            continue
        exit_time = datetime.strptime(item["Waktu Keluar"], "%Y-%m-%d %H:%M:%S")
        if start_date and exit_time.date() < start_date:
            continue
        filtered.append(item)

    st.caption(f"Menampilkan {len(filtered)} dari {len(riwayat)} transaksi.")
    st.download_button(
        "Unduh CSV",
        data=pd.DataFrame(filtered).to_csv(index=False).encode("utf-8-sig"),
        file_name="riwayat_parkir.csv",
        mime="text/csv",
        disabled=not filtered,
    )
    if filtered:
        st.dataframe(pd.DataFrame(filtered), hide_index=True, width="stretch")
    else:
        st.info("Belum ada transaksi yang cocok dengan filter.")


def render_admin_demo():
    with st.sidebar.expander("Admin / Demo"):
        zone_names = list(init_default_zonas())
        demo_zone = st.selectbox("Zona simulasi", zone_names, key="demo_zone")
        if st.button("Simulasi ramai (+5)", key="simulate_parking"):
            try:
                zonas, riwayat, version = load_data()
            except StorageConfigurationError as exc:
                st.error(str(exc))
            else:
                registered_plates = [
                    slot.kendaraan
                    for zona in zonas.values()
                    for slot in zona.slots
                    if slot.kendaraan
                ]
                added = zonas[demo_zone].simulasi_ramai(5, registered_plates)
                if added:
                    save_current_state(zonas, riwayat, version)
                    st.sidebar.success(f"{added} kendaraan ditambahkan ke {demo_zone}.")
                else:
                    st.sidebar.warning(f"{demo_zone} tidak memiliki slot kosong.")

        if st.session_state.get("confirm_parking_reset", False):
            st.sidebar.warning("Reset akan mengosongkan semua slot dan riwayat.")
            confirm_column, cancel_column = st.sidebar.columns(2)
            with confirm_column:
                confirmed = st.button("Ya, reset", key="confirm_reset")
            with cancel_column:
                cancelled = st.button("Batal", key="cancel_reset")
            if confirmed:
                try:
                    _, _, version = load_data()
                except StorageConfigurationError as exc:
                    st.sidebar.error(str(exc))
                else:
                    save_current_state(init_default_zonas(), [], version)
                    st.session_state.confirm_parking_reset = False
                    st.rerun()
            elif cancelled:
                st.session_state.confirm_parking_reset = False
                st.rerun()
        elif st.button("Reset semua parkiran", key="start_reset"):
            st.session_state.confirm_parking_reset = True
            st.rerun()


# BAGIAN 9: PEMUATAN HALAMAN DAN PEMBARUAN DATA BERKALA
@st.fragment(run_every="5s")
def render_main_content(page, is_admin):
    # Perbarui data yang ditampilkan secara berkala tanpa pengguna memuat ulang halaman.
    try:
        zonas, riwayat, version = load_data()
    except StorageConfigurationError as exc:
        st.error(str(exc))
        st.stop()

    page_copy = {
        "Home": (
            "Home",
            "Informasi ketersediaan slot dan biaya parkir yang berjalan.",
        ),
        "Parking Slot": (
            "Parking Slot",
            "Lihat status petak parkir secara otomatis dan terkini.",
        ),
        "Report Problem": (
            "Report Problem",
            "Kirim laporan kondisi lapangan langsung ke Admin Satpam.",
        ),
        "Parking History": (
            "Parking History",
            "Riwayat check-out kendaraan.",
        ),
        "Data & Analytics": (
            "Data & Analytics",
            "Ringkasan penggunaan area parkir dan pendapatan.",
        ),
        "Reports": (
            "Reports",
            "Notifikasi dan tindak lanjut laporan dari pengguna.",
        ),
    }
    title, description = page_copy[page]
    st.title(title)
    st.caption(description)

    if page == "Home":
        render_home(zonas, riwayat, is_admin)
    elif page == "Parking Slot":
        render_parking_map(zonas, is_admin)
        if is_admin:
            st.divider()
            render_relocation(zonas, riwayat, version)
    elif page == "Report Problem":
        render_quick_report(zonas)
    elif page == "Reports" and is_admin:
        render_admin_reports()
    elif page == "Parking History" and is_admin:
        render_history(riwayat)
    elif page == "Data & Analytics" and is_admin:
        render_analytics(zonas, riwayat)
    else:
        st.error("Halaman ini hanya tersedia untuk Admin Satpam.")


# BAGIAN 10: ROLE PENGGUNA, NAVIGASI, DAN LOGIN ADMIN
st.sidebar.header("Smart Parking Monitor")
# Mode publik menjadi tampilan awal; login membuka menu dan aksi khusus Admin.
is_admin = bool(st.session_state.get("admin_authenticated", False))
if is_admin:
    st.sidebar.success("Mode Admin Satpam")
    render_admin_demo()
    if st.sidebar.button("Logout", key="admin_logout", width="stretch"):
        st.session_state.admin_authenticated = False
        st.session_state.pop("nav_menu", None)
        st.rerun()

st.sidebar.divider()
if is_admin:
    menu = [
        "Home",
        "Parking Slot",
        "Parking History",
        "Data & Analytics",
        "Reports",
    ]
else:
    menu = ["Home", "Parking Slot", "Report Problem"]

if st.session_state.get("nav_menu") not in menu:
    st.session_state.nav_menu = "Home"
page = st.sidebar.radio(
    "Menu utama",
    menu,
    key="nav_menu",
    label_visibility="collapsed",
)
if not is_admin:
    st.markdown(
        f"""
        <style>
        section[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input[value="2"])::before {{
            content: ""; background-image: url("data:image/png;base64,{NAV_ICONS["Report Problem"]}");
            background-size: 22px 22px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
if not is_admin:
    st.sidebar.divider()
    with st.sidebar.expander("Login Admin"):
        with st.form("admin_login_form"):
            username_input = st.text_input("Username")
            password_input = st.text_input("Password", type="password")
            login_clicked = st.form_submit_button("Login")
        if login_clicked:
            credentials = admin_credentials()
            if credentials is None:
                st.sidebar.error("Kredensial admin belum dikonfigurasi di Streamlit Secrets.")
            elif (
                hmac.compare_digest(username_input, credentials[0])
                and hmac.compare_digest(password_input, credentials[1])
            ):
                st.session_state.admin_authenticated = True
                st.rerun()
            else:
                st.sidebar.error("Username atau password salah.")
render_main_content(page, is_admin)
