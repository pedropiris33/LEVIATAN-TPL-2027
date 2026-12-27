import streamlit as st
import pandas as pd
import numpy as np
import datetime
from motor import (
    LIGAS_COD, PERFILES, cargar_todas_las_ligas,
    buscar_equipo_global, buscar_xi_arbitro_espn,
    time_decay_anti_inflacion, calibrar,
    matriz_poisson_dc, simulacion_montecarlo,
    obtener_colores_camiseta
)

st.set_page_config(page_title="LEVIATAN TLP 2027", page_icon="🐺", layout="centered")

st.markdown("""
<style>
.stApp { background-color: #070B14; color: #FFFFFF; }
label, p, span, div[data-testid="stMarkdownContainer"] { color: #F8FAFC !important; }
input, select, textarea { color: #FFFFFF !important; background-color: #1E293B !important; border: 1px solid #475569 !important; }
button[kind="secondary"], button[kind="primary"] { background-color: #1E293B !important; color: #00F0FF !important; border: 1px solid #00F0FF !important; font-weight: 800 !important; }
div[data-baseweb="tab-list"] button { color: #CBD5E1 !important; font-weight: 700 !important; }
div[data-baseweb="tab-list"] button[aria-selected="true"] { color: #00F0FF !important; border-bottom-color: #00F0FF !important; }
div[data-testid="stAlert"] { background-color: #1E293B !important; border: 1px solid #00F0FF !important; color: #FFFFFF !important; }
.hdr-box { background: linear-gradient(135deg, #0F172A, #1E293B); border: 1px solid #00F0FF; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.card-aprobada { background: #052E16; border: 2px solid #22C55E; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.card-resp { background: #422006; border: 2px solid #F59E0B; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.card-bloqueada { background: #450A0A; border: 2px solid #EF4444; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.card-player { background: #0C4A6E; border: 2px solid #00F0FF; border-radius: 12px; padding: 12px; margin-bottom: 10px; }
.reg-banner { background: #1E1B4B; border: 1px solid #818CF8; border-radius: 10px; padding: 10px; margin-bottom: 10px; font-size: 13px; color: #FFFFFF !important; }
.badge-g { background: #22C55E; color: #052E16 !important; font-weight: 900; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
.badge-y { background: #F59E0B; color: #422006 !important; font-weight: 900; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
.badge-r { background: #EF4444; color: #FFFFFF !important; font-weight: 900; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
.badge-b { background: #00F0FF; color: #082F49 !important; font-weight: 900; padding: 2px 8px; border-radius: 6px; font-size: 12px; }
.big-num { font-size: 20px; font-weight: 900; color: #FFFFFF !important; }
.sub-txt { font-size: 12px; color: #E2E8F0 !important; }
</style>
""", unsafe_allow_html=True)

COLS_BP = ["Fecha", "Liga", "Partido", "Seleccion", "XI_Guardado", "Marcador", "Estado"]
if "base_propia" not in st.session_state:
    st.session_state.base_propia = pd.DataFrame(columns=COLS_BP)

def calcular_pesos_ia(df_bp):
    w = {"goles": 1.0, "corners": 1.0, "doble": 1.0, "remates": 1.0, "tarjetas": 1.0}
    if df_bp.empty or "Estado" not in df_bp.columns:
        return w
    cerr = df_bp[df_bp["Estado"].isin(["VERDE", "ROJO"])]
    if cerr.empty:
        return w
    for k, pat in [("goles", "Goles|Under|BTTS"), ("corners", "Corner"), ("doble", "1X|X2"), ("remates", "Remate|SOT"), ("tarjetas", "Tarjeta")]:
        sub = cerr[cerr["Seleccion"].str.contains(pat, case=False, na=False)]
        if len(sub) >= 2:
            acc = (sub["Estado"] == "VERDE").mean()
            w[k] = round(max(0.88, min(1.08, 0.90 + acc * 0.18)), 3)
    return w

def detectar_top_jugadores(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v):
    xi_l = xi_data.get("xi_l", [])
    xi_v = xi_data.get("xi_v", [])
    candidatos = []
    for eq, xi, lam, sf in [(local, xi_l, lam_l, sf_l), (visita, xi_v, lam_v, sf_v)]:
        if len(xi) >= 9:
            atacantes = xi[7:11]
            pesos_pos = [0.22, 0.28, 0.22, 0.35]
            for (num, nom), p_pos in zip(atacantes, pesos_pos):
                p_rem = min(89.0, round((sf * p_pos * 28.0) + 32.0, 1))
                p_gol = min(68.0, round((lam * p_pos * 48.0) + 12.0, 1))
                candidatos.append((p_rem, p_gol, f"#{num} {nom} ({eq})"))
    candidatos.sort(reverse=True)
    if candidatos:
        return candidatos[:2]
    top_eq = local if (lam_l + sf_l*0.2) >= (lam_v + sf_v*0.2) else visita
    lam_top = max(lam_l, lam_v)
    sf_top = max(sf_l, sf_v)
    p_r = min(86.0, round(sf_top * 9.5 + 34.0, 1))
    p_g = min(62.0, round(lam_top * 24.0 + 14.0, 1))
    return [(p_r, p_g, f"Delantero Centro / #9 ({top_eq}) — Confirmar XI 1h antes")]

def dibujar_cancha_svg(local, visita, xi_l, xi_v, arbitro, col_l, col_v):
    pos_l = [(75,180),(155,60),(155,140),(155,220),(155,300),(235,110),(235,250),(315,70),(315,180),(315,290),(375,180)]
    pos_v = [(725,180),(645,60),(645,140),(645,220),(645,300),(565,110),(565,250),(485,70),(485,180),(485,290),(425,180)]
    svg = [
        '<svg viewBox="0 0 800 360" style="width:100%; border-radius:12px; border:1px solid #00F0FF; background:#14532D;">',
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
        rf = sub["AS"].dropna().tolist() if "AS" in sub else []
        rc = sub["HS"].dropna().tolist() if "HS" in sub else []
        sf = sub["AST"].dropna().tolist() if "AST" in sub else []
        sc = sub["HST"].dropna().tolist() if "HST" in sub else []
        cf = sub["AC"].dropna().tolist() if "AC" in sub else []
        cc = sub["HC"].dropna().tolist() if "HC" in sub else []
        tf = sub["AY"].dropna().tolist() if "AY" in sub else []
    goles_tot = [a + b for a, b in zip(gf, gc)]
    btts_hist = [1 if (a > 0 and b > 0) else 0 for a, b in zip(gf, gc)]
    cor_tot = [a + b for a, b in zip(cf, cc)]
    rem_tot = [a + b for a, b in zip(rf, rc)]
    sot_tot = [a + b for a, b in zip(sf, sc)]
    tar_tot = [x + p["t"] * 0.5 for x in tf] if tf else []
    pts = [3 if a > b else (1 if a == b else 0) for a, b in zip(gf, gc)]
    no_pierde = [1 if a >= b else 0 for a, b in zip(gf, gc)]
    return {
        "gf": gf, "gc": gc, "rf": rf, "rc": rc, "sf": sf, "sc": sc,
        "cf": cf, "cc": cc, "tf": tf, "goles_tot": goles_tot,
        "btts_hist": btts_hist, "cor_tot": cor_tot, "rem_tot": rem_tot,
        "sot_tot": sot_tot, "tar_tot": tar_tot, "pts": pts, "no_pierde": no_pierde
    }
LOGO_LEVIATAN_SVG = """
<svg viewBox="0 0 120 120" width="68" height="68" style="flex-shrink:0;">
  <polygon points="60,6 112,24 102,88 60,114 18,88 8,24" fill="#0A1931" stroke="#00F0FF" stroke-width="3.5"/>
  <polygon points="60,14 102,29 94,82 60,104 26,82 18,29" fill="#102A54" stroke="#38BDF8" stroke-width="1.5"/>
  <polygon points="24,48 12,38 16,60 28,66" fill="#64748B" stroke="#00F0FF" stroke-width="1.5"/>
  <circle cx="19" cy="51" r="2" fill="#00F0FF"/>
  <polygon points="96,48 108,38 104,60 92,66" fill="#64748B" stroke="#00F0FF" stroke-width="1.5"/>
  <circle cx="101" cy="51" r="2" fill="#00F0FF"/>
  <polygon points="60,22 44,14 42,38 34,54 46,74 60,84 74,74 86,54 78,38 76,14" fill="#94A3B8" stroke="#0F172A" stroke-width="2"/>
  <polygon points="60,28 47,42 52,66 60,74 68,66 73,42" fill="#E2E8F0"/>
  <polygon points="48,46 55,49 50,53" fill="#00F0FF"/>
  <polygon points="72,46 65,49 70,53" fill="#00F0FF"/>
  <polygon points="56,63 64,63 60,69" fill="#0F172A"/>
  <rect x="22" y="80" width="76" height="18" rx="6" fill="#060D1F" stroke="#00F0FF" stroke-width="2"/>
  <text x="60" y="93" text-anchor="middle" fill="#FFFFFF" font-size="11" font-weight="900" letter-spacing="1">LEVIATAN</text>
</svg>
"""

def analizar_partido(local, visita, sl, sv, perf, n_eq, df_bp, xi_data, es_interliga=False):
    p = PERFILES[perf]
    w = calcular_pesos_ia(df_bp)
    gf_l, _, nl = time_decay_anti_inflacion(sl["gf"], p["g"]*0.55)
    gc_l, _, _ = time_decay_anti_inflacion(sl["gc"], p["g"]*0.45)
    gf_v, _, nv = time_decay_anti_inflacion(sv["gf"], p["g"]*0.45)
    gc_v, _, _ = time_decay_anti_inflacion(sv["gc"], p["g"]*0.55)

    lam_l = calibrar((gf_l * 0.58 + gc_v * 0.42), p["g"]*0.55)
    lam_v = calibrar((gf_v * 0.58 + gc_l * 0.42), p["g"]*0.45)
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

    gk_l = max(0.50, min(0.90, 1.0 - (gc_l / max(1.0, sc_l))))
    gk_v = max(0.50, min(0.90, 1.0 - (gc_v / max(1.0, sc_v))))
    conv_l = gf_l / max(1.0, sf_l)
    conv_v = gf_v / max(1.0, sf_v)
    ipa_l = round(lam_l * 1.4 + sf_l * 0.35, 2)
    ipa_v = round(lam_v * 1.4 + sf_v * 0.35, 2)

    pts_l = np.mean(sl["pts"]) if sl["pts"] else 1.5
    pts_v = np.mean(sv["pts"]) if sv["pts"] else 1.2
    brecha = round((pts_l - pts_v) * 18 + (ipa_l - ipa_v) * 6, 1)

    if sot_tot >= 8.0 and poi["po15"] >= 74 and (conv_l >= 0.27 or conv_v >= 0.27):
        regimen = "🔥 ABIERTO (Goles / Remates)"
    elif (gc_l <= 1.15 or gc_v <= 1.15) and (lam_l + lam_v) <= 2.35:
        regimen = "🔒 CERRADO (Bloque Defensivo / Under 3.5)"
    elif abs(brecha) >= 16:
        regimen = "⚡ DESIGUAL (Superioridad Real)"
    else:
        regimen = "⚖️ MIXTO (Volumen / Corners)"

    um_c = max(5.5, round(cor_tot * 0.78 * 2) / 2)
    um_r = max(14.5, round(rem_tot * 0.80 * 2) / 2)
    um_s = max(4.5, round(sot_tot * 0.76 * 2) / 2)
    um_t = max(2.5, round(tar_tot * 0.72 * 2) / 2)

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c)

    def rep(arr, um):
        return (sum(1 for x in arr if x > um) / len(arr) * 100.0) if arr else 75.0

    rl_o15, rv_o15 = rep(sl["goles_tot"], 1.5), rep(sv["goles_tot"], 1.5)
    rl_o05, rv_o05 = rep(sl["goles_tot"], 0.5), rep(sv["goles_tot"], 0.5)
    rl_u35 = (sum(1 for x in sl["goles_tot"] if x < 3.5) / len(sl["goles_tot"]) * 100.0) if sl["goles_tot"] else 82.0
    rv_u35 = (sum(1 for x in sv["goles_tot"] if x < 3.5) / len(sv["goles_tot"]) * 100.0) if sv["goles_tot"] else 82.0
    rl_btts = (np.mean(sl["btts_hist"]) * 100.0) if sl["btts_hist"] else 58.0
    rv_btts = (np.mean(sv["btts_hist"]) * 100.0) if sv["btts_hist"] else 58.0
    rl_btts_no = 100.0 - rl_btts
    rv_btts_no = 100.0 - rv_btts
    rl_c, rv_c = rep(sl["cor_tot"], um_c), rep(sv["cor_tot"], um_c)
    rl_r, rv_r = rep(sl["rem_tot"], um_r), rep(sv["rem_tot"], um_r)
    rl_s, rv_s = rep(sl["sot_tot"], um_s), rep(sv["sot_tot"], um_s)
    rl_t, rv_t = rep(sl["tar_tot"], um_t), rep(sv["tar_tot"], um_t)
    rl_1x = (np.mean(sl["no_pierde"]) * 100.0) if sl["no_pierde"] else 75.0
    rv_x2 = (np.mean(sv["no_pierde"]) * 100.0) if sv["no_pierde"] else 72.0

    p_o15 = min(96.0, round((poi["po15"] * 0.45 + mc["mc_o15"] * 0.30 + (rl_o15 + rv_o15) * 0.125) * w["goles"], 1))
    p_o05 = min(98.0, round((poi["po05"] * 0.65 + (rl_o05 + rv_o05) * 0.175) * w["goles"], 1))
    p_u35 = min(95.0, round(((100.0 - max(0, (lam_l + lam_v - 1.8) * 14)) * 0.55 + (rl_u35 + rv_u35) * 0.225) * w["goles"], 1))
    p_btts_si = min(94.0, round((poi["btts_si"] * 0.45 + mc["mc_btts_si"] * 0.30 + (rl_btts + rv_btts) * 0.125) * w["goles"], 1))
    p_btts_no = min(95.0, round((poi["btts_no"] * 0.45 + mc["mc_btts_no"] * 0.30 + (rl_btts_no + rv_btts_no) * 0.125) * w["goles"], 1))
    p_cor = min(96.0, round((mc["mc_cor"] * 0.50 + (rl_c + rv_c) * 0.25) * w["corners"], 1))
    p_rem = min(97.0, round(((rl_r + rv_r) * 0.50) * w["remates"], 1))
    p_sot = min(96.0, round(((rl_s + rv_s) * 0.50) * w["remates"], 1))
    p_tar = min(94.0, round(((rl_t + rv_t) * 0.50) * w["tarjetas"], 1))
    p_1x = min(95.0, round((poi["p1x"] * 0.50 + mc["mc_1x"] * 0.30 + rl_1x * 0.20) * w["doble"], 1))
    p_x2 = min(94.0, round((poi["px2"] * 0.50 + mc["mc_x2"] * 0.30 + rv_x2 * 0.20) * w["doble"], 1))
    ambas_permeables = (gc_l >= 1.20) and (gc_v >= 1.20)
    punteria_ok = (conv_l >= 0.27 or conv_v >= 0.27)
    bloque_defensivo = ((gc_l <= 1.15 and gk_l >= 0.72) or (gc_v <= 1.15 and gk_v >= 0.72)) and ((lam_l + lam_v) <= 2.35)

    tarjetas = []
    if ambas_permeables and punteria_ok and sot_tot >= 8.0 and p_o15 >= 78.0 and rl_o15 >= 78.0 and rv_o15 >= 78.0:
        tarjetas.append(("1. GOLES", "OVER 1.5 GOLES", p_o15, f"Def. permeables ({gc_l:.1f}/{gc_v:.1f}) · Ind: {rl_o15:.0f}%/{rv_o15:.0f}%", "APROBADA", "Stake 3%"))
    elif bloque_defensivo and p_u35 >= 78.0 and rl_u35 >= 73.0 and rv_u35 >= 73.0:
        tarjetas.append(("1. GOLES", "UNDER 3.5 GOLES", p_u35, f"Bloque defensivo (GC {gc_l:.1f}/{gc_v:.1f} · GK {gk_l*100:.0f}%/{gk_v*100:.0f}%)", "APROBADA", "Stake 3%"))
    elif poi["p00"] < 11.0 and punteria_ok and p_o05 >= 88.0:
        tarjetas.append(("1. GOLES", "OVER 0.5 GOLES (Colchon)", p_o05, f"Riesgo 0-0: {poi['p00']:.1f}% · O1.5 bloqueado anti 1-0", "RESPONSABILIDAD", "Stake 1.5%"))
    else:
        tarjetas.append(("1. GOLES", "NO TOCAR GOLES (Alerta 0-0/1-0)", max(p_o15, p_u35), f"Riesgo 0-0: {poi['p00']:.1f}% · Punteria ({conv_l*100:.0f}%/{conv_v*100:.0f}%)", "BLOQUEADA", "Stake 0%"))

    st_c = "APROBADA" if (p_cor >= 78.0 and rl_c >= 73.0 and rv_c >= 73.0) else ("RESPONSABILIDAD" if p_cor >= 73.0 else "BLOQUEADA")
    tarjetas.append(("2. CORNERS TOTALES", f"OVER {um_c}", p_cor, f"Proy: {cor_tot:.1f} · Ind: {rl_c:.0f}%/{rv_c:.0f}%", st_c, "Stake 3%" if st_c=="APROBADA" else ("Stake 1.5%" if st_c=="RESPONSABILIDAD" else "Stake 0%")))

    if brecha >= 0:
        ok_1x = (not es_interliga) and (p_1x >= 80.0) and (brecha >= 16.0) and (ipa_l > ipa_v + 0.7) and (gc_l <= 1.25) and (rl_1x >= 73.0)
        st_d = "APROBADA" if ok_1x else ("RESPONSABILIDAD" if (not es_interliga and p_1x >= 75.0 and brecha >= 12.0 and gc_l <= 1.35) else "BLOQUEADA")
        mot_d = f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Brecha:{brecha:+.0f}" + (" · Trampa/Interliga Bloq." if not ok_1x else "")
        tarjetas.append(("3. DOBLE OPORTUNIDAD", f"1X {local}", p_1x, mot_d, st_d, "Stake 3%" if st_d=="APROBADA" else ("Stake 1.5%" if st_d=="RESPONSABILIDAD" else "Stake 0%")))
    else:
        ok_x2 = (not es_interliga) and (p_x2 >= 80.0) and (brecha <= -16.0) and (ipa_v > ipa_l + 0.6) and (gc_v <= 1.25) and (rv_x2 >= 73.0)
        st_d = "APROBADA" if ok_x2 else ("RESPONSABILIDAD" if (not es_interliga and p_x2 >= 75.0 and brecha <= -12.0 and gc_v <= 1.35) else "BLOQUEADA")
        mot_d = f"1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}% · Brecha:{brecha:+.0f}" + (" · Visita Oculta +EV" if ok_x2 else " · Trampa/Interliga Bloq.")
        tarjetas.append(("3. DOBLE OPORTUNIDAD", f"X2 {visita}", p_x2, mot_d, st_d, "Stake 3%" if st_d=="APROBADA" else ("Stake 1.5%" if st_d=="RESPONSABILIDAD" else "Stake 0%")))

    st_r = "APROBADA" if (p_rem >= 78.0 and rl_r >= 73.0 and rv_r >= 73.0) else ("RESPONSABILIDAD" if p_rem >= 73.0 else "BLOQUEADA")
    tarjetas.append(("4. REMATES TOTALES", f"OVER {um_r} REMATES", p_rem, f"Proy: {rem_tot:.1f} · Ind: {rl_r:.0f}%/{rv_r:.0f}%", st_r, "Stake 2%" if st_r=="APROBADA" else ("Stake 1%" if st_r=="RESPONSABILIDAD" else "Stake 0%")))

    st_s = "APROBADA" if (p_sot >= 78.0 and rl_s >= 73.0 and rv_s >= 73.0) else ("RESPONSABILIDAD" if p_sot >= 73.0 else "BLOQUEADA")
    tarjetas.append(("5. TIROS AL ARCO (SOT)", f"OVER {um_s} SOT", p_sot, f"Proy: {sot_tot:.1f} · Ind: {rl_s:.0f}%/{rv_s:.0f}%", st_s, "Stake 2%" if st_s=="APROBADA" else ("Stake 1%" if st_s=="RESPONSABILIDAD" else "Stake 0%")))

    st_t = "RESPONSABILIDAD" if (p_tar >= 74.0 and rl_t >= 70.0 and rv_t >= 70.0) else "BLOQUEADA"
    tarjetas.append(("6. TARJETAS TOTALES", f"OVER {um_t} TARJETAS", p_tar, f"Proy: {tar_tot:.1f} · Arb: {xi_data.get('arbitro','Pendiente')}", st_t, "Stake 1%" if st_t=="RESPONSABILIDAD" else "Stake 0%"))

    btts_5_filtros = (lam_l >= 1.15) and (lam_v >= 1.15) and (gc_l >= 1.15) and (gc_v >= 1.15) and (sf_l >= 3.5) and (sf_v >= 3.5) and (gk_l <= 0.76) and (gk_v <= 0.76) and (rl_btts >= 65.0) and (rv_btts >= 65.0)
    btts_no_ok = ((lam_l <= 0.85 or conv_l < 0.25) and (gc_v <= 1.05 and gk_v >= 0.74)) or ((lam_v <= 0.85 or conv_v < 0.25) and (gc_l <= 1.05 and gk_l >= 0.74))
    if btts_5_filtros and p_btts_si >= 78.0:
        tarjetas.append(("8. AMBOS MARCAN (BTTS)", "BTTS — SI", p_btts_si, f"5/5 Filtros OK · xG:{lam_l:.1f}/{lam_v:.1f} · SOT:{sf_l:.1f}/{sf_v:.1f} · Hist:{rl_btts:.0f}%/{rv_btts:.0f}%", "APROBADA", "Stake 3%"))
    elif btts_5_filtros and p_btts_si >= 73.0:
        tarjetas.append(("8. AMBOS MARCAN (BTTS)", "BTTS — SI", p_btts_si, f"5/5 Filtros OK · xG:{lam_l:.1f}/{lam_v:.1f} · Hist:{rl_btts:.0f}%/{rv_btts:.0f}%", "RESPONSABILIDAD", "Stake 1.5%"))
    elif btts_no_ok and p_btts_no >= 78.0 and rl_btts_no >= 73.0 and rv_btts_no >= 73.0:
        tarjetas.append(("8. AMBOS MARCAN (BTTS)", "BTTS — NO", p_btts_no, f"Bloque/Asimetria · xG:{lam_l:.1f}/{lam_v:.1f} · Hist NO:{rl_btts_no:.0f}%/{rv_btts_no:.0f}%", "APROBADA", "Stake 3%"))
    elif btts_no_ok and p_btts_no >= 73.0:
        tarjetas.append(("8. AMBOS MARCAN (BTTS)", "BTTS — NO", p_btts_no, f"Bloque/Asimetria · xG:{lam_l:.1f}/{lam_v:.1f} · Hist NO:{rl_btts_no:.0f}%/{rv_btts_no:.0f}%", "RESPONSABILIDAD", "Stake 1.5%"))
    else:
        tarjetas.append(("8. AMBOS MARCAN (BTTS)", "NO TOCAR BTTS", max(p_btts_si, p_btts_no), f"SI:{p_btts_si:.0f}% / NO:{p_btts_no:.0f}% · Sin confirmacion 5/5", "BLOQUEADA", "Stake 0%"))

    top_jug = detectar_top_jugadores(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v)
    return {"regimen": regimen, "gc_l": gc_l, "gc_v": gc_v, "gk_l": gk_l, "gk_v": gk_v, "ipa_l": ipa_l, "ipa_v": ipa_v, "muestra": f"{nl}/{nv}j", "tarjetas": tarjetas, "top_jug": top_jug}

c_t1, c_t2 = st.columns([4, 1])
with c_t1:
    st.markdown(f'<div class="hdr-box" style="display:flex;align-items:center;gap:12px;">{LOGO_LEVIATAN_SVG}<div><b style="font-size:19px;color:#00F0FF;">LEVIATAN TLP 2027</b><br><span class="sub-txt">Wolf Pack v3 · Prioridad Liga · BTTS 5-Filtros</span></div></div>', unsafe_allow_html=True)
with c_t2:
    if st.button("🔄 Sync"):
        st.cache_data.clear()
        st.rerun()

db_ligas = cargar_todas_las_ligas()
tabs = st.tabs(["🔍 Buscador IA", "🌐 Manual", "🗂️ Base & IA"])

with tabs[0]:
    opciones_liga = ["Todas / Auto (Prioridad Top)"] + [f"{nom} [{cod}]" for nom, (cod, _) in LIGAS_COD.items()]
    sel_liga = st.selectbox("Competicion (Prioridad de busqueda)", opciones_liga)
    cod_filtro = None if sel_liga.startswith("Todas") else sel_liga.split("[")[-1].replace("]", "")

    c1, c2 = st.columns(2)
    txt_l = c1.text_input("Local", value="Arsenal")
    txt_v = c2.text_input("Visita", value="Aston Villa")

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

    if st.button("🚀 ESCANEAR Y AUTO-ENTRENAR", use_container_width=True):
        if not res_l or not res_v:
            st.markdown('<div class="card-bloqueada"><b>⚠️ Equipo no encontrado en esa competicion. Proba cambiar "Competicion" o usa la pestaña 🌐 Manual.</b></div>', unsafe_allow_html=True)
        else:
            eq_l, cod_l, nom_l, perf_l, df_l = res_l
            eq_v, cod_v, nom_v, perf_v, df_v = res_v
            interliga = (cod_l != cod_v)
            xi_info = buscar_xi_arbitro_espn(cod_l, eq_l, eq_v)
            sl = extraer_series_equipo(df_l, eq_l, True, perf_l)
            sv = extraer_series_equipo(df_v, eq_v, False, perf_v)
            out = analizar_partido(eq_l, eq_v, sl, sv, perf_l, 8, st.session_state.base_propia, xi_info, interliga)
            st.session_state.ultimo_scan = {"local": eq_l, "visita": eq_v, "liga": f"{cod_l}/{cod_v}" if interliga else cod_l, "nom_liga": f"{nom_l} vs {nom_v}" if interliga else nom_l, "out": out, "xi": xi_info}

    if "ultimo_scan" in st.session_state:
        sc = st.session_state.ultimo_scan
        out = sc["out"]
        xi = sc["xi"]
        col_l = obtener_colores_camiseta(sc["local"], True)
        col_v = obtener_colores_camiseta(sc["visita"], False)
        st.markdown(dibujar_cancha_svg(sc["local"], sc["visita"], xi["xi_l"], xi["xi_v"], xi["arbitro"], col_l, col_v), unsafe_allow_html=True)
        st.markdown(f'<div class="reg-banner"><b>Liga:</b> {sc["nom_liga"]}<br><b>Regimen:</b> {out["regimen"]} · <b>Muestra:</b> {out["muestra"]}<br><b>Defensa GC:</b> {out["gc_l"]:.1f} vs {out["gc_v"]:.1f} · <b>GK:</b> {out["gk_l"]*100:.0f}% vs {out["gk_v"]*100:.0f}% · <b>IPA:</b> {out["ipa_l"]} vs {out["ipa_v"]}</div>', unsafe_allow_html=True)
        jug_html = "<br>".join([f"• <b>{nom}</b> — Remate al Arco: <b>{pr:.0f}%</b> · Gol: <b>{pg:.0f}%</b>" for pr, pg, nom in out["top_jug"]])
        st.markdown(f'<div class="card-player"><div style="display:flex;justify-content:space-between;"><b>7. JUGADORES A REMATAR / GOL</b><span class="badge-b">🎯 TOP RADAR</span></div><div class="sub-txt" style="margin-top:6px;">{jug_html}</div></div>', unsafe_allow_html=True)
        aprobadas = []
        for tit, sel, prob, det, est, stk in out["tarjetas"]:
            cls = "card-aprobada" if est=="APROBADA" else ("card-resp" if est=="RESPONSABILIDAD" else "card-bloqueada")
            bdg = f'<span class="badge-g">🟢 {est} - {stk}</span>' if est=="APROBADA" else (f'<span class="badge-y">🟡 APOSTA BAJO TU RESPONSABILIDAD - {stk}</span>' if est=="RESPONSABILIDAD" else f'<span class="badge-r">🔴 {est}</span>')
            cj = round(100.0 / max(1.0, prob), 2)
            cv = round(cj * 1.04, 2)
            st.markdown(f'<div class="{cls}"><div style="display:flex;justify-content:space-between;"><b>{tit}</b>{bdg}</div><div class="big-num">{sel} ({prob:.0f}%)</div><div class="sub-txt">Cuota Justa: {cj} (Valor &gt;= {cv}) · {det}</div></div>', unsafe_allow_html=True)
            if est in ["APROBADA", "RESPONSABILIDAD"]:
                if st.checkbox(f"Apostada: {sel}", key=f"chk_{tit}"):
                    aprobadas.append(sel)
        if aprobadas and st.button("✅ APOSTADO — GUARDAR EN AUDITORIA", use_container_width=True):
            nueva = pd.DataFrame([{"Fecha": xi["fecha_partido"], "Liga": sc["liga"], "Partido": f"{sc['local']} vs {sc['visita']}", "Seleccion": " + ".join(aprobadas), "XI_Guardado": "Auto", "Marcador": "-", "Estado": "PENDIENTE"}])
            st.session_state.base_propia = pd.concat([nueva, st.session_state.base_propia], ignore_index=True)
            st.markdown('<div class="card-aprobada"><b>✅ Guardado en Base & IA!</b></div>', unsafe_allow_html=True)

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
        sl_m = {"gf":[gfl]*6,"gc":[gcl]*6,"rf":[12]*6,"rc":[10]*6,"sf":[4.5]*6,"sc":[3.8]*6,"cf":[5]*6,"cc":[4]*6,"tf":[2]*6,"goles_tot":[gfl+gcl]*6,"btts_hist":[1 if (gfl>=1 and gcl>=1) else 0]*6,"cor_tot":[corl]*6,"rem_tot":[22]*6,"sot_tot":[8]*6,"tar_tot":[4]*6,"pts":[2]*6,"no_pierde":[1]*6}
        sv_m = {"gf":[gfv]*6,"gc":[gcv]*6,"rf":[11]*6,"rc":[11]*6,"sf":[4.0]*6,"sc":[4.2]*6,"cf":[4]*6,"cc":[5]*6,"tf":[2]*6,"goles_tot":[gfv+gcv]*6,"btts_hist":[1 if (gfv>=1 and gcv>=1) else 0]*6,"cor_tot":[corv]*6,"rem_tot":[22]*6,"sot_tot":[8]*6,"tar_tot":[4]*6,"pts":[1]*6,"no_pierde":[1]*6}
        out_m = analizar_partido(m_l, m_v, sl_m, sv_m, m_p, 6, st.session_state.base_propia, {"arbitro":"Manual","xi_l":[],"xi_v":[],"fecha_partido":datetime.datetime.now().strftime("%Y-%m-%d")}, False)
        jug_m = "<br>".join([f"• <b>{nom}</b> — Remate al Arco: <b>{pr:.0f}%</b> · Gol: <b>{pg:.0f}%</b>" for pr, pg, nom in out_m["top_jug"]])
        st.markdown(f'<div class="card-player"><b>7. JUGADORES A REMATAR / GOL</b><div class="sub-txt" style="margin-top:6px;">{jug_m}</div></div>', unsafe_allow_html=True)
        for tit, sel, prob, det, est, stk in out_m["tarjetas"]:
            cls = "card-aprobada" if est=="APROBADA" else ("card-resp" if est=="RESPONSABILIDAD" else "card-bloqueada")
            st.markdown(f'<div class="{cls}"><b>{tit} — {est}</b><div class="big-num">{sel} ({prob:.0f}%)</div><div class="sub-txt">{det}</div></div>', unsafe_allow_html=True)

with tabs[2]:
    up = st.file_uploader("📤 Cargar CSV Historico", type=["csv"])
    if up is not None:
        try:
            df_up = pd.read_csv(up)
            if set(COLS_BP).issubset(df_up.columns):
                st.session_state.base_propia = df_up[COLS_BP].copy()
                st.markdown(f'<div class="card-aprobada"><b>✅ Cargadas {len(df_up)} filas correctamente.</b></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="card-resp"><b>⚠️ El CSV debe tener las 7 columnas oficiales de BASE_PROPIA.csv.</b></div>', unsafe_allow_html=True)
        except Exception as ex:
            st.markdown(f'<div class="card-bloqueada"><b>❌ Error leyendo CSV: {ex}</b></div>', unsafe_allow_html=True)
    if not st.session_state.base_propia.empty:
        ed = st.data_editor(st.session_state.base_propia, use_container_width=True, num_rows="dynamic")
        st.session_state.base_propia = ed
        cerr = ed[ed["Estado"].isin(["VERDE", "ROJO"])]
        if not cerr.empty:
            v_cnt = int((cerr["Estado"] == "VERDE").sum())
            st.markdown(f'<div class="reg-banner"><b>📊 Memoria activa:</b> {len(cerr)} cerradas · {v_cnt} Verdes ({v_cnt/len(cerr)*100:.1f}%)</div>', unsafe_allow_html=True)
        st.download_button("💾 Descargar BASE_PROPIA.csv", ed.to_csv(index=False).encode("utf-8"), "BASE_PROPIA.csv", "text/csv", use_container_width=True)
