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
    

