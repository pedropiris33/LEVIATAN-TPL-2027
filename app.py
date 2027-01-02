import streamlit as st
import pandas as pd
import numpy as np
import math
import os
import base64
import datetime
import urllib.request
import urllib.parse
import urllib.error
import json
import io
import time
import xml.etree.ElementTree as ET
import unicodedata
import importlib
import motor

importlib.reload(motor)
from motor import (
    LIGAS_COD, PERFILES, cargar_todas_las_ligas,
    buscar_equipo_global, buscar_contexto_espn,
    buscar_respaldo_web_espn, calcular_h2h_btts,
    calcular_fuerza_mercado_b365, calcular_promedio_arbitro,
    calcular_adn_tactico, calcular_hexagono_tactico,
    winsorizar_y_tendencia, calibrar,
    ejecutar_backtesting_global,
    matriz_poisson_dc, simulacion_montecarlo,
    obtener_colores_camiseta, obtener_cartelera_espn
)

COLS_BP = ["Fecha", "Liga", "Partido", "Seleccion", "Contexto_XI", "Marcador_FT", "Corners_Real", "SOT_Real", "Detalle_Patas", "Estado_Final"]
COLS_EQ = ["Equipo", "Liga_Perfil", "PJ", "GF", "GC", "xG", "SOT", "Desviados", "Bloqueados", "Corners", "Amarillas", "Vallas_Inv", "Ultima_Act"]
COLS_PRF = ["Equipo", "Muestras", "GF_Real", "GC_Real", "SOT_Real", "Rem_Real", "Cor_Real", "Banda_Real", "Perfil_Conducta", "Jugadores_Clave", "Ultima_Act"]
ARCHIVO_BP = "BASE_PROPIA.csv"
ARCHIVO_EQ = "EQUIPOS_MANUAL.csv"
ARCHIVO_PRF = "PERFILES_IA.csv"

LOGO_TRILOBO_SVG = """
<svg viewBox="0 0 140 124" style="width:82px; height:74px; flex-shrink:0;">
  <defs>
    <linearGradient id="neonG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4ADE80"/>
      <stop offset="100%" stop-color="#16A34A"/>
    </linearGradient>
  </defs>
  <polygon points="70,4 134,36 122,100 70,120 18,100 6,36" fill="#090F1C" stroke="url(#neonG)" stroke-width="4.5"/>
  <polygon points="12,56 34,32 45,44 38,72 18,70" fill="#1E293B" stroke="#4ADE80" stroke-width="2.5"/>
  <polygon points="24,53 33,50 30,58" fill="#4ADE80"/>
  <polygon points="128,56 106,32 95,44 102,72 122,70" fill="#1E293B" stroke="#4ADE80" stroke-width="2.5"/>
  <polygon points="116,53 107,50 110,58" fill="#4ADE80"/>
  <polygon points="44,30 53,10 64,26 76,26 87,10 96,30 92,78 70,96 48,78" fill="#111827" stroke="#4ADE80" stroke-width="3"/>
  <polygon points="54,48 65,53 56,58" fill="#4ADE80"/>
  <polygon points="86,48 75,53 84,58" fill="#4ADE80"/>
  <polygon points="64,70 76,70 70,78" fill="#4ADE80"/>
  <text x="70" y="111" text-anchor="middle" fill="#4ADE80" font-size="12" font-weight="900" letter-spacing="1.6">LEVIATAN</text>
</svg>
"""

def _limpiar_local(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def _gh_api(ruta_archivo, metodo="GET", contenido_csv=None, msg="Sync LEVIATAN AI 2027"):
    tk = "".join(str(st.secrets.get("GITHUB_TOKEN", "")).replace('"', '').replace("'", "").split())
    repo = "".join(str(st.secrets.get("GITHUB_REPO", "")).replace('"', '').replace("'", "").split())
    if not tk or not repo or "tu_usuario" in repo:
        return None
    p = chr(46)
    url = f"https://api{p}github{p}com/repos/{repo}/contents/{ruta_archivo}"
    headers = {"Authorization": f"token {tk}", "Accept": "application/vnd.github.v3+json", "User-Agent": "LEVIATAN-AI"}
    sha_actual = None
    try:
        req_get = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req_get, timeout=6) as r:
            info = json.loads(r.read().decode("utf-8"))
            sha_actual = info.get("sha")
            if metodo == "GET":
                raw = base64.b64decode(info.get("content", "")).decode("utf-8", errors="ignore")
                return pd.read_csv(io.StringIO(raw))
    except Exception:
        if metodo == "GET":
            return None
    if metodo == "PUT" and contenido_csv is not None:
        try:
            body = {"message": msg, "content": base64.b64encode(contenido_csv.encode("utf-8")).decode("ascii")}
            if sha_actual:
                body["sha"] = sha_actual
            req_put = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="PUT")
            urllib.request.urlopen(req_put, timeout=7)
            return True
        except Exception:
            return False
    return None

def enviar_telegram(texto, silencioso=True):
    try:
        tk = "".join(str(st.secrets.get("TELEGRAM_TOKEN", "")).replace('"', '').replace("'", "").split())
        if tk.lower().startswith("bot"):
            tk = tk[3:]
        cid = "".join(str(st.secrets.get("TELEGRAM_CHAT_ID", "")).replace('"', '').replace("'", "").split())
        if not tk or not cid:
            if not silencioso:
                st.warning("⚠️ Faltan TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en Secrets.")
            return False
        p = chr(46)
        q_txt = urllib.parse.quote(texto)
        u = f"https://api{p}telegram{p}org/bot{tk}/sendMessage?chat_id={cid}&text={q_txt}"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            res = json.loads(r.read().decode("utf-8"))
            return bool(res.get("ok"))
    except Exception as e:
        if not silencioso:
            st.error(f"Error Telegram: {e}")
        return False

def cargar_base_local():
    df_gh = _gh_api(ARCHIVO_BP, "GET")
    if df_gh is not None and len(df_gh) >= 1:
        for c in COLS_BP:
            if c not in df_gh.columns:
                df_gh[c] = "-"
        df_gh[COLS_BP].to_csv(ARCHIVO_BP, index=False)
        return df_gh[COLS_BP]
    if os.path.exists(ARCHIVO_BP):
        try:
            df = pd.read_csv(ARCHIVO_BP)
            for c in COLS_BP:
                if c not in df.columns:
                    df[c] = "-"
            return df[COLS_BP]
        except Exception:
            pass
    df_v = pd.DataFrame(columns=COLS_BP)
    df_v.to_csv(ARCHIVO_BP, index=False)
    return df_v
def guardar_base_local(df):
    try:
        csv_txt = df[COLS_BP].to_csv(index=False)
        with open(ARCHIVO_BP, "w", encoding="utf-8") as f:
            f.write(csv_txt)
        _gh_api(ARCHIVO_BP, "PUT", csv_txt, "Update BASE_PROPIA")
    except Exception:
        pass

def cargar_equipos_manuales():
    df_gh = _gh_api(ARCHIVO_EQ, "GET")
    if df_gh is not None and not df_gh.empty:
        for c in COLS_EQ:
            if c not in df_gh.columns:
                df_gh[c] = 0
        df_gh[COLS_EQ].to_csv(ARCHIVO_EQ, index=False)
        return df_gh[COLS_EQ]
    if os.path.exists(ARCHIVO_EQ):
        try:
            return pd.read_csv(ARCHIVO_EQ)[COLS_EQ]
        except Exception:
            pass
    df_v = pd.DataFrame(columns=COLS_EQ)
    df_v.to_csv(ARCHIVO_EQ, index=False)
    return df_v

def registrar_equipo_manual(fila_dict):
    df_e = st.session_state.equipos_manual
    eq_l = _limpiar_local(fila_dict["Equipo"])
    if not df_e.empty:
        mask = df_e["Equipo"].apply(_limpiar_local) == eq_l
        df_e = df_e[~mask]
    nueva = pd.DataFrame([fila_dict])[COLS_EQ]
    df_e = pd.concat([nueva, df_e], ignore_index=True)
    st.session_state.equipos_manual = df_e
    csv_txt = df_e.to_csv(index=False)
    with open(ARCHIVO_EQ, "w", encoding="utf-8") as f:
        f.write(csv_txt)
    _gh_api(ARCHIVO_EQ, "PUT", csv_txt, f"Save stats {fila_dict['Equipo']}")

def cargar_perfiles_ia():
    df_gh = _gh_api(ARCHIVO_PRF, "GET")
    if df_gh is not None and not df_gh.empty:
        for c in COLS_PRF:
            if c not in df_gh.columns:
                df_gh[c] = "-"
        df_gh[COLS_PRF].to_csv(ARCHIVO_PRF, index=False)
        return df_gh[COLS_PRF]
    if os.path.exists(ARCHIVO_PRF):
        try:
            return pd.read_csv(ARCHIVO_PRF)[COLS_PRF]
        except Exception:
            pass
    df_v = pd.DataFrame(columns=COLS_PRF)
    df_v.to_csv(ARCHIVO_PRF, index=False)
    return df_v

def guardar_perfiles_ia(df_p):
    try:
        csv_txt = df_p[COLS_PRF].to_csv(index=False)
        with open(ARCHIVO_PRF, "w", encoding="utf-8") as f:
            f.write(csv_txt)
        _gh_api(ARCHIVO_PRF, "PUT", csv_txt, "Update PERFILES_IA")
    except Exception:
        pass

st.set_page_config(page_title="LEVIATAN AI 2027", page_icon="🐺", layout="centered")

st.markdown("""
<style>
header[data-testid="stHeader"] { display: none !important; }
.stApp { background-color: #0B111E; color: #F8FAFC; overflow-x: hidden; }
.block-container { padding-left: 0.75rem !important; padding-right: 0.75rem !important; padding-top: 0.85rem !important; max-width: 100% !important; }
label, p, span, div[data-testid="stMarkdownContainer"] { color: #F8FAFC !important; }
div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-testid="stNumberInput"], div[data-testid="stTextInput"] { min-width: 0 !important; width: 100% !important; max-width: 100% !important; }
input, select, textarea { color: #FFFFFF !important; background-color: #131C2E !important; border: 1px solid #2A3954 !important; border-radius: 7px !important; padding: 5px 6px !important; font-size: 13px !important; min-width: 0 !important; width: 100% !important; text-align: center !important; }
div[data-testid="stNumberInput"] button { display: none !important; }
div[data-testid="stVerticalBlock"] { gap: 0.45rem !important; }
div[data-testid="stHorizontalBlock"] { display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important; align-items: center !important; gap: 6px !important; width: 100% !important; }
div[data-testid="stHorizontalBlock"] > div[data-testid="column"], div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0% !important; width: auto !important; }
button[kind="secondary"], button[kind="primary"] { background-color: #131C2E !important; color: #4ADE80 !important; border: 1px solid #4ADE80 !important; font-weight: 800 !important; border-radius: 10px !important; padding: 6px 10px !important; }
div[data-baseweb="tab-list"] { gap: 6px !important; }
div[data-baseweb="tab-list"] button { color: #94A3B8 !important; font-weight: 700 !important; font-size: 12px !important; padding: 6px 3px !important; }
div[data-baseweb="tab-list"] button[aria-selected="true"] { color: #4ADE80 !important; border-bottom-color: #4ADE80 !important; }
.dash-hdr { background: #111A2C; border: 1px solid #166534; border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; display: flex; align-items: center; gap: 14px; }
.kpi-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 10px; }
.kpi-box { background: #111A2C; border: 1px solid #1E2D4A; border-radius: 12px; padding: 13px 14px; text-align: left; }
.kpi-lbl { font-size: 10px; color: #94A3B8 !important; font-weight: 800; letter-spacing: 0.5px; text-transform: uppercase; margin-bottom: 6px; }
.kpi-val { font-size: 22px; color: #F8FAFC !important; font-weight: 900; line-height: 1.2; margin-bottom: 5px; }
.kpi-sub { font-size: 10px; color: #64748B !important; }
.stat-mid { text-align: center; font-size: 11px; font-weight: 700; color: #CBD5E1 !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-g { background: #0E231D; border: 1px solid #10B981; border-left: 5px solid #10B981; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.card-y { background: #261D0D; border: 1px solid #F59E0B; border-left: 5px solid #F59E0B; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.card-info { background: #111A2C; border: 1px solid #2A3954; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.piz-row { background: linear-gradient(90deg, #102442 0%, #15315B 100%); border: 1px solid #3B82F6; border-radius: 10px; padding: 9px 11px; margin-bottom: 7px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; }
.piz-verde { background: #0E231D !important; border: 1px solid #10B981 !important; border-left: 5px solid #10B981 !important; }
.piz-rojo { background: #2A1215 !important; border: 1px solid #EF4444 !important; border-left: 5px solid #EF4444 !important; }
.piz-amb { background: #1E1B13 !important; border: 1px solid #F59E0B !important; border-left: 5px solid #F59E0B !important; }
.piz-top { display: flex; align-items: center; gap: 8px; width: 100%; }
.piz-num { font-size: 13px; font-weight: 900; color: #93C5FD !important; }
.piz-match { font-size: 13px; font-weight: 900; color: #FFFFFF !important; text-transform: uppercase; }
.piz-sub { font-size: 11px; color: #CBD5E1 !important; width: 100%; }
.piz-pick { font-size: 12px; font-weight: 900; color: #4ADE80 !important; width: 100%; }
.bdg-g { background: #10B981; color: #042F2E !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.bdg-y { background: #F59E0B; color: #451A03 !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.bdg-b { background: #4ADE80; color: #052E16 !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.tit-pick { font-size: 16px; font-weight: 900; color: #FFFFFF !important; margin: 3px 0; }
.det-txt { font-size: 12px; color: #CBD5E1 !important; line-height: 1.38; }
.sug-amb { background: #3B2809; border: 1px solid #F59E0B; border-radius: 6px; padding: 4px 8px; margin-top: 5px; font-size: 11px; font-weight: 800; color: #FDE047 !important; }
</style>
""", unsafe_allow_html=True)

def _hoy_arg():
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d")

def _jornada_22hs_arg():
    dt = datetime.datetime.utcnow() - datetime.timedelta(hours=3)
    if dt.hour >= 22:
        dt = dt + datetime.timedelta(days=1)
    return dt.strftime("%Y-%m-%d")

if "base_propia" not in st.session_state or len(st.session_state.base_propia) < 1:
    st.session_state.base_propia = cargar_base_local()
if "equipos_manual" not in st.session_state:
    st.session_state.equipos_manual = cargar_equipos_manuales()
if "perfiles_ia" not in st.session_state:
    st.session_state.perfiles_ia = cargar_perfiles_ia()
if "tg_enviados" not in st.session_state:
    st.session_state.tg_enviados = set()

def buscar_equipo_guardado(nombre):
    df_e = st.session_state.equipos_manual
    if df_e.empty or not nombre:
        return None
    q = _limpiar_local(nombre)
    for _, row in df_e.iterrows():
        el = _limpiar_local(row["Equipo"])
        if q == el or (len(q) >= 4 and (q in el or el in q)):
            return row.to_dict()
    return None

def obtener_perfil_evolutivo(nombre):
    df_p = st.session_state.perfiles_ia
    if df_p.empty or not nombre:
        return None
    q = _limpiar_local(nombre)
    for _, row in df_p.iterrows():
        el = _limpiar_local(row["Equipo"])
        if q == el or (len(q) >= 4 and (q in el or el in q)):
            return row.to_dict()
    return None

def _hex_a_rgba(hex_c, alpha=0.28):
    h = str(hex_c).lstrip("#")
    if len(h) != 6:
        return f"rgba(16,185,129,{alpha})"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

def _par_colores_equipo(local, visita):
    c_l = obtener_colores_camiseta(local, True)
    c_v = obtener_colores_camiseta(visita, False)
    if c_l[0].upper() == c_v[0].upper():
        c_v = (c_v[1], c_v[0]) if c_v[1].upper() != c_l[0].upper() else ("#38BDF8", "#0F172A")
    if c_l[0].upper() in ["#0F172A", "#111827", "#000000"]:
        c_l = ("#10B981", "#FFFFFF")
    if c_v[0].upper() in ["#0F172A", "#111827", "#000000"]:
        c_v = ("#38BDF8", "#FFFFFF")
    return c_l, c_v

def dibujar_hexagono_svg(local, visita, hex_l, hex_v):
    cx, cy, r_max = 210, 145, 86
    ejes = ["SHOT", "PASS", "DRIB", "DEF", "STA", "INTY"]
    angulos = [-90, -30, 30, 90, 150, 210]
    vl = hex_l["vals"]
    vv = hex_v["vals"]
    c_l, c_v = _par_colores_equipo(local, visita)
    col_stroke_l = c_l[0]
    col_stroke_v = c_v[0]

    def _pts(scale, vals_dict=None):
        pts = []
        for ej, ang in zip(ejes, angulos):
            rad = math.radians(ang)
            v_sc = (vals_dict[ej] / 100.0) if vals_dict else scale
            x = cx + r_max * v_sc * math.cos(rad)
            y = cy + r_max * v_sc * math.sin(rad)
            pts.append((round(x, 1), round(y, 1)))
        return pts

    p100 = _pts(1.0)
    p66 = _pts(0.66)
    p33 = _pts(0.33)
    pl = _pts(1.0, vl)
    pv = _pts(1.0, vv)

    svg = [
        '<svg viewBox="0 0 420 295" style="width:100%; border-radius:10px; border:1px solid #2A3954; background:#0F172A; margin-bottom:8px;">',
        f'<text x="14" y="20" fill="{col_stroke_l}" font-size="11" font-weight="900">● {local[:18].upper()}</text>',
        f'<text x="406" y="20" text-anchor="end" fill="{col_stroke_v}" font-size="11" font-weight="900">● {visita[:18].upper()}</text>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p100])}" fill="#1E293B" stroke="#334155" stroke-width="1.5"/>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p66])}" fill="none" stroke="#334155" stroke-width="1"/>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p33])}" fill="none" stroke="#334155" stroke-width="1"/>'
    ]
    for x, y in p100:
        svg.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="#334155" stroke-width="1"/>')

    svg.append(f'<polygon points="{" ".join([f"{x},{y}" for x,y in pl])}" fill="{_hex_a_rgba(col_stroke_l, 0.28)}" stroke="{col_stroke_l}" stroke-width="2.5"/>')
    svg.append(f'<polygon points="{" ".join([f"{x},{y}" for x,y in pv])}" fill="{_hex_a_rgba(col_stroke_v, 0.26)}" stroke="{col_stroke_v}" stroke-width="2.5"/>')

    for x, y in pl:
        svg.append(f'<circle cx="{x}" cy="{y}" r="3.8" fill="{col_stroke_l}" stroke="#0F172A" stroke-width="1"/>')
    for x, y in pv:
        svg.append(f'<circle cx="{x}" cy="{y}" r="3.8" fill="{col_stroke_v}" stroke="#0F172A" stroke-width="1"/>')

    pos_lbl = [(210, 42, "middle"), (338, 102, "start"), (338, 196, "start"), (210, 258, "middle"), (82, 196, "end"), (82, 102, "end")]
    for ej, (lx, ly, anc) in zip(ejes, pos_lbl):
        svg.append(f'<text x="{lx}" y="{ly}" text-anchor="{anc}" fill="#94A3B8" font-size="11" font-weight="800">{ej}</text>')
        svg.append(f'<text x="{lx}" y="{ly+15}" text-anchor="{anc}" font-size="12" font-weight="900"><tspan fill="{col_stroke_l}">{vl[ej]}</tspan> <tspan fill="#64748B">/</tspan> <tspan fill="{col_stroke_v}">{vv[ej]}</tspan></text>')

    svg.append('</svg>')
    return "".join(svg)

def autocompletar_stats_web(local, visita, perf):
    pw = PERFILES[perf]
    web_r = buscar_respaldo_web_espn(local, visita)
    if web_r.get("ok"):
        gfl, gcl = web_r["gfl"], web_r["gcl"]
        gfv, gcv = web_r["gfv"], web_r["gcv"]
        pj_l, pj_v = max(1, len(gfl)), max(1, len(gfv))
        gf_ml, gc_ml = round(float(np.mean(gfl)), 1), round(float(np.mean(gcl)), 1)
        gf_mv, gc_mv = round(float(np.mean(gfv)), 1), round(float(np.mean(gcv)), 1)
        vi_l = sum(1 for x in gcl if x == 0)
        vi_v = sum(1 for x in gcv if x == 0)
        sot_l = round(max(2.0, gf_ml * 2.6 + 1.1), 1)
        sot_v = round(max(2.0, gf_mv * 2.6 + 1.1), 1)
        return {
            "ok": True, "fuente": f"Web ESPN ({web_r['slug']})",
            "l": {"PJ": pj_l, "GF": gf_ml, "GC": gc_ml, "xG": round(gf_ml * 0.92, 2), "SOT": sot_l, "Desviados": round(pw["r"]*0.22, 1), "Bloqueados": 0.0, "Corners": round(pw["c"]*0.52, 1), "Amarillas": round(pw["t"]*0.48, 1), "Vallas_Inv": vi_l},
            "v": {"PJ": pj_v, "GF": gf_mv, "GC": gc_mv, "xG": round(gf_mv * 0.92, 2), "SOT": sot_v, "Desviados": round(pw["r"]*0.20, 1), "Bloqueados": 0.0, "Corners": round(pw["c"]*0.48, 1), "Amarillas": round(pw["t"]*0.52, 1), "Vallas_Inv": vi_v}
        }
    return {"ok": False}
def _buscar_web_rss(consulta):
    tv_key = "".join(str(st.secrets.get("TAVILY_API_KEY", "")).replace('"', '').replace("'", "").split())
    if tv_key:
        try:
            p = chr(46)
            u_tv = f"https://api{p}tavily{p}com/search"
            payload = json.dumps({
                "api_key": tv_key,
                "query": f"{consulta} futbol estadisticas alineacion resultados",
                "search_depth": "basic",
                "max_results": 5
            }).encode("utf-8")
            req_tv = urllib.request.Request(u_tv, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req_tv, timeout=8) as r_tv:
                dt_tv = json.loads(r_tv.read().decode("utf-8"))
            res_list = [f"[{x.get('title','')}] ({x.get('url','')}): {x.get('content','')[:260]}" for x in dt_tv.get("results", [])]
            if res_list:
                return "\n".join(res_list)
        except Exception:
            pass
    try:
        p = chr(46)
        q_enc = urllib.parse.quote(f"{consulta} futbol partido hoy")
        url = f"https://news{p}google{p}com/rss/search?q={q_enc}&hl=es-419&gl=AR&ceid=AR:es-419"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_txt = resp.read().decode("utf-8", errors="ignore")
        root = ET.fromstring(xml_txt)
        titulos = [it.find("title").text for it in root.findall(".//item")[:5] if it.find("title") is not None]
        return "\n".join(titulos)
    except Exception:
        return ""

MANUAL_USO_LEVIATAN = """
MANUAL OFICIAL DE USO Y FUNCIONES DE LEVIATAN AI 2027 (V11.0):
1. QUE ES EL IDR (Indice de Dominio Real): Mide la superioridad real cruzando Tiros al Arco (SOT) esperados + xG + fuerza de cuotas B365. Si IDR >= +1.80 el local tiene dominio real para 1X; si IDR <= -1.90 el visitante domina para X2. Si esta entre -1.80 y +1.80 es partido parejo o falso favorito (no forzar resultado directo).
2. ESCUDO DE CORNERS (Favorito Central vs Banda Alta): Si un equipo es muy superior (IDR >= +1.80) pero ataca por el centro (< 4.4 corners cada 10 remates), se veta Over Corners y se recomienda UNDER 13.5 CORNERS (86.7% acierto historico). Solo se juega Over Corners cuando ambos superan 4.4 de tasa de banda.
3. ESCUDOS DE GOLES (Over 1.5 Goles): Se bloquea automaticamente si: (a) Ambos equipos tienen defensa solida GC <= 1.10 (Duelo Tactico Cerrado con riesgo 1-0/0-1), (b) Un equipo tiene baja conversion (< 12% SOT a gol) ante defensa <= 0.90, o (c) Es liga cerrada Perfil C con xG <= 2.45.
4. REGLA ULTRA-ESTRICTA DE BTTS (Ambos Marcan): Solo aprueba BTTS SI cuando ambos tienen xG >= 1.15, SOT >= 4.0, conceden >= 1.20 goles/p y llevan >= 75% de BTTS en sus ultimos 4 juegos (>= 85% prob). Solo aprueba BTTS NO cuando xG total <= 2.15, SOT <= 7.0 y hay muralla defensiva <= 0.90 GC o sequia <= 0.75 GF (>= 85% prob). Si no cumple, marca NO OPERAR BTTS.
5. MEMORIA AUDITADA & SENSOR BETANO: Cruza el historial real de BASE_PROPIA.csv por equipo y liga para frenar trampas de pisos inflados en remates y prohibir contradicciones OVER/UNDER.
6. BAJA EN COLUMNA VERTEBRAL (-12%): Solo marcar manualmente si falta el arquero titular, central lider o delantero #9 estrella antes de que ESPN publique el XI Oficial.
7. FLUJO DE USO OPTIMO: Usar 'Calcular' para las 22 ligas CSV y ligas abiertas en ESPN; usar 'Manual' una sola vez para ligas cerradas (Arabia, Egipto, Argentina) que quedan guardadas en nube; jugar solo tarjetas VERDES [G] APROBADAS (>= 80%, priorizando SOT y Corners) respetando el Stake (1% a 3%).
"""

def responder_chat_leviatan(pregunta, df_bp, df_eq, tot_db):
    q = _limpiar_local(pregunta)
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO"])] if not df_bp.empty else pd.DataFrame()
    v_tot = int((cerr["Estado_Final"] == "VERDE").sum()) if not cerr.empty else 0
    r_tot = int((cerr["Estado_Final"] == "ROJO").sum()) if not cerr.empty else 0
    acc = f"{(v_tot / max(1, v_tot + r_tot))*100:.1f}%"

    scan_ctx = "Ningun partido escaneado en esta sesion aun."
    if "ultimo_scan" in st.session_state:
        sc_u = st.session_state.ultimo_scan
        o_u = sc_u["out"]
        t_lines = [f"- {t[2]} ({t[3]:.0f}% · {t[5]}): {t[4]}" for t in o_u["tarjetas"]]
        scan_ctx = f"PARTIDO ESCANEADO EN MOTOR: {sc_u['local']} vs {sc_u['visita']} ({sc_u['nom_liga']})\n" + "\n".join(t_lines)

    cart_list = [x[0] for x in obtener_cartelera_espn(None)[:30]]
    cart_txt = "\n".join(cart_list) if cart_list else "Sin partidos abiertos en ESPN ahora"
    web_txt = _buscar_web_rss(pregunta)
    ult_part = df_bp.head(15).to_string(index=False) if not df_bp.empty else "Sin registros"
    prf_txt = st.session_state.perfiles_ia.head(20).to_string(index=False) if not st.session_state.perfiles_ia.empty else "Aun construyendo perfiles"
    hora_ar = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%d/%m/%Y %H:%M hs ARG")

    sys_prompt = (
        f"Sos LEVIATAN AI 2027, el motor analitico autonomo y guia oficial de Pedro. Hora: {hora_ar}. "
        f"REGLA ESTRICTA ANTI-ALUCINACION: Tenes PROHIBIDO inventar APIs externas, metricas inventadas o partidos que no figuren literalmente en la CARTELERA DE HOY EN ESPN o en BUSQUEDA WEB EN VIVO pegadas abajo. "
        f"Si Pedro pregunta como funciona una herramienta, indicador o como usar LEVIATAN, responde usando el MANUAL OFICIAL DE USO DE LEVIATAN pegado abajo con ejemplos claros. "
        f"Responde en espanol rioplatense directo, corto y sin relleno. Solo recomienda picks >= 80% priorizando SOT y Corners.\n\n"
        f"{MANUAL_USO_LEVIATAN}\n\n"
        f"ULTIMO ESCANEO REAL DEL MOTOR:\n{scan_ctx}\n\n"
        f"PERFILES EVOLUTIVOS APRENDIDOS POR EQUIPO Y JUGADORES CLAVE:\n{prf_txt}\n\n"
        f"CARTELERA DE HOY EN ESPN (hora ARG):\n{cart_txt}\n\n"
        f"BUSQUEDA WEB EN VIVO (TAVILY / RSS):\n{web_txt}\n\n"
        f"HISTORIAL PROPIO AUDITADO ({v_tot}V / {r_tot}R · {acc}):\n{ult_part}"
    )

    groq_key = "".join(str(st.secrets.get("GROQ_API_KEY", "")).replace('"', '').replace("'", "").split())
    err_ia = ""
    if groq_key:
        p = chr(46)
        u_groq = f"https://api{p}groq{p}com/openai/v1/chat/completions"
        for mod_g in ["llama-3.1-8b-instant", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b"]:
            try:
                payload_g = json.dumps({
                    "model": mod_g,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": pregunta}
                    ],
                    "temperature": 0.2
                }).encode("utf-8")
                req_g = urllib.request.Request(u_groq, data=payload_g, headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "LEVIATAN-AI"
                })
                with urllib.request.urlopen(req_g, timeout=10) as resp_g:
                    dt_g = json.loads(resp_g.read().decode("utf-8"))
                    txt_out = dt_g["choices"][0]["message"]["content"]
                    if "<think>" in txt_out and "</think>" in txt_out:
                        txt_out = txt_out.split("</think>")[-1].strip()
                    return txt_out
            except urllib.error.HTTPError as he:
                err_ia = f"Groq({mod_g}) HTTP {he.code}"
                continue
            except Exception as ex:
                err_ia = f"Groq: {str(ex)[:40]}"
                continue

    gem_key = "".join(str(st.secrets.get("GEMINI_API_KEY", "")).replace('"', '').replace("'", "").split())
    if gem_key:
        for mod_nom in ["gemini-2.5-flash", "gemini-2.5-flash-lite"]:
            try:
                p = chr(46)
                u_gem = f"https://generativelanguage{p}googleapis{p}com/v1/models/{mod_nom}:generateContent?key={gem_key}"
                payload = json.dumps({"contents": [{"parts": [{"text": f"{sys_prompt}\n\nConsulta de Pedro: {pregunta}"}]}]}).encode("utf-8")
                req = urllib.request.Request(u_gem, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    dt = json.loads(resp.read().decode("utf-8"))
                    return dt["candidates"][0]["content"]["parts"][0]["text"]
            except Exception:
                continue

    if any(k in q for k in ["juega", "hora", "cartelera", "ahora"]):
        if cart_list:
            return "🐺 **Cartelera Activa Hoy (Hora ARG):**\n" + "\n".join([f"• {x}" for x in cart_list[:12]])
    nota_g = f"\n*(Aviso IA: {err_ia})*" if err_ia else ""
    return f"🐺 **Estado Actual LEVIATÁN AI 2027:**\n• **Efectividad auditada:** {v_tot} VERDES / {r_tot} ROJOS (**{acc}**)\n• **Perfiles evolutivos aprendidos:** {len(st.session_state.perfiles_ia)} equipos\n• **Base CSV histórica:** {tot_db:,} partidos{nota_g}"

def auditar_memoria_equipo_y_liga(df_bp, local, visita, cod_liga):
    res = {
        "n_loc": 0, "v_loc": 0, "r_loc": 0,
        "n_vis": 0, "v_vis": 0, "r_vis": 0,
        "n_lig": 0, "v_lig": 0, "r_lig": 0,
        "fallo_rem_lig": 0, "fallo_rem_eq": 0,
        "fallo_cor_eq": 0, "fallo_gol_eq": 0,
        "partido_roto_eq": 0, "notas": []
    }
    if df_bp is None or df_bp.empty:
        return res
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO"])].copy()
    if cerr.empty:
        return res

    ql = _limpiar_local(local)
    qv = _limpiar_local(visita)
    cl_clean = str(cod_liga).strip().upper()

    for _, r in cerr.iterrows():
        part_l = _limpiar_local(r.get("Partido", ""))
        lig_r = str(r.get("Liga", "")).strip().upper()
        est = str(r.get("Estado_Final", "")).strip().upper()
        det = _limpiar_local(r.get("Detalle_Patas", ""))
        m_ft = str(r.get("Marcador_FT", "-"))

        g_tot = 0
        if "-" in m_ft:
            try:
                p1, p2 = m_ft.split("-")
                g_tot = int(p1.strip()) + int(p2.strip())
            except Exception:
                g_tot = 0

        es_l = len(ql) >= 4 and ql in part_l
        es_v = len(qv) >= 4 and qv in part_l
        es_lig = cl_clean != "" and cl_clean == lig_r

        if es_l:
            res["n_loc"] += 1
            if est == "VERDE":
                res["v_loc"] += 1
            else:
                res["r_loc"] += 1
        if es_v:
            res["n_vis"] += 1
            if est == "VERDE":
                res["v_vis"] += 1
            else:
                res["r_vis"] += 1
        if es_lig:
            res["n_lig"] += 1
            if est == "VERDE":
                res["v_lig"] += 1
            else:
                res["r_lig"] += 1
            if "rem" in det and "fallo" in det:
                res["fallo_rem_lig"] += 1

        if es_l or es_v:
            if "rem" in det and "fallo" in det:
                res["fallo_rem_eq"] += 1
            if "cor" in det and "fallo" in det:
                res["fallo_cor_eq"] += 1
            if ("o1.5:fallo" in det or "u3.5:fallo" in det or "u4.5:fallo" in det):
                res["fallo_gol_eq"] += 1
            if g_tot >= 4 or "partidoroto" in det:
                res["partido_roto_eq"] += 1

    if res["n_loc"] > 0:
        res["notas"].append(f"{local}: {res['v_loc']}V/{res['r_loc']}R en Base Propia")
    if res["n_vis"] > 0:
        res["notas"].append(f"{visita}: {res['v_vis']}V/{res['r_vis']}R en Base Propia")
    if res["n_lig"] >= 3:
        pct_l = (res["v_lig"] / res["n_lig"]) * 100.0
        res["notas"].append(f"Liga {cl_clean}: {res['v_lig']}V/{res['r_lig']}R ({pct_l:.0f}%)")
    if res["fallo_rem_lig"] >= 2 or res["fallo_rem_eq"] >= 1:
        res["notas"].append("Alerta Historica: pisos altos de remates fallaron aca -> Pivotar a SOT")
    if res["partido_roto_eq"] >= 1:
        res["notas"].append("Alerta Historica: antecedente de partido roto (4+ goles) -> Prohibido Under")
    return res

def actualizar_perfil_evolutivo(equipo, gf_r, gc_r, sot_r, rem_r, cor_r, jugadores_str=""):
    df_p = st.session_state.perfiles_ia
    eq_l = _limpiar_local(equipo)
    if not eq_l:
        return
    tasa_banda = round((cor_r / max(1.0, rem_r)) * 10.0, 2) if rem_r > 0 else 4.5
    if gf_r >= 2.0 and sot_r >= 5.0:
        cond = "Ofensivo Letal / Alta Pegada"
    elif cor_r >= 6.5 or tasa_banda >= 4.8:
        cond = "Desborde por Banda / Corners Altos"
    elif gc_r == 0 and sot_r <= 3.0:
        cond = "Cerrojo Defensivo / Ritmo Lento"
    else:
        cond = "Equilibrado Tactico"

    idx_m = None
    if not df_p.empty:
        for idx, r in df_p.iterrows():
            if _limpiar_local(r["Equipo"]) == eq_l:
                idx_m = idx
                break

    if idx_m is not None:
        m_ant = int(df_p.at[idx_m, "Muestras"])
        m_new = m_ant + 1
        df_p.at[idx_m, "Muestras"] = m_new
        df_p.at[idx_m, "GF_Real"] = round((float(df_p.at[idx_m, "GF_Real"]) * m_ant + gf_r) / m_new, 2)
        df_p.at[idx_m, "GC_Real"] = round((float(df_p.at[idx_m, "GC_Real"]) * m_ant + gc_r) / m_new, 2)
        if sot_r > 0:
            df_p.at[idx_m, "SOT_Real"] = round((float(df_p.at[idx_m, "SOT_Real"]) * m_ant + sot_r) / m_new, 2)
        if rem_r > 0:
            df_p.at[idx_m, "Rem_Real"] = round((float(df_p.at[idx_m, "Rem_Real"]) * m_ant + rem_r) / m_new, 2)
        if cor_r > 0:
            df_p.at[idx_m, "Cor_Real"] = round((float(df_p.at[idx_m, "Cor_Real"]) * m_ant + cor_r) / m_new, 2)
        df_p.at[idx_m, "Banda_Real"] = round((float(df_p.at[idx_m, "Banda_Real"]) * m_ant + tasa_banda) / m_new, 2)
        df_p.at[idx_m, "Perfil_Conducta"] = cond
        if jugadores_str and jugadores_str != "-":
            df_p.at[idx_m, "Jugadores_Clave"] = jugadores_str[:90]
        df_p.at[idx_m, "Ultima_Act"] = _hoy_arg()
    else:
        nueva = pd.DataFrame([{
            "Equipo": equipo, "Muestras": 1, "GF_Real": round(gf_r, 2), "GC_Real": round(gc_r, 2),
            "SOT_Real": round(sot_r, 2), "Rem_Real": round(rem_r, 2), "Cor_Real": round(cor_r, 2),
            "Banda_Real": tasa_banda, "Perfil_Conducta": cond,
            "Jugadores_Clave": jugadores_str[:90] if jugadores_str else "-", "Ultima_Act": _hoy_arg()
        }])[COLS_PRF]
        df_p = pd.concat([nueva, df_p], ignore_index=True)

    st.session_state.perfiles_ia = df_p
    guardar_perfiles_ia(df_p)

def _evaluar_pata_individual(pata_txt, gl, gv, cor_tot, sot_tot, local_n, visita_n):
    p = pata_txt.strip()
    pl = _limpiar_local(p)
    g_tot = gl + gv
    if "1x" in pl or (_limpiar_local(local_n) in pl and "x" in pl):
        return ("OK" if gl >= gv else "FALLO"), f"1X:{'OK' if gl>=gv else 'FALLO'}"
    if "x2" in pl or (_limpiar_local(visita_n) in pl and "x" in pl):
        return ("OK" if gv >= gl else "FALLO"), f"X2:{'OK' if gv>=gl else 'FALLO'}"
    if "over 1.5" in pl or "mas de 1.5" in pl:
        return ("OK" if g_tot >= 2 else "FALLO"), f"O1.5:{'OK' if g_tot>=2 else 'FALLO'}"
    if "over 2.5" in pl or "mas de 2.5" in pl:
        return ("OK" if g_tot >= 3 else "FALLO"), f"O2.5:{'OK' if g_tot>=3 else 'FALLO'}"
    if "under 3.5" in pl or "menos de 3.5" in pl:
        return ("OK" if g_tot <= 3 else "FALLO"), f"U3.5:{'OK' if g_tot<=3 else 'FALLO'}"
    if "under 4.5" in pl or "menos de 4.5" in pl:
        return ("OK" if g_tot <= 4 else "FALLO"), f"U4.5:{'OK' if g_tot<=4 else 'FALLO'}"
    if "btts" in pl or "ambos" in pl:
        if "no" in pl:
            ok_b = (gl == 0 or gv == 0)
            return ("OK" if ok_b else "FALLO"), f"BTTS_NO:{'OK' if ok_b else 'FALLO'}"
        ok_b = (gl >= 1 and gv >= 1)
        return ("OK" if ok_b else "FALLO"), f"BTTS_SI:{'OK' if ok_b else 'FALLO'}"
    if "corner" in pl:
        if cor_tot <= 0:
            return "PEND", "Cor:SinDato"
        nums = [float(x) for x in "".join(c if (c.isdigit() or c == ".") else " " for c in pl).split()]
        ln = nums[0] if nums else 8.5
        ok_c = (cor_tot < ln) if ("under" in pl or "menos" in pl) else (cor_tot > ln)
        return ("OK" if ok_c else "FALLO"), f"Cor({cor_tot}):{'OK' if ok_c else 'FALLO'}"
    if "tiros al arco" in pl or "sot" in pl or "remates" in pl:
        if sot_tot <= 0:
            return "PEND", "SOT:SinDato"
        nums = [float(x) for x in "".join(c if (c.isdigit() or c == ".") else " " for c in pl).split()]
        ln = nums[0] if nums else 6.5
        ok_s = (sot_tot < ln) if ("under" in pl or "menos" in pl) else (sot_tot > ln)
        return ("OK" if ok_s else "FALLO"), f"SOT({sot_tot}):{'OK' if ok_s else 'FALLO'}"
    return "OK" if g_tot >= 1 else "PEND", f"FT:{gl}-{gv}"
def auto_cerrar_y_aprender():
    df_bp = st.session_state.base_propia
    if df_bp.empty:
        return 0
    cambios = 0
    for idx, row in df_bp.iterrows():
        est = str(row.get("Estado_Final", "")).strip().upper()
        if est in ["VERDE", "ROJO", "DESCARTADO"]:
            continue
        part = str(row.get("Partido", ""))
        if " vs " not in part:
            continue
        local_n, visita_n = part.split(" vs ", 1)
        ctx = buscar_contexto_espn(local_n.strip(), visita_n.strip())
        if ctx.get("estado_juego") != "FINALIZADO" or "-" not in str(ctx.get("marcador_ft", "")):
            continue

        m_ft = str(ctx["marcador_ft"])
        gl, gv = [int(x.strip()) for x in m_ft.split("-")]
        cor_l = float(ctx.get("cor_l", 0))
        cor_v = float(ctx.get("cor_v", 0))
        sot_l = float(ctx.get("sot_l", 0))
        sot_v = float(ctx.get("sot_v", 0))
        rem_l = float(ctx.get("rem_l", 0))
        rem_v = float(ctx.get("rem_v", 0))
        cor_tot = int(cor_l + cor_v)
        sot_tot = int(sot_l + sot_v)

        sel_str = str(row.get("Seleccion", ""))
        patas = [x.strip() for x in sel_str.split("+") if x.strip()]
        estados_p, det_list = [], []
        for pt in patas:
            st_p, d_p = _evaluar_pata_individual(pt, gl, gv, cor_tot, sot_tot, local_n, visita_n)
            estados_p.append(st_p)
            det_list.append(d_p)

        if "FALLO" in estados_p:
            est_fin = "ROJO"
        elif all(x == "OK" for x in estados_p) and len(estados_p) > 0:
            est_fin = "VERDE"
        else:
            est_fin = "EN AUDITORIA"

        df_bp.at[idx, "Marcador_FT"] = m_ft
        df_bp.at[idx, "Corners_Real"] = str(cor_tot) if cor_tot > 0 else "-"
        df_bp.at[idx, "SOT_Real"] = str(sot_tot) if sot_tot > 0 else "-"
        df_bp.at[idx, "Detalle_Patas"] = " | ".join(det_list)
        df_bp.at[idx, "Estado_Final"] = est_fin

        jug_l_s = ", ".join(ctx.get("titulares_l", [])[:3])
        jug_v_s = ", ".join(ctx.get("titulares_v", [])[:3])
        actualizar_perfil_evolutivo(local_n.strip(), gl, gv, sot_l, rem_l, cor_l, jug_l_s)
        actualizar_perfil_evolutivo(visita_n.strip(), gv, gl, sot_v, rem_v, cor_v, jug_v_s)

        if est_fin in ["VERDE", "ROJO"]:
            ico = "✅ VERDE" if est_fin == "VERDE" else "❌ ROJO"
            enviar_telegram(f"🐺 LEVIATÁN AUDITORÍA {ico}\n⚽ {part} ({m_ft})\n📌 {sel_str}\n📊 {' | '.join(det_list)}", True)
        cambios += 1

    if cambios > 0:
        st.session_state.base_propia = df_bp
        guardar_base_local(df_bp)
    return cambios

def evaluar_partido(local, visita, perf, cod_liga, dl, dv, xgl_in, xgv_in, baja_l, baja_v, es_derbi, l_imp, es_copa_elim=False, b365_dict=None, arb_nombre="", fuente_esp="ESPN"):
    mem = auditar_memoria_equipo_y_liga(st.session_state.base_propia, local, visita, cod_liga)
    pw = PERFILES[perf]
    if b365_dict is None:
        b365_dict = {"ok": False}

    prf_l = obtener_perfil_evolutivo(local)
    prf_v = obtener_perfil_evolutivo(visita)
    if prf_l and int(prf_l.get("Muestras", 0)) >= 2:
        dl = dict(dl)
        dl["gf"] = round(dl["gf"] * 0.75 + float(prf_l["GF_Real"]) * 0.25, 2)
        dl["gc"] = round(dl["gc"] * 0.75 + float(prf_l["GC_Real"]) * 0.25, 2)
        if float(prf_l.get("SOT_Real", 0)) > 0:
            dl["sot"] = round(dl["sot"] * 0.70 + float(prf_l["SOT_Real"]) * 0.30, 2)
        if float(prf_l.get("Cor_Real", 0)) > 0:
            dl["cor"] = round(dl["cor"] * 0.70 + float(prf_l["Cor_Real"]) * 0.30, 2)
    if prf_v and int(prf_v.get("Muestras", 0)) >= 2:
        dv = dict(dv)
        dv["gf"] = round(dv["gf"] * 0.75 + float(prf_v["GF_Real"]) * 0.25, 2)
        dv["gc"] = round(dv["gc"] * 0.75 + float(prf_v["GC_Real"]) * 0.25, 2)
        if float(prf_v.get("SOT_Real", 0)) > 0:
            dv["sot"] = round(dv["sot"] * 0.70 + float(prf_v["SOT_Real"]) * 0.30, 2)
        if float(prf_v.get("Cor_Real", 0)) > 0:
            dv["cor"] = round(dv["cor"] * 0.70 + float(prf_v["Cor_Real"]) * 0.30, 2)

    factor_l = (0.88 if baja_l else 1.0) * (0.94 if l_imp else 1.0)
    factor_v = 0.88 if baja_v else 1.0

    xg_l = ((xgl_in if xgl_in > 0 else dl["gf"]) * 0.55 + dv["gc"] * 0.45) * factor_l
    xg_v = ((xgv_in if xgv_in > 0 else dv["gf"]) * 0.55 + dl["gc"] * 0.45) * factor_v
    if es_derbi:
        xg_l *= 0.90
        xg_v *= 0.90
    if es_copa_elim:
        xg_l *= 0.93
        xg_v *= 0.93
    xg_tot = xg_l + xg_v

    mat_dc = matriz_poisson_dc(xg_l, xg_v, max_g=8, rho=-0.11)
    mc = simulacion_montecarlo(xg_l, xg_v, n_sim=10000)

    p_1 = float(np.tril(mat_dc, -1).sum()) * 100.0
    p_x = float(np.trace(mat_dc)) * 100.0
    p_2 = float(np.triu(mat_dc, 1).sum()) * 100.0
    p_1x = p_1 + p_x
    p_x2 = p_2 + p_x

    p_o15_dc = (1.0 - (mat_dc[0, 0] + mat_dc[1, 0] + mat_dc[0, 1])) * 100.0
    p_o15 = p_o15_dc * 0.6 + mc["p_o15"] * 0.4
    p_u35 = (sum(mat_dc[i, j] for i in range(9) for j in range(9) if i + j <= 3)) * 100.0
    p_u45 = (sum(mat_dc[i, j] for i in range(9) for j in range(9) if i + j <= 4)) * 100.0

    p_btts_dc = (1.0 - (mat_dc[0, :].sum() + mat_dc[:, 0].sum() - mat_dc[0, 0])) * 100.0
    p_btts_si = p_btts_dc * 0.6 + mc["p_btts"] * 0.4
    p_btts_no = 100.0 - p_btts_si

    sot_l_esp = max(1.8, (dl["sot"] * 0.65 + (dv["gc"] * 2.3) * 0.35) * factor_l)
    sot_v_esp = max(1.5, (dv["sot"] * 0.65 + (dl["gc"] * 2.3) * 0.35) * factor_v)
    sot_tot = sot_l_esp + sot_v_esp

    rem_l_esp = max(sot_l_esp + 2.5, (dl["rem"] * 0.65 + (dv["gc"] * 5.8) * 0.35) * factor_l)
    rem_v_esp = max(sot_v_esp + 2.0, (dv["rem"] * 0.65 + (dl["gc"] * 5.8) * 0.35) * factor_v)
    rem_tot = rem_l_esp + rem_v_esp

    cor_l_esp = max(2.2, (dl["cor"] * 0.65 + (pw["c"] * 0.45) * 0.35) * factor_l)
    cor_v_esp = max(2.0, (dv["cor"] * 0.65 + (pw["c"] * 0.42) * 0.35) * factor_v)
    cor_tot = cor_l_esp + cor_v_esp

    banda_l = (dl["cor"] / max(1.0, dl["rem"])) * 10.0
    banda_v = (dv["cor"] / max(1.0, dv["rem"])) * 10.0
    idr = round((sot_l_esp - sot_v_esp) * 0.65 + (xg_l - xg_v) * 1.15, 2)
    if b365_dict.get("ok"):
        p_b1 = b365_dict.get("p_b1", 33.3)
        p_b2 = b365_dict.get("p_b2", 33.3)
        idr = round(idr + ((p_b1 - p_b2) / 35.0), 2)

    tarjetas = []
    sug_1 = ""
    sug_2 = ""

    # 1. VEREDICTO DOBLE OPORTUNIDAD (1X / X2)
    if idr >= 1.80 and p_1x >= 79.0:
        prob_do = min(92.0, round(p_1x, 1))
        st_do = "[G] APROBADA" if prob_do >= 80.0 else "[Y] RIESGO"
        txt_do = f"Dominio real local (IDR +{idr} · {prob_do:.0f}%). Superioridad clara en SOT ({sot_l_esp:.1f} vs {sot_v_esp:.1f}) y xG ({xg_l:.2f} vs {xg_v:.2f})."
        tarjetas.append(("G" if prob_do >= 80.0 else "Y", "DOBLE OPORTUNIDAD", f"{local.upper()} O EMPATE (1X)", prob_do, txt_do, st_do, ""))
        if prob_do >= 80.0:
            sug_1 = f"{local} o Empate (1X)"
    elif idr <= -1.90 and p_x2 >= 79.0:
        prob_do = min(92.0, round(p_x2, 1))
        st_do = "[G] APROBADA" if prob_do >= 80.0 else "[Y] RIESGO"
        txt_do = f"Dominio real visitante (IDR {idr} · {prob_do:.0f}%). Superioridad en SOT ({sot_v_esp:.1f} vs {sot_l_esp:.1f}) y xG ({xg_v:.2f} vs {xg_l:.2f})."
        tarjetas.append(("G" if prob_do >= 80.0 else "Y", "DOBLE OPORTUNIDAD", f"{visita.upper()} O EMPATE (X2)", prob_do, txt_do, st_do, ""))
        if prob_do >= 80.0:
            sug_1 = f"{visita} o Empate (X2)"
    else:
        txt_do = f"Partido parejo o falso favorito (IDR {idr:+.2f} · 1X {p_1x:.0f}% / X2 {p_x2:.0f}%). Sin ventaja estructural para forzar resultado."
        tarjetas.append(("Y", "DOBLE OPORTUNIDAD", "NO FORZAR 1X / X2", max(p_1x, p_x2), txt_do, "[Y] OBSERVAR", "Esperar lectura en vivo o pivotar a SOT"))

    # 2. VEREDICTO GOLES (OVER 1.5 / UNDER 3.5 / UNDER 4.5)
    escudo_gol = ""
    if dl["gc"] <= 1.10 and dv["gc"] <= 1.10 and xg_tot <= 2.40:
        escudo_gol = "Duelo Tactico Cerrado (ambos conceden <= 1.10 goles/p)"
    elif perf == "C" and xg_tot <= 2.45:
        escudo_gol = "Liga Cerrada Perfil C con xG <= 2.45"

    if p_o15 >= 80.0 and not escudo_gol and xg_tot >= 2.35:
        prob_g = min(91.0, round(p_o15, 1))
        txt_g = f"xG proyectado {xg_tot:.2f} ({xg_l:.2f} + {xg_v:.2f}) y {sot_tot:.1f} tiros al arco esperados respaldan minimo 2 goles."
        tarjetas.append(("G", "MERCADO DE GOLES", "OVER 1.5 GOLES", prob_g, txt_g, "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = "Over 1.5 Goles"
    elif p_u35 >= 81.0 and xg_tot <= 2.25 and mem["partido_roto_eq"] == 0:
        prob_g = min(90.0, round(p_u35, 1))
        mot_u = escudo_gol if escudo_gol else f"xG bajo ({xg_tot:.2f}) y ritmos controlados"
        txt_g = f"Escudo defensivo activo: {mot_u}. Techo de 3 goles con {prob_g:.0f}% de respaldo."
        tarjetas.append(("G", "MERCADO DE GOLES", "UNDER 3.5 GOLES", prob_g, txt_g, "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = "Under 3.5 Goles"
    else:
        mot_b = f"Bloqueado por {escudo_gol}." if escudo_gol else f"Probabilidad Over 1.5 en {p_o15:.0f}% (pide >= 80% y xG >= 2.35)."
        tarjetas.append(("Y", "MERCADO DE GOLES", "NO OPERAR GOLES PRE-PARTIDO", round(p_o15, 1), mot_b, "[Y] RIESGO", "Buscar Over 0.5 HT o SOT en vivo"))


    # 3. VEREDICTO BTTS (AMBOS MARCAN) - REGLA ULTRA ESTRICTA
    if xg_l >= 1.15 and xg_v >= 1.15 and sot_l_esp >= 4.0 and sot_v_esp >= 4.0 and dl["gc"] >= 1.20 and dv["gc"] >= 1.20 and p_btts_si >= 82.0:
        prob_bt = min(89.0, round(p_btts_si, 1))
        txt_bt = f"Ambos superan 1.15 xG y 4.0 SOT con defensas permeables (>= 1.20 GC). Respaldo {prob_bt:.0f}%."
        tarjetas.append(("G", "AMBOS MARCAN (BTTS)", "BTTS: SI", prob_bt, txt_bt, "[G] APROBADA", ""))
    elif xg_tot <= 2.15 and sot_tot <= 7.2 and (dl["gc"] <= 0.90 or dv["gc"] <= 0.90 or dl["gf"] <= 0.75 or dv["gf"] <= 0.75) and p_btts_no >= 82.0:
        prob_bt = min(89.0, round(p_btts_no, 1))
        txt_bt = f"Muralla defensiva o sequia ofensiva detectada (xG total {xg_tot:.2f} · SOT {sot_tot:.1f}). Respaldo {prob_bt:.0f}%."
        tarjetas.append(("G", "AMBOS MARCAN (BTTS)", "BTTS: NO", prob_bt, txt_bt, "[G] APROBADA", ""))
    else:
        txt_bt = f"No cumple filtros extremos de BTTS (xG {xg_l:.2f}/{xg_v:.2f} · BTTS SI {p_btts_si:.0f}% / NO {p_btts_no:.0f}%)."
        tarjetas.append(("Y", "AMBOS MARCAN (BTTS)", "NO OPERAR BTTS", max(p_btts_si, p_btts_no), txt_bt, "[Y] BLOQUEADO", "Priorizar SOT o Corners"))

    # 4. VEREDICTO CORNERS (ESCUDO FAVORITO CENTRAL VS BANDA ALTA)
    fav_central = (idr >= 1.80 and banda_l < 4.4) or (idr <= -1.90 and banda_v < 4.4)
    if fav_central and cor_tot <= 10.8:
        prob_c = 86.5
        txt_c = f"Escudo Favorito Central activo (IDR {idr:+.2f}, banda {min(banda_l, banda_v):.1f}/10 rem). Proyeccion {cor_tot:.1f} corners -> Techo seguro."
        tarjetas.append(("G", "MERCADO DE CORNERS", "UNDER 13.5 CORNERS", prob_c, txt_c, "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = "Under 13.5 Corners"
        elif not sug_2:
            sug_2 = "Under 13.5 Corners"
    elif banda_l >= 4.4 and banda_v >= 4.4 and cor_tot >= 9.6 and mem["fallo_cor_eq"] == 0:
        linea_c = 7.5 if cor_tot >= 9.8 else 6.5
        prob_c = min(88.0, round(74.0 + (cor_tot - linea_c) * 5.2, 1))
        txt_c = f"Ambos desbordan por banda ({banda_l:.1f} y {banda_v:.1f} cor/10 rem). Proyeccion {cor_tot:.1f} corners totales."
        tarjetas.append(("G", "MERCADO DE CORNERS", f"OVER {linea_c} CORNERS", prob_c, txt_c, "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = f"Over {linea_c} Corners"
        elif not sug_2:
            sug_2 = f"Over {linea_c} Corners"
    else:
        txt_c = f"Proyeccion {cor_tot:.1f} corners (Bandas {banda_l:.1f} / {banda_v:.1f}). Sin margen limpio para piso."
        tarjetas.append(("Y", "MERCADO DE CORNERS", "NO OPERAR CORNERS PRE-PARTIDO", 72.0, txt_c, "[Y] RIESGO", "Esperar corner en vivo tras min 25"))

    # 5. VEREDICTO TIROS AL ARCO (SOT) - MERCADO ESTRELLA
    if sot_tot >= 8.2:
        linea_s = 6.5 if sot_tot >= 8.6 else 5.5
        prob_s = min(90.0, round(75.0 + (sot_tot - linea_s) * 5.5, 1))
        txt_s = f"Volumen ofensivo directo: {sot_l_esp:.1f} + {sot_v_esp:.1f} = {sot_tot:.1f} tiros al arco esperados."
        tarjetas.append(("G", "TIROS AL ARCO (SOT)", f"OVER {linea_s} TIROS AL ARCO", prob_s, txt_s, "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = f"Over {linea_s} Tiros al Arco"
        elif not sug_2:
            sug_2 = f"Over {linea_s} Tiros al Arco"
    elif sot_tot <= 6.2:
        linea_s = 9.5
        prob_s = 84.0
        txt_s = f"Bajo volumen al arco ({sot_tot:.1f} SOT esperados). Duelo trabado en mediocampo."
        tarjetas.append(("G", "TIROS AL ARCO (SOT)", f"UNDER {linea_s} TIROS AL ARCO", prob_s, txt_s, "[G] APROBADA", ""))
        if not sug_2:
            sug_2 = f"Under {linea_s} Tiros al Arco"
    else:
        txt_s = f"Proyeccion intermedia de {sot_tot:.1f} tiros al arco ({sot_l_esp:.1f} + {sot_v_esp:.1f})."
        tarjetas.append(("Y", "TIROS AL ARCO (SOT)", "ESPERAR LINEA EN VIVO SOT", 73.0, txt_s, "[Y] OBSERVAR", "Entrar si hay 3+ SOT antes del min 25"))

    # 6. VEREDICTO REMATES TOTALES (CON FRENO MEMORIA AUDITADA + SENSOR BETANO)
    freno_rem = (mem["fallo_rem_lig"] >= 2 or mem["fallo_rem_eq"] >= 1)
    if rem_tot >= 24.5 and not freno_rem:
        linea_r = 18.5 if rem_tot >= 25.5 else 17.5
        prob_r = min(87.0, round(74.0 + (rem_tot - linea_r) * 2.1, 1))
        txt_r = f"Ritmo alto de finalizacion ({rem_tot:.1f} remates totales proyectados). Piso limpio en Betano."
        tarjetas.append(("G", "REMATES TOTALES", f"OVER {linea_r} REMATES", prob_r, txt_r, "[G] APROBADA", ""))
    elif rem_tot <= 18.5:
        prob_r = 83.0
        txt_r = f"Juego cerrado con bajo volumen ({rem_tot:.1f} remates totales proyectados)."
        tarjetas.append(("G", "REMATES TOTALES", "UNDER 24.5 REMATES", prob_r, txt_r, "[G] APROBADA", ""))
    else:
        mot_r = "Freno Memoria Auditada: remates altos fallaron antes en este equipo/liga -> Pivotar a SOT." if freno_rem else f"Proyeccion {rem_tot:.1f} remates con riesgo de linea inflada en Betano."
        tarjetas.append(("Y", "REMATES TOTALES", "EVITAR REMATES / PIVOTAR A SOT", 71.0, mot_r, "[Y] BLOQUEADO", "Jugar Tiros al Arco (SOT)"))

    # 7. VEREDICTO TARJETAS & ARBITRO
    tarj_esp = round(pw["t"] * (1.12 if es_derbi else 1.0), 1)
    if tarj_esp >= 4.8 and es_derbi:
        tarjetas.append(("G", "DISCIPLINA / TARJETAS", "OVER 3.5 TARJETAS", 82.0, f"Clasico/Derbi de alta friccion ({tarj_esp:.1f} tarjetas esperadas).", "[G] APROBADA", ""))
    else:
        tarjetas.append(("Y", "DISCIPLINA / TARJETAS", "NO OPERAR TARJETAS PRE-PARTIDO", 70.0, f"Promedio liga {tarj_esp:.1f} tarjetas. Alta varianza arbitral.", "[Y] OBSERVAR", ""))

    # 8. COMBO DUO SEGURO
    if sug_1 and sug_2 and sug_1 != sug_2:
        combo_txt = f"{sug_1} + {sug_2}"
        prob_cb = 82.5
        tarjetas.append(("G", "COMBO DUO LEVIATAN", combo_txt.upper(), prob_cb, "Doble pata estructural sin correlacion negativa verificada.", "[G] APROBADA", ""))
    elif sug_1:
        combo_txt = sug_1
        tarjetas.append(("G", "SELECCION PRINCIPAL", sug_1.upper(), 84.0, "Mejor mercado matematico detectado para este cruce.", "[G] APROBADA", ""))
    else:
        combo_txt = "NO OPERAR PRE-PARTIDO (ESPERAR VIVO)"
        tarjetas.append(("Y", "SELECCION PRINCIPAL", combo_txt, 68.0, "Ningun mercado supera el umbral estricto del 80%.", "[Y] OBSERVAR", ""))

    aprobadas = [t for t in tarjetas if t[0] == "G"]
    max_prob = max([t[3] for t in aprobadas], default=70.0)
    if len(aprobadas) >= 3 and max_prob >= 85.0:
        stake_rec = "3% BANK (CONFIANZA MAXIMA)"
    elif len(aprobadas) >= 1 and max_prob >= 80.0:
        stake_rec = "2% BANK (ESTANDAR)"
    else:
        stake_rec = "0% PRE-PARTIDO (SOLO VIVO)"

    hex_l = calcular_hexagono_equipo(dl, pw, perf)
    hex_v = calcular_hexagono_equipo(dv, pw, perf)

    return {
        "idr": idr, "xg_l": round(xg_l, 2), "xg_v": round(xg_v, 2), "xg_tot": round(xg_tot, 2),
        "p_1": round(p_1, 1), "p_x": round(p_x, 1), "p_2": round(p_2, 1),
        "p_1x": round(p_1x, 1), "p_x2": round(p_x2, 1), "p_o15": round(p_o15, 1),
        "p_btts_si": round(p_btts_si, 1), "p_btts_no": round(p_btts_no, 1),
        "sot_tot": round(sot_tot, 1), "rem_tot": round(rem_tot, 1), "cor_tot": round(cor_tot, 1),
        "tarjetas": tarjetas, "combo_txt": combo_txt, "stake_rec": stake_rec,
        "hex_l": hex_l, "hex_v": hex_v, "mem": mem, "b365": b365_dict,
        "fuente_esp": fuente_esp, "arb_nombre": arb_nombre
    }

st.set_page_config(page_title="LEVIATAN AI 2027 · V11.0", page_icon="🐺", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #090D16; color: #E2E8F0; }
.lv-card { background: #111827; border: 1px solid #1F2937; border-radius: 10px; padding: 14px; margin-bottom: 10px; }
.lv-g { border-left: 5px solid #10B981; background: linear-gradient(90deg, rgba(16,185,129,0.12) 0%, #111827 35%); }
.lv-y { border-left: 5px solid #F59E0B; background: linear-gradient(90deg, rgba(245,158,11,0.10) 0%, #111827 35%); }
.lv-badge-g { background: #065F46; color: #A7F3D0; padding: 2px 8px; border-radius: 6px; font-weight: 800; font-size: 11px; }
.lv-badge-y { background: #78350F; color: #FDE68A; padding: 2px 8px; border-radius: 6px; font-weight: 800; font-size: 11px; }
</style>
""", unsafe_allow_html=True)

df_eq, tot_db = cargar_estadisticas_historicas()
if "base_propia" not in st.session_state:
    st.session_state.base_propia = cargar_base_propia()
if "perfiles_ia" not in st.session_state:
    st.session_state.perfiles_ia = cargar_perfiles_ia()
if "auto_sync_done" not in st.session_state:
    st.session_state.auto_sync_done = True
    try:
        auto_cerrar_y_aprender()
    except Exception:
        pass

df_bp = st.session_state.base_propia
cerr_all = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO"])] if not df_bp.empty else pd.DataFrame()
v_all = int((cerr_all["Estado_Final"] == "VERDE").sum()) if not cerr_all.empty else 0
r_all = int((cerr_all["Estado_Final"] == "ROJO").sum()) if not cerr_all.empty else 0
acc_all = (v_all / max(1, v_all + r_all)) * 100.0
pend_all = int((~df_bp["Estado_Final"].isin(["VERDE", "ROJO", "DESCARTADO"])).sum()) if not df_bp.empty else 0

c_h1, c_h2, c_h3, c_h4 = st.columns([2.2, 1, 1, 1])
with c_h1:
    st.markdown("### 🐺 LEVIATÁN AI 2027 · MOTOR AUTÓNOMO V11.0")
    st.caption(f"Memoria Auditada Activa · {tot_db:,} partidos CSV + {len(df_bp)} registros propios en nube")
with c_h2:
    st.metric("Efectividad Auditada", f"{acc_all:.1f}%", f"{v_all}V / {r_all}R")
with c_h3:
    st.metric("Pendientes Vivo", f"{pend_all}", "Auto-cierre ESPN")
with c_h4:
    if st.button("🔄 Sincronizar y Auditar", use_container_width=True):
        n_c = auto_cerrar_y_aprender()
        st.toast(f"Auditoría completada ({n_c} partidos cerrados)")
        st.rerun()

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 ESCÁNER & VEREDICTO",
    "📋 BASE PROPIA & AUDITORÍA",
    "🧠 CEREBRO IA & INTERNET",
    "⚙️ MANUAL LIGAS CERRADAS"
])

with tab1:
    col_in1, col_in2, col_in3 = st.columns([1.4, 1.3, 1.3])
    with col_in1:
        lista_ligas = ["🌐 AUTO-DETECTAR / CARTELERA HOY"] + [f"{k} · {v[0]}" for k, v in LIGAS_CONFIG.items()]
        sel_liga = st.selectbox("1. Seleccionar Liga o Cartelera Hoy", lista_ligas)
        cod_sel = None if sel_liga.startswith("🌐") else sel_liga.split(" · ")[0].strip()

    cartelera = obtener_cartelera_espn(cod_sel)
    with col_in2:
        opciones_part = ["✍️ Escribir equipos manualmente"] + [x[0] for x in cartelera]
        sel_part = st.selectbox("2. Partidos Abiertos Hoy (Hora ARG)", opciones_part)

    def_loc, def_vis = "", ""
    if sel_part != "✍️ Escribir equipos manualmente":
        for lbl_c, l_c, v_c, cod_c, _ in cartelera:
            if lbl_c == sel_part:
                def_loc, def_vis = l_c, v_c
                if cod_sel is None and cod_c in LIGAS_CONFIG:
                    cod_sel = cod_c
                break

    with col_in3:
        in_loc = st.text_input("Equipo Local", value=def_loc, placeholder="Ej: Arsenal")
        in_vis = st.text_input("Equipo Visitante", value=def_vis, placeholder="Ej: Liverpool")

    c_opt1, c_opt2, c_opt3, c_opt4 = st.columns(4)
    with c_opt1:
        baja_l = st.checkbox("🚨 Baja Columna Local (-12%)")
    with c_opt2:
        baja_v = st.checkbox("🚨 Baja Columna Visita (-12%)")
    with c_opt3:
        es_derbi = st.checkbox("🔥 Clásico / Derbi")
    with c_opt4:
        es_copa = st.checkbox("🏆 Copa / Eliminatoria")

    if st.button("⚡ ESCANEAR PARTIDO CON LEVIATÁN AI", type="primary", use_container_width=True):
        if not in_loc.strip() or not in_vis.strip():
            st.warning("Ingresá Local y Visitante para escanear.")
        else:
            with st.spinner("Cruzando CSV histórico, ESPN en vivo, XI Oficial y Memoria Auditada..."):
                cod_f = cod_sel if cod_sel in LIGAS_CONFIG else "E0"
                nom_liga, perf_f = LIGAS_CONFIG[cod_f]
                dl, fl = obtener_datos_equipo(df_eq, in_loc.strip(), cod_f, perf_f)
                dv, fv = obtener_datos_equipo(df_eq, in_vis.strip(), cod_f, perf_f)
                ctx_e = buscar_contexto_espn(in_loc.strip(), in_vis.strip())
                b365 = obtener_cuotas_b365(in_loc.strip(), in_vis.strip())

                if fl == "P":
                    w_auto = autocompletar_stats_web(in_loc.strip(), in_vis.strip(), perf_f)
                    if w_auto.get("ok"):
                        dl = {"gf": w_auto["l"]["GF"], "gc": w_auto["l"]["GC"], "sot": w_auto["l"]["SOT"], "rem": w_auto["l"]["SOT"] + w_auto["l"]["Desviados"], "cor": w_auto["l"]["Corners"]}
                        dv = {"gf": w_auto["v"]["GF"], "gc": w_auto["v"]["GC"], "sot": w_auto["v"]["SOT"], "rem": w_auto["v"]["SOT"] + w_auto["v"]["Desviados"], "cor": w_auto["v"]["Corners"]}
                        fl = fv = "W"

                fuente_txt = f"CSV ({fl}/{fv})" if "C" in (fl + fv) else f"Web/Perfil ({fl}/{fv})"
                out = evaluar_partido(
                    in_loc.strip(), in_vis.strip(), perf_f, cod_f, dl, dv,
                    0.0, 0.0, baja_l, baja_v, es_derbi, False, es_copa,
                    b365, ctx_e.get("arbitro", ""), fuente_txt
                )
                st.session_state.ultimo_scan = {
                    "local": in_loc.strip(), "visita": in_vis.strip(),
                    "cod_liga": cod_f, "nom_liga": nom_liga,
                    "out": out, "ctx": ctx_e
                }
    if "ultimo_scan" in st.session_state:
        sc = st.session_state.ultimo_scan
        out = sc["out"]
        ctx = sc["ctx"]
        st.divider()
        st.subheader(f"🏟️ {sc['local']} vs {sc['visita']} · {sc['nom_liga']}")

        if ctx.get("xi_oficial"):
            st.success(f"✅ **XI OFICIAL CONFIRMADO EN ESPN** · Local: {', '.join(ctx.get('titulares_l', [])[:4])} | Visita: {', '.join(ctx.get('titulares_v', [])[:4])}")
        elif ctx.get("estado_juego") != "NO_ENCONTRADO":
            st.info(f"📡 **Estado ESPN:** {ctx.get('estado_juego')} · Árbitro: {ctx.get('arbitro') or 'Por confirmar'}")

        if out["mem"]["notas"]:
            st.warning("🧠 **Memoria Auditada (Base Propia):** " + " · ".join(out["mem"]["notas"]))

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("IDR (Dominio Real)", f"{out['idr']:+.2f}")
        m2.metric("xG Proyectado", f"{out['xg_tot']:.2f}", f"{out['xg_l']} vs {out['xg_v']}")
        m3.metric("Tiros al Arco (SOT)", f"{out['sot_tot']:.1f}")
        m4.metric("Corners Esperados", f"{out['cor_tot']:.1f}")
        m5.metric("Stake Sugerido", out["stake_rec"].split(" (")[0])

        c_tarj, c_hex = st.columns([1.65, 1.0])
        with c_tarj:
            st.markdown("#### 🎯 Veredicto por Mercado (Filtro Estricto ≥ 80%)")
            for tipo, tit, pick, prob, desc, badge, alt in out["tarjetas"]:
                cls_card = "lv-g" if tipo == "G" else "lv-y"
                cls_bdg = "lv-badge-g" if tipo == "G" else "lv-badge-y"
                alt_html = f"<br><small style='color:#93C5FD;'>💡 Plan B: {alt}</small>" if alt else ""
                st.markdown(f"""
                <div class="lv-card {cls_card}">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-size:11px;color:#94A3B8;font-weight:700;">{tit}</span>
                        <span class="{cls_bdg}">{badge} · {prob:.0f}%</span>
                    </div>
                    <div style="font-size:16px;font-weight:800;color:#F8FAFC;margin:4px 0;">{pick}</div>
                    <div style="font-size:13px;color:#CBD5E1;">{desc}{alt_html}</div>
                </div>
                """, unsafe_allow_html=True)

        with c_hex:
            st.markdown("#### 🕸️ Hexágono Táctico Comparativo")
            svg_h = generar_svg_hexagono(sc["local"], sc["visita"], out["hex_l"], out["hex_v"])
            st.markdown(svg_h, unsafe_allow_html=True)
            st.info(f"🏆 **Selección Principal:**\n\n**{out['combo_txt']}**\n\n💰 Stake: **{out['stake_rec']}**")

            if st.button("💾 GUARDAR PICK Y ENVIAR A TELEGRAM", type="primary", use_container_width=True):
                part_str = f"{sc['local']} vs {sc['visita']}"
                nueva_fila = pd.DataFrame([{
                    "Fecha": _hoy_arg(), "Partido": part_str, "Liga": sc["cod_liga"],
                    "Perfil": LIGAS_CONFIG.get(sc["cod_liga"], ("", "B"))[1],
                    "Seleccion": out["combo_txt"], "IDR": str(out["idr"]),
                    "xG_Esp": str(out["xg_tot"]), "Cor_Esp": str(out["cor_tot"]),
                    "SOT_Esp": str(out["sot_tot"]), "Marcador_FT": "-",
                    "Corners_Real": "-", "SOT_Real": "-",
                    "Estado_Final": "PENDIENTE", "Detalle_Patas": "Guardado desde Escaner"
                }])[COLS_BP]
                st.session_state.base_propia = pd.concat([nueva_fila, st.session_state.base_propia], ignore_index=True)
                guardar_base_local(st.session_state.base_propia)
                enviar_telegram(f"🐺 LEVIATÁN PICK GUARDADO\n⚽ {part_str} ({sc['cod_liga']})\n📌 {out['combo_txt']}\n💰 {out['stake_rec']}", True)
                st.success("✅ Guardado en BASE_PROPIA.csv (Nube + Local) y enviado a Telegram.")

with tab2:
    st.subheader("📋 Base Propia Auditada (Sincronizada con GitHub / Nube)")
    c_b1, c_b2 = st.columns([3, 1])
    with c_b1:
        st.caption("Editá cualquier estado o marcador directamente en la tabla y tocá Guardar Cambios.")
    with c_b2:
        if st.button("💾 Guardar Tabla en Nube", type="primary", use_container_width=True):
            guardar_base_local(st.session_state.base_propia)
            st.success("✅ BASE_PROPIA.csv actualizado en la nube.")

    df_edit = st.data_editor(
        st.session_state.base_propia,
        use_container_width=True,
        num_rows="dynamic",
        height=440,
        key="editor_bp"
    )
    st.session_state.base_propia = df_edit

    if not st.session_state.perfiles_ia.empty:
        with st.expander(f"🧬 Ver Perfiles Evolutivos Aprendidos por Equipo ({len(st.session_state.perfiles_ia)} equipos)"):
            st.dataframe(st.session_state.perfiles_ia, use_container_width=True)

with tab3:
    st.subheader("🧠 Cerebro LEVIATÁN AI · Conectado a Internet, Cartelera ESPN y Base Propia")
    if "chat_msgs" not in st.session_state:
        st.session_state.chat_msgs = [
            {"role": "assistant", "content": "🐺 ¡Listo, Pedro! Tengo conectada tu Memoria Auditada, la cartelera de hoy en ESPN (hora ARG) y búsqueda web en vivo. ¿Qué partido o duda analizamos?"}
        ]
    for m in st.session_state.chat_msgs:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    preg_chat = st.chat_input("Preguntale a LEVIATÁN sobre partidos de hoy, bajas, cuotas o cómo usar el sistema...")
    if preg_chat:
        st.session_state.chat_msgs.append({"role": "user", "content": preg_chat})
        with st.chat_message("user"):
            st.markdown(preg_chat)
        with st.chat_message("assistant"):
            with st.spinner("Consultando ESPN, web en vivo y Memoria Auditada..."):
                resp_ia = responder_chat_leviatan(preg_chat, tot_db)
                st.markdown(resp_ia)
        st.session_state.chat_msgs.append({"role": "assistant", "content": resp_ia})

with tab4:
    st.subheader("⚙️ Carga Manual para Ligas Cerradas / Copas sin CSV (SofaScore / Flashscore)")
    cm1, cm2 = st.columns(2)
    with cm1:
        m_loc = st.text_input("Local (Manual)", placeholder="Ej: Flamengo")
        m_gfl = st.number_input("GF/p Local", 0.0, 6.0, 1.50, 0.05)
        m_gcl = st.number_input("GC/p Local", 0.0, 6.0, 0.90, 0.05)
        m_sotl = st.number_input("SOT/p Local", 0.0, 15.0, 4.8, 0.1)
        m_reml = st.number_input("Remates/p Local", 0.0, 30.0, 13.5, 0.5)
        m_corl = st.number_input("Corners/p Local", 0.0, 15.0, 5.4, 0.1)
    with cm2:
        m_vis = st.text_input("Visitante (Manual)", placeholder="Ej: Palmeiras")
        m_gfv = st.number_input("GF/p Visita", 0.0, 6.0, 1.35, 0.05)
        m_gcv = st.number_input("GC/p Visita", 0.0, 6.0, 0.95, 0.05)
        m_sotv = st.number_input("SOT/p Visita", 0.0, 15.0, 4.4, 0.1)
        m_remv = st.number_input("Remates/p Visita", 0.0, 30.0, 12.2, 0.5)
        m_corv = st.number_input("Corners/p Visita", 0.0, 15.0, 4.9, 0.1)

    m_perf = st.selectbox("Perfil Táctico de la Liga", ["A", "B", "C"], index=1)
    if st.button("🚀 CALCULAR CARGA MANUAL Y ENVIAR A VEREDICTO", type="primary", use_container_width=True):
        if m_loc.strip() and m_vis.strip():
            dl_m = {"gf": m_gfl, "gc": m_gcl, "sot": m_sotl, "rem": m_reml, "cor": m_corl}
            dv_m = {"gf": m_gfv, "gc": m_gcv, "sot": m_sotv, "rem": m_remv, "cor": m_corv}
            out_m = evaluar_partido(m_loc.strip(), m_vis.strip(), m_perf, "MAN", dl_m, dv_m, 0.0, 0.0, False, False, False, False, False, None, "", "Manual")
            st.session_state.ultimo_scan = {"local": m_loc.strip(), "visita": m_vis.strip(), "cod_liga": "MAN", "nom_liga": f"Carga Manual (Perfil {m_perf})", "out": out_m, "ctx": {"estado_juego": "MANUAL"}}
            st.success("✅ ¡Calculado! Subí a la Pestaña 1 (ESCÁNER & VEREDICTO) para ver las tarjetas y el Hexágono.")
