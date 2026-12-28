import html
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from calculations import calculate_complete_journey
from vehicles import vehicles

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="EVision | EV Energy Analyzer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# 2. DESIGN TOKENS & CONSTANTS
# =========================================================

NAVY = "#0B1F33"
NAVY_SURFACE = "#132D46"
NAVY_ACTIVE = "#1A4367"
BLUE = "#0F6292"
TEAL = "#0D9488"
TEAL_BRIGHT = "#2DD4BF"
GOLD = "#C8922E"
SLATE_900 = "#0F172A"
SLATE_700 = "#334155"
SLATE_500 = "#64748B"
BORDER = "#E2E8F0"
CANVAS = "#F6F8FB"

EMERALD = "#059669"
AMBER = "#D97706"
ROSE = "#DC2626"

_app_dir = Path(__file__).parent
LOGO_PATH = next(
    (p for name in ["uet_logo.png", "uet_logo.jpg", "uet_logo.jpeg", "uet_logo.webp"]
     if (p := _app_dir / name).exists()),
    _app_dir / "uet_logo.png",
)

VEHICLE_IMAGE_BASES = {
    "BYD ATTO 3 Evo": "byd_atto_3",
    "Tesla Model 3": "tesla_model_3",
}

PAGES = [
    "Dashboard",
    "Vehicle Configuration",
    "Journey Configuration",
    "Energy Analysis",
    "Vehicle Comparison",
    "Engineering Recommendations",
    "References & Sources",
]

DRIVING_MODES = ["Eco", "Normal", "Sport"]

# EVision simulation assumptions. These factors represent a simplified mode effect
# on the modelled cruising speed / power demand. They are NOT manufacturer-published
# speed limits. BYD and Tesla manuals describe mode response/acceleration behaviour,
# not fixed Eco/Normal/Sport maximum-speed bands.
DEFAULT_DRIVING_MODES = {
    "Eco": {
        "speed_factor": 0.90,
        "aux_factor": 0.75,
        "efficiency_offset": 0.02,
        "label": "Eco — 90% simulated speed factor, reduced auxiliary demand and improved efficiency",
    },
    "Normal": {
        "speed_factor": 1.00,
        "aux_factor": 1.00,
        "efficiency_offset": 0.00,
        "label": "Normal — 100% reference speed, balanced power and efficiency",
    },
    "Sport": {
        "speed_factor": 1.12,
        "aux_factor": 1.20,
        "efficiency_offset": -0.04,
        "label": "Sport — 112% simulated speed response, higher auxiliary/power demand; capped at vehicle top speed",
    },
}

DEFAULT_JOURNEY = {
    "distance_km": 100.0,
    "speed_kmh": 80,
    "initial_soc": 100,
    "target_soc": 20,
    "passengers": 2,
    "passenger_mass": 75,
    "luggage_mass": 20,
    "wind_speed_kmh": 0,
    "gradient_percent": 0.0,
    "auxiliary_power_w": 1200,
}

JOURNEY_PRESETS = {
    "City Commute": {
        "distance_km": 40.0,
        "speed_kmh": 50,
        "initial_soc": 90,
        "target_soc": 20,
        "passengers": 1,
        "passenger_mass": 75,
        "luggage_mass": 10,
        "wind_speed_kmh": 0,
        "gradient_percent": 0.0,
        "auxiliary_power_w": 900,
    },
    "M-2 Motorway": {
        "distance_km": 375.0,
        "speed_kmh": 110,
        "initial_soc": 100,
        "target_soc": 15,
        "passengers": 3,
        "passenger_mass": 75,
        "luggage_mass": 45,
        "wind_speed_kmh": 0,
        "gradient_percent": 0.5,
        "auxiliary_power_w": 1500,
    },
    "Hilly Ascent": {
        "distance_km": 120.0,
        "speed_kmh": 70,
        "initial_soc": 95,
        "target_soc": 20,
        "passengers": 4,
        "passenger_mass": 75,
        "luggage_mass": 50,
        "wind_speed_kmh": 10,
        "gradient_percent": 4.0,
        "auxiliary_power_w": 1800,
    },
    "Headwind Cruise": {
        "distance_km": 200.0,
        "speed_kmh": 100,
        "initial_soc": 100,
        "target_soc": 20,
        "passengers": 2,
        "passenger_mass": 75,
        "luggage_mass": 25,
        "wind_speed_kmh": 30,
        "gradient_percent": 0.0,
        "auxiliary_power_w": 1400,
    },
}


# =========================================================
# 3. SESSION STATE MANAGEMENT (PERSISTENT ACROSS ALL PAGES)
# =========================================================

if "journey_config" not in st.session_state:
    st.session_state.journey_config = DEFAULT_JOURNEY.copy()

if "main_navigation" not in st.session_state:
    st.session_state.main_navigation = PAGES[0]

if "saved_vehicle" not in st.session_state:
    st.session_state.saved_vehicle = list(vehicles.keys())[0]

if "saved_mode" not in st.session_state:
    st.session_state.saved_mode = "Normal"


def get_vehicle_top_speed(vehicle_name, vehicle_dict):
    if "top_speed_kmh" in vehicle_dict:
        return int(vehicle_dict["top_speed_kmh"])
    return 200 if "tesla" in vehicle_name.lower() else 160


def get_vehicle_modes(vehicle_dict):
    return vehicle_dict.get("driving_modes", DEFAULT_DRIVING_MODES)


def get_vehicle_image(vehicle_name):
    base = VEHICLE_IMAGE_BASES.get(vehicle_name)
    if not base:
        return None
    for ext in [".png", ".jpg", ".jpeg", ".webp"]:
        p = _app_dir / f"{base}{ext}"
        if p.exists():
            return str(p)
    return None


def apply_journey_preset(preset_values):
    st.session_state.journey_config = preset_values.copy()
    for wkey in [
        "jc_distance", "jc_speed", "jc_init_soc", "jc_target_soc",
        "jc_passengers", "jc_pax_mass", "jc_luggage",
        "jc_wind", "jc_gradient", "jc_aux",
    ]:
        if wkey in st.session_state:
            del st.session_state[wkey]


def get_active_preset_name():
    cfg = st.session_state.journey_config
    for name, vals in JOURNEY_PRESETS.items():
        if all(float(cfg[k]) == float(vals[k]) for k in vals):
            return name
    if all(float(cfg[k]) == float(DEFAULT_JOURNEY[k]) for k in DEFAULT_JOURNEY):
        return "Reset Defaults"
    return None


def set_page(target_page):
    st.session_state.main_navigation = target_page


# =========================================================
# 4. EVISION DESIGN SYSTEM (CSS)
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: light !important;
    --ev-navy: #0B1F33;
    --ev-navy-surface: #132D46;
    --ev-navy-active: #1A4367;
    --ev-blue: #0F6292;
    --ev-teal: #0D9488;
    --ev-teal-bright: #2DD4BF;
    --ev-gold: #C8922E;
    --ev-canvas: #F6F8FB;
    --ev-card: #FFFFFF;
    --ev-border: #E2E8F0;
    --ev-text: #0F172A;
    --ev-body: #334155;
    --ev-muted: #64748B;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.stApp { background-color: var(--ev-canvas) !important; color: var(--ev-body) !important; }

header[data-testid="stHeader"] { background-color: transparent !important; border-bottom: none !important; height: 2.5rem !important; }
header[data-testid="stHeader"] button, header[data-testid="stHeader"] svg { color: var(--ev-navy) !important; fill: var(--ev-navy) !important; }

/* Visible sidebar UNHIDE button */
[data-testid="collapsedControl"], [data-testid="stExpandSidebarButton"] {
    background-color: #FFFFFF !important; border: 1px solid #CBD5E1 !important; border-radius: 8px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08) !important; color: #0B1F33 !important; opacity: 1 !important; visibility: visible !important;
}
[data-testid="collapsedControl"] button, [data-testid="stExpandSidebarButton"] button,
[data-testid="collapsedControl"] svg, [data-testid="stExpandSidebarButton"] svg { color: #0B1F33 !important; fill: #0B1F33 !important; opacity: 1 !important; }
[data-testid="collapsedControl"]:hover, [data-testid="stExpandSidebarButton"]:hover { background-color: #EFF6FF !important; border-color: #0F6292 !important; }

[data-testid="stToolbar"] { right: 1rem; top: 0.25rem; }
[data-testid="stDecoration"] { background: linear-gradient(90deg, #0B1F33 0%, #0F6292 55%, #0D9488 100%) !important; height: 3px !important; }
[data-testid="stMain"] .block-container { max-width: 1520px; padding: 3.1rem 2.2rem 1.0rem 2.2rem !important; }
[data-testid="stMain"] [data-testid="stVerticalBlock"] { gap: 0.6rem !important; }

h1, h2, h3, h4 { color: var(--ev-text) !important; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important; letter-spacing: -0.025em !important; }
p, label, .stMarkdown { color: var(--ev-body); }
[data-testid="stCaptionContainer"] p { color: var(--ev-muted) !important; font-size: 13px !important; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background-color: var(--ev-navy) !important; border-right: 1px solid #16304B !important; min-width: 286px !important; max-width: 286px !important; }
section[data-testid="stSidebar"] > div:first-child { background-color: var(--ev-navy) !important; padding: 0.55rem 0.95rem 0.85rem 0.95rem !important; }
[data-testid="stSidebarHeader"] { height: 2rem !important; min-height: 2rem !important; padding: 0.3rem 0.4rem 0 0 !important; margin-bottom: 0.15rem !important; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.42rem !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] { background-color: var(--ev-navy) !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(148, 163, 184, 0.18) !important; margin: 0.7rem 0 !important; }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span { color: #CBD5E1; }
[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarCollapseButton"] svg { color: #CBD5E1 !important; fill: #CBD5E1 !important; }

.ev-brand { display: flex; align-items: center; gap: 12px; padding: 4px 4px 6px 4px; }
.ev-brand-mark { width: 44px; height: 44px; min-width: 44px; border-radius: 10px; background: #FFFFFF; color: #0B1F33; border: 2px solid #C8922E; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 800; }
.ev-brand-title { color: #FFFFFF; font-size: 19px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.15; }
.ev-brand-sub { color: #94A3B8; font-size: 10px; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase; margin-top: 2px; }
.ev-nav-heading { color: #5EEAD4; font-size: 10px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; padding: 2px 6px 6px 6px; margin-bottom: 2px; }

section[data-testid="stSidebar"] .stButton > button { width: 100% !important; min-height: 38px !important; padding: 0.42rem 0.85rem !important; border-radius: 8px !important; justify-content: flex-start !important; text-align: left !important; font-size: 13px !important; box-shadow: none !important; }
section[data-testid="stSidebar"] .stButton > button > div, section[data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] { width: 100% !important; display: flex !important; justify-content: flex-start !important; text-align: left !important; }
section[data-testid="stSidebar"] .stButton > button p { text-align: left !important; width: 100% !important; margin: 0 !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] { background: transparent !important; color: #CBD5E1 !important; border: 1px solid transparent !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] p { color: #CBD5E1 !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover { background: rgba(255,255,255,0.07) !important; }
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover p { color: #FFFFFF !important; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"] { background: #1A4367 !important; color: #FFFFFF !important; border: 1px solid rgba(94, 234, 212, 0.25) !important; box-shadow: inset 3px 0 0 #2DD4BF !important; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"] p { color: #FFFFFF !important; font-weight: 600 !important; }

.ev-meta-card { background: rgba(255, 255, 255, 0.055); border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 12px; padding: 16px; margin-top: 10px; }
.ev-meta-title { color: #5EEAD4; font-size: 11.5px; font-weight: 800; letter-spacing: 0.11em; text-transform: uppercase; margin-bottom: 12px; padding-bottom: 7px; border-bottom: 1px solid rgba(148, 163, 184, 0.18); }
.ev-meta-grid { display: grid; grid-template-columns: 1fr; gap: 10px; }
.ev-meta-row { display: flex; flex-direction: column; gap: 1px; }
.ev-meta-key { color: #94A3B8; font-size: 10.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; }
.ev-meta-val { color: #FFFFFF; font-size: 14.5px; font-weight: 700; line-height: 1.25; }
.ev-meta-uni { margin-top: 8px; padding-top: 7px; border-top: 1px solid rgba(148, 163, 184, 0.2); line-height: 1.3; }
.ev-meta-uni-name { color: #E2E8F0; font-size: 13px; font-weight: 700; }
.ev-meta-uni-loc { color: #94A3B8; font-size: 12px; font-weight: 500; margin-top: 1px; }

/* ---------- Header & Context Strip ---------- */
.ev-topbar { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding-bottom: 12px; margin-bottom: 8px; border-bottom: 1px solid var(--ev-border); }
.ev-eyebrow { font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ev-blue); margin-bottom: 2px; }
.ev-page-title { color: var(--ev-text); font-size: 26px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.14; margin: 0; }
.ev-page-subtitle { color: var(--ev-muted); font-size: 13.5px; margin-top: 3px; line-height: 1.35; }
.ev-context-strip { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 10px; padding: 6px 10px; }
.ev-ctx-item { display: flex; align-items: baseline; gap: 4px; padding: 2px 8px; border-right: 1px solid #E2E8F0; }
.ev-ctx-item:last-child { border-right: none; }
.ev-ctx-label { font-size: 10.5px; font-weight: 600; color: var(--ev-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.ev-ctx-value { font-size: 12.5px; font-weight: 700; color: var(--ev-text); font-variant-numeric: tabular-nums; }

.ev-section { color: var(--ev-text); font-size: 15px; font-weight: 700; margin: 12px 0 6px 0; display: flex; align-items: center; gap: 8px; }
.ev-section::before { content: ""; width: 3px; height: 14px; border-radius: 2px; background: var(--ev-blue); display: inline-block; }

/* ---------- KPI & Cards ---------- */
.ev-kpi-card { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px; padding: 16px 18px 14px 18px; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04); min-height: 124px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }
.ev-kpi-label { font-size: 11.5px; font-weight: 600; color: var(--ev-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px; }
.ev-kpi-value-row { display: flex; align-items: baseline; gap: 6px; }
.ev-kpi-value { font-size: 29px; font-weight: 800; color: var(--ev-text); letter-spacing: -0.03em; line-height: 1.1; font-variant-numeric: tabular-nums; }
.ev-kpi-unit { font-size: 13.5px; font-weight: 600; color: var(--ev-muted); }
.ev-kpi-sub { margin-top: 7px; font-size: 12px; color: var(--ev-muted); display: flex; align-items: center; gap: 6px; }
.ev-bar-track { width: 100%; height: 6px; background: #E2E8F0; border-radius: 999px; margin-top: 8px; overflow: hidden; }
.ev-bar-fill { height: 100%; border-radius: 999px; }

.ev-badge { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; white-space: nowrap; }
.ev-badge-green { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.ev-badge-amber { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.ev-badge-red { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }
.ev-badge-blue { background: #EFF6FF; color: #0F6292; border: 1px solid #BFDBFE; }
.ev-badge-slate { background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; }

.ev-ref-card { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px; padding: 16px 18px; margin-bottom: 10px; display: flex; flex-direction: column; gap: 6px; }
.ev-ref-title { font-size: 15px; font-weight: 700; color: var(--ev-text); }
.ev-ref-desc { font-size: 12.5px; color: var(--ev-muted); line-height: 1.45; }
.ev-ref-link { font-size: 12.5px; font-weight: 600; color: var(--ev-blue) !important; text-decoration: none; word-break: break-all; }
.ev-cfg-title { font-size: 13px; font-weight: 700; color: var(--ev-blue); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; padding-bottom: 6px; border-bottom: 1px solid #F1F5F9; }

.ev-telemetry-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-top: 4px; }
.ev-telemetry-item { background: #FFFFFF; border: 1px solid var(--ev-border); border-radius: 11px; padding: 13px 16px; display: flex; align-items: center; justify-content: space-between; }
.ev-telemetry-text { display: flex; flex-direction: column; gap: 2px; }
.ev-telemetry-label { font-size: 12px; color: var(--ev-text); font-weight: 700; }
.ev-telemetry-hint { font-size: 11px; color: var(--ev-muted); }
.ev-telemetry-val { font-size: 18px; color: var(--ev-blue); font-weight: 800; font-variant-numeric: tabular-nums; }

.ev-rec-card { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 11px; padding: 14px 16px; height: 100%; margin-bottom: 10px; }
.ev-rec-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.ev-rec-title { font-size: 13.5px; font-weight: 700; color: var(--ev-text); }
.ev-rec-body { font-size: 12.5px; color: var(--ev-body); line-height: 1.5; }

.ev-status-banner { border-radius: 11px; padding: 14px 18px; margin: 12px 0 16px 0; border: 1px solid; }
.ev-status-green { background: #ECFDF5; border-color: #A7F3D0; color: #065F46; }
.ev-status-amber { background: #FFFBEB; border-color: #FDE68A; color: #92400E; }
.ev-status-red { background: #FEF2F2; border-color: #FECACA; color: #991B1B; }
.ev-status-title { font-size: 14px; font-weight: 700; margin-bottom: 3px; }
.ev-status-text { font-size: 12.5px; line-height: 1.45; }

[data-testid="stPlotlyChart"] { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 11px; padding: 8px 12px 4px 12px; }
[data-testid="stVerticalBlockBorderWrapper"] { background: var(--ev-card) !important; border: 1px solid var(--ev-border) !important; border-radius: 12px !important; padding: 10px 12px !important; margin-bottom: 6px !important; }

/* Main Buttons */
[data-testid="stMain"] .stButton > button[kind="secondary"] { background: #FFFFFF !important; color: var(--ev-text) !important; border: 1px solid #CBD5E1 !important; border-radius: 8px !important; font-size: 12.5px !important; font-weight: 600 !important; }
[data-testid="stMain"] .stButton > button[kind="primary"] { background: var(--ev-navy) !important; color: #FFFFFF !important; border: 1px solid var(--ev-teal) !important; border-radius: 8px !important; font-size: 12.5px !important; font-weight: 700 !important; box-shadow: 0 3px 10px rgba(11, 31, 51, 0.18), inset 0 -2px 0 var(--ev-teal-bright) !important; }
[data-testid="stMain"] .stButton > button[kind="primary"] p { color: #FFFFFF !important; font-weight: 700 !important; margin: 0 !important; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--ev-border); margin-bottom: 14px; }
.stTabs [data-baseweb="tab"] { padding: 9px 18px !important; background: transparent !important; border: none !important; border-bottom: 2px solid transparent !important; border-radius: 8px 8px 0 0 !important; }
.stTabs [data-baseweb="tab"] p { color: var(--ev-muted) !important; font-size: 13.5px !important; font-weight: 600 !important; margin: 0 !important; }
.stTabs [data-baseweb="tab"][aria-selected="true"] { background: #EFF6FF !important; border-bottom: 2px solid var(--ev-blue) !important; }
.stTabs [data-baseweb="tab"][aria-selected="true"] p { color: var(--ev-blue) !important; font-weight: 700 !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--ev-blue) !important; height: 2px !important; }

/* Tables */
.ev-table-wrap { background: var(--ev-card); border: 1px solid var(--ev-border); border-radius: 12px; overflow: hidden; margin-bottom: 12px; }
table.ev-table { width: 100%; border-collapse: collapse; font-size: 13px; }
table.ev-table thead th { background: #F8FAFC; color: var(--ev-muted); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; padding: 10px 14px; text-align: left; border-bottom: 1px solid var(--ev-border); }
table.ev-table thead th.num, table.ev-table tbody td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.ev-table tbody td { padding: 10px 14px; color: var(--ev-body); border-bottom: 1px solid #F1F5F9; }
table.ev-table tbody tr:last-child td { border-bottom: none; }
table.ev-table tbody td.param { color: var(--ev-text); font-weight: 600; }
table.ev-table tbody tr.total-row td { background: #F8FAFC; color: var(--ev-text); font-weight: 700; border-top: 1px solid var(--ev-border); }

.ev-footer { margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--ev-border); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; color: var(--ev-muted); font-size: 11.5px; }

@media (max-width: 960px) {
    [data-testid="stMain"] .block-container { padding: 2.6rem 1rem 0.8rem 1rem !important; }
    .ev-telemetry-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 5. HELPER FUNCTIONS
# =========================================================

def get_mode_speed_factor(vehicle, mode_name=None):
    """Return the EVision mode speed factor (a transparent simulation assumption)."""
    active_mode = mode_name or st.session_state.saved_mode
    mode_cfg = get_vehicle_modes(vehicle).get(active_mode, DEFAULT_DRIVING_MODES["Normal"])
    return max(0.10, float(mode_cfg.get("speed_factor", 1.0)))


def get_effective_mode_speed(reference_speed_kmh, vehicle, vehicle_name=None, mode_name=None):
    """Convert the user's reference speed to the simulated mode speed, capped by vehicle top speed."""
    name = vehicle_name or st.session_state.saved_vehicle
    physical_top_speed = get_vehicle_top_speed(name, vehicle)
    factor = get_mode_speed_factor(vehicle, mode_name)
    return min(float(physical_top_speed), max(1.0, float(reference_speed_kmh) * factor))


def get_mode_speed_ceiling(vehicle, vehicle_name=None, mode_name=None):
    """Maximum effective speed shown for the selected mode in EVision's simulation."""
    name = vehicle_name or st.session_state.saved_vehicle
    physical_top_speed = get_vehicle_top_speed(name, vehicle)
    factor = get_mode_speed_factor(vehicle, mode_name)
    return min(float(physical_top_speed), physical_top_speed * factor)


def run_vehicle_calculation(vehicle, overrides=None, mode_name=None, vehicle_name=None):
    cfg = st.session_state.journey_config.copy()
    if overrides:
        cfg.update(overrides)

    active_mode = mode_name or st.session_state.saved_mode
    mode_cfg = get_vehicle_modes(vehicle).get(active_mode, DEFAULT_DRIVING_MODES["Normal"])

    adj_vehicle = vehicle.copy()
    eff_off = mode_cfg.get("efficiency_offset", 0.0)
    adj_vehicle["efficiency_min"] = max(0.50, min(0.98, vehicle["efficiency_min"] + eff_off))
    adj_vehicle["efficiency_max"] = max(0.55, min(0.99, vehicle["efficiency_max"] + eff_off))

    eff_aux = cfg["auxiliary_power_w"] * mode_cfg.get("aux_factor", 1.0)
    eff_speed = get_effective_mode_speed(
        cfg["speed_kmh"], vehicle, vehicle_name=vehicle_name, mode_name=active_mode
    )

    return calculate_complete_journey(
        vehicle=adj_vehicle,
        distance_km=cfg["distance_km"],
        speed_kmh=eff_speed,
        initial_soc=cfg["initial_soc"],
        passengers=cfg["passengers"],
        passenger_mass=cfg["passenger_mass"],
        luggage_mass=cfg["luggage_mass"],
        wind_speed=cfg["wind_speed_kmh"] / 3.6,
        gradient_percent=cfg["gradient_percent"],
        auxiliary_power_w=eff_aux,
    )


def section_title(title):
    st.markdown(f'<div class="ev-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def render_page_header(title, subtitle, eyebrow="EVision Motorway Analyzer"):
    cfg = st.session_state.journey_config
    active_vehicle_name = st.session_state.saved_vehicle
    active_vehicle = vehicles[active_vehicle_name]
    effective_speed = get_effective_mode_speed(
        cfg["speed_kmh"], active_vehicle, active_vehicle_name, st.session_state.saved_mode
    )
    items = [
        ("Mode", st.session_state.saved_mode),
        ("Dist", f"{cfg['distance_km']:.0f} km"),
        ("Speed", f"{effective_speed:.0f} km/h"),
        ("SOC", f"{cfg['initial_soc']}%→{cfg.get('target_soc', 20)}%"),
        ("Load", f"{cfg['passengers']} pax"),
    ]
    if cfg["wind_speed_kmh"] != 0:
        items.append(("Wind", f"{abs(cfg['wind_speed_kmh'])} km/h {'HW' if cfg['wind_speed_kmh'] > 0 else 'TW'}"))
    if cfg["gradient_percent"] != 0:
        items.append(("Grade", f"{cfg['gradient_percent']:+.1f}%"))

    chips_html = "".join(f'<div class="ev-ctx-item"><span class="ev-ctx-label">{k}</span><span class="ev-ctx-value">{v}</span></div>' for k, v in items)
    st.markdown(f'<div class="ev-topbar"><div><div class="ev-eyebrow">{html.escape(eyebrow)}</div><div class="ev-page-title">{html.escape(title)}</div><div class="ev-page-subtitle">{html.escape(subtitle)}</div></div><div class="ev-context-strip">{chips_html}</div></div>', unsafe_allow_html=True)


def render_kpi_card(label, value, unit="", sub_html="", progress_pct=None, progress_color=TEAL):
    bar_html = ""
    if progress_pct is not None:
        bar_html = f'<div class="ev-bar-track"><div class="ev-bar-fill" style="width:{max(0.0, min(100.0, float(progress_pct))):.1f}%;background:{progress_color};"></div></div>'
    unit_html = f'<span class="ev-kpi-unit">{html.escape(unit)}</span>' if unit else ""
    sub_block = f'<div class="ev-kpi-sub">{sub_html}</div>' if sub_html else ""
    st.markdown(f'<div class="ev-kpi-card"><div class="ev-kpi-label">{html.escape(label)}</div><div class="ev-kpi-value-row"><span class="ev-kpi-value">{html.escape(value)}</span>{unit_html}</div>{sub_block}{bar_html}</div>', unsafe_allow_html=True)


def soc_color(soc_pct, target_soc=10):
    return ROSE if soc_pct < target_soc else (AMBER if soc_pct < target_soc + 10 else TEAL)


def soc_badge(soc_pct, target_soc=10):
    if soc_pct < target_soc:
        return f'<span class="ev-badge ev-badge-red">Below {target_soc:.0f}% Target</span>'
    if soc_pct < target_soc + 10:
        return f'<span class="ev-badge ev-badge-amber">Near {target_soc:.0f}% Target</span>'
    return f'<span class="ev-badge ev-badge-green">Meets {target_soc:.0f}% Target</span>'


def render_html_table(headers, rows, align_right_cols=None, total_last=False):
    align_right_cols = set(align_right_cols or [])
    thead = "".join(f'<th class="{"num" if i in align_right_cols else ""}">{html.escape(str(h))}</th>' for i, h in enumerate(headers))
    tbody_rows = []
    for r_idx, row in enumerate(rows):
        cls = ' class="total-row"' if (total_last and r_idx == len(rows) - 1) else ""
        cells = [f'<td class="param">{html.escape(str(v))}</td>' if c == 0 else (f'<td class="num">{v}</td>' if c in align_right_cols else f"<td>{html.escape(str(v))}</td>") for c, v in enumerate(row)]
        tbody_rows.append(f"<tr{cls}>{''.join(cells)}</tr>")
    st.markdown(f'<div class="ev-table-wrap"><table class="ev-table"><thead><tr>{thead}</tr></thead><tbody>{"".join(tbody_rows)}</tbody></table></div>', unsafe_allow_html=True)


def apply_plotly_theme(fig, height=330, show_legend=False):
    fig.update_layout(
        template="plotly_white", height=height,
        font=dict(family="Inter, sans-serif", color=SLATE_700, size=12),
        title=dict(font=dict(size=14.5, color=SLATE_900, weight="bold"), x=0.01, xanchor="left", y=0.96),
        paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", margin=dict(l=14, r=16, t=46, b=40),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5, title=dict(text=""), font=dict(color=SLATE_700, size=11.5)),
        xaxis=dict(gridcolor="#F1F5F9", showline=True, linecolor="#E2E8F0"),
        yaxis=dict(gridcolor="#F1F5F9", showline=False),
        bargap=0.36,
    )
    return fig


def show_chart(fig, height=340, show_legend=False):
    fig = apply_plotly_theme(fig, height=height, show_legend=show_legend)
    st.plotly_chart(fig, use_container_width=True, theme=None, config={"displayModeBar": False, "responsive": True})


def render_footer():
    st.markdown('<div class="ev-footer"><span><strong>EVision</strong> &middot; Electric Vehicle Motorway Energy Analyzer</span><span>ICP for Data Science &middot; University of Engineering and Technology, Lahore</span></div>', unsafe_allow_html=True)


# =========================================================
# 6. SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:
    if LOGO_PATH.exists():
        try:
            logo_col, text_col = st.columns([1, 2.6])
            with logo_col:
                st.image(str(LOGO_PATH), width=46)
            with text_col:
                st.markdown('<div style="padding-top:2px;"><div class="ev-brand-title">EVision</div><div class="ev-brand-sub">EV Energy Analyzer</div></div>', unsafe_allow_html=True)
        except Exception:
            st.markdown('<div class="ev-brand"><div class="ev-brand-mark">UET</div><div><div class="ev-brand-title">EVision</div><div class="ev-brand-sub">EV Energy Analyzer</div></div></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="ev-brand"><div class="ev-brand-mark">UET</div><div><div class="ev-brand-title">EVision</div><div class="ev-brand-sub">EV Energy Analyzer</div></div></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="ev-nav-heading">Navigation</div>', unsafe_allow_html=True)

    for nav_item in PAGES:
        st.button(
            nav_item,
            key=f"nav_btn_{nav_item}",
            use_container_width=True,
            type="primary" if st.session_state.main_navigation == nav_item else "secondary",
            on_click=set_page,
            args=(nav_item,),
        )

    st.markdown("---")
    st.markdown(
        """
        <div class="ev-meta-card">
            <div class="ev-meta-title">Project Information</div>
            <div class="ev-meta-grid">
                <div class="ev-meta-row"><span class="ev-meta-key">Developed by</span><span class="ev-meta-val">Farhan Naeem</span></div>
                <div class="ev-meta-row"><span class="ev-meta-key">Reg. No.</span><span class="ev-meta-val">2025-AU-46</span></div>
                <div class="ev-meta-row"><span class="ev-meta-key">Submitted to</span><span class="ev-meta-val">Mr. Usman Sheikh</span></div>
                <div class="ev-meta-row"><span class="ev-meta-key">Course</span><span class="ev-meta-val">ICP for Data Science</span></div>
            </div>
            <div class="ev-meta-uni">
                <div class="ev-meta-uni-name">University of Engineering &amp; Technology</div>
                <div class="ev-meta-uni-loc">Lahore, Pakistan</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

page = st.session_state.main_navigation
v_list = list(vehicles.keys())


# =========================================================
# 7. PAGE: DASHBOARD
# =========================================================

if page == "Dashboard":
    render_page_header("Executive Dashboard", "Real-time motorway energy consumption, range feasibility, and resistance overview.")
    cfg = st.session_state.journey_config
    target_soc = float(cfg.get("target_soc", 20))

    lbl_col, ctrl_left, ctrl_right = st.columns([0.9, 2.2, 2.9], vertical_alignment="center")
    with lbl_col:
        st.markdown('<div style="font-size:12px;font-weight:700;color:#475569;text-transform:uppercase;">Active Vehicle</div>', unsafe_allow_html=True)
    with ctrl_left:
        st.session_state.saved_vehicle = st.selectbox("Active Electric Vehicle", v_list, index=v_list.index(st.session_state.saved_vehicle), label_visibility="collapsed")

    selected_vehicle = st.session_state.saved_vehicle
    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    rem_soc = result["Remaining SOC (%)"]

    with ctrl_right:
        badge = soc_badge(rem_soc, target_soc)
        st.markdown(f'<div style="text-align:right;">{badge}</div>', unsafe_allow_html=True)

    initial_energy = vehicle["battery_usable_kwh"] * cfg["initial_soc"] / 100.0
    consumed_energy = min(initial_energy, max(0.0, result["Net Energy Used (kWh)"]))
    remaining_energy = max(0.0, initial_energy - consumed_energy)
    delta_wh = result["Consumption (Wh/km)"] - vehicle["consumption_wh_km"]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Usable Battery", f"{vehicle['battery_usable_kwh']:.1f}", "kWh", f"{initial_energy:.1f} kWh available at {cfg['initial_soc']}% SOC")
    with k2:
        render_kpi_card("Energy Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f'<span class="ev-badge {"ev-badge-green" if delta_wh <= 0 else "ev-badge-amber"}">{delta_wh:+.1f} vs {vehicle["consumption_wh_km"]} bench</span>')
    with k3:
        range_margin = result["Estimated Range (km)"] - cfg["distance_km"]
        render_kpi_card("Estimated Range", f"{result['Estimated Range (km)']:.1f}", "km", f"{range_margin:+.1f} km vs destination")
    with k4:
        render_kpi_card("Remaining Battery", f"{rem_soc:.1f}", "%", soc_badge(rem_soc, target_soc), progress_pct=rem_soc, progress_color=soc_color(rem_soc, target_soc))

    section_title("Performance Overview")
    left, right = st.columns(2)
    with left:
        fig_donut = go.Figure(data=[go.Pie(labels=["Consumed Energy", "Remaining Energy"], values=[consumed_energy, remaining_energy], hole=0.58, marker=dict(colors=[BLUE, TEAL], line=dict(color="#FFFFFF", width=3)), textinfo="percent", textfont=dict(color="#FFFFFF", size=13))])
        fig_donut.add_annotation(text=f"<b style='font-size:26px;color:#0F172A;'>{consumed_energy:.1f}</b><span style='font-size:12.5px;color:#64748B;'><br>kWh used</span>", x=0.5, y=0.5, showarrow=False)
        fig_donut = apply_plotly_theme(fig_donut, height=345, show_legend=True)
        fig_donut.update_layout(title=dict(text="Battery Energy Distribution", x=0.01, xanchor="left", y=0.95))
        st.plotly_chart(fig_donut, use_container_width=True, theme=None, config={"displayModeBar": False, "responsive": True})
    with right:
        force_df = pd.DataFrame({"Resistance": ["Gradient", "Rolling", "Aerodynamic"], "Force (N)": [result["Gradient Resistance (N)"], result["Rolling Resistance (N)"], result["Aerodynamic Drag (N)"]]})
        fig_force = px.bar(force_df, x="Force (N)", y="Resistance", orientation="h", title="Resistance Force Breakdown", color="Resistance", color_discrete_map={"Rolling": BLUE, "Aerodynamic": TEAL, "Gradient": GOLD}, text="Force (N)")
        fig_force.update_traces(texttemplate="%{text:.1f} N", textposition="outside", cliponaxis=False)
        fig_force.update_layout(xaxis_title="Force (N)", yaxis_title="", xaxis_range=[min(0, force_df["Force (N)"].min() * 1.25), max(force_df["Force (N)"].max(), 1.0) * 1.26])
        show_chart(fig_force, height=345, show_legend=False)

    dashboard_speed = get_effective_mode_speed(
        cfg["speed_kmh"], vehicle, st.session_state.saved_vehicle, st.session_state.saved_mode
    )
    est_time_min = (cfg["distance_km"] / max(dashboard_speed, 1)) * 60.0
    time_str = f"{int(est_time_min // 60)}h {int(round(est_time_min % 60))}m" if est_time_min >= 60 else f"{int(round(est_time_min))} min"
    section_title("Power & Load Telemetry")
    st.markdown(f'<div class="ev-telemetry-grid"><div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Total Tractive Force</span><span class="ev-telemetry-hint">Rolling + Aero + Grade</span></div><span class="ev-telemetry-val">{result["Total Tractive Force (N)"]:.1f} N</span></div><div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Wheel Power</span><span class="ev-telemetry-hint">Mechanical output</span></div><span class="ev-telemetry-val">{result["Wheel Power (kW)"]:.2f} kW</span></div><div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Battery Power</span><span class="ev-telemetry-hint">Electrical draw</span></div><span class="ev-telemetry-val">{result["Battery Power (kW)"]:.2f} kW</span></div><div class="ev-telemetry-item"><div class="ev-telemetry-text"><span class="ev-telemetry-label">Est. Travel Time</span><span class="ev-telemetry-hint">At {dashboard_speed:.1f} km/h ({st.session_state.saved_mode})</span></div><span class="ev-telemetry-val">{time_str}</span></div></div>', unsafe_allow_html=True)


# =========================================================
# 8. PAGE: VEHICLE CONFIGURATION
# =========================================================

elif page == "Vehicle Configuration":
    render_page_header("Vehicle Configuration", "Inspect physical, aerodynamic, battery, top speed, and drivetrain parameters for each EV.")
    st.session_state.saved_vehicle = st.selectbox("Select Electric Vehicle", v_list, index=v_list.index(st.session_state.saved_vehicle))
    selected_vehicle = st.session_state.saved_vehicle
    vehicle = vehicles[selected_vehicle]
    top_spd = get_vehicle_top_speed(selected_vehicle, vehicle)

    img_path = get_vehicle_image(selected_vehicle)
    if img_path:
        with st.container(border=True):
            _, mid, _ = st.columns([1, 2, 1])
            with mid:
                st.image(img_path, caption=selected_vehicle, use_container_width=True)

    c1, c2, c3, c4 = st.columns(4)
    with c1: render_kpi_card("Curb Mass", f"{vehicle['mass_kg']:,}", "kg", "Unladen vehicle weight")
    with c2: render_kpi_card("Usable Battery", f"{vehicle['battery_usable_kwh']:.1f}", "kWh", "Net pack capacity")
    with c3: render_kpi_card("Drag Coefficient", f"{vehicle['drag_coefficient']:.3f}", "Cd", f"Frontal area {vehicle['frontal_area_m2']} m²")
    with c4: render_kpi_card("Top Speed Limit", f"{top_spd}", "km/h", "Configured speed cap")

    left, right = st.columns([1.25, 1])
    with left:
        section_title("Full Technical Specifications")
        rows = [
            ["Curb Mass", f"{vehicle['mass_kg']:,}", "kg"],
            ["Drag Coefficient (Cd)", f"{vehicle['drag_coefficient']:.3f}", "—"],
            ["Frontal Area (A)", f"{vehicle['frontal_area_m2']:.2f}", "m²"],
            ["Rolling Resistance (Crr)", f"{vehicle['rolling_resistance']:.4f}", "—"],
            ["Usable Battery Capacity", f"{vehicle['battery_usable_kwh']:.1f}", "kWh"],
            ["Top Speed Limit", f"{top_spd}", "km/h"],
            ["Benchmark Consumption", f"{vehicle['consumption_wh_km']}", "Wh/km"],
        ]
        render_html_table(["Engineering Parameter", "Value", "Unit"], rows, align_right_cols={1})
    with right:
        section_title("Benchmark Efficiency vs Fleet")
        fleet_df = pd.DataFrame([{"Vehicle": name, "Benchmark (Wh/km)": v["consumption_wh_km"], "Highlight": "Selected" if name == selected_vehicle else "Other"} for name, v in vehicles.items()])
        fig_fleet = px.bar(fleet_df, x="Vehicle", y="Benchmark (Wh/km)", color="Highlight", color_discrete_map={"Selected": BLUE, "Other": "#94A3B8"}, text="Benchmark (Wh/km)", title="Rated Consumption Benchmark (Lower is Better)")
        fig_fleet.update_traces(texttemplate="%{text:.0f} Wh/km", textposition="outside", cliponaxis=False)
        fig_fleet.update_layout(xaxis_title="", yaxis_range=[0, fleet_df["Benchmark (Wh/km)"].max() * 1.25])
        show_chart(fig_fleet, height=360, show_legend=False)


# =========================================================
# 9. PAGE: JOURNEY CONFIGURATION (100% PERSISTENT)
# =========================================================

elif page == "Journey Configuration":
    render_page_header(
        "Journey Configuration",
        "Select vehicle, driving mode, target arrival SOC, and route parameters in one complete view.",
    )

    v_col, m_col = st.columns([1.4, 1.6])
    with v_col:
        st.session_state.saved_vehicle = st.selectbox(
            "Active Vehicle",
            v_list,
            index=v_list.index(st.session_state.saved_vehicle),
        )
    with m_col:
        st.session_state.saved_mode = st.radio(
            "Driving Mode",
            DRIVING_MODES,
            index=DRIVING_MODES.index(st.session_state.saved_mode),
            horizontal=True,
        )

    active_vehicle_name = st.session_state.saved_vehicle
    active_vehicle = vehicles[active_vehicle_name]
    max_speed = get_vehicle_top_speed(active_vehicle_name, active_vehicle)
    cfg = st.session_state.journey_config

    if cfg["speed_kmh"] > max_speed:
        cfg["speed_kmh"] = max_speed

    mode_ceiling = get_mode_speed_ceiling(
        active_vehicle, active_vehicle_name, st.session_state.saved_mode
    )
    effective_journey_speed = get_effective_mode_speed(
        cfg["speed_kmh"], active_vehicle, active_vehicle_name, st.session_state.saved_mode
    )
    st.caption(
        f"Active Mode: **{get_vehicle_modes(active_vehicle)[st.session_state.saved_mode]['label']}** "
        f"| Vehicle physical top speed: **{max_speed} km/h** "
        f"| EVision simulated mode speed envelope: **1–{mode_ceiling:.0f} km/h** "
        f"| Effective speed for this journey: **{effective_journey_speed:.1f} km/h**. "
        "Mode speed factors are educational simulation assumptions, not OEM speed-limit specifications."
    )

    section_title("Quick Scenarios")
    active_preset = get_active_preset_name()
    pcols = st.columns(len(JOURNEY_PRESETS) + 1)
    for idx, (preset_name, preset_vals) in enumerate(JOURNEY_PRESETS.items()):
        is_sel = active_preset == preset_name
        with pcols[idx]:
            st.button(
                f"✓ {preset_name}" if is_sel else preset_name,
                key=f"preset_{preset_name}",
                use_container_width=True,
                type="primary" if is_sel else "secondary",
                on_click=apply_journey_preset,
                args=(preset_vals,),
            )
    with pcols[-1]:
        is_def = active_preset == "Reset Defaults"
        st.button(
            "✓ Reset Defaults" if is_def else "Reset Defaults",
            key="preset_reset",
            use_container_width=True,
            type="primary" if is_def else "secondary",
            on_click=apply_journey_preset,
            args=(DEFAULT_JOURNEY,),
        )

    _fields = {
        "jc_distance": ("distance_km", float),
        "jc_speed": ("speed_kmh", int),
        "jc_init_soc": ("initial_soc", int),
        "jc_target_soc": ("target_soc", int),
        "jc_passengers": ("passengers", int),
        "jc_pax_mass": ("passenger_mass", int),
        "jc_luggage": ("luggage_mass", int),
        "jc_wind": ("wind_speed_kmh", int),
        "jc_gradient": ("gradient_percent", float),
        "jc_aux": ("auxiliary_power_w", int),
    }

    for wkey, (ckey, cast) in _fields.items():
        if wkey not in st.session_state:
            st.session_state[wkey] = cast(cfg[ckey])
    if st.session_state["jc_speed"] > max_speed:
        st.session_state["jc_speed"] = max_speed

    def _save(wkey, ckey):
        st.session_state.journey_config[ckey] = st.session_state[wkey]

    section_title("Route & Environment Parameters")
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">1. Journey &amp; Battery</div>', unsafe_allow_html=True)
            st.number_input("Distance (km)", min_value=1.0, max_value=2000.0, step=5.0, key="jc_distance", on_change=_save, args=("jc_distance", "distance_km"))
            st.number_input(f"Reference Cruise Speed (km/h · vehicle max {max_speed})", min_value=1, max_value=max_speed, step=5, key="jc_speed", on_change=_save, args=("jc_speed", "speed_kmh"))
            st.slider("Initial Battery SOC (%)", min_value=0, max_value=100, key="jc_init_soc", on_change=_save, args=("jc_init_soc", "initial_soc"))
            st.slider("Target Arrival SOC (%)", min_value=5, max_value=90, key="jc_target_soc", on_change=_save, args=("jc_target_soc", "target_soc"))

    with col_b:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">2. Passengers &amp; Payload</div>', unsafe_allow_html=True)
            st.number_input("Number of Passengers", min_value=1, max_value=7, key="jc_passengers", on_change=_save, args=("jc_passengers", "passengers"))
            st.number_input("Avg. Passenger Mass (kg)", min_value=40, max_value=150, step=5, key="jc_pax_mass", on_change=_save, args=("jc_pax_mass", "passenger_mass"))
            st.number_input("Luggage Mass (kg)", min_value=0, max_value=300, step=5, key="jc_luggage", on_change=_save, args=("jc_luggage", "luggage_mass"))

    with col_c:
        with st.container(border=True):
            st.markdown('<div class="ev-cfg-title">3. Road &amp; Weather</div>', unsafe_allow_html=True)
            st.slider("Wind Speed (km/h)", min_value=-60, max_value=60, key="jc_wind", on_change=_save, args=("jc_wind", "wind_speed_kmh"))
            st.caption("Positive = headwind · Negative = tailwind")
            st.number_input("Road Gradient (%)", min_value=-15.0, max_value=15.0, step=0.5, key="jc_gradient", on_change=_save, args=("jc_gradient", "gradient_percent"))
            st.number_input("Auxiliary Power (W)", min_value=0, max_value=5000, step=100, key="jc_aux", on_change=_save, args=("jc_aux", "auxiliary_power_w"))

    payload_kg = cfg["passengers"] * cfg["passenger_mass"] + cfg["luggage_mass"]
    rel_air_kmh = max(0, effective_journey_speed + cfg["wind_speed_kmh"])
    travel_hrs = cfg["distance_km"] / max(effective_journey_speed, 1)
    aux_kwh = (cfg["auxiliary_power_w"] / 1000.0) * travel_hrs

    section_title("Derived Journey Summary (Auto-Saved)")
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_kpi_card("Travel Time", f"{travel_hrs:.2f}", "hours", f"{int(round(travel_hrs * 60))} minutes at {effective_journey_speed:.1f} km/h ({st.session_state.saved_mode})")
    with s2:
        render_kpi_card("Total Payload", f"{payload_kg}", "kg", f"{cfg['passengers']} × {cfg['passenger_mass']} kg + {cfg['luggage_mass']} kg")
    with s3:
        render_kpi_card("Relative Air Speed", f"{rel_air_kmh}", "km/h", "Headwind adds drag" if cfg["wind_speed_kmh"] > 0 else ("Tailwind lowers drag" if cfg["wind_speed_kmh"] < 0 else "Calm air conditions"))
    with s4:
        render_kpi_card("Auxiliary Load", f"{aux_kwh:.2f}", "kWh", f"{cfg['auxiliary_power_w']} W base draw")

    section_title(f"Instant Fleet Feasibility Preview ({st.session_state.saved_mode} Mode)")
    target_soc = float(cfg.get("target_soc", 20))
    preview_rows = []
    for vname, vdata in vehicles.items():
        vres = run_vehicle_calculation(vdata, vehicle_name=vname)
        rem = vres["Remaining SOC (%)"]
        preview_rows.append([
            vname,
            f"{vres['Consumption (Wh/km)']:.1f}",
            f"{vres['Net Energy Used (kWh)']:.2f}",
            f"{vres['Estimated Range (km)']:.1f}",
            f"{rem:.1f}%",
            f"Below {target_soc:.0f}% Target" if rem < target_soc else ("Tight Margin" if rem < target_soc + 10 else "Meets Target"),
        ])
    render_html_table(
        ["Vehicle", "Consumption (Wh/km)", "Net Energy (kWh)", "Est. Range (km)", "Arrival SOC", "Target Status"],
        preview_rows,
        align_right_cols={1, 2, 3, 4},
    )


# =========================================================
# 10. PAGE: ENERGY ANALYSIS
# =========================================================

elif page == "Energy Analysis":
    render_page_header("Energy Analysis", "Speed/range curves, SOC depletion, driving mode comparison, and resistive force breakdowns.")
    st.session_state.saved_vehicle = st.selectbox("Select Vehicle for Analysis", v_list, index=v_list.index(st.session_state.saved_vehicle))
    selected_vehicle = st.session_state.saved_vehicle
    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    cfg = st.session_state.journey_config
    target_soc = float(cfg.get("target_soc", 20))
    max_spd = get_vehicle_top_speed(selected_vehicle, vehicle)

    k1, k2, k3, k4 = st.columns(4)
    with k1: render_kpi_card("Net Energy Used", f"{result['Net Energy Used (kWh)']:.2f}", "kWh", f"Over {cfg['distance_km']:.1f} km ({st.session_state.saved_mode})")
    with k2: render_kpi_card("Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f"Benchmark: {vehicle['consumption_wh_km']} Wh/km")
    with k3: render_kpi_card("Remaining SOC", f"{result['Remaining SOC (%)']:.1f}", "%", soc_badge(result["Remaining SOC (%)"], target_soc), progress_pct=result["Remaining SOC (%)"], progress_color=soc_color(result["Remaining SOC (%)"], target_soc))
    with k4: render_kpi_card("Estimated Range", f"{result['Estimated Range (km)']:.1f}", "km", f"From {cfg['initial_soc']}% starting SOC")

    tab1, tab2, tab3, tab4 = st.tabs(["Speed & Range Curves", "SOC vs Distance", "Driving Modes", "Forces & Energy"])

    with tab1:
        reference_speeds = list(range(20, max_spd + 1, 10))
        sweep_rows = []
        for reference_speed in reference_speeds:
            sweep_result = run_vehicle_calculation(
                vehicle, overrides={"speed_kmh": reference_speed}, vehicle_name=selected_vehicle
            )
            sweep_rows.append({
                "Speed (km/h)": get_effective_mode_speed(
                    reference_speed, vehicle, selected_vehicle, st.session_state.saved_mode
                ),
                "Consumption (Wh/km)": sweep_result["Consumption (Wh/km)"],
                "Estimated Range (km)": sweep_result["Estimated Range (km)"],
            })
        sweep_df = pd.DataFrame(sweep_rows).drop_duplicates(subset=["Speed (km/h)"]).sort_values("Speed (km/h)")
        cur_spd = get_effective_mode_speed(
            cfg["speed_kmh"], vehicle, selected_vehicle, st.session_state.saved_mode
        )
        c1, c2 = st.columns(2)
        with c1:
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=sweep_df["Speed (km/h)"], y=sweep_df["Consumption (Wh/km)"], mode="lines+markers", name="Consumption", line=dict(color=BLUE, width=3)))
            fig1.add_trace(go.Scatter(x=[cur_spd], y=[result["Consumption (Wh/km)"]], mode="markers", name="Current Speed", marker=dict(size=12, color=GOLD)))
            fig1.update_layout(title="Energy Consumption vs. Speed", xaxis_title="Speed (km/h)", yaxis_title="Wh/km")
            show_chart(fig1, height=360, show_legend=True)
        with c2:
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=sweep_df["Speed (km/h)"], y=sweep_df["Estimated Range (km)"], mode="lines+markers", name="Estimated Range", line=dict(color=TEAL, width=3)))
            fig2.add_trace(go.Scatter(x=[cur_spd], y=[result["Estimated Range (km)"]], mode="markers", name="Current Speed", marker=dict(size=12, color=GOLD)))
            fig2.update_layout(title="Driving Range vs. Speed", xaxis_title="Speed (km/h)", yaxis_title="km")
            show_chart(fig2, height=360, show_legend=True)

    with tab2:
        init_soc, rem_soc, dist_km = float(cfg["initial_soc"]), float(result["Remaining SOC (%)"]), float(cfg["distance_km"])
        dists = [dist_km * i / 24 for i in range(25)]
        socs = [max(0.0, init_soc - (init_soc - rem_soc) * (i / 24)) for i in range(25)]
        fig_soc = go.Figure()
        fig_soc.add_trace(go.Scatter(x=dists, y=socs, mode="lines+markers", name="Battery SOC (%)", line=dict(color=soc_color(rem_soc, target_soc), width=3), fill="tozeroy"))
        fig_soc.add_hline(y=10, line_dash="dash", line_color=ROSE, line_width=2, annotation_text="Minimum Reserve (10%)", annotation_position="top right")
        fig_soc.add_hline(y=target_soc, line_dash="dot", line_color=AMBER, line_width=2, annotation_text=f"Target SOC ({target_soc:.0f}%)", annotation_position="bottom right")
        fig_soc.update_layout(title="Battery SOC vs. Distance", xaxis_title="Distance (km)", yaxis_title="SOC (%)", yaxis_range=[0, 105])
        show_chart(fig_soc, height=370, show_legend=True)

    with tab3:
        mode_rows, mode_table = [], []
        for m in DRIVING_MODES:
            mr = run_vehicle_calculation(vehicle, mode_name=m, vehicle_name=selected_vehicle)
            mode_rows.extend([{"Mode": m, "Metric": "Consumption (Wh/km)", "Value": mr["Consumption (Wh/km)"]}, {"Mode": m, "Metric": "Estimated Range (km)", "Value": mr["Estimated Range (km)"]}])
            mode_speed = get_effective_mode_speed(cfg["speed_kmh"], vehicle, selected_vehicle, m)
            mode_time = cfg["distance_km"] / max(mode_speed, 1.0)
            mode_table.append([m, f"{mode_speed:.1f}", f"{mode_time:.2f}", f"{mr['Consumption (Wh/km)']:.1f}", f"{mr['Net Energy Used (kWh)']:.2f}", f"{mr['Estimated Range (km)']:.1f}", f"{mr['Remaining SOC (%)']:.1f}%"])
        mode_df = pd.DataFrame(mode_rows)
        fig_mode = px.bar(mode_df, x="Mode", y="Value", color="Metric", barmode="group", color_discrete_map={"Consumption (Wh/km)": BLUE, "Estimated Range (km)": TEAL}, text="Value", title=f"Driving Mode Comparison — {selected_vehicle}")
        fig_mode.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
        fig_mode.update_layout(yaxis_range=[0, max(mode_df["Value"].max() * 1.24, 1.0)])
        show_chart(fig_mode, height=350, show_legend=True)
        render_html_table(["Mode", "Effective Speed (km/h)", "Travel Time (h)", "Consumption (Wh/km)", "Net Energy (kWh)", "Range (km)", "Arrival SOC"], mode_table, align_right_cols={1, 2, 3, 4, 5, 6})

    with tab4:
        c1, c2 = st.columns(2)
        with c1:
            fdf = pd.DataFrame({"Force": ["Rolling", "Aerodynamic", "Gradient", "Total"], "N": [result["Rolling Resistance (N)"], result["Aerodynamic Drag (N)"], result["Gradient Resistance (N)"], result["Total Tractive Force (N)"]]})
            ff = px.bar(fdf, x="Force", y="N", color="Force", color_discrete_map={"Rolling": BLUE, "Aerodynamic": TEAL, "Gradient": GOLD, "Total": NAVY}, text="N", title="Resistance Forces (N)")
            ff.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
            show_chart(ff, height=330, show_legend=False)
        with c2:
            edf = pd.DataFrame({"Component": ["Traction", "Accel", "Aux", "Regen", "Net"], "kWh": [result["Traction Energy (kWh)"], result["Acceleration Energy (kWh)"], result["Auxiliary Energy (kWh)"], -result["Recovered Energy (kWh)"], result["Net Energy Used (kWh)"]]})
            fe = px.bar(edf, x="Component", y="kWh", color="Component", color_discrete_map={"Traction": BLUE, "Accel": TEAL, "Aux": GOLD, "Regen": EMERALD, "Net": NAVY}, text="kWh", title="Energy Breakdown (kWh)")
            fe.update_traces(texttemplate="%{text:.2f}", textposition="outside", cliponaxis=False)
            show_chart(fe, height=330, show_legend=False)


# =========================================================
# 11. PAGE: VEHICLE COMPARISON
# =========================================================

elif page == "Vehicle Comparison":
    render_page_header(
        "Vehicle Comparison",
        "Side-by-side efficiency, driving range, and specification comparison.",
    )
    sel_a, sel_b = st.columns(2)
    with sel_a:
        first_name = st.selectbox("Vehicle A", v_list, index=0, key="cmp_a")
    with sel_b:
        second_name = st.selectbox("Vehicle B", v_list, index=1 if len(v_list) > 1 else 0, key="cmp_b")

    first, second = vehicles[first_name], vehicles[second_name]
    r1 = run_vehicle_calculation(first, vehicle_name=first_name)
    r2 = run_vehicle_calculation(second, vehicle_name=second_name)

    card_a, card_b = st.columns(2)
    for col, name, data, res, accent in [
        (card_a, first_name, first, r1, BLUE),
        (card_b, second_name, second, r2, TEAL),
    ]:
        with col:
            with st.container(border=True):
                st.markdown(
                    f'<div style="font-size:17px;font-weight:800;color:{SLATE_900};margin-bottom:4px;">{html.escape(name)}</div>',
                    unsafe_allow_html=True,
                )
                img_path = get_vehicle_image(name)
                if img_path:
                    st.image(img_path, use_container_width=True)
                st.markdown(
                    f"""
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:8px;padding-top:8px;border-top:1px solid #F1F5F9;">
                        <div>
                            <div style="font-size:11px;font-weight:600;color:#64748B;text-transform:uppercase;">Consumption</div>
                            <div style="font-size:22px;font-weight:800;color:{accent};">{res['Consumption (Wh/km)']:.1f} <span style="font-size:12px;font-weight:600;color:#64748B;">Wh/km</span></div>
                        </div>
                        <div>
                            <div style="font-size:11px;font-weight:600;color:#64748B;text-transform:uppercase;">Est. Range</div>
                            <div style="font-size:22px;font-weight:800;color:{accent};">{res['Estimated Range (km)']:.1f} <span style="font-size:12px;font-weight:600;color:#64748B;">km</span></div>
                        </div>
                    </div>
                    <div style="display:flex;justify-content:space-between;font-size:12px;color:#64748B;margin-top:8px;padding-top:6px;border-top:1px solid #F1F5F9;">
                        <span>Battery: <strong style="color:#0F172A;">{data['battery_usable_kwh']} kWh</strong></span>
                        <span>Top Speed: <strong style="color:#0F172A;">{get_vehicle_top_speed(name, data)} km/h</strong></span>
                        <span>Arrival SOC: <strong style="color:#0F172A;">{res['Remaining SOC (%)']:.1f}%</strong></span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    c1, c2 = st.columns(2)
    with c1:
        df_c = pd.DataFrame({"Vehicle": [first_name, second_name], "Wh/km": [r1["Consumption (Wh/km)"], r2["Consumption (Wh/km)"]]})
        fc = px.bar(df_c, x="Vehicle", y="Wh/km", color="Vehicle", color_discrete_map={first_name: BLUE, second_name: TEAL}, text="Wh/km", title="Consumption (Wh/km) · Lower is Better")
        fc.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
        fc.update_layout(yaxis_range=[0, df_c["Wh/km"].max() * 1.24])
        show_chart(fc, height=320, show_legend=False)
    with c2:
        df_r = pd.DataFrame({"Vehicle": [first_name, second_name], "km": [r1["Estimated Range (km)"], r2["Estimated Range (km)"]]})
        fr = px.bar(df_r, x="Vehicle", y="km", color="Vehicle", color_discrete_map={first_name: BLUE, second_name: TEAL}, text="km", title="Estimated Range (km) · Higher is Better")
        fr.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
        fr.update_layout(yaxis_range=[0, df_r["km"].max() * 1.24])
        show_chart(fr, height=320, show_legend=False)


# =========================================================
# 12. PAGE: ENGINEERING RECOMMENDATIONS
# =========================================================

elif page == "Engineering Recommendations":
    render_page_header("Engineering Recommendations", "Actionable, quantified optimizations evaluated against your target arrival SOC.")
    st.session_state.saved_vehicle = st.selectbox("Select Electric Vehicle", v_list, index=v_list.index(st.session_state.saved_vehicle))
    selected_vehicle = st.session_state.saved_vehicle
    vehicle = vehicles[selected_vehicle]
    result = run_vehicle_calculation(vehicle, vehicle_name=selected_vehicle)
    cfg = st.session_state.journey_config
    rem_soc, target_soc, bat_cap = result["Remaining SOC (%)"], float(cfg.get("target_soc", 20)), vehicle["battery_usable_kwh"]

    k1, k2, k3 = st.columns(3)
    with k1: render_kpi_card("Energy Consumption", f"{result['Consumption (Wh/km)']:.1f}", "Wh/km", f"Mode: {st.session_state.saved_mode}")
    with k2: render_kpi_card("Remaining SOC", f"{rem_soc:.1f}", "%", soc_badge(rem_soc, target_soc), progress_pct=rem_soc, progress_color=soc_color(rem_soc, target_soc))
    with k3: render_kpi_card("Target Arrival SOC", f"{target_soc:.0f}", "%", f"Trip distance: {cfg['distance_km']:.0f} km")

    if rem_soc < target_soc:
        short_pct = target_soc - rem_soc
        cls, title, msg = "ev-status-red", f"Target Arrival SOC Not Met ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)", f"You arrive {short_pct:.1f}% ({short_pct/100*bat_cap:.1f} kWh) below your {target_soc:.0f}% target. Reduce speed, switch to Eco mode, or add a charging stop."
    elif rem_soc < target_soc + 10:
        cls, title, msg = "ev-status-amber", f"Target Met With Tight Buffer ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)", "You meet your target SOC with less than 10% buffer."
    else:
        cls, title, msg = "ev-status-green", f"Target Arrival SOC Comfortably Met ({rem_soc:.1f}% vs {target_soc:.0f}% Goal)", f"Projected arrival SOC beats your target by +{rem_soc - target_soc:.1f}%."

    st.markdown(f'<div class="ev-status-banner {cls}"><div class="ev-status-title">{title}</div><div class="ev-status-text">{msg}</div></div>', unsafe_allow_html=True)

    section_title("Quantified What-If Recommendations")
    recs = []
    if st.session_state.saved_mode != "Eco":
        eco_res = run_vehicle_calculation(vehicle, mode_name="Eco", vehicle_name=selected_vehicle)
        recs.append(("Switch to Eco Mode", f"Saves {result['Net Energy Used (kWh)'] - eco_res['Net Energy Used (kWh)']:.2f} kWh", "ev-badge-green", f"Lifts arrival SOC from {rem_soc:.1f}% to {eco_res['Remaining SOC (%)']:.1f}%."))
    if cfg["speed_kmh"] > 80:
        eco_s = max(70, cfg["speed_kmh"] - 20)
        sr = run_vehicle_calculation(vehicle, overrides={"speed_kmh": eco_s}, vehicle_name=selected_vehicle)
        recs.append((f"Reduce Speed to {eco_s} km/h", f"Saves {result['Net Energy Used (kWh)'] - sr['Net Energy Used (kWh)']:.2f} kWh", "ev-badge-blue", f"Lowers consumption to {sr['Consumption (Wh/km)']:.1f} Wh/km and lifts arrival SOC to {sr['Remaining SOC (%)']:.1f}%."))
    if cfg["auxiliary_power_w"] > 700:
        ar = run_vehicle_calculation(vehicle, overrides={"auxiliary_power_w": 700}, vehicle_name=selected_vehicle)
        recs.append(("Optimize HVAC & Auxiliary", f"Saves {result['Net Energy Used (kWh)'] - ar['Net Energy Used (kWh)']:.2f} kWh", "ev-badge-blue", "Pre-condition the cabin while plugged in."))
    best_name, best_res = min(((n, run_vehicle_calculation(v, vehicle_name=n)) for n, v in vehicles.items()), key=lambda x: x[1]["Consumption (Wh/km)"])
    recs.append(("Best EV for This Trip", "Fleet Leader", "ev-badge-green", f"{best_name} achieves {best_res['Consumption (Wh/km)']:.1f} Wh/km and {best_res['Remaining SOC (%)']:.1f}% arrival SOC."))

    for i in range(0, len(recs), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(recs):
                t, b, bc, body = recs[i + j]
                with cols[j]:
                    st.markdown(f'<div class="ev-rec-card"><div class="ev-rec-top"><span class="ev-rec-title">{html.escape(t)}</span><span class="ev-badge {bc}">{html.escape(b)}</span></div><div class="ev-rec-body">{html.escape(body)}</div></div>', unsafe_allow_html=True)


# =========================================================
# 13. PAGE: REFERENCES & SOURCES
# =========================================================

elif page == "References & Sources":
    render_page_header("References & Sources", "External vehicle specification sources, EV databases, and model constants.")
    tab1, tab2 = st.tabs(["Vehicle Sources & Links", "Model Constants & Notes"])
    with tab1:
        sources = [
            ("BYD Atto 3 — Wikipedia", "General vehicle specs, battery architecture, and drivetrain overview.", "https://en.wikipedia.org/wiki/BYD_Atto_3"),
            ("Tesla Model 3 — Wikipedia", "Aerodynamic drag coefficient, curb weight, and battery variants.", "https://en.wikipedia.org/wiki/Tesla_Model_3"),
            ("Tesla Model 3 RWD — EV Database", "Real-world energy consumption, usable battery, and range data.", "https://ev-database.org/car/3403/Tesla-Model-3-RWD"),
            ("BYD Atto 3 Evo AWD Excellence — EV Database", "Usable battery, efficiency ratings, and motorway range.", "http://ev-database.org/uk/car/3475/BYD-ATTO-3-Evo-AWD-Excellence"),
        ]
        for i in range(0, len(sources), 2):
            cols = st.columns(2)
            for j in range(2):
                if i + j < len(sources):
                    st_t, st_d, st_u = sources[i + j]
                    with cols[j]:
                        st.markdown(f'<div class="ev-ref-card"><div class="ev-ref-title">{html.escape(st_t)}</div><div class="ev-ref-desc">{html.escape(st_d)}</div><a class="ev-ref-link" href="{html.escape(st_u)}" target="_blank">&#x1F517; {html.escape(st_u)}</a></div>', unsafe_allow_html=True)
    with tab2:
        render_html_table(["Model Constant", "Value", "Notes"], [["Air Density (ρ)", "1.225 kg/m³", "Standard sea-level"], ["Gravity (g)", "9.81 m/s²", "Earth surface gravity"], ["Default Passenger Mass", "75 kg/person", "Configurable"], ["Minimum Battery Reserve", "10%", "Safety threshold"]])


# =========================================================
# 14. FOOTER
# =========================================================

render_footer()
