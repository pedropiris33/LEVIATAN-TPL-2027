import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from motor import (
    LIGAS_COD, PERFILES, obtener_colores_camiseta,
    cargar_todas_las_ligas, cargar_csv_historico,
    buscar_xi_arbitro_espn, buscar_equipo_global,
    time_decay_anti_inflacion, calibrar,
    matriz_poisson_dc, simulacion_montecarlo
)

st.set_page_config(page_title="LEVIATAN TLP 2027", page_icon="🐺", layout="centered")

st.markdown("""
<style>
.stApp { background-color: #000000; font-family: 'Courier New', monospace; color: #e5e7eb; }
h1, h2, h3, p, label, .stMarkdown, button { font-family: 'Courier New', monospace !important; color: #e5e7eb !important; }
.match-banner { background: #0d1117; border: 1px solid #334155; border-radius: 10px; padding: 14px; text-align: center; margin-bottom: 14px; }
.card-ok { background-color: #050a07; border-radius: 6px; padding: 12px 16px; margin-bottom: 4px; border: 1px solid #00ff41; border-left: 6px solid #00ff41; }
.card-warn { background-color: #120d03; border-radius: 6px; padding: 12px 16px; margin-bottom: 4px; border: 1px solid #f59e0b; border-left: 6px solid #f59e0b; }
.card-no { background-color: #0c0406; border-radius: 6px; padding: 12px 16px; margin-bottom: 4px; border: 1px solid #7f1d1d; border-left: 6px solid #ff2a55; }
.card-prop { background-color: #080d16; border-radius: 6px; padding: 10px 14px; margin-bottom: 6px; border: 1px solid #38bdf8; border-left: 5px solid #38bdf8; }
.card-title { font-size: 11px; font-weight: 700; color: #9ca3af; text-transform: uppercase; }
.card-row { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }
.card-pick-ok { font-size: 18px; font-weight: 800; color: #00ff41; }
.card-pick-warn { font-size: 18px; font-weight: 800; color: #fbbf24; }
.card-pick-no { font-size: 18px; font-weight: 800; color: #ff2a55; }
.card-pct-ok { font-size: 19px; font-weight: 800; color: #00ff41; }
.card-pct-warn { font-size: 19px; font-weight: 800; color: #fbbf24; }
.card-pct-no { font-size: 19px; font-weight: 800; color: #ff2a55; }
.card-sub { font-size: 12px; color: #cbd5e1; margin-top: 4px; }
.card-ev { font-size: 11px; font-weight: 700; color: #00ff41; border: 1px dashed #00ff41; padding: 3px 8px; border-radius: 4px; margin-top: 6px; display: inline-block; }
.badge-ok { color: #00ff41; border: 1px solid #00ff41; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 800; }
.badge-warn { color: #fbbf24; border: 1px solid #fbbf24; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 800; }
.badge-no { color: #ff2a55; border: 1px solid #ff2a55; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 800; }
div[data-testid="stAlert"] { background-color: #0d1117 !important; border: 1px solid #00ff41 !important; color: #00ff41 !important; }
div[data-testid="stAlert"] p { color: #00ff41 !important; font-weight: 700 !important; }
button[kind="secondary"] { background-color: #0d1117 !important; border: 1px solid #00ff41 !important; color: #00ff41 !important; }
</style>
""", unsafe_allow_html=True)

if "base_propia" not in st.session_state:
    st.session_state.base_propia = pd.DataFrame([
        {"Fecha": "2026-12-24", "Liga": "Irak_Stars", "Partido": "Al Talaba vs Erbil", "Seleccion": "X2 Erbil", "XI_Guardado": "Manual", "Marcador": "0-1", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Emiratos_Pro", "Partido": "Al Sharjah vs Al Ain", "Seleccion": "Goles Over 1.5 + X2 Al Ain", "XI_Guardado": "Manual", "Marcador": "1-2", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Albania_Sup", "Partido": "KF Teuta Durres vs KF Egnatia", "Seleccion": "1X Teuta Durres", "XI_Guardado": "Manual", "Marcador": "3-0", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Tanzania_PL", "Partido": "Dodoma Jiji vs Young Africans", "Seleccion": "X2 Young Africans", "XI_Guardado": "Manual", "Marcador": "0-5", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Israel_Alef", "Partido": "FC Kfar Saba vs SC Dimona", "Seleccion": "X2 SC Dimona", "XI_Guardado": "Manual", "Marcador": "2-3", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Egipto_Premier", "Partido": "Ceramica Cleopatra vs Al-Ahly", "Seleccion": "X2 Al-Ahly + Goles Over 0.5", "XI_Guardado": "Manual", "Marcador": "2-2", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Egipto_Premier", "Partido": "Petrojet Suez vs Modern Sport", "Seleccion": "Goles Over 0.5", "XI_Guardado": "Manual", "Marcador": "0-1", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Copa_Turquia", "Partido": "Goztepe SK vs Corum Belediyespor", "Seleccion": "1X Goztepe + Under 3.5", "XI_Guardado": "Manual", "Marcador": "0-0", "Estado": "VERDE"},
        {"Fecha": "2026-12-24", "Liga": "Senegal_Copa", "Partido": "ASFA vs FC Dakar", "Seleccion": "Goles Over 1.5", "XI_Guardado": "Manual", "Marcador": "0-1", "Estado": "ROJO"},
    ])

SLUGS_MAP = {
    "E0": "eng.1", "E1": "eng.2", "E2": "eng.3", "SC0": "sco.1", "SC1": "sco.2",
    "SP1": "esp.1", "SP2": "esp.2", "I1": "ita.1", "I2": "ita.2", "D1": "ger.1",
    "F1": "fra.1", "P1": "por.1", "N1": "ned.1", "B1": "bel.1", "G1": "gre.1",
    "T1": "tur.1", "ARG": "arg.1", "BRA": "bra.1", "USA": "usa.1", "MEX": "mex.1"
}

@st.cache_data(ttl=1800)
def obtener_atacantes_espn(cod_liga, equipo_nombre, xg_eq, sot_eq):
    slug = SLUGS_MAP.get(cod_liga, "eng.1")
    base_e = "https://espn.com"
    eq_q = equipo_nombre.lower()[:5]
    jugs = []
    try:
        req = urllib.request.Request(f"{base_e}{slug}/teams", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp: tdata = json.loads(resp.read().decode("utf-8"))
        teams = tdata.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", [])
        tid = None
        for t in teams:
            tm = t.get("team", {})
            if eq_q in tm.get("displayName", "").lower() or eq_q in tm.get("shortDisplayName", "").lower():
                tid = tm.get("id"); break
        if tid:
            req2 = urllib.request.Request(f"{base_e}{slug}/teams/{tid}/roster", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req2, timeout=4) as resp2: rdata = json.loads(resp2.read().decode("utf-8"))
            for ath in rdata.get("athletes", []):
                pos = ath.get("position", {}).get("abbreviation", "")
                if pos in ["F", "FW", "ST", "CF", "LW", "RW", "M", "AM", "CAM"]:
                    nom = ath.get("displayName", ""); num = str(ath.get("jersey", "")); st_dict = {}
                    for cat in ath.get("statistics", {}).get("splits", {}).get("categories", []):
                        for s in cat.get("stats", []): st_dict[s.get("name", "")] = float(s.get("value", 0))
                    app = max(st_dict.get("appearances", 0), 1.0); sh = st_dict.get("totalShots", 0); sot = st_dict.get("shotsOnTarget", 0); gl = st_dict.get("totalGoals", 0)
                    if sh > 0 or sot > 0 or pos in ["F", "FW", "ST", "CF"]:
                        jugs.append({"num": num, "nom": nom, "pos": pos, "sh_p": sh / app, "sot_p": sot / app, "gl_p": gl / app, "apps": st_dict.get("appearances", 0)})
    except Exception: pass
    jugs = sorted(jugs, key=lambda x: (x["sot_p"] * 2.0 + x["sh_p"] + x["gl_p"] * 3.0), reverse=True)[:3]
    res_j = []
    pesos = [0.34, 0.24, 0.18]
    for i, j in enumerate(jugs):
        lam_sot = j["sot_p"] if j["apps"] >= 3 and j["sot_p"] > 0 else max(0.45, sot_eq * pesos[i])
        lam_rem = j["sh_p"] if j["apps"] >= 3 and j["sh_p"] > 0 else max(1.40, lam_sot * 2.4)
        lam_gl = j["gl_p"] if j["apps"] >= 3 and j["gl_p"] > 0 else max(0.18, xg_eq * pesos[i])
        res_j.append({"num": j["num"], "nom": j["nom"], "pos": j["pos"], "p_1sot": (1.0 - math.exp(-lam_sot)) * 100.0, "p_2sot": (1.0 - math.exp(-lam_sot) * (1.0 + lam_sot)) * 100.0, "p_2rem": (1.0 - math.exp(-lam_rem) * (1.0 + lam_rem)) * 100.0, "p_gol": (1.0 - math.exp(-lam_gl)) * 100.0})
    return res_j

def extraer_condicion(sub, es_local_fijo):
    gf, gc, rf, rc, sf, sc, cf, cc, tf, tc, ff, pts = [], [], [], [], [], [], [], [], [], [], [], []
    for _, r in sub.iterrows():
        g_f = float(r["FTHG"] if es_local_fijo else r["FTAG"]); g_c = float(r["FTAG"] if es_local_fijo else r["FTHG"])
        gf.append(g_f); gc.append(g_c); pts.append(3.0 if g_f > g_c else (1.0 if g_f == g_c else 0.0))
        if "HS" in r and pd.notna(r["HS"]): rf.append(float(r["HS"] if es_local_fijo else r["AS"])); rc.append(float(r["AS"] if es_local_fijo else r["HS"]))
        if "HST" in r and pd.notna(r["HST"]): sf.append(float(r["HST"] if es_local_fijo else r["AST"])); sc.append(float(r["AST"] if es_local_fijo else r["HST"]))
        if "HC" in r and pd.notna(r["HC"]): cf.append(float(r["HC"] if es_local_fijo else r["AC"])); cc.append(float(r["AC"] if es_local_fijo else r["HC"]))
        if "HY" in r and pd.notna(r["HY"]): tf.append(float(r["HY"] if es_local_fijo else r["AY"])); tc.append(float(r["AY"] if es_local_fijo else r["HY"]))
        if "HF" in r and pd.notna(r["HF"]): ff.append(float(r["HF"] if es_local_fijo else r["AF"]))
    return {"gf": gf, "gc": gc, "rf": rf, "rc": rc, "sf": sf, "sc": sc, "cf": cf, "cc": cc, "tf": tf, "tc": tc, "ff": ff, "pts": pts}

def evaluar_bidireccional(serie_l, serie_v, proy_tot, div_over, mult_under, umb_bajo, bonus=0.0, solo_over=False):
    if not serie_l or not serie_v or proy_tot <= 0:
        return "NO", "OVER 0.5", 0.5, 0.0, 0.0, 0.0
    if (proy_tot <= umb_bajo) and not solo_over:
        um = math.ceil(proy_tot * mult_under) - 0.5
        rl = float(np.mean([1 if x < um else 0 for x in serie_l])) * 100.0
        rv = float(np.mean([1 if x < um else 0 for x in serie_v])) * 100.0
        rep = (rl + rv) / 2.0
        st_res = "OK" if (rl >= 75.0 and rv >= 75.0 and rep >= (80.0 + bonus)) else ("WARN" if (rl >= 70.0 and rv >= 70.0 and rep >= (75.0 + bonus)) else "NO")
        return st_res, f"UNDER {um}", um, rep, rl, rv
    um = max(0.5, math.floor(proy_tot / div_over) + 0.5)
    rl = float(np.mean([1 if x > um else 0 for x in serie_l])) * 100.0
    rv = float(np.mean([1 if x > um else 0 for x in serie_v])) * 100.0
    rep = (rl + rv) / 2.0
    st_res = "OK" if (rl >= 75.0 and rv >= 75.0 and rep >= (80.0 + bonus)) else ("WARN" if (rl >= 70.0 and rv >= 70.0 and rep >= (75.0 + bonus)) else "NO")
    return st_res, f"OVER {um}", um, rep, rl, rv
def analizar_cruce_general(df_l, df_v, local, visita, perf_l, perf_v, contexto="Liga Normal", bajas_fav=0, alineacion="XI Titular", arbitro="Normal", ajustes=None):
    if ajustes is None:
        ajustes = {"Goles": 0.0, "Corners": 0.0, "1X2": 0.0, "Remates": 0.0, "SOT": 0.0, "Tarjetas": 0.0}
    pl, pv = PERFILES[perf_l], PERFILES[perf_v]
    p_avg = {k: (pl[k] + pv[k]) / 2.0 for k in pl}
    sub_l = df_l[df_l["HomeTeam"] == local].tail(8)
    sub_v = df_v[df_v["AwayTeam"] == visita].tail(8)
    if len(sub_l) < 4: sub_l = df_l[(df_l["HomeTeam"] == local) | (df_l["AwayTeam"] == local)].tail(8)
    if len(sub_v) < 4: sub_v = df_v[(df_v["HomeTeam"] == visita) | (df_v["AwayTeam"] == visita)].tail(8)
    dl, dv = extraer_condicion(sub_l, True), extraer_condicion(sub_v, False)

    gf_l, _, _ = time_decay_anti_inflacion(dl["gf"], pl["g"], 3); gc_l, _, _ = time_decay_anti_inflacion(dl["gc"], pl["g"], 3)
    gf_v, _, _ = time_decay_anti_inflacion(dv["gf"], pv["g"], 3); gc_v, _, _ = time_decay_anti_inflacion(dv["gc"], pv["g"], 3)
    lam_l = (calibrar(gf_l, pl["g"]) * calibrar(gc_v, pv["g"])) / p_avg["g"]
    lam_v = (calibrar(gf_v, pv["g"]) * calibrar(gc_l, pl["g"])) / p_avg["g"]
    if "Final" in contexto: lam_l *= 0.80; lam_v *= 0.80
    if "Rotacion" in alineacion: lam_l *= 0.88; lam_v *= 0.88
    elif "Bajas" in alineacion: lam_l *= 1.12; lam_v *= 1.12
    mp = matriz_poisson_dc(lam_l, lam_v, -0.10)
    mp["p00"] = mp.get("p00", math.exp(-(lam_l + lam_v)) * 100.0); mp["po05"] = mp.get("po05", 100.0 - mp["p00"])

    ff_l, _, _ = time_decay_anti_inflacion(dl["ff"], pl["f"]); ff_v, _, _ = time_decay_anti_inflacion(dv["ff"], pv["f"])
    f_pace = (0.90 if (calibrar(ff_l, pl["f"]) + calibrar(ff_v, pv["f"])) > 27.0 else 1.0) * (1.05 if "Permisivo" in arbitro else 1.0)
    rf_l, _, _ = time_decay_anti_inflacion(dl["rf"], pl["r"]); rc_l, _, _ = time_decay_anti_inflacion(dl["rc"], pl["r"])
    rf_v, _, _ = time_decay_anti_inflacion(dv["rf"], pv["r"]); rc_v, _, _ = time_decay_anti_inflacion(dv["rc"], pv["r"])
    rem_tot = (((calibrar(rf_l, pl["r"]) * calibrar(rc_v, pv["r"])) / p_avg["r"]) + ((calibrar(rf_v, pv["r"]) * calibrar(rc_l, pl["r"])) / p_avg["r"])) * f_pace
    sf_l, _, _ = time_decay_anti_inflacion(dl["sf"], pl["sot"]); sc_l, _, _ = time_decay_anti_inflacion(dl["sc"], pl["sot"])
    sf_v, _, _ = time_decay_anti_inflacion(dv["sf"], pv["sot"]); sc_v, _, _ = time_decay_anti_inflacion(dv["sc"], pv["sot"])
    sot_l = (calibrar(sf_l, pl["sot"]) * calibrar(sc_v, pv["sot"])) / p_avg["sot"]; sot_v = (calibrar(sf_v, pv["sot"]) * calibrar(sc_l, pl["sot"])) / p_avg["sot"]
    sot_tot = (sot_l + sot_v) * f_pace

    gk_l = max(0.45, min(0.92, 1.0 - (gc_l / max(sc_l, 1.5))))
    gk_v = max(0.45, min(0.92, 1.0 - (gc_v / max(sc_v, 1.5))))
    def_solida = (gc_l <= 1.25) and (gc_v <= 1.25) and (sc_l <= 4.6) and (sc_v <= 4.6) and (gk_l >= 0.70) and (gk_v >= 0.70)
    def_rota = (gc_l >= 1.35) or (gc_v >= 1.35) or (gk_l < 0.68) or (gk_v < 0.68)

    cf_l, std_cl, _ = time_decay_anti_inflacion(dl["cf"], pl["c"]); cc_l, _, _ = time_decay_anti_inflacion(dl["cc"], pl["c"])
    cf_v, std_cv, _ = time_decay_anti_inflacion(dv["cf"], pv["c"]); cc_v, _, _ = time_decay_anti_inflacion(dv["cc"], pv["c"])
    vol_cor = (std_cl + std_cv) / 2.0
    cor_tot = (((cf_l + cc_v + cf_v + cc_l) / 2.0) if "Asedio" in contexto else (((calibrar(cf_l, pl["c"]) * calibrar(cc_v, pv["c"])) / p_avg["c"]) + ((calibrar(cf_v, pv["c"]) * calibrar(cc_l, pl["c"])) / p_avg["c"]))) * f_pace
    tf_l, _, _ = time_decay_anti_inflacion(dl["tf"], pl["t"]); tf_v, _, _ = time_decay_anti_inflacion(dv["tf"], pv["t"])
    tar_tot = (calibrar(tf_l, pl["t"]) + calibrar(tf_v, pv["t"])) * (1.25 if "Tarjetero" in arbitro else 1.0)

    ipa_l = (sot_l + (cf_l * 0.25) + ((sot_l / max(rf_l, 1.0)) * 2.0) + sc_v) / 2.0
    ipa_v = (sot_v + (cf_v * 0.25) + ((sot_v / max(rf_v, 1.0)) * 2.0) + sc_l) / 2.0
    ica_l = ((sot_l / max(rf_l, 1.0)) * 50.0) + ((lam_l / max(sot_l, 0.5)) * 50.0)
    ica_v = ((sot_v / max(rf_v, 1.0)) * 50.0) + ((lam_v / max(sot_v, 0.5)) * 50.0)
    pts_l = float(np.mean(dl["pts"])) if dl["pts"] else 1.5; pts_v = float(np.mean(dv["pts"])) if dv["pts"] else 1.5
    tend_l = (float(np.mean(dl["pts"][-3:])) * 2.0 + pts_l) / 3.0 if len(dl["pts"]) >= 3 else pts_l
    tend_v = (float(np.mean(dv["pts"][-3:])) * 2.0 + pts_v) / 3.0 if len(dv["pts"]) >= 3 else pts_v
    ifr_l = min(100.0, max(0.0, (pts_l / 3.0 * 35.0) + (tend_l / 3.0 * 30.0) + 10.0 + (min(ipa_l, 10.0) / 10.0 * 15.0)))
    ifr_v = min(100.0, max(0.0, (pts_v / 3.0 * 35.0) + (tend_v / 3.0 * 30.0) + 10.0 + (min(ipa_v, 10.0) / 10.0 * 15.0)))
    if bajas_fav >= 5:
        if ifr_l >= ifr_v: ifr_l = max(0.0, ifr_l - 15.0)
        else: ifr_v = max(0.0, ifr_v - 15.0)

    brecha = ifr_l - ifr_v
    if abs(brecha) >= 16.0: regimen = "⚡ DESIGUAL"
    elif (ipa_l >= 5.1) and (ipa_v >= 5.1) and ((lam_l + lam_v) >= 2.45): regimen = "🔥 ABIERTO"
    elif def_solida and (ipa_l < 4.6) and (ipa_v < 4.6) and (sot_tot < 7.2): regimen = "🔒 CERRADO"
    else: regimen = "⚖️ MIXTO"

    g_l = [a + b for a, b in zip(dl["gf"], dl["gc"])]; g_v = [a + b for a, b in zip(dv["gf"], dv["gc"])]
    rep_gl = float(np.mean([1 if x > 1.5 else 0 for x in g_l])) * 100.0 if g_l else 0.0
    rep_gv = float(np.mean([1 if x > 1.5 else 0 for x in g_v])) * 100.0 if g_v else 0.0
    rep_g = (rep_gl + rep_gv) / 2.0
    rep_u35_l = float(np.mean([1 if x <= 3 else 0 for x in g_l])) * 100.0 if g_l else 0.0
    rep_u35_v = float(np.mean([1 if x <= 3 else 0 for x in g_v])) * 100.0 if g_v else 0.0
    rep_u35 = (rep_u35_l + rep_u35_v) / 2.0
    rep_05_l = float(np.mean([1 if x >= 1 else 0 for x in g_l])) * 100.0 if g_l else 0.0
    rep_05_v = float(np.mean([1 if x >= 1 else 0 for x in g_v])) * 100.0 if g_v else 0.0

    alerta_00 = (mp["p00"] >= 11.0) or (sot_tot < 6.8) or ("Final" in contexto)
    ok_g = (not alerta_00) and (mp["po15"] >= (80.0 + ajustes["Goles"])) and (rep_gl >= 75.0) and (rep_gv >= 75.0) and (rep_g >= 82.0)
    ok_u35 = (not ok_g) and def_solida and (regimen == "🔒 CERRADO") and (rep_u35_l >= 85.0) and (rep_u35_v >= 85.0)
    escudo_05 = (not ok_g) and (not ok_u35) and (not alerta_00) and (mp["po05"] >= 90.0) and (rep_05_l >= 85.0) and (rep_05_v >= 85.0)

    c_l = [a + b for a, b in zip(dl["cf"], dl["cc"])]; c_v = [a + b for a, b in zip(dv["cf"], dv["cc"])]
    st_c, lbl_c, um_c, rep_c, rep_cl, rep_cv = "NO", "OVER 6.5", 6.5, 0.0, 0.0, 0.0
    if c_l and c_v:
        if cor_tot <= 7.8:
            um_c = math.ceil(cor_tot * 1.25) - 0.5; lbl_c = f"UNDER {um_c}"
            rep_cl = float(np.mean([1 if x < um_c else 0 for x in c_l])) * 100.0; rep_cv = float(np.mean([1 if x < um_c else 0 for x in c_v])) * 100.0
        else:
            um_c = min(6.5, math.floor((cor_tot / (1.25 if vol_cor > 3.2 else 1.18)) * 2.0) / 2.0); lbl_c = f"OVER {um_c}"
            rep_cl = float(np.mean([1 if x > um_c else 0 for x in c_l])) * 100.0; rep_cv = float(np.mean([1 if x > um_c else 0 for x in c_v])) * 100.0
        rep_c = (rep_cl + rep_cv) / 2.0
        if (rep_cl >= 75.0) and (rep_cv >= 75.0) and (rep_c >= (80.0 + ajustes["Corners"])): st_c = "OK"
        elif (rep_cl >= 70.0) and (rep_cv >= 70.0) and (rep_c >= (75.0 + ajustes["Corners"])): st_c = "WARN"

    st_rem, lbl_rem, um_rem, rep_rem, rep_reml, rep_remv = evaluar_bidireccional([a+b for a,b in zip(dl["rf"],dl["rc"])], [a+b for a,b in zip(dv["rf"],dv["rc"])], rem_tot, 1.24, 1.22, 18.5, ajustes["Remates"])
    st_sot, lbl_sot, um_sot, rep_sot, rep_sotl, rep_sotv = evaluar_bidireccional([a+b for a,b in zip(dl["sf"],dl["sc"])], [a+b for a,b in zip(dv["sf"],dv["sc"])], sot_tot, 1.28, 1.25, 6.2, ajustes["SOT"])
    st_tar, lbl_tar, um_tar, rep_tar, rep_tarl, rep_tarv = evaluar_bidireccional([a+b for a,b in zip(dl["tf"],dl["tc"])], [a+b for a,b in zip(dv["tf"],dv["tc"])], tar_tot, 1.30, 1.30, 0.0, ajustes["Tarjetas"], solo_over=True)

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c)
    ok_1x = (brecha >= (16.0 + ajustes["1X2"])) and (mp["p1x"] >= 81.0) and ("Final" not in contexto)
    ok_x2 = (brecha <= -(25.0 + ajustes["1X2"])) and (mp["px2"] >= 83.0) and ("Final" not in contexto)
    st_1x2 = "OK" if (ok_1x or ok_x2) else ("WARN" if ((brecha >= 11.0 and mp["p1x"] >= 76.0) or (brecha <= -18.0 and mp["px2"] >= 78.0)) and ("Final" not in contexto) else "NO")
    return {
        "dl": dl, "dv": dv, "lam_l": lam_l, "lam_v": lam_v, "sot_l": sot_l, "sot_v": sot_v,
        "gk_l": gk_l, "gk_v": gk_v, "gc_l": gc_l, "gc_v": gc_v, "def_solida": def_solida, "def_rota": def_rota, "regimen": regimen,
        "mp": mp, "mc": mc, "rem_tot": rem_tot, "sot_tot": sot_tot, "cor_tot": cor_tot, "tar_tot": tar_tot,
        "ifr_l": ifr_l, "ifr_v": ifr_v, "ipa_l": ipa_l, "ipa_v": ipa_v, "ica_l": ica_l, "ica_v": ica_v,
        "um_g": 1.5, "rep_g": rep_g, "rep_gl": rep_gl, "rep_gv": rep_gv, "rep_u35": rep_u35, "prob_g_poisson": mp["po15"],
        "ok_g": ok_g, "ok_u35": ok_u35, "escudo_10": escudo_05, "alerta_00": alerta_00,
        "um_c": um_c, "lbl_c": lbl_c, "rep_c": rep_c, "rep_cl": rep_cl, "rep_cv": rep_cv, "ok_c": st_c == "OK", "st_c": st_c,
        "ok_rem": st_rem == "OK", "st_rem": st_rem, "lbl_rem": lbl_rem, "um_rem": um_rem, "rep_rem": rep_rem, "rep_reml": rep_reml, "rep_remv": rep_remv,
        "ok_sot": st_sot == "OK", "st_sot": st_sot, "lbl_sot": lbl_sot, "um_sot": um_sot, "rep_sot": rep_sot, "rep_sotl": rep_sotl, "rep_sotv": rep_sotv,
        "ok_tar": st_tar == "OK", "st_tar": st_tar, "lbl_tar": lbl_tar, "um_tar": um_tar, "rep_tar": rep_tar, "rep_tarl": rep_tarl, "rep_tarv": rep_tarv,
        "brecha_ifr": brecha, "ok_1x": ok_1x, "ok_x2": ok_x2, "ok_1x2": st_1x2 == "OK", "st_1x2": st_1x2
    }
def auto_entrenar_con_liga(df_liga, perf, df_bp):
    ajustes = {"Goles": 0.0, "Corners": 0.0, "1X2": 0.0, "Remates": 0.0, "SOT": 0.0, "Tarjetas": 0.0}
    stats = {k: [] for k in ajustes}
    d = df_liga.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
    if len(d) > 45:
        ini = max(30, len(d) - 55)
        for idx in range(ini, len(d)):
            pas = d.iloc[max(0, idx - 100):idx]; f = d.iloc[idx]
            hg, ag = float(f["FTHG"]), float(f["FTAG"]); r12 = "1" if hg > ag else ("X" if hg == ag else "2")
            r = analizar_cruce_general(pas, pas, f["HomeTeam"], f["AwayTeam"], perf, perf)
            if r["ok_g"]: stats["Goles"].append((hg + ag) > 1.5)
            elif r["ok_u35"]: stats["Goles"].append((hg + ag) <= 3.5)
            if r["ok_c"] and ("HC" in f) and pd.notna(f["HC"]):
                ct = float(f["HC"]) + float(f["AC"])
                stats["Corners"].append((ct < r["um_c"]) if "UNDER" in r["lbl_c"] else (ct > r["um_c"]))
            if r["ok_1x"]: stats["1X2"].append(r12 in ["1", "X"])
            elif r["ok_x2"]: stats["1X2"].append(r12 in ["2", "X"])
            if r["ok_rem"] and ("HS" in f) and pd.notna(f["HS"]):
                rt = float(f["HS"]) + float(f["AS"])
                stats["Remates"].append((rt < r["um_rem"]) if "UNDER" in r["lbl_rem"] else (rt > r["um_rem"]))
            if r["ok_sot"] and ("HST" in f) and pd.notna(f["HST"]):
                st_v = float(f["HST"]) + float(f["AST"])
                stats["SOT"].append((st_v < r["um_sot"]) if "UNDER" in r["lbl_sot"] else (st_v > r["um_sot"]))
            if r["ok_tar"] and ("HY" in f) and pd.notna(f["HY"]): stats["Tarjetas"].append((float(f["HY"]) + float(f["AY"])) > r["um_tar"])

    cerr = df_bp[df_bp["Estado"].isin(["VERDE", "ROJO"])]
    mapa_bp = {"Goles": "Goles", "Under": "Goles", "Corners": "Corners", "1X": "1X2", "X2": "1X2", "Remates": "Remates", "Arco": "SOT", "Tarjetas": "Tarjetas"}
    for cl, cat in mapa_bp.items():
        sub = cerr[cerr["Seleccion"].str.contains(cl, case=False, na=False)]
        for est in sub["Estado"]: stats[cat].append(est == "VERDE")

    tot_ok, tot_j, pen = 0, 0, []
    for cat, arr in stats.items():
        if len(arr) >= 4:
            tasa = float(np.mean(arr)) * 100.0; tot_ok += sum(arr); tot_j += len(arr)
            if tasa < 78.0: ajustes[cat] = 4.0; pen.append(f"{cat} ({tasa:.0f}%)")
    return ajustes, (tot_ok / tot_j * 100.0) if tot_j > 0 else 84.0, tot_j, pen

def dibujar_cancha_tactica(local, visita, res, info_espn):
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    fig.patch.set_facecolor("#050505"); ax.set_facecolor("#07140b"); ax.set_xlim(0, 100); ax.set_ylim(0, 68); ax.axis("off")
    c_l1, c_l2 = obtener_colores_camiseta(local, True); c_v1, c_v2 = obtener_colores_camiseta(visita, False)
    txt_l = "#000000" if c_l1 == "#FFFFFF" else "#FFFFFF"; txt_v = "#000000" if c_v1 == "#FFFFFF" else "#FFFFFF"

    ax.add_patch(patches.Rectangle((4, 5), 92, 54, linewidth=1.5, edgecolor="#00ff41", facecolor="none", alpha=0.55))
    ax.plot([50, 50], [5, 59], color="#00ff41", linewidth=1.2, alpha=0.55)
    ax.add_patch(patches.Circle((50, 32), 8, linewidth=1.2, edgecolor="#00ff41", facecolor="none", alpha=0.55))
    ax.add_patch(patches.Rectangle((4, 17), 14, 30, linewidth=1.1, edgecolor="#00ff41", facecolor="none", alpha=0.45))
    ax.add_patch(patches.Rectangle((82, 17), 14, 30, linewidth=1.1, edgecolor="#00ff41", facecolor="none", alpha=0.45))
    ax.add_patch(patches.Rectangle((4, 24), 5, 16, linewidth=1.0, edgecolor="#00ff41", facecolor="none", alpha=0.45))
    ax.add_patch(patches.Rectangle((91, 24), 5, 16, linewidth=1.0, edgecolor="#00ff41", facecolor="none", alpha=0.45))

    ax.text(50, 63, f"ARB: {info_espn['arbitro']} | xG: {res['lam_l']:.2f} - {res['lam_v']:.2f}", color="#fde047", fontsize=9.5, fontweight="bold", ha="center")
    xi_l, xi_v = info_espn.get("xi_l", []), info_espn.get("xi_v", [])
    if len(xi_l) >= 11 and len(xi_v) >= 11:
        pos_l = [(8, 32), (20, 51), (20, 38), (20, 26), (20, 13), (33, 46), (33, 32), (33, 18), (44, 48), (44, 32), (44, 16)]
        pos_v = [(92, 32), (80, 51), (80, 38), (80, 26), (80, 13), (67, 46), (67, 32), (67, 18), (56, 48), (56, 32), (56, 16)]
        for i, ((x, y), item) in enumerate(zip(pos_l, xi_l[:11])):
            num, nom = item if isinstance(item, tuple) else (str(i + 1), str(item))
            ax.add_patch(patches.Circle((x, y), 2.3, facecolor=c_l1, edgecolor=c_l2, linewidth=1.4, zorder=4))
            ax.text(x, y, num[:2], color=txt_l, fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=5)
            ax.text(x, y - 3.6, nom[:10], color="#e5e7eb", fontsize=6.5, ha="center", fontweight="bold")
        for i, ((x, y), item) in enumerate(zip(pos_v, xi_v[:11])):
            num, nom = item if isinstance(item, tuple) else (str(i + 1), str(item))
            ax.add_patch(patches.Circle((x, y), 2.3, facecolor=c_v1, edgecolor=c_v2, linewidth=1.4, zorder=4))
            ax.text(x, y, num[:2], color=txt_v, fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=5)
            ax.text(x, y - 3.6, nom[:10], color="#e5e7eb", fontsize=6.5, ha="center", fontweight="bold")
    else:
        ax.add_patch(patches.Circle((27, 37), 6.5, facecolor=c_l1, edgecolor=c_l2, linewidth=2.2, alpha=0.9))
        ax.text(27, 37, local[:3].upper(), color=txt_l, fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(27, 26, f"{local}\nGC:{res['gc_l']:.1f} | GK:{res['gk_l']*100:.0f}% | IPA:{res['ipa_l']:.1f}", color="#e5e7eb", fontsize=8.5, ha="center", va="top")
        ax.add_patch(patches.Circle((73, 37), 6.5, facecolor=c_v1, edgecolor=c_v2, linewidth=2.2, alpha=0.9))
        ax.text(73, 37, visita[:3].upper(), color=txt_v, fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(73, 26, f"{visita}\nGC:{res['gc_v']:.1f} | GK:{res['gk_v']*100:.0f}% | IPA:{res['ipa_v']:.1f}", color="#e5e7eb", fontsize=8.5, ha="center", va="top")
        ax.text(50, 12, "XI con dorsales reales se dibujan 1h antes", color="#9ca3af", fontsize=7.5, ha="center")
    ax.text(50, 1.8, f"REM: {res['rem_tot']:.1f} | SOT: {res['sot_tot']:.1f} | COR: {res['cor_tot']:.1f}", color="#9ca3af", fontsize=8.5, ha="center")
    return fig

def render_card(titulo, pick, pct, estado_tipo, detalle, stake="", cuota_casa=0.0):
    if estado_tipo == "OK": badge, c_cls, p_cls, pct_cls = f'<span class="badge-ok">APROBADA - {stake}</span>', "card-ok", "card-pick-ok", "card-pct-ok"
    elif estado_tipo == "WARN": badge, c_cls, p_cls, pct_cls = f'<span class="badge-warn">APOSTA BAJO TU RESPONSABILIDAD - {stake}</span>', "card-warn", "card-pick-warn", "card-pct-warn"
    else: badge, c_cls, p_cls, pct_cls = '<span class="badge-no">NO APROBADA</span>', "card-no", "card-pick-no", "card-pct-no"
    c_justa = 100.0 / max(pct, 1.0); ev_html = ""
    if estado_tipo in ["OK", "WARN"]:
        if cuota_casa > 1.0:
            edge = (((pct / 100.0) * cuota_casa) - 1.0) * 100.0
            ev_html = f'<div class="card-ev">VALOR +EV: +{edge:.1f}% (Justa: {c_justa:.2f})</div>' if edge > 0 else f'<div class="card-ev">CUOTA RECORTADA (Justa: {c_justa:.2f})</div>'
        else: ev_html = f'<div class="card-ev">Justa: {c_justa:.2f} | Valor: >= {c_justa*1.04:.2f}</div>'
    st.markdown(f'<div class="{c_cls}"><div class="card-row"><span class="card-title">{titulo}</span>{badge}</div><div class="card-row"><span class="{p_cls}">{pick}</span><span class="{pct_cls}">{pct:.0f}%</span></div><div class="card-sub">{detalle}</div>{ev_html}</div>', unsafe_allow_html=True)
st.title("🐺 LEVIATAN TLP 2027")
st.caption("root@leviatan:~# Autopsia Defensa/GK · Bidireccional")
tab1, tab2, tab3, tab4 = st.tabs(["🔍 Buscador IA", "🌐 Manual", "🗂️ Base & IA", "🧪 Backtest 45K"])

with tab1:
    c_t1, c_t2 = st.columns([3, 1])
    c_t1.caption("Europa + Escocia + Argentina + Brasil + MLS + Mexico:")
    if c_t2.button("🔄 Sync"): st.cache_data.clear()
    db_ligas = cargar_todas_las_ligas()
    c_in1, c_in2 = st.columns(2)
    txt_local = c_in1.text_input("Local:", "Arsenal")
    txt_visita = c_in2.text_input("Visita:", "Aston Villa")
    c_p1, c_p2 = st.columns(2)
    alin_sel = c_p1.selectbox("Ajuste XI:", ["XI Titular", "Rotacion (-12%)", "Bajas Def (+12%)"])
    arb_sel = c_p2.selectbox("Ajuste Arbitro:", ["Normal", "Tarjetero (+25%)", "Permisivo (+5%)"])
    c_p3, c_p4 = st.columns(2)
    contexto = c_p3.selectbox("Contexto:", ["Liga Normal", "Final (-20%)", "Asedio Local"])
    bajas_fav = c_p4.number_input("Bajas fav:", 0, 15, 0)
    with st.expander("💰 Comparador de Cuotas (+EV)"):
        q1, q2, q3 = st.columns(3)
        cuota_g_in = q1.number_input("Cuota Goles:", 0.0, 10.0, 0.0, step=0.05)
        cuota_c_in = q2.number_input("Cuota Cor:", 0.0, 10.0, 0.0, step=0.05)
        cuota_1x_in = q3.number_input("Cuota 1X/X2:", 0.0, 10.0, 0.0, step=0.05)

    if st.button("🚀 ESCANEAR Y AUTO-ENTRENAR", type="primary", use_container_width=True):
        enc_l, enc_v = buscar_equipo_global(db_ligas, txt_local), buscar_equipo_global(db_ligas, txt_visita)
        if not enc_l or not enc_v: st.error("No encontrado en bases auto (usa pestaña Manual).")
        else:
            nom_l, cod_l, lig_l, perf_l, df_l = enc_l; nom_v, cod_v, lig_v, perf_v, df_v = enc_v
            es_inter = cod_l != cod_v
            aj_auto, tasa_l, n_j, pen_l = auto_entrenar_con_liga(df_l, perf_l, st.session_state.base_propia)
            res = analizar_cruce_general(df_l, df_v, nom_l, nom_v, perf_l, perf_v, contexto, bajas_fav, alin_sel, arb_sel, aj_auto)
            info_e = buscar_xi_arbitro_espn(cod_l, nom_l, nom_v)
            props_l = obtener_atacantes_espn(cod_l, nom_l, res["lam_l"], res["sot_l"])
            props_v = obtener_atacantes_espn(cod_v, nom_v, res["lam_v"], res["sot_v"])
            st.session_state["ultimo_analisis"] = {"liga": f"{cod_l}-{cod_v}" if es_inter else cod_l, "etiqueta": f"INTERLIGA: {lig_l} vs {lig_v}" if es_inter else lig_l, "fecha": info_e.get("fecha_partido", "Prox. Fecha"), "partido": f"{nom_l} vs {nom_v}", "local": nom_l, "visita": nom_v, "res": res, "info_espn": info_e, "props_l": props_l, "props_v": props_v, "ia_info": f"IA Auto-Calibrada ({n_j} jugadas · {tasa_l:.1f}% acierto · Endurecidos: {', '.join(pen_l) if pen_l else 'Ninguno'})"}

    if "ultimo_analisis" in st.session_state:
        ua = st.session_state["ultimo_analisis"]; res, mp, mc = ua["res"], ua["res"]["mp"], ua["res"]["mc"]
        nom_l, nom_v, info_e = ua["local"], ua["visita"], ua.get("info_espn", {"arbitro": "Pendiente", "xi_l": [], "xi_v": []})
        if "ia_info" in ua: st.info(f"🧠 {ua['ia_info']}")
        def_txt = "🛡️ DEFENSAS FIRMES" if res["def_solida"] else ("🚨 DEFENSA PERMEABLE (Prohibido Under)" if res["def_rota"] else "⚖️ DEFENSA MEDIA")
        st.markdown(f'<div class="match-banner"><div style="font-size:11px; color:#00ff41; font-weight:800;">{ua["etiqueta"]} · {ua["fecha"]}</div><div style="font-size:18px; font-weight:900; color:#ffffff; margin-top:4px;">{nom_l} vs {nom_v}</div><div style="font-size:12px; color:#38bdf8; font-weight:800; margin-top:4px;">REGIMEN: {res["regimen"]} · {def_txt}</div><div style="font-size:11px; color:#fde047; margin-top:3px;">Arb: {info_e["arbitro"]} | GK: {res["gk_l"]*100:.0f}% vs {res["gk_v"]*100:.0f}%</div></div>', unsafe_allow_html=True)
        st.pyplot(dibujar_cancha_tactica(nom_l, nom_v, res, info_e))
        m1, m2, m3 = st.columns(3)
        m1.metric("1 / X / 2", f"{mp['p1']:.0f}/{mp['px']:.0f}/{mp['p2']:.0f}%", f"1X: {mp['p1x']:.0f}%")
        m2.metric("P(0-0) / O0.5", f"{mp['p00']:.1f}% / {mp['po05']:.0f}%", f"SOT: {res['sot_tot']:.1f}")
        m3.metric("Tarjetas", f"{res['tar_tot']:.1f}", f"GC: {res['gc_l']:.1f}-{res['gc_v']:.1f}")

        st.subheader("Seleccion de Lineas (Bidireccional)")
        elegidas = []
        if res.get("ok_u35"):
            render_card("1. GOLES (REGIMEN CERRADO + DEF FIRMES)", "UNDER 3.5 GOLES", res["rep_u35"], "WARN", f"Aguanta hasta 3 goles · U3.5 hist: {res['rep_u35']:.0f}%", "Stake 1.5%", cuota_g_in)
            lbl_g, val_g = "Under 3.5 Goles", True
        elif res["alerta_00"]:
            render_card("1. GOLES (🚨 RIESGO 0-0 / DEF PERMEABLE)", "NO TOCAR GOLES", mp["po15"], "NO", f"P(0-0): {mp['p00']:.1f}% · SOT: {res['sot_tot']:.1f}")
            lbl_g, val_g = "Goles Over 1.5", False
        elif res["escudo_10"]:
            render_card("1. GOLES (RESPALDO 1+ GOL REAL)", "OVER 0.5 GOLES", mp["po05"], "WARN", f"P(1+ Gol): {mp['po05']:.0f}% · Colchon maximo", "Stake 1.5%", cuota_g_in)
            lbl_g, val_g = "Goles Over 0.5", True
        else:
            render_card("1. GOLES TOTALES", "OVER 1.5", min(res["rep_g"], mp["po15"]), "OK" if res["ok_g"] else "NO", f"Poisson: {mp['po15']:.0f}% · Ind: {res['rep_gl']:.0f}%/{res['rep_gv']:.0f}%", "Stake 3%", cuota_g_in)
            lbl_g, val_g = "Goles Over 1.5", res["ok_g"]
        if st.checkbox(f"Apostada: {lbl_g}", value=val_g, key="chk_g"): elegidas.append(lbl_g)

        st_c = res.get("st_c", "NO"); lbl_c = res.get("lbl_c", f"OVER {res['um_c']}")
        render_card("2. CORNERS TOTALES", lbl_c, res["rep_c"], st_c, f"Proy: {res['cor_tot']:.1f} · Ind: {res['rep_cl']:.0f}%/{res['rep_cv']:.0f}%", "Stake 3%" if st_c == "OK" else "Stake 1.5%", cuota_c_in)
        if st.checkbox(f"Apostada: Corners {lbl_c}", value=res["ok_c"], key="chk_c"): elegidas.append(f"Corners {lbl_c}")

        fav_loc = res["brecha_ifr"] >= 0; pick_1x2 = f"1X {nom_l}" if fav_loc else f"X2 {nom_v}"; prob_1x2 = mp["p1x"] if fav_loc else mp["px2"]; st_1x2 = res.get("st_1x2", "NO")
        render_card("3. DOBLE OPORTUNIDAD", pick_1x2, prob_1x2, st_1x2, f"Poisson: {prob_1x2:.0f}% · Brecha: {res['brecha_ifr']:+.0f}", "Stake 3%" if st_1x2 == "OK" else "Stake 1.5%", cuota_1x_in)
        if st.checkbox(f"Apostada: {pick_1x2}", value=res["ok_1x2"], key="chk_1x2"): elegidas.append(pick_1x2)

        st_rem = res.get("st_rem", "NO"); lbl_rem = res.get("lbl_rem", f"OVER {res['um_rem']}")
        render_card("4. REMATES TOTALES", f"{lbl_rem} REMATES", res["rep_rem"], st_rem, f"Proy: {res['rem_tot']:.1f} · Ind: {res['rep_reml']:.0f}%/{res['rep_remv']:.0f}%", "Stake 2%" if st_rem == "OK" else "Stake 1.5%")
        if st.checkbox(f"Apostada: Remates {lbl_rem}", value=res["ok_rem"], key="chk_rem"): elegidas.append(f"Remates {lbl_rem}")

        st_sot = res.get("st_sot", "NO"); lbl_sot = res.get("lbl_sot", f"OVER {res['um_sot']}")
        render_card("5. TIROS AL ARCO (SOT)", f"{lbl_sot} SOT", res["rep_sot"], st_sot, f"Proy: {res['sot_tot']:.1f} · Ind: {res['rep_sotl']:.0f}%/{res['rep_sotv']:.0f}%", "Stake 2%" if st_sot == "OK" else "Stake 1.5%")
        if st.checkbox(f"Apostada: Tiros al Arco {lbl_sot}", value=res["ok_sot"], key="chk_sot"): elegidas.append(f"Tiros al Arco {lbl_sot}")

        st_tar = res.get("st_tar", "NO"); lbl_tar = res.get("lbl_tar", f"OVER {res['um_tar']}")
        render_card("6. TARJETAS AMARILLAS", f"{lbl_tar} TARJETAS", res["rep_tar"], st_tar, f"Proy: {res['tar_tot']:.1f} · Ind: {res['rep_tarl']:.0f}%/{res['rep_tarv']:.0f}%", "Stake 2%" if st_tar == "OK" else "Stake 1.5%")
        if st.checkbox(f"Apostada: Tarjetas {lbl_tar}", value=res["ok_tar"], key="chk_tar"): elegidas.append(f"Tarjetas {lbl_tar}")

        p_l, p_v = ua.get("props_l", []), ua.get("props_v", [])
        if p_l or p_v:
            st.subheader("🎯 Radar Jugadores (1+ SOT · 2+ SOT · Rem · Gol)")
            for eq_tag, lista_j in [(nom_l, p_l), (nom_v, p_v)]:
                for j in lista_j:
                    st.markdown(f'<div class="card-prop"><div style="font-size:11px; color:#38bdf8; font-weight:800;">{eq_tag.upper()} · #{j["num"]} {j["nom"]} ({j["pos"]})</div><div style="font-size:12px; color:#e5e7eb; margin-top:4px;">1+ SOT: <b>{j["p_1sot"]:.0f}%</b> · 2+ SOT: <b>{j["p_2sot"]:.0f}%</b> · +1.5 Rem: <b>{j["p_2rem"]:.0f}%</b> · Gol: <b>{j["p_gol"]:.0f}%</b></div></div>', unsafe_allow_html=True)

        extra_p = st.text_input("Otra linea / jugador manual (opcional):", "")
        if extra_p.strip(): elegidas.append(extra_p.strip())
        if st.button("✅ APOSTADO — GUARDAR EN AUDITORIA", type="primary", use_container_width=True):
            sel_f = " + ".join(elegidas) if elegidas else "Apostado Manual"
            f_xi = lambda lst: ", ".join([f"{n} {a}" if isinstance(x, tuple) else str(x) for x in lst for n, a in ([x] if isinstance(x, tuple) else [("", x)])])
            xi_str = f"{nom_l}: {f_xi(info_e['xi_l'])} | {nom_v}: {f_xi(info_e['xi_v'])}" if len(info_e.get("xi_l", [])) >= 11 else "XI no confirmado"
            nueva = pd.DataFrame([{"Fecha": ua["fecha"], "Liga": ua["liga"], "Partido": ua["partido"], "Seleccion": sel_f, "XI_Guardado": xi_str, "Marcador": "-", "Estado": "PENDIENTE"}])
            st.session_state.base_propia = pd.concat([nueva, st.session_state.base_propia], ignore_index=True)
            st.success(f"Guardado: {ua['partido']} -> {sel_f}")

with tab2:
    st.subheader("Calculadora Ficha Web")
    liga_w = st.text_input("Liga:", "Primera_C_ARG"); eq_l_w = st.text_input("Local:", "Yupanqui"); eq_v_w = st.text_input("Visita:", "Barracas"); perfil_w = st.selectbox("Perfil:", ["C", "B", "A"])
    c_w1, c_w2 = st.columns(2)
    gfl_w = c_w1.number_input("GF Local:", 0.0, 5.0, 1.10); gcl_w = c_w1.number_input("GC Local:", 0.0, 5.0, 1.15); cl_w = c_w1.number_input("Cor Local:", 0.0, 15.0, 4.5)
    gfv_w = c_w2.number_input("GF Visita:", 0.0, 5.0, 0.90); gcv_w = c_w2.number_input("GC Visita:", 0.0, 5.0, 1.30); cv_w = c_w2.number_input("Cor Visita:", 0.0, 15.0, 4.1)
    if st.button("⚡ Calcular Ficha"):
        pw = PERFILES[perfil_w]; gl_p = (calibrar(gfl_w, pw["g"]) * calibrar(gcv_w, pw["g"])) / pw["g"]; gv_p = (calibrar(gfv_w, pw["g"]) * calibrar(gcl_w, pw["g"])) / pw["g"]
        mp_w = matriz_poisson_dc(gl_p, gv_p); ct_p = calibrar(cl_w, pw["c"]) + calibrar(cv_w, pw["c"])
        res_m = f"1X: {mp_w['p1x']:.0f}% | O1.5: {mp_w['po15']:.0f}% | Cor: {ct_p:.1f}"
        st.session_state["ultima_manual"] = {"liga": liga_w, "partido": f"{eq_l_w} vs {eq_v_w}", "resumen": res_m}
        st.success(f"{eq_l_w} vs {eq_v_w}: Goles {gl_p+gv_p:.2f} | {res_m}")
    if "ultima_manual" in st.session_state:
        um = st.session_state["ultima_manual"]; pick_m = st.text_input("Linea apostada:", um["resumen"])
        if st.button("✅ APOSTADO — GUARDAR MANUAL", use_container_width=True):
            hoy_s = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%Y-%m-%d")
            nueva_m = pd.DataFrame([{"Fecha": hoy_s, "Liga": um["liga"], "Partido": um["partido"], "Seleccion": pick_m, "XI_Guardado": "Manual", "Marcador": "-", "Estado": "PENDIENTE"}])
            st.session_state.base_propia = pd.concat([nueva_m, st.session_state.base_propia], ignore_index=True)
            st.success(f"Guardado: {um['partido']}")

with tab3:
    st.subheader("🧠 Auto-Aprendizaje & Base Propia")
    up_csv = st.file_uploader("📤 Cargar CSV Historico para entrenar IA:", type=["csv"])
    if up_csv is not None: st.session_state.base_propia = pd.read_csv(up_csv); st.success("Memoria cargada.")
    df_bp = st.session_state.base_propia; cerradas = df_bp[df_bp["Estado"].isin(["VERDE", "ROJO"])]; verdes = len(df_bp[df_bp["Estado"] == "VERDE"])
    b1, b2, b3 = st.columns(3); b1.metric("Cerradas", len(cerradas)); b2.metric("Verdes", verdes); b3.metric("Acierto %", f"{(verdes / len(cerradas) * 100.0) if len(cerradas) > 0 else 0.0:.1f}%")
    st.dataframe(df_bp, use_container_width=True)
    if len(df_bp) > 0:
        opts = [f"{i} | {r['Partido']} ({r['Seleccion']})" for i, r in df_bp.iterrows()]
        sel_a = st.selectbox("Partido a liquidar:", opts); idx_a = int(sel_a.split(" | ")[0])
        ca1, ca2 = st.columns(2); marc_a = ca1.text_input("Marcador:", df_bp.loc[idx_a, "Marcador"]); est_a = ca2.selectbox("Estado:", ["VERDE", "ROJO", "PENDIENTE"])
        if st.button("✅ LIQUIDAR Y ENTRENAR IA", type="primary", use_container_width=True):
            st.session_state.base_propia.loc[idx_a, "Marcador"] = marc_a; st.session_state.base_propia.loc[idx_a, "Estado"] = est_a; st.rerun()
    st.download_button("⬇️ Descargar CSV Memoria", st.session_state.base_propia.to_csv(index=False).encode("utf-8"), "BASE_PROPIA.csv", "text/csv")

with tab4:
    st.subheader("🧪 Backtest 45.000 Juegos + Monte Carlo")
    opciones_bt = ["🌍 TODAS LAS LIGAS (45.000 Partidos)"] + list(LIGAS_COD.keys())
    liga_bt = st.selectbox("Alcance:", opciones_bt, key="sel_bt"); n_test = st.slider("Partidos:", 1000, 45000, 10000, step=1000)
    cuota_mc = st.number_input("Cuota promedio simulada:", 1.10, 2.00, 1.35, step=0.05)
    if st.button("🔬 EJECUTAR BACKTEST + 10.000 MONTE CARLO", type="primary", use_container_width=True):
        lista_cods = list(LIGAS_COD.values()) if "TODAS" in liga_bt else [LIGAS_COD[liga_bt]]
        por_liga = max(40, math.ceil(n_test / len(lista_cods))); regs = []; tot_eval = 0
        with st.spinner("Auditando ligas reales y 10.000 simulaciones..."):
            for cod_bt, perf_bt in lista_cods:
                if tot_eval >= n_test: break
                df_bt = cargar_csv_historico(cod_bt).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
                if len(df_bt) <= 45: continue
                ev_l = min(por_liga, n_test - tot_eval, len(df_bt) - 35); inicio = len(df_bt) - ev_l
                for idx in range(inicio, len(df_bt)):
                    df_pas = df_bt.iloc[max(0, idx - 140):idx]; f = df_bt.iloc[idx]; loc, vis = f["HomeTeam"], f["AwayTeam"]; hg, ag = float(f["FTHG"]), float(f["FTAG"])
                    r12 = "1" if hg > ag else ("X" if hg == ag else "2")
                    r = analizar_cruce_general(df_pas, df_pas, loc, vis, perf_bt, perf_bt)
                    if r["ok_g"]: regs.append({"Categoria": "1. Goles Over 1.5", "Acierto": (hg + ag) > 1.5})
                    elif r["ok_u35"]: regs.append({"Categoria": "1b. Goles Under 3.5", "Acierto": (hg + ag) <= 3.5})
                    if r["ok_c"] and ("HC" in f) and pd.notna(f["HC"]):
                        ct = float(f["HC"]) + float(f["AC"])
                        regs.append({"Categoria": f"2. Corners ({r['lbl_c'].split()[0]})", "Acierto": (ct < r["um_c"]) if "UNDER" in r["lbl_c"] else (ct > r["um_c"])})
                    if r["ok_1x"]: regs.append({"Categoria": "3. Doble Op. 1X", "Acierto": r12 in ["1", "X"]})
                    elif r["ok_x2"]: regs.append({"Categoria": "3. Doble Op. X2", "Acierto": r12 in ["2", "X"]})
                    if r["ok_rem"] and ("HS" in f) and pd.notna(f["HS"]):
                        rt = float(f["HS"]) + float(f["AS"])
                        regs.append({"Categoria": f"4. Remates ({r['lbl_rem'].split()[0]})", "Acierto": (rt < r["um_rem"]) if "UNDER" in r["lbl_rem"] else (rt > r["um_rem"])})
                    if r["ok_sot"] and ("HST" in f) and pd.notna(f["HST"]):
                        st_v = float(f["HST"]) + float(f["AST"])
                        regs.append({"Categoria": f"5. Tiros Arco ({r['lbl_sot'].split()[0]})", "Acierto": (st_v < r["um_sot"]) if "UNDER" in r["lbl_sot"] else (st_v > r["um_sot"])})
                    if r["ok_tar"] and ("HY" in f) and pd.notna(f["HY"]): regs.append({"Categoria": "6. Tarjetas Over", "Acierto": (float(f["HY"]) + float(f["AY"])) > r["um_tar"]})
                tot_eval += ev_l
        if not regs: st.info("Sin aprobadas.")
        else:
            df_r = pd.DataFrame(regs); p_win = float(df_r["Acierto"].mean())
            cm1, cm2, cm3 = st.columns(3); cm1.metric("Partidos Reales", tot_eval); cm2.metric("Aprobadas", len(df_r)); cm3.metric("Efectividad", f"{p_win*100:.1f}%")
            res_m = df_r.groupby("Categoria")["Acierto"].agg(["count", "sum", "mean"]).reset_index(); res_m["Acierto %"] = (res_m["mean"] * 100).round(1); res_m.columns = ["Mercado", "Jugadas", "Aciertos", "Media", "Acierto %"]
            st.dataframe(res_m[["Mercado", "Jugadas", "Aciertos", "Acierto %"]], use_container_width=True)
            rng = np.random.default_rng(42); sims = rng.random((10000, 100)) < p_win; banca = np.ones(10000) * 100.0; max_r = np.zeros(10000); r_act = np.zeros(10000)
            for j in range(100):
                g = sims[:, j]; stk = banca * 0.03; banca = np.where(g, banca + stk * (cuota_mc - 1.0), banca - stk); r_act = np.where(g, 0, r_act + 1); max_r = np.maximum(max_r, r_act)
            mc1, mc2, mc3 = st.columns(3); mc1.metric("Banca Final Mediana", f"${np.median(banca):.0f}", f"+{np.median(banca)-100:.0f}%"); mc2.metric("Peor Racha (P95)", f"{int(np.percentile(max_r, 95))} rojas", "10.000 sims"); mc3.metric("Prob. Ganar", f"{np.mean(banca > 100.0)*100:.1f}%", f"Ruina: {np.mean(banca < 20.0)*100:.1f}%")
