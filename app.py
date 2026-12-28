import streamlit as st
import pandas as pd
import numpy as np
import math
import os
import datetime
import urllib.request
import json
import io
import unicodedata
import importlib
import motor

importlib.reload(motor)
from motor import (
    LIGAS_COD, PERFILES, cargar_todas_las_ligas,
    buscar_equipo_global, buscar_contexto_espn,
    buscar_respaldo_web_espn, calcular_h2h_btts,
    time_decay_anti_inflacion, calibrar,
    matriz_poisson_dc, simulacion_montecarlo,
    obtener_colores_camiseta
)

COLS_BP = ["Fecha", "Liga", "Partido", "Seleccion", "Contexto_XI", "Marcador_FT", "Corners_Real", "SOT_Real", "Detalle_Patas", "Estado_Final"]
ARCHIVO_BP = "BASE_PROPIA.csv"

SEMILLA_HOY = """Fecha,Liga,Partido,Seleccion,Contexto_XI,Marcador_FT,Corners_Real,SOT_Real,Detalle_Patas,Estado_Final
2026-12-27,I2,FC Sudtirol vs Carrarese,UNDER 3.5 GOLES,XI Confirmado,0-0,8,5,U3.5:OK,VERDE
2026-12-27,I2,US Cremonese vs Ascoli,1X US Cremonese + OVER 6.5 CORNERS,XI Confirmado,1-0,9,6,1X:OK | Corners:OK | U4.5:OK,VERDE
2026-12-27,ITA3,SS Arezzo vs LR Vicenza,1X SS Arezzo + UNDER 3.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,8,5,1X:OK | U3.5:OK | Corners:OK,VERDE
2026-12-27,POR2,AVS Futebol vs FC Porto II,OVER 1.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,2-3,10,9,O1.5:OK | Corners:OK,VERDE
2026-12-27,ITA3,Virtus Entella vs Benevento,UNDER 3.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,9,4,U3.5:OK | Corners:OK,VERDE
2026-12-27,E0,Coventry vs Chelsea,OVER 1.5 GOLES + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,1-3,6,11,O1.5:OK | SOT:OK | Corners:FALLO(6),ROJO
2026-12-27,I2,Mantova vs Padova,1X Mantova + OVER 1.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,8,5,1X:OK | Corners:OK | O1.5:FALLO(1-0),ROJO
2026-12-27,I2,Catanzaro vs Empoli,1X Catanzaro + OVER 1.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,0-0,9,4,1X:OK | Corners:OK | O1.5:FALLO(0-0),ROJO
2026-12-27,P1,CD Santa Clara vs CF Estrela,OVER 1.5 GOLES + UNDER 9.5 CORNERS,XI Confirmado,4-0,7,8,O1.5:OK | U9.5Corners:OK,VERDE
2026-12-27,AFC,Al-Nassr FC vs Al Wasl SC,OVER 1.5 GOLES + BTTS — SI,XI Confirmado,1-2,9,10,O1.5:OK | BTTS:OK,VERDE
2026-12-27,I2,Cesena vs AC Pisa 1909,O0.5 + U4.5 + OVER 7.5 CORNERS,XI Confirmado,2-0,9,7,O0.5:OK | U4.5:OK | Corners:OK,VERDE
2026-12-27,E0,Man United vs Nottingham Forest,OVER 1.5 GOLES + 1X + OVER 6.5 CORNERS + OVER 6.5 SOT,XI Confirmado,2-0,8,9,O1.5:OK | 1X:OK | Corners:OK | SOT:OK,VERDE
2026-12-27,EGY1,Pyramids FC vs El Zamalek,O0.5 + U4.5 + 1X Pyramids FC,XI Confirmado,1-0,7,5,O0.5:OK | U4.5:OK | 1X:OK,VERDE
2026-12-27,POR2,FC Felgueiras 1932 vs Academica Coimbra,O0.5 + U4.5 + 1X + OVER 7.5 CORNERS,XI Confirmado,2-1,9,7,O0.5:OK | U4.5:OK | 1X:OK | Corners:OK,VERDE
2026-12-27,B1,KV Mechelen vs SV Zulte Waregem,O0.5 + U5.5 + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,2-1,8,8,O0.5:OK | U5.5:OK | SOT:OK | Corners:OK,VERDE
2026-12-27,E0,Crystal Palace FC vs Arsenal FC,OVER 1.5 GOLES + X2 Arsenal FC + OVER 6.5 CORNERS + OVER 6.5 SOT,XI Confirmado,0-2,9,8,O1.5:OK | X2:OK | Corners:OK | SOT:OK,VERDE
2026-12-27,POR2,SC Farense vs Portimonense SC,UNDER 4.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,1-1,9,6,U4.5:OK | Corners:OK,VERDE
2026-12-27,ALB,KF Egnatia vs FC Dinamo City,GANA FC DINAMO CITY,XI Confirmado,2-3,8,9,Gana2:OK,VERDE
2026-12-27,B1,KAA Gent vs Royal Antwerp FC,OVER 1.5 GOLES + 1X + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,3-0,4,9,O1.5:OK | 1X:OK | SOT:OK | Corners:FALLO(4),ROJO
2026-12-27,I2,UC Sampdoria vs Hellas Verona,O0.5 + U4.5 + OVER 6.5 CORNERS,XI Confirmado,1-1,8,6,O0.5:OK | U4.5:OK | Corners:OK,VERDE
"""

def _limpiar_local(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def enviar_telegram(texto):
    try:
        tk = st.secrets.get("TELEGRAM_TOKEN", "").strip()
        cid = st.secrets.get("TELEGRAM_CHAT_ID", "").strip()
        if not tk or not cid:
            return
        u = "https://telegram.org" + tk + "/sendMessage"
        payload = json.dumps({"chat_id": str(cid), "text": texto}).encode("utf-8")
        req = urllib.request.Request(u, data=payload, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass

def cargar_base_local():
    if os.path.exists(ARCHIVO_BP):
        try:
            df = pd.read_csv(ARCHIVO_BP)
            if not df.empty:
                for c in COLS_BP:
                    if c not in df.columns:
                        df[c] = "-"
                return df[COLS_BP]
        except Exception:
            pass
    df_sem = pd.read_csv(io.StringIO(SEMILLA_HOY))
    df_sem[COLS_BP].to_csv(ARCHIVO_BP, index=False)
    return df_sem[COLS_BP]

def guardar_base_local(df):
    try:
        df[COLS_BP].to_csv(ARCHIVO_BP, index=False)
    except Exception:
        pass

st.set_page_config(page_title="LEVIATAN AI 2027", page_icon="🐺", layout="centered")

st.markdown("""
<style>
.stApp { background-color: #0B111E; color: #F8FAFC; }
label, p, span, div[data-testid="stMarkdownContainer"] { color: #F8FAFC !important; }
input, select, textarea { color: #FFFFFF !important; background-color: #131C2E !important; border: 1px solid #2A3954 !important; border-radius: 8px !important; }
button[kind="secondary"], button[kind="primary"] { background-color: #131C2E !important; color: #38BDF8 !important; border: 1px solid #38BDF8 !important; font-weight: 800 !important; border-radius: 10px !important; }
div[data-baseweb="tab-list"] button { color: #94A3B8 !important; font-weight: 700 !important; font-size: 14px !important; }
div[data-baseweb="tab-list"] button[aria-selected="true"] { color: #38BDF8 !important; border-bottom-color: #38BDF8 !important; }
.dash-hdr { background: #111A2C; border: 1px solid #1E2D4A; border-radius: 14px; padding: 16px; margin-bottom: 12px; }
.kpi-box { background: #111A2C; border: 1px solid #1E2D4A; border-radius: 12px; padding: 10px; text-align: left; }
.kpi-lbl { font-size: 10px; color: #94A3B8 !important; font-weight: 800; letter-spacing: 0.4px; text-transform: uppercase; }
.kpi-val { font-size: 20px; color: #F8FAFC !important; font-weight: 900; margin-top: 2px; }
.kpi-sub { font-size: 10px; color: #64748B !important; margin-top: 2px; }
.card-g { background: #0E231D; border: 1px solid #10B981; border-left: 5px solid #10B981; border-radius: 12px; padding: 14px; margin-bottom: 10px; }
.card-y { background: #261D0D; border: 1px solid #F59E0B; border-left: 5px solid #F59E0B; border-radius: 12px; padding: 14px; margin-bottom: 10px; }
.card-r { background: #261014; border: 1px solid #EF4444; border-left: 5px solid #EF4444; border-radius: 12px; padding: 14px; margin-bottom: 10px; }
.card-info { background: #111A2C; border: 1px solid #2A3954; border-radius: 12px; padding: 14px; margin-bottom: 10px; }
.bdg-g { background: #10B981; color: #042F2E !important; font-weight: 900; padding: 3px 8px; border-radius: 6px; font-size: 11px; }
.bdg-y { background: #F59E0B; color: #451A03 !important; font-weight: 900; padding: 3px 8px; border-radius: 6px; font-size: 11px; }
.bdg-r { background: #EF4444; color: #FFFFFF !important; font-weight: 900; padding: 3px 8px; border-radius: 6px; font-size: 11px; }
.bdg-b { background: #38BDF8; color: #082F49 !important; font-weight: 900; padding: 3px 8px; border-radius: 6px; font-size: 11px; }
.tit-pick { font-size: 19px; font-weight: 900; color: #FFFFFF !important; margin: 4px 0; }
.det-txt { font-size: 13px; color: #CBD5E1 !important; line-height: 1.45; }
</style>
""", unsafe_allow_html=True)

if "base_propia" not in st.session_state or st.session_state.base_propia.empty:
    st.session_state.base_propia = cargar_base_local()
def calcular_aprendizaje_ia(df_bp):
    w = {"goles": 1.0, "corners": 1.0, "doble": 1.0, "remates": 1.0, "tarjetas": 1.0, "alerta_flojos": []}
    if df_bp.empty or "Estado_Final" not in df_bp.columns:
        return w
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO"])]
    if cerr.empty:
        return w
    for k, pat, nom in [
        ("goles", "OVER 1.5|UNDER|BTTS|1T", "Goles/BTTS"),
        ("corners", "CORNER|ESQUINA", "Tiros de Esquina"),
        ("doble", "1X|X2|GANA", "Resultado/Doble"),
        ("remates", "REMATE|SOT", "Remates/SOT"),
        ("tarjetas", "TARJETA", "Tarjetas")
    ]:
        sub = cerr[cerr["Seleccion"].str.contains(pat, case=False, na=False)]
        if len(sub) >= 2:
            acc = (sub["Estado_Final"] == "VERDE").mean()
            w[k] = round(max(0.86, min(1.06, 0.88 + acc * 0.18)), 3)
            if acc < 0.75:
                w["alerta_flojos"].append(f"{nom} ({acc*100:.0f}% acierto)")
    if "Detalle_Patas" in cerr.columns:
        fallos_cor = cerr["Detalle_Patas"].str.contains("Corners:FALLO", case=False, na=False).sum()
        if fallos_cor >= 2:
            w["corners"] = min(w["corners"], 0.91)
            w["alerta_flojos"].append(f"Corners penalizados ({fallos_cor} fallos previos)")
    return w

def calcular_jugadores_detallados(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v):
    xi_l = xi_data.get("xi_l", [])
    xi_v = xi_data.get("xi_v", [])
    candidatos = []
    for eq, xi, lam, sf in [(local, xi_l, lam_l, sf_l), (visita, xi_v, lam_v, sf_v)]:
        if xi:
            ofensivos = [x for x in xi if len(x) >= 3 and x[2] in ["F", "FW", "ST", "M", "MF"]]
            if len(ofensivos) < 2:
                ofensivos = xi[7:11] if len(xi) >= 9 else xi[-3:]
            pesos_pos = [0.34, 0.27, 0.23, 0.20]
            for idx_p, item in enumerate(ofensivos[:4]):
                num, nom = item[0], item[1]
                w_p = pesos_pos[idx_p] if idx_p < len(pesos_pos) else 0.20
                lam_sot_j = max(0.35, sf * w_p * 1.15)
                lam_gol_j = max(0.12, lam * w_p * 1.25)
                p_1sot = min(92.0, round((1.0 - math.exp(-lam_sot_j)) * 100.0, 1))
                p_2sot = min(74.0, round((1.0 - math.exp(-lam_sot_j) * (1.0 + lam_sot_j)) * 100.0, 1))
                p_1gol = min(72.0, round((1.0 - math.exp(-lam_gol_j)) * 100.0, 1))
                p_2gol = min(38.0, round((1.0 - math.exp(-lam_gol_j) * (1.0 + lam_gol_j)) * 100.0, 1))
                candidatos.append((p_1sot, p_2sot, p_1gol, p_2gol, f"#{num} {nom} ({eq})"))
    candidatos.sort(reverse=True)
    if candidatos:
        return candidatos[:3]
    top_eq = local if (lam_l + sf_l*0.2) >= (lam_v + sf_v*0.2) else visita
    ls = max(1.1, max(sf_l, sf_v) * 0.34)
    lg = max(0.45, max(lam_l, lam_v) * 0.36)
    return [(
        round((1.0 - math.exp(-ls)) * 100.0, 1),
        round((1.0 - math.exp(-ls) * (1.0 + ls)) * 100.0, 1),
        round((1.0 - math.exp(-lg)) * 100.0, 1),
        round((1.0 - math.exp(-lg) * (1.0 + lg)) * 100.0, 1),
        f"Delantero Centro / #9 ({top_eq}) — Planilla aun no publicada"
    )]

def dibujar_cancha_svg(local, visita, xi_l, xi_v, arbitro, col_l, col_v):
    pos_l = [(75,180),(155,60),(155,140),(155,220),(155,300),(235,110),(235,250),(315,70),(315,180),(315,290),(375,180)]
    pos_v = [(725,180),(645,60),(645,140),(645,220),(645,300),(565,110),(565,250),(485,70),(485,180),(485,290),(425,180)]
    svg = [
        '<svg viewBox="0 0 800 360" style="width:100%; border-radius:12px; border:1px solid #2A3954; background:#14532D; margin-bottom:10px;">',
        '<rect x="15" y="15" width="770" height="330" fill="none" stroke="#86EFAC" stroke-width="2"/>',
        '<line x1="400" y1="15" x2="400" y2="345" stroke="#86EFAC" stroke-width="2"/>',
        '<circle cx="400" cy="180" r="45" fill="none" stroke="#86EFAC" stroke-width="2"/>',
        '<rect x="15" y="95" width="110" height="170" fill="none" stroke="#86EFAC" stroke-width="2"/>',
        '<rect x="675" y="95" width="110" height="170" fill="none" stroke="#86EFAC" stroke-width="2"/>'
    ]
    for i, (x, y) in enumerate(pos_l):
        num = xi_l[i][0] if i < len(xi_l) else str(i+1)
        nom = xi_l[i][1][:9] if i < len(xi_l) else local[:7]
        svg.append(f'<circle cx="{x}" cy="{y}" r="14" fill="{col_l[0]}" stroke="{col_l[1]}" stroke-width="2"/>')
        svg.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="{col_l[1]}" font-size="11" font-weight="bold">{num}</text>')
        svg.append(f'<text x="{x}" y="{y+26}" text-anchor="middle" fill="#FFFFFF" font-size="10" font-weight="bold">{nom}</text>')
    for i, (x, y) in enumerate(pos_v):
        num = xi_v[i][0] if i < len(xi_v) else str(i+1)
        nom = xi_v[i][1][:9] if i < len(xi_v) else visita[:7]
        svg.append(f'<circle cx="{x}" cy="{y}" r="14" fill="{col_v[0]}" stroke="{col_v[1]}" stroke-width="2"/>')
        svg.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="{col_v[1]}" font-size="11" font-weight="bold">{num}</text>')
        svg.append(f'<text x="{x}" y="{y+26}" text-anchor="middle" fill="#FFFFFF" font-size="10" font-weight="bold">{nom}</text>')
    svg.append(f'<text x="400" y="336" text-anchor="middle" fill="#FDE047" font-size="11" font-weight="bold">Arbitro: {arbitro}</text>')
    svg.append('</svg>')
    return "".join(svg)

def extraer_series_equipo(df, equipo, es_local, perf):
    p = PERFILES[perf]
    if es_local:
        sub = df[df["HomeTeam"] == equipo].tail(8)
        gf = sub["FTHG"].dropna().tolist() if "FTHG" in sub else []
        gc = sub["FTAG"].dropna().tolist() if "FTAG" in sub else []
        ht_f = sub["HTHG"].dropna().tolist() if "HTHG" in sub else []
        ht_c = sub["HTAG"].dropna().tolist() if "HTAG" in sub else []
        rf = sub["HS"].dropna().tolist() if "HS" in sub else []
        rc = sub["AS"].dropna().tolist() if "AS" in sub else []
        sf = sub["HST"].dropna().tolist() if "HST" in sub else []
        sc = sub["AST"].dropna().tolist() if "AST" in sub else []
        cf = sub["HC"].dropna().tolist() if "HC" in sub else []
        cc = sub["AC"].dropna().tolist() if "AC" in sub else []
        tf = sub["HY"].dropna().tolist() if "HY" in sub else []
    else:
        sub = df[df["AwayTeam"] == equipo].tail(8)
        gf = sub["FTAG"].dropna().tolist() if "FTAG" in sub else []
        gc = sub["FTHG"].dropna().tolist() if "FTHG" in sub else []
        ht_f = sub["HTAG"].dropna().tolist() if "HTAG" in sub else []
        ht_c = sub["HTHG"].dropna().tolist() if "HTHG" in sub else []
        rf = sub["AS"].dropna().tolist() if "AS" in sub else []
        rc = sub["HS"].dropna().tolist() if "HS" in sub else []
        sf = sub["AST"].dropna().tolist() if "AST" in sub else []
        sc = sub["HST"].dropna().tolist() if "HST" in sub else []
        cf = sub["AC"].dropna().tolist() if "AC" in sub else []
        cc = sub["HC"].dropna().tolist() if "HC" in sub else []
        tf = sub["AY"].dropna().tolist() if "AY" in sub else []
    goles_tot = [a + b for a, b in zip(gf, gc)]
    goles_1t = [a + b for a, b in zip(ht_f, ht_c)]
    btts_hist = [1 if (a > 0 and b > 0) else 0 for a, b in zip(gf, gc)]
    cor_tot = [a + b for a, b in zip(cf, cc)]
    rem_tot = [a + b for a, b in zip(rf, rc)]
    sot_tot = [a + b for a, b in zip(sf, sc)]
    tar_tot = [x + p["t"] * 0.5 for x in tf] if tf else []
    pts = [3 if a > b else (1 if a == b else 0) for a, b in zip(gf, gc)]
    no_pierde = [1 if a >= b else 0 for a, b in zip(gf, gc)]
    return {
        "gf": gf, "gc": gc, "goles_1t": goles_1t, "rf": rf, "rc": rc, "sf": sf, "sc": sc,
        "cf": cf, "cc": cc, "tf": tf, "goles_tot": goles_tot,
        "btts_hist": btts_hist, "cor_tot": cor_tot, "rem_tot": rem_tot,
        "sot_tot": sot_tot, "tar_tot": tar_tot, "pts": pts, "no_pierde": no_pierde
    }
def analizar_partido(local, visita, sl, sv, perf, df_bp, xi_data, es_interliga=False, h2h_info=(None, 0), pen_man=(1.0, 1.0, 1.0, 1.0)):
    p = PERFILES[perf]
    w = calcular_aprendizaje_ia(df_bp)
    gf_l, _, nl = time_decay_anti_inflacion(sl["gf"], p["g"]*0.55)
    gc_l, _, _ = time_decay_anti_inflacion(sl["gc"], p["g"]*0.45)
    gf_v, _, nv = time_decay_anti_inflacion(sv["gf"], p["g"]*0.45)
    gc_v, _, _ = time_decay_anti_inflacion(sv["gc"], p["g"]*0.55)

    p_ofl = xi_data.get("penal_of_l", 1.0) * pen_man[0]
    p_defl = xi_data.get("penal_def_l", 1.0) * pen_man[1]
    p_ofv = xi_data.get("penal_of_v", 1.0) * pen_man[2]
    p_defv = xi_data.get("penal_def_v", 1.0) * pen_man[3]

    gc_l_adj = gc_l * p_defl
    gc_v_adj = gc_v * p_defv
    lam_l = calibrar((gf_l * p_ofl * 0.58 + gc_v_adj * 0.42), p["g"]*0.55)
    lam_v = calibrar((gf_v * p_ofv * 0.58 + gc_l_adj * 0.42), p["g"]*0.45)
    poi = matriz_poisson_dc(lam_l, lam_v)

    cor_l, std_cl, _ = time_decay_anti_inflacion(sl["cor_tot"], p["c"])
    cor_v, std_cv, _ = time_decay_anti_inflacion(sv["cor_tot"], p["c"])
    cor_tot = calibrar((cor_l + cor_v) * 0.5, p["c"])
    vol_cor = (std_cl + std_cv) * 0.5

    rem_l, _, _ = time_decay_anti_inflacion(sl["rem_tot"], p["r"])
    rem_v, _, _ = time_decay_anti_inflacion(sv["rem_tot"], p["r"])
    rem_tot = calibrar((rem_l + rem_v) * 0.5, p["r"])

    sot_l, _, _ = time_decay_anti_inflacion(sl["sot_tot"], p["sot"])
    sot_v, _, _ = time_decay_anti_inflacion(sv["sot_tot"], p["sot"])
    sot_tot = calibrar((sot_l + sot_v) * 0.5, p["sot"])

    tar_l, _, _ = time_decay_anti_inflacion(sl["tar_tot"], p["t"])
    tar_v, _, _ = time_decay_anti_inflacion(sv["tar_tot"], p["t"])
    tar_tot = calibrar((tar_l + tar_v) * 0.5, p["t"])

    sf_l, _, _ = time_decay_anti_inflacion(sl["sf"], p["sot"]*0.55)
    sf_v, _, _ = time_decay_anti_inflacion(sv["sf"], p["sot"]*0.45)
    sc_l, _, _ = time_decay_anti_inflacion(sl["sc"], p["sot"]*0.45)
    sc_v, _, _ = time_decay_anti_inflacion(sv["sc"], p["sot"]*0.55)

    gk_l = max(0.50, min(0.90, 1.0 - (gc_l_adj / max(1.0, sc_l))))
    gk_v = max(0.50, min(0.90, 1.0 - (gc_v_adj / max(1.0, sc_v))))
    conv_l = (gf_l * p_ofl) / max(1.0, sf_l)
    conv_v = (gf_v * p_ofv) / max(1.0, sf_v)
    ipa_l = round(lam_l * 1.4 + sf_l * 0.35, 2)
    ipa_v = round(lam_v * 1.4 + sf_v * 0.35, 2)

    pts_l = np.mean(sl["pts"]) if sl["pts"] else 1.5
    pts_v = np.mean(sv["pts"]) if sv["pts"] else 1.2
    brecha = round((pts_l - pts_v) * 18 + (ipa_l - ipa_v) * 6, 1)

    if sot_tot >= 8.0 and poi["po15"] >= 74 and (conv_l >= 0.27 or conv_v >= 0.27):
        regimen = "🔥 ABIERTO (Goles / Remates)"
    elif (gc_l_adj <= 1.15 or gc_v_adj <= 1.15) and (lam_l + lam_v) <= 2.35:
        regimen = "🔒 CERRADO (Bloque Defensivo / Under 3.5)"
    elif abs(brecha) >= 16:
        regimen = "⚡ DESIGUAL (Superioridad Real)"
    else:
        regimen = "⚖️ MIXTO (Volumen / Corners)"

    um_c = max(5.5, math.floor(cor_tot * 0.78) + 0.5)
    um_r = max(14.5, math.floor(rem_tot * 0.80) + 0.5)
    um_s = max(4.5, math.floor(sot_tot * 0.76) + 0.5)
    um_t = max(2.5, math.floor(tar_tot * 0.72) + 0.5)

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c)

    def rep(arr, um):
        return (sum(1 for x in arr if x > um) / len(arr) * 100.0) if arr else 75.0

    rl_o15, rv_o15 = rep(sl["goles_tot"], 1.5), rep(sv["goles_tot"], 1.5)
    rl_o05, rv_o05 = rep(sl["goles_tot"], 0.5), rep(sv["goles_tot"], 0.5)
    rl_u35 = (sum(1 for x in sl["goles_tot"] if x < 3.5) / len(sl["goles_tot"]) * 100.0) if sl["goles_tot"] else 82.0
    rv_u35 = (sum(1 for x in sv["goles_tot"] if x < 3.5) / len(sv["goles_tot"]) * 100.0) if sv["goles_tot"] else 82.0
    rl_1t = rep(sl["goles_1t"], 0.5) if sl["goles_1t"] else 72.0
    rv_1t = rep(sv["goles_1t"], 0.5) if sv["goles_1t"] else 72.0
    rl_btts = (np.mean(sl["btts_hist"]) * 100.0) if sl["btts_hist"] else 58.0
    rv_btts = (np.mean(sv["btts_hist"]) * 100.0) if sv["btts_hist"] else 58.0
    ult4_l = (np.mean(sl["btts_hist"][-4:]) * 100.0) if len(sl["btts_hist"]) >= 2 else rl_btts
    ult4_v = (np.mean(sv["btts_hist"][-4:]) * 100.0) if len(sv["btts_hist"]) >= 2 else rv_btts
    rl_btts_no, rv_btts_no = 100.0 - rl_btts, 100.0 - rv_btts

    rl_c, rv_c = rep(sl["cor_tot"], um_c), rep(sv["cor_tot"], um_c)
    rl_r, rv_r = rep(sl["rem_tot"], um_r), rep(sv["rem_tot"], um_r)
    rl_s, rv_s = rep(sl["sot_tot"], um_s), rep(sv["sot_tot"], um_s)
    rl_t, rv_t = rep(sl["tar_tot"], um_t), rep(sv["tar_tot"], um_t)
    rl_1x = (np.mean(sl["no_pierde"]) * 100.0) if sl["no_pierde"] else 75.0
    rv_x2 = (np.mean(sv["no_pierde"]) * 100.0) if sv["no_pierde"] else 72.0

    p_o15 = min(96.0, round((poi["po15"] * 0.45 + mc["mc_o15"] * 0.30 + (rl_o15 + rv_o15) * 0.125) * w["goles"], 1))
    p_o05 = min(98.0, round((poi["po05"] * 0.65 + (rl_o05 + rv_o05) * 0.175) * w["goles"], 1))
    p_u35 = min(95.0, round(((100.0 - max(0, (lam_l + lam_v - 1.8) * 14)) * 0.55 + (rl_u35 + rv_u35) * 0.225) * w["goles"], 1))
    p_1t = min(94.0, round((poi["po05_1t"] * 0.45 + mc["mc_o05_1t"] * 0.30 + (rl_1t + rv_1t) * 0.125) * w["goles"], 1))
    p_btts_si = min(94.0, round((poi["btts_si"] * 0.45 + mc["mc_btts_si"] * 0.30 + (rl_btts + rv_btts) * 0.125) * w["goles"], 1))
    p_btts_no = min(95.0, round((poi["btts_no"] * 0.45 + mc["mc_btts_no"] * 0.30 + (rl_btts_no + rv_btts_no) * 0.125) * w["goles"], 1))
    p_cor = min(96.0, round((mc["mc_cor"] * 0.50 + (rl_c + rv_c) * 0.25) * w["corners"], 1))
    p_rem = min(97.0, round(((rl_r + rv_r) * 0.50) * w["remates"], 1))
    p_sot = min(96.0, round(((rl_s + rv_s) * 0.50) * w["remates"], 1))
    p_tar = min(94.0, round(((rl_t + rv_t) * 0.50) * w["tarjetas"], 1))
    p_1x = min(95.0, round((poi["p1x"] * 0.50 + mc["mc_1x"] * 0.30 + rl_1x * 0.20) * w["doble"], 1))
    p_x2 = min(94.0, round((poi["px2"] * 0.50 + mc["mc_x2"] * 0.30 + rv_x2 * 0.20) * w["doble"], 1))

    es_desconocido = (perf == "C") or es_interliga or (nl < 6) or (nv < 6)
    um_aprob = 83.0 if es_desconocido else 80.0
    um_ind = 78.0 if es_desconocido else 74.0

    tarjetas = []
    ambas_permeables = (gc_l_adj >= 1.20) and (gc_v_adj >= 1.20)
    punteria_ok = (conv_l >= 0.27 or conv_v >= 0.27)
    p_cortos = 100.0 - poi["po15"]
    under_7_candados = ((lam_l + lam_v) <= 2.38) and (lam_l <= 1.80) and (lam_v <= 1.80) and (sot_tot <= 8.4 or gk_l >= 0.73 or gk_v >= 0.73) and (p_1t <= 75.0) and (rl_u35 >= 78.0) and (rv_u35 >= 78.0)

    if (perf != "C") and ambas_permeables and punteria_ok and sot_tot >= 8.0 and p_o15 >= um_aprob and rl_o15 >= um_ind and rv_o15 >= um_ind:
        tarjetas.append((0, "GOLES PARTIDO", "OVER 1.5 GOLES", p_o15, f"Umbral {um_aprob:.0f}% OK · Ind: {rl_o15:.0f}%/{rv_o15:.0f}%", "APROBADA", "Stake 3%"))
    elif under_7_candados and p_u35 >= um_aprob:
        tarjetas.append((0, "GOLES PARTIDO", "UNDER 3.5 GOLES", p_u35, f"7/7 Candados Under · xG:{lam_l+lam_v:.2f} · 0-0/1-0:{p_cortos:.0f}%", "APROBADA", "Stake 3%"))
    elif p_u35 >= (um_aprob - 5.0) and (lam_l + lam_v) <= 2.55 and lam_l <= 1.85 and lam_v <= 1.85:
        tarjetas.append((1, "GOLES PARTIDO", "UNDER 3.5 GOLES", p_u35, f"Ritmo contenido · xG:{lam_l+lam_v:.2f} · 0-0:{poi['p00']:.1f}%", "RESPONSABILIDAD", "Stake 1.5%"))
    elif poi["p00"] < 11.0 and punteria_ok and p_o05 >= 88.0:
        tarjetas.append((1, "GOLES PARTIDO", "OVER 0.5 + UNDER 4.5 (Colchon)", p_o05, f"Riesgo 0-0: {poi['p00']:.1f}% · Anti 1-0", "RESPONSABILIDAD", "Stake 1.5%"))
    else:
        tarjetas.append((2, "GOLES PARTIDO", "NO TOCAR GOLES (Partido Impredecible)", max(p_o15, p_u35), f"xG:{lam_l+lam_v:.2f} · SOT:{sot_tot:.1f}", "BLOQUEADA", "Stake 0%"))

    h2h_pct, h2h_n = h2h_info
    h2h_ok = True if (h2h_pct is None or h2h_n < 2) else (h2h_pct >= 50.0)
    golpes_ult4 = (ult4_l >= 50.0) and (ult4_v >= 50.0)
    btts_7_filtros = (lam_l >= 1.15) and (lam_v >= 1.15) and (gc_l_adj >= 1.15) and (gc_v_adj >= 1.15) and (sf_l >= 3.5) and (sf_v >= 3.5) and (gk_l <= 0.76) and (gk_v <= 0.76) and (rl_btts >= 65.0) and (rv_btts >= 65.0) and h2h_ok and golpes_ult4
    btts_no_ok = ((lam_l <= 0.85 or conv_l < 0.25) and (gc_v_adj <= 1.05 and gk_v >= 0.74)) or ((lam_v <= 0.85 or conv_v < 0.25) and (gc_l_adj <= 1.05 and gk_l >= 0.74))
    h2h_tag = f"H2H:{h2h_pct:.0f}%({h2h_n}j)" if h2h_pct is not None else "H2H:Sin previos"
    if btts_7_filtros and p_btts_si >= um_aprob:
        tarjetas.append((0, "AMBOS MARCAN (BTTS)", "BTTS — SI", p_btts_si, f"7/7 Filtros OK (>={um_aprob:.0f}%) · {h2h_tag} · Ult4:{ult4_l:.0f}%/{ult4_v:.0f}%", "APROBADA", "Stake 3%"))
    elif btts_7_filtros and p_btts_si >= (um_aprob - 5.0):
        tarjetas.append((1, "AMBOS MARCAN (BTTS)", "BTTS — SI", p_btts_si, f"7/7 Filtros OK · {h2h_tag} · Ult4:{ult4_l:.0f}%/{ult4_v:.0f}%", "RESPONSABILIDAD", "Stake 1.5%"))
    elif btts_no_ok and p_btts_no >= um_aprob and rl_btts_no >= um_ind and rv_btts_no >= um_ind:
        tarjetas.append((0, "AMBOS MARCAN (BTTS)", "BTTS — NO", p_btts_no, f"Bloque/Asimetria (>={um_aprob:.0f}%) · {h2h_tag}", "APROBADA", "Stake 3%"))
    elif btts_no_ok and p_btts_no >= (um_aprob - 5.0):
        tarjetas.append((1, "AMBOS MARCAN (BTTS)", "BTTS — NO", p_btts_no, f"Bloque/Asimetria · {h2h_tag}", "RESPONSABILIDAD", "Stake 1.5%"))
    else:
        tarjetas.append((2, "AMBOS MARCAN (BTTS)", "NO TOCAR BTTS", max(p_btts_si, p_btts_no), f"SI:{p_btts_si:.0f}% / NO:{p_btts_no:.0f}% · {h2h_tag} · Sin 7/7", "BLOQUEADA", "Stake 0%"))

    ok_1t = (p_1t >= um_aprob) and (rl_1t >= um_ind) and (rv_1t >= um_ind) and ((lam_l + lam_v) >= 2.55) and (sot_tot >= 8.5)
    if ok_1t:
        tarjetas.append((0, "PRIMER TIEMPO (1T)", "OVER 0.5 GOLES 1T", p_1t, f"Arranque rapido (>={um_aprob:.0f}%) · Ind 1T: {rl_1t:.0f}%/{rv_1t:.0f}%", "APROBADA", "Stake 2%"))
    elif p_1t >= (um_aprob - 5.0) and rl_1t >= 70.0 and rv_1t >= 70.0:
        tarjetas.append((1, "PRIMER TIEMPO (1T)", "OVER 0.5 GOLES 1T", p_1t, f"Ind 1T: {rl_1t:.0f}%/{rv_1t:.0f}% · xG:{lam_l+lam_v:.2f}", "RESPONSABILIDAD", "Stake 1%"))
    else:
        tarjetas.append((2, "PRIMER TIEMPO (1T)", "NO TOCAR GOLES 1T", p_1t, f"Ritmo inicial bajo · Ind 1T: {rl_1t:.0f}%/{rv_1t:.0f}%", "BLOQUEADA", "Stake 0%"))
    if brecha >= 0:
        ok_1x = (not es_interliga) and (p_1x >= um_aprob) and (brecha >= 16.0) and (ipa_l > ipa_v + 0.7) and (gc_l_adj <= 1.25) and (rl_1x >= um_ind)
        cj_1x = round(100.0 / max(1.0, p_1x), 2)
        cj_1 = round(100.0 / max(1.0, poi["p1"]), 2)
        if ok_1x:
            tarjetas.append((0, "DOBLE OPORTUNIDAD / GANADOR", f"1X {local} (Linea Justa >= {round(cj_1x*1.04,2)})", p_1x, f"Gana {local} Justa >= {round(cj_1*1.05,2)} ({poi['p1']:.0f}%) · Brecha:{brecha:+.0f}", "APROBADA", "Stake 3%"))
        elif (not es_interliga) and p_1x >= (um_aprob - 5.0) and brecha >= 12.0 and gc_l_adj <= 1.35:
            tarjetas.append((1, "DOBLE OPORTUNIDAD / GANADOR", f"1X {local} (Linea Justa >= {round(cj_1x*1.04,2)})", p_1x, f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Brecha:{brecha:+.0f}", "RESPONSABILIDAD", "Stake 1.5%"))
        else:
            tarjetas.append((2, "DOBLE OPORTUNIDAD / GANADOR", f"1X {local}", p_1x, f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Trampa/Interliga Bloq.", "BLOQUEADA", "Stake 0%"))
    else:
        ok_x2 = (not es_interliga) and (p_x2 >= um_aprob) and (brecha <= -16.0) and (ipa_v > ipa_l + 0.6) and (gc_v_adj <= 1.25) and (rv_x2 >= um_ind)
        cj_x2 = round(100.0 / max(1.0, p_x2), 2)
        cj_2 = round(100.0 / max(1.0, poi["p2"]), 2)
        if ok_x2:
            tarjetas.append((0, "DOBLE OPORTUNIDAD / GANADOR", f"X2 {visita} (Linea Justa >= {round(cj_x2*1.04,2)})", p_x2, f"Gana {visita} Justa >= {round(cj_2*1.05,2)} ({poi['p2']:.0f}%) · Visita Oculta +EV", "APROBADA", "Stake 3%"))
        elif (not es_interliga) and p_x2 >= (um_aprob - 5.0) and brecha <= -12.0 and gc_v_adj <= 1.35:
            tarjetas.append((1, "DOBLE OPORTUNIDAD / GANADOR", f"X2 {visita} (Linea Justa >= {round(cj_x2*1.04,2)})", p_x2, f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Brecha:{brecha:+.0f}", "RESPONSABILIDAD", "Stake 1.5%"))
        else:
            tarjetas.append((2, "DOBLE OPORTUNIDAD / GANADOR", f"X2 {visita}", p_x2, f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Trampa/Interliga Bloq.", "BLOQUEADA", "Stake 0%"))

    st_c = "APROBADA" if (p_cor >= 83.0 and rl_c >= 80.0 and rv_c >= 80.0) else ("RESPONSABILIDAD" if p_cor >= 76.0 else "BLOQUEADA")
    tarjetas.append((0 if st_c=="APROBADA" else (1 if st_c=="RESPONSABILIDAD" else 2), "TIROS DE ESQUINA", f"OVER {um_c} CORNERS", p_cor, f"Proy: {cor_tot:.1f} · Ind: {rl_c:.0f}%/{rv_c:.0f}% (Filtro >=83%)", st_c, "Stake 2.5%" if st_c=="APROBADA" else ("Stake 1%" if st_c=="RESPONSABILIDAD" else "Stake 0%")))

    st_r = "APROBADA" if (p_rem >= um_aprob and rl_r >= um_ind and rv_r >= um_ind) else ("RESPONSABILIDAD" if p_rem >= (um_aprob - 5.0) else "BLOQUEADA")
    tarjetas.append((0 if st_r=="APROBADA" else (1 if st_r=="RESPONSABILIDAD" else 2), "REMATES TOTALES", f"OVER {um_r} REMATES", p_rem, f"Proy: {rem_tot:.1f} · Ind: {rl_r:.0f}%/{rv_r:.0f}%", st_r, "Stake 2%" if st_r=="APROBADA" else ("Stake 1%" if st_r=="RESPONSABILIDAD" else "Stake 0%")))

    st_s = "APROBADA" if (p_sot >= um_aprob and rl_s >= um_ind and rv_s >= um_ind) else ("RESPONSABILIDAD" if p_sot >= (um_aprob - 5.0) else "BLOQUEADA")
    tarjetas.append((0 if st_s=="APROBADA" else (1 if st_s=="RESPONSABILIDAD" else 2), "TIROS AL ARCO (SOT)", f"OVER {um_s} SOT", p_sot, f"Proy: {sot_tot:.1f} · Ind: {rl_s:.0f}%/{rv_s:.0f}%", st_s, "Stake 2%" if st_s=="APROBADA" else ("Stake 1%" if st_s=="RESPONSABILIDAD" else "Stake 0%")))

    st_t = "RESPONSABILIDAD" if (p_tar >= 75.0 and rl_t >= 70.0 and rv_t >= 70.0) else "BLOQUEADA"
    tarjetas.append((1 if st_t=="RESPONSABILIDAD" else 2, "TARJETAS TOTALES", f"OVER {um_t} TARJETAS", p_tar, f"Proy: {tar_tot:.1f} · Arb: {xi_data.get('arbitro','Pendiente')}", st_t, "Stake 1%" if st_t=="RESPONSABILIDAD" else "Stake 0%"))

    tarjetas.sort(key=lambda x: (x[0], -x[3]))
    top_jug = calcular_jugadores_detallados(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v)
    verdes_txt = [f"{t[2]} ({t[3]:.0f}%)" for t in tarjetas if t[5] == "APROBADA"]
    flojos_str = " | ".join(w["alerta_flojos"]) if w["alerta_flojos"] else "Sin desviaciones criticas"
    narrativa = [
        f"1. CONTEXTO Y UMBRAL: Regimen {regimen} · Umbral Aprobacion: {um_aprob:.0f}% · Muestra {nl}/{nv}j · XI: {'✅ Confirmado' if xi_data.get('xi_confirmado') else '⏳ Pendiente'} · Arbitro: {xi_data.get('arbitro','Pendiente')}.",
        f"2. AUDITORIA DEFENSIVA: GC ajustado {gc_l_adj:.2f} vs {gc_v_adj:.2f} · Arqueros GK {gk_l*100:.0f}% vs {gk_v*100:.0f}% · Riesgo 0-0: {poi['p00']:.1f}%.",
        f"3. RADAR BTTS (7 FILTROS): SI {p_btts_si:.0f}% / NO {p_btts_no:.0f}% · {h2h_tag} · Ult4: {ult4_l:.0f}%/{ult4_v:.0f}%.",
        f"4. PRIMER TIEMPO (1T): Probabilidad Over 0.5 1T: {p_1t:.0f}% (Hist 1T: {rl_1t:.0f}%/{rv_1t:.0f}%).",
        f"5. MEMORIA IA (AUTO-CORRECCION): {flojos_str}.",
        f"6. VEREDICTO EJECUTIVO: {'🟢 ' + ' + '.join(verdes_txt) if verdes_txt else '⚠️ Sin selecciones verdes — operar solo bajo responsabilidad o pasar partido.'}"
    ]
    return {"regimen": regimen, "gc_l": gc_l_adj, "gc_v": gc_v_adj, "gk_l": gk_l, "gk_v": gk_v, "ipa_l": ipa_l, "ipa_v": ipa_v, "muestra": f"{nl}/{nv}j", "tarjetas": tarjetas, "top_jug": top_jug, "narrativa": narrativa}

def auto_auditar_pendientes():
    df_a = st.session_state.base_propia
    if df_a.empty or "Estado_Final" not in df_a.columns:
        return
    pend = df_a[df_a["Estado_Final"] == "PENDIENTE"]
    if pend.empty:
        return
    slugs_rev = ["eng.1", "eng.2", "esp.1", "ita.1", "ita.2", "ita.3", "ger.1", "fra.1", "bel.1", "por.1", "por.2", "ned.1", "uefa.champions", "afc.champions", "sau.1", "egy.1", "arg.1", "bra.1"]
    eventos_fin = []
    for slug in slugs_rev:
        u = "https://" + "espn.com" + slug + "/scoreboard"
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                dt = json.loads(resp.read().decode("utf-8"))
            for ev in dt.get("events", []):
                cp = ev.get("competitions", [{}])[0]
                if cp.get("status", {}).get("type", {}).get("state") == "post":
                    eh, ea, gh, ga = "", "", 0, 0
                    for c in cp.get("competitors", []):
                        tn = _limpiar_local(c.get("team", {}).get("displayName", ""))
                        sc_v = int(float(c.get("score", 0)))
                        if c.get("homeAway") == "home":
                            eh, gh = tn, sc_v
                        else:
                            ea, ga = tn, sc_v
                    eventos_fin.append((slug, ev.get("id"), eh, ea, gh, ga))
        except Exception:
            continue
    hubo_cambios = False
    for idx, row in pend.iterrows():
        part_l = _limpiar_local(str(row["Partido"]))
        partes = part_l.split(" vs ")
        if len(partes) != 2:
            continue
        loc_q, vis_q = partes[0].strip(), partes[1].strip()
        for slug, ev_id, eh, ea, gh, ga in eventos_fin:
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                cor_tot, sot_tot = 0, 0
                try:
                    us = "https://" + "espn.com" + slug + "/summary?event=" + str(ev_id)
                    rs = urllib.request.Request(us, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(rs, timeout=3) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    for tm in sd.get("boxscore", {}).get("teams", []):
                        for st_i in tm.get("statistics", []):
                            nm_s = st_i.get("name", "")
                            vl_s = int(float(st_i.get("displayValue", 0)))
                            if nm_s == "wonCorners":
                                cor_tot += vl_s
                            elif nm_s == "shotsOnTarget":
                                sot_tot += vl_s
                except Exception:
                    pass
                st.session_state.base_propia.at[idx, "Marcador_FT"] = f"{gh}-{ga}"
                st.session_state.base_propia.at[idx, "Corners_Real"] = str(cor_tot) if cor_tot > 0 else "-"
                st.session_state.base_propia.at[idx, "SOT_Real"] = str(sot_tot) if sot_tot > 0 else "-"
                sel = str(row["Seleccion"]).upper()
                tot_g = gh + ga
                ok = True
                det_p = []
                if "OVER 1.5" in sel:
                    c_ok = tot_g >= 2
                    ok = ok and c_ok
                    det_p.append(f"O1.5:{'OK' if c_ok else 'FALLO'}")
                if "UNDER 3.5" in sel:
                    c_ok = tot_g <= 3
                    ok = ok and c_ok
                    det_p.append(f"U3.5:{'OK' if c_ok else 'FALLO'}")
                if "BTTS — SI" in sel:
                    c_ok = (gh >= 1 and ga >= 1)
                    ok = ok and c_ok
                    det_p.append(f"BTTS:{'OK' if c_ok else 'FALLO'}")
                if "BTTS — NO" in sel:
                    c_ok = not (gh >= 1 and ga >= 1)
                    ok = ok and c_ok
                    det_p.append(f"BTTS_NO:{'OK' if c_ok else 'FALLO'}")
                if sel.startswith("1X"):
                    c_ok = gh >= ga
                    ok = ok and c_ok
                    det_p.append(f"1X:{'OK' if c_ok else 'FALLO'}")
                if sel.startswith("X2"):
                    c_ok = ga >= gh
                    ok = ok and c_ok
                    det_p.append(f"X2:{'OK' if c_ok else 'FALLO'}")
                est_f = "AUDITADO" if "SIN VERDES" in sel else ("VERDE" if ok else "ROJO")
                st.session_state.base_propia.at[idx, "Detalle_Patas"] = " | ".join(det_p) if det_p else "Boxscore OK"
                st.session_state.base_propia.at[idx, "Estado_Final"] = est_f
                hubo_cambios = True
                enviar_telegram(f"🐺 LEVIATAN AI 2027 · Auditoria Cerrada\n⚽ {row['Partido']} ({gh}-{ga})\n📊 Corners: {cor_tot} | SOT: {sot_tot}\n📌 Estado: {est_f} ({st.session_state.base_propia.at[idx, 'Detalle_Patas']})")
                break
    if hubo_cambios:
        guardar_base_local(st.session_state.base_propia)

db_ligas = cargar_todas_las_ligas()
tot_partidos_db = sum(len(v["df"]) for v in db_ligas.values())
df_bp = st.session_state.base_propia
n_analizados = len(df_bp)
n_verdes = int((df_bp["Estado_Final"] == "VERDE").sum()) if not df_bp.empty else 0
n_rojos = int((df_bp["Estado_Final"] == "ROJO").sum()) if not df_bp.empty else 0
n_auditados = n_verdes + n_rojos
acc_txt = f"{(n_verdes / n_auditados)*100:.0f}%" if n_auditados > 0 else "—"

c_h1, c_h2 = st.columns([4, 1])
with c_h1:
    st.markdown('<div class="dash-hdr"><div style="font-size:11px;color:#38BDF8;font-weight:800;letter-spacing:1px;">SISTEMA AUTONOMO · MEMORIA DE APRENDIZAJE ACTIVA</div><div style="font-size:22px;font-weight:900;color:#F8FAFC;margin-top:2px;">🐺 LEVIATAN AI 2027 · V5</div><div style="font-size:12px;color:#94A3B8;margin-top:4px;">Umbral 80%/83% · Under 7-Candados · Telegram Live</div></div>', unsafe_allow_html=True)
with c_h2:
    if st.button("🔄 Sync"):
        auto_auditar_pendientes()
        st.cache_data.clear()
        st.rerun()

k1, k2, k3, k4, k5 = st.columns(5)
k1.markdown(f'<div class="kpi-box"><div class="kpi-lbl">ANALIZADOS</div><div class="kpi-val">{n_analizados}</div><div class="kpi-sub">Total</div></div>', unsafe_allow_html=True)
k2.markdown(f'<div class="kpi-box"><div class="kpi-lbl">AUDITADOS</div><div class="kpi-val">{n_auditados}</div><div class="kpi-sub">Cerrados</div></div>', unsafe_allow_html=True)
k3.markdown(f'<div class="kpi-box"><div class="kpi-lbl">ACIERTOS</div><div class="kpi-val" style="color:#10B981 !important;">{n_verdes}</div><div class="kpi-sub">Verdes</div></div>', unsafe_allow_html=True)
k4.markdown(f'<div class="kpi-box"><div class="kpi-lbl">ERRORES</div><div class="kpi-val" style="color:#EF4444 !important;">{n_rojos}</div><div class="kpi-sub">Rojos</div></div>', unsafe_allow_html=True)
k5.markdown(f'<div class="kpi-box"><div class="kpi-lbl">EFECTIVIDAD</div><div class="kpi-val" style="color:#38BDF8 !important;">{acc_txt}</div><div class="kpi-sub">{tot_partidos_db:,} DB</div></div>', unsafe_allow_html=True)

tabs = st.tabs(["📊 Calcular Partido", "🛠️ Manual", "🗂️ Auditoria & Base"])

with tabs[0]:
    opciones_liga = ["Todas / Auto + Respaldo Web ESPN"] + [f"{nom} [{cod}]" for nom, (cod, _) in LIGAS_COD.items()]
    sel_liga = st.selectbox("Competicion (Prioridad de busqueda)", opciones_liga)
    cod_filtro = None if sel_liga.startswith("Todas") else sel_liga.split("[")[-1].replace("]", "")

    c1, c2 = st.columns(2)
    txt_l = c1.text_input("Local", value="Arsenal")
    txt_v = c2.text_input("Visita", value="Aston Villa")

    with st.expander("🩺 Contexto prepartido · bajas columna vertebral (opcional)"):
        cb1, cb2 = st.columns(2)
        b_of_l = cb1.checkbox("Baja Delantero / Enganche Local (-12%)")
        b_df_l = cb1.checkbox("Baja Defensa / Arquero Local (+12% GC)")
        b_of_v = cb2.checkbox("Baja Delantero / Enganche Visita (-12%)")
        b_df_v = cb2.checkbox("Baja Defensa / Arquero Visita (+12% GC)")

    res_l = buscar_equipo_global(db_ligas, txt_l, cod_filtro)
    res_v = buscar_equipo_global(db_ligas, txt_v, cod_filtro)

    if isinstance(res_l, dict) and res_l.get("ambiguo"):
        cands_l = res_l["candidatos"]
        idx_l = st.selectbox("Local ambiguo — elegi el equipo exacto:", range(len(cands_l)), format_func=lambda i: f"{cands_l[i][0]} ({cands_l[i][2]})")
        res_l = cands_l[idx_l]

    if isinstance(res_v, dict) and res_v.get("ambiguo"):
        cands_v = res_v["candidatos"]
        idx_v = st.selectbox("Visita ambigua — elegi el equipo exacto:", range(len(cands_v)), format_func=lambda i: f"{cands_v[i][0]} ({cands_v[i][2]})")
        res_v = cands_v[idx_v]

    if st.button("🚀 ESCANEAR Y GUARDAR EN BASE PERMANENTE", use_container_width=True):
        pen_m = (0.88 if b_of_l else 1.0, 1.12 if b_df_l else 1.0, 0.88 if b_of_v else 1.0, 1.12 if b_df_v else 1.0)
        if res_l and res_v and not isinstance(res_l, dict) and not isinstance(res_v, dict):
            eq_l, cod_l, nom_l, perf_l, df_l = res_l
            eq_v, cod_v, nom_v, perf_v, df_v = res_v
            interliga = (cod_l != cod_v)
            xi_info = buscar_contexto_espn(cod_l, eq_l, eq_v)
            sl = extraer_series_equipo(df_l, eq_l, True, perf_l)
            sv = extraer_series_equipo(df_v, eq_v, False, perf_v)
            h2h_d = calcular_h2h_btts(df_l, eq_l, eq_v) if not interliga else (None, 0)
            out = analizar_partido(eq_l, eq_v, sl, sv, perf_l, st.session_state.base_propia, xi_info, interliga, h2h_d, pen_m)
            st.session_state.ultimo_scan = {"local": eq_l, "visita": eq_v, "liga": f"{cod_l}/{cod_v}" if interliga else cod_l, "nom_liga": f"{nom_l} vs {nom_v}" if interliga else nom_l, "out": out, "xi": xi_info}
        else:
            web_res = buscar_respaldo_web_espn(txt_l, txt_v)
            if web_res.get("ok"):
                eq_l, eq_v = web_res["local"], web_res["visita"]
                xi_info = buscar_contexto_espn(web_res["slug"], eq_l, eq_v)
                gfl, gcl, gfv, gcv = web_res["gfl"], web_res["gcl"], web_res["gfv"], web_res["gcv"]
                sl_w = {"gf": gfl, "gc": gcl, "goles_1t": [], "rf": [11]*len(gfl), "rc": [11]*len(gfl), "sf": [4.0]*len(gfl), "sc": [4.0]*len(gfl), "cf": [4.8]*len(gfl), "cc": [4.8]*len(gfl), "tf": [2.1]*len(gfl), "goles_tot": [a+b for a,b in zip(gfl,gcl)], "btts_hist": [1 if(a>0 and b>0) else 0 for a,b in zip(gfl,gcl)], "cor_tot": [9.6]*len(gfl), "rem_tot": [22.0]*len(gfl), "sot_tot": [8.0]*len(gfl), "tar_tot": [4.2]*len(gfl), "pts": [3 if a>b else(1 if a==b else 0) for a,b in zip(gfl,gcl)], "no_pierde": [1 if a>=b else 0 for a,b in zip(gfl,gcl)]}
                sv_w = {"gf": gfv, "gc": gcv, "goles_1t": [], "rf": [11]*len(gfv), "rc": [11]*len(gfv), "sf": [4.0]*len(gfv), "sc": [4.0]*len(gfv), "cf": [4.8]*len(gfv), "cc": [4.8]*len(gfv), "tf": [2.1]*len(gfv), "goles_tot": [a+b for a,b in zip(gfv,gcv)], "btts_hist": [1 if(a>0 and b>0) else 0 for a,b in zip(gfv,gcv)], "cor_tot": [9.6]*len(gfv), "rem_tot": [22.0]*len(gfv), "sot_tot": [8.0]*len(gfv), "tar_tot": [4.2]*len(gfv), "pts": [3 if a>b else(1 if a==b else 0) for a,b in zip(gfv,gcv)], "no_pierde": [1 if a>=b else 0 for a,b in zip(gfv,gcv)]}
                out = analizar_partido(eq_l, eq_v, sl_w, sv_w, "C", st.session_state.base_propia, xi_info, False, (None, 0), pen_m)
                st.session_state.ultimo_scan = {"local": eq_l, "visita": eq_v, "liga": f"WEB:{web_res['slug']}", "nom_liga": f"Respaldo Web ESPN ({web_res['slug']})", "out": out, "xi": xi_info}
            else:
                st.markdown('<div class="card-r"><b>⚠️ Partido no encontrado en bases CSV ni en cartelera activa de ESPN. Usa la pestaña 🛠️ Manual.</b></div>', unsafe_allow_html=True)

        if "ultimo_scan" in st.session_state:
            sc_a = st.session_state.ultimo_scan
            verdes_auto = [t[2] for t in sc_a["out"]["tarjetas"] if t[5] == "APROBADA"]
            sel_auto = " + ".join(verdes_auto) if verdes_auto else "SIN VERDES (Solo Observacion)"
            part_str = f"{sc_a['local']} vs {sc_a['visita']}"
            fecha_str = sc_a["xi"]["fecha_partido"]
            ya_existe = False
            if not st.session_state.base_propia.empty:
                ya_existe = ((st.session_state.base_propia["Fecha"] == fecha_str) & (st.session_state.base_propia["Partido"] == part_str)).any()
            if not ya_existe:
                xi_tag = "XI Confirmado" if sc_a["xi"].get("xi_confirmado") else "XI Pendiente"
                nueva_f = pd.DataFrame([{"Fecha": fecha_str, "Liga": sc_a["liga"], "Partido": part_str, "Seleccion": sel_auto, "Contexto_XI": xi_tag, "Marcador_FT": "-", "Corners_Real": "-", "SOT_Real": "-", "Detalle_Patas": "Pendiente", "Estado_Final": "PENDIENTE"}])
                st.session_state.base_propia = pd.concat([nueva_f, st.session_state.base_propia], ignore_index=True)
                guardar_base_local(st.session_state.base_propia)

    if "ultimo_scan" in st.session_state:
        sc = st.session_state.ultimo_scan
        out = sc["out"]
        xi = sc["xi"]
        col_l = obtener_colores_camiseta(sc["local"], True)
        col_v = obtener_colores_camiseta(sc["visita"], False)
        st.markdown(dibujar_cancha_svg(sc["local"], sc["visita"], xi["xi_l"], xi["xi_v"], xi["arbitro"], col_l, col_v), unsafe_allow_html=True)

        est_xi = "✅ XI Oficial Confirmado" if xi.get("xi_confirmado") else "⏳ XI Probable / Esperando planilla"
        bajas_txt = ""
        if xi.get("bajas_l") or xi.get("bajas_v"):
            bl = ", ".join(xi.get("bajas_l", [])) or "Sin bajas"
            bv = ", ".join(xi.get("bajas_v", [])) or "Sin bajas"
            bajas_txt = f"<br><b>🩺 Bajas/Dudas:</b> {sc['local']}: {bl} | {sc['visita']}: {bv}"
        st.markdown(f'<div class="card-info"><b>{sc["nom_liga"]}</b> · <span class="bdg-b">{est_xi}</span><br><div class="det-txt" style="margin-top:6px;"><b>Regimen:</b> {out["regimen"]} · <b>Muestra:</b> {out["muestra"]}<br><b>Defensa GC:</b> {out["gc_l"]:.2f} vs {out["gc_v"]:.2f} · <b>GK:</b> {out["gk_l"]*100:.0f}% vs {out["gk_v"]*100:.0f}% · <b>IPA:</b> {out["ipa_l"]} vs {out["ipa_v"]}{bajas_txt}</div></div>', unsafe_allow_html=True)

        narr_html = "<br>".join([f"• {linea}" for linea in out["narrativa"]])
        st.markdown(f'<div class="card-info"><div style="font-weight:900;color:#38BDF8;margin-bottom:6px;">🧠 VEREDICTO TACTICO COMANDO POR COMANDO</div><div class="det-txt">{narr_html}</div></div>', unsafe_allow_html=True)

        jug_html = "<br>".join([f"• <b>{nom}</b><br>&nbsp;&nbsp;↳ 1+ SOT: <b>{p1s:.0f}%</b> · 2+ SOT: <b>{p2s:.0f}%</b> | 1+ Gol: <b>{p1g:.0f}%</b> · 2+ Goles: <b>{p2g:.0f}%</b>" for p1s, p2s, p1g, p2g, nom in out["top_jug"]])
        st.markdown(f'<div class="card-info" style="border-left:5px solid #38BDF8;"><div style="display:flex;justify-content:space-between;"><b>🎯 JUGADORES DESTACADOS (SOT Y GOL)</b><span class="bdg-b">TOP RADAR</span></div><div class="det-txt" style="margin-top:6px;">{jug_html}</div></div>', unsafe_allow_html=True)

        for _, tit, sel, prob, det, est, stk in out["tarjetas"]:
            cls = "card-g" if est=="APROBADA" else ("card-y" if est=="RESPONSABILIDAD" else "card-r")
            bdg = f'<span class="bdg-g">🟢 {est} · {stk}</span>' if est=="APROBADA" else (f'<span class="bdg-y">🟡 RESPONSABILIDAD · {stk}</span>' if est=="RESPONSABILIDAD" else f'<span class="bdg-r">🔴 {est}</span>')
            cj = round(100.0 / max(1.0, prob), 2)
            cv = round(cj * 1.04, 2)
            st.markdown(f'<div class="{cls}"><div style="display:flex;justify-content:space-between;align-items:center;"><b>{tit}</b>{bdg}</div><div class="tit-pick">{sel} ({prob:.0f}%)</div><div class="det-txt">Cuota Justa: <b>{cj}</b> (Valor &gt;= <b>{cv}</b>) · {det}</div></div>', unsafe_allow_html=True)

with tabs[1]:
    m_l = st.text_input("Local Manual", "Local")
    m_v = st.text_input("Visita Manual", "Visita")
    m_p = st.selectbox("Perfil Liga", ["A", "B", "C"])
    c1, c2 = st.columns(2)
    gfl = c1.number_input("GF Local", 0.0, 5.0, 1.4)
    gcl = c1.number_input("GC Local", 0.0, 5.0, 1.0)
    corl = c1.number_input("Corners Tot Local", 2.0, 18.0, 9.5)
    gfv = c2.number_input("GF Visita", 0.0, 5.0, 1.2)
    gcv = c2.number_input("GC Visita", 0.0, 5.0, 1.1)
    corv = c2.number_input("Corners Tot Visita", 2.0, 18.0, 9.5)
    if st.button("⚡ CALCULAR MANUAL", use_container_width=True):
        sl_m = {"gf": [gfl]*6, "gc": [gcl]*6, "goles_1t": [], "rf": [12]*6, "rc": [10]*6, "sf": [4.5]*6, "sc": [3.8]*6, "cf": [5]*6, "cc": [4]*6, "tf": [2]*6, "goles_tot": [gfl+gcl]*6, "btts_hist": [1 if (gfl>=1 and gcl>=1) else 0]*6, "cor_tot": [corl]*6, "rem_tot": [22]*6, "sot_tot": [8]*6, "tar_tot": [4]*6, "pts": [2]*6, "no_pierde": [1]*6}
        sv_m = {"gf": [gfv]*6, "gc": [gcv]*6, "goles_1t": [], "rf": [11]*6, "rc": [11]*6, "sf": [4.0]*6, "sc": [4.2]*6, "cf": [4]*6, "cc": [5]*6, "tf": [2]*6, "goles_tot": [gfv+gcv]*6, "btts_hist": [1 if (gfv>=1 and gcv>=1) else 0]*6, "cor_tot": [corv]*6, "rem_tot": [22]*6, "sot_tot": [8]*6, "tar_tot": [4]*6, "pts": [1]*6, "no_pierde": [1]*6}
        xi_m = {"arbitro": "Manual", "xi_confirmado": False, "xi_l": [], "xi_v": [], "fecha_partido": datetime.datetime.now().strftime("%Y-%m-%d")}
        out_m = analizar_partido(m_l, m_v, sl_m, sv_m, m_p, st.session_state.base_propia, xi_m, False)
        for _, tit, sel, prob, det, est, stk in out_m["tarjetas"]:
            cls = "card-g" if est=="APROBADA" else ("card-y" if est=="RESPONSABILIDAD" else "card-r")
            st.markdown(f'<div class="{cls}"><b>{tit} · {est}</b><div class="tit-pick">{sel} ({prob:.0f}%)</div><div class="det-txt">{det}</div></div>', unsafe_allow_html=True)

with tabs[2]:
    auto_auditar_pendientes()
    if st.button("⚡ Auditar Marcadores + Telegram", use_container_width=True):
        auto_auditar_pendientes()
        st.rerun()
    up = st.file_uploader("📤 Cargar CSV Historico", type=["csv"])
    if up is not None:
        df_up = pd.read_csv(up)
        if set(COLS_BP).issubset(df_up.columns):
            st.session_state.base_propia = df_up[COLS_BP].copy()
            guardar_base_local(st.session_state.base_propia)
            st.markdown('<div class="card-g"><b>✅ CSV cargado y guardado.</b></div>', unsafe_allow_html=True)
    if not st.session_state.base_propia.empty:
        ed = st.data_editor(st.session_state.base_propia, use_container_width=True, num_rows="dynamic")
        st.session_state.base_propia = ed
        guardar_base_local(ed)
        st.download_button("💾 Descargar BASE_PROPIA.csv", ed.to_csv(index=False).encode("utf-8"), "BASE_PROPIA.csv", "text/csv", use_container_width=True)
