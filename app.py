import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches

st.set_page_config(page_title="LEVIATAN TLP 2027 · PRO TERMINAL", page_icon="🐺", layout="centered")

st.markdown("""
<style>
.stApp {
    background-color: #000000;
    background-image:
        radial-gradient(circle at 50% 45%, rgba(0, 255, 65, 0.05) 0%, rgba(0, 0, 0, 0.96) 75%),
        url("data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 240 240'><g fill='none' stroke='%236b7280' stroke-width='2.2' stroke-opacity='0.20'><path d='M55,35 L85,80 L40,105 L65,155 L120,195 L175,155 L200,105 L155,80 L185,35 L140,70 L100,70 Z'/><polygon points='85,105 102,115 88,122' fill='%236b7280' fill-opacity='0.22'/><polygon points='155,105 138,115 152,122' fill='%236b7280' fill-opacity='0.22'/><polyline points='95,148 120,165 145,148'/><line x1='120' y1='165' x2='120' y2='195'/></g></svg>");
    background-repeat: no-repeat;
    background-position: center center;
    background-attachment: fixed;
    background-size: cover, 330px 330px;
    font-family: 'Courier New', Courier, monospace;
    color: #e5e7eb;
}
h1, h2, h3, p, label, .stMarkdown, button {
    font-family: 'Courier New', Courier, monospace !important;
    color: #e5e7eb !important;
}
.match-banner {
    background: linear-gradient(90deg, rgba(0,255,65,0.10) 0%, rgba(15,23,42,0.95) 50%, rgba(56,189,248,0.10) 100%);
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 14px;
    text-align: center;
    margin-bottom: 14px;
}
.card-ok {
    background-color: rgba(5, 10, 7, 0.94);
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 4px;
    border: 1px solid #00ff41;
    border-left: 6px solid #00ff41;
    box-shadow: 0 0 14px rgba(0, 255, 65, 0.16);
}
.card-no {
    background-color: rgba(12, 4, 6, 0.94);
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 4px;
    border: 1px solid #7f1d1d;
    border-left: 6px solid #ff2a55;
    box-shadow: 0 0 12px rgba(255, 42, 85, 0.14);
}
.card-title { font-size: 11px; font-weight: 700; color: #9ca3af; text-transform: uppercase; letter-spacing: 1.2px; }
.card-row { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }
.card-pick-ok { font-size: 18px; font-weight: 800; color: #00ff41; text-shadow: 0 0 8px rgba(0, 255, 65, 0.35); }
.card-pick-no { font-size: 18px; font-weight: 800; color: #ff2a55; }
.card-pct-ok { font-size: 19px; font-weight: 800; color: #00ff41; }
.card-pct-no { font-size: 19px; font-weight: 800; color: #ff2a55; }
.card-sub { font-size: 12px; color: #cbd5e1; margin-top: 4px; }
.card-ev { font-size: 11px; font-weight: 700; color: #00ff41; background-color: rgba(0, 255, 65, 0.08); border: 1px dashed #00ff41; padding: 3px 8px; border-radius: 4px; margin-top: 6px; display: inline-block; }
.badge-ok { background-color: rgba(0, 255, 65, 0.15); color: #00ff41; border: 1px solid #00ff41; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 800; }
.badge-no { background-color: rgba(255, 42, 85, 0.15); color: #ff2a55; border: 1px solid #ff2a55; padding: 2px 8px; border-radius: 4px; font-size: 10px; font-weight: 800; }
</style>
""", unsafe_allow_html=True)

CODIGOS = [
    ("Premier League (ENG)", "E0", "A", "eng.1"), ("Championship (ENG)", "E1", "B", "eng.2"),
    ("League One (ENG)", "E2", "B", "eng.3"), ("LaLiga (ESP)", "SP1", "B", "esp.1"),
    ("Segunda Div (ESP)", "SP2", "C", "esp.2"), ("Serie A (ITA)", "I1", "B", "ita.1"),
    ("Serie B (ITA)", "I2", "C", "ita.2"), ("Bundesliga (GER)", "D1", "A", "ger.1"),
    ("Ligue 1 (FRA)", "F1", "B", "fra.1"), ("Primeira Liga (POR)", "P1", "B", "por.1"),
    ("Eredivisie (NED)", "N1", "A", "ned.1"), ("Jupiler League (BEL)", "B1", "A", "bel.1"),
    ("Superliga (GRE)", "G1", "C", "gre.1"), ("Super Lig (TUR)", "T1", "A", "tur.1"),
]
BASE_FD = "https://www." + "football-data.co.uk/mmz4281/"
LIGAS_COD = {nom: (cod, perf) for nom, cod, perf, _ in CODIGOS}
ESPN_SLUGS = {cod: slug for _, cod, _, slug in CODIGOS}

PERFILES = {
    "A": {"g": 1.50, "r": 13.5, "sot": 4.8, "c": 5.2, "t": 2.1, "f": 11.5},
    "B": {"g": 1.35, "r": 12.0, "sot": 4.2, "c": 4.9, "t": 2.2, "f": 12.5},
    "C": {"g": 1.10, "r": 10.2, "sot": 3.5, "c": 4.5, "t": 2.5, "f": 13.5},
}

if "base_propia" not in st.session_state:
    st.session_state.base_propia = pd.DataFrame([
        {"Fecha": "2026-12-23", "Liga": "Egipto_Premier", "Partido": "Al-Masry vs El Gouna", "Seleccion": "1X Al-Masry", "Marcador": "5-2", "Estado": "✅ VERDE"},
        {"Fecha": "2026-12-23", "Liga": "Grecia_Copa", "Partido": "AE Kifisia vs Kalamata", "Seleccion": "1X Kifisia", "Marcador": "0-1", "Estado": "❌ ROJO"},
        {"Fecha": "2026-12-23", "Liga": "Grecia_Copa", "Partido": "OFI Crete vs Asteras", "Seleccion": "1X OFI Crete", "Marcador": "0-3", "Estado": "❌ ROJO"},
        {"Fecha": "2026-12-23", "Liga": "Escocia_Champ", "Partido": "Ayr United vs Morton", "Seleccion": "1X Ayr United", "Marcador": "1-0", "Estado": "✅ VERDE"},
        {"Fecha": "2026-12-23", "Liga": "Escocia_Champ", "Partido": "Arbroath vs Inverness", "Seleccion": "Corners Over 7.5", "Marcador": "0-1", "Estado": "✅ VERDE"},
        {"Fecha": "2026-12-23", "Liga": "Escocia_L2", "Partido": "Stranraer vs Annan", "Seleccion": "Goles Over 1.5", "Marcador": "2-4", "Estado": "✅ VERDE"},
    ])

@st.cache_data(ttl=3600)
def cargar_todas_las_ligas():
    db = {}
    for nom, cod, perf, _ in CODIGOS:
        try:
            d = pd.read_csv(BASE_FD + "2627/" + cod + ".csv", encoding="latin1")
            if len(d) > 0 and "HomeTeam" in d.columns:
                db[cod] = {"nombre": nom, "perfil": perf, "df": d}
        except Exception:
            pass
    return db

@st.cache_data(ttl=3600)
def cargar_csv_historico(cod):
    frames = []
    for temp in ["2425", "2526", "2627"]:
        try:
            d = pd.read_csv(BASE_FD + temp + "/" + cod + ".csv", encoding="latin1")
            frames.append(d)
        except Exception:
            pass
    return pd.concat(frames, ignore_index=True) if len(frames) > 0 else pd.DataFrame()

def buscar_xi_arbitro_espn(cod_liga, local, visita):
    slug = ESPN_SLUGS.get(cod_liga, "eng.1")
    slugs_probar = [slug, "uefa.champions", "uefa.europa"] if slug not in ["uefa.champions"] else [slug]
    loc_q = local.lower()[:5]
    vis_q = visita.lower()[:5]
    for sl in slugs_probar:
        try:
            url = f"https://espn.com{sl}/scoreboard"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                teams = comp.get("competitors", [])
                if len(teams) < 2:
                    continue
                t0 = teams[0].get("team", {}).get("displayName", "").lower()
                t1 = teams[1].get("team", {}).get("displayName", "").lower()
                if (loc_q in t0 or loc_q in t1) and (vis_q in t0 or vis_q in t1):
                    ev_id = ev.get("id")
                    url_sum = f"https://espn.com{sl}/summary?event={ev_id}"
                    req2 = urllib.request.Request(url_sum, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req2, timeout=4) as resp2:
                        sdata = json.loads(resp2.read().decode("utf-8"))
                    officials = sdata.get("gameInfo", {}).get("officials", [])
                    arbitro = officials[0].get("displayName", "No confirmado") if len(officials) > 0 else "No confirmado"
                    rosters = sdata.get("rosters", [])
                    xi_l, xi_v = [], []
                    for ros in rosters:
                        ha = ros.get("homeAway", "")
                        titulares = [p.get("athlete", {}).get("lastName", p.get("athlete", {}).get("displayName", "")) for p in ros.get("roster", []) if p.get("starter")]
                        if ha == "home":
                            xi_l = titulares[:11]
                        elif ha == "away":
                            xi_v = titulares[:11]
                    return {"arbitro": arbitro, "xi_l": xi_l, "xi_v": xi_v, "encontrado": True}
        except Exception:
            pass
    return {"arbitro": "Pendiente (1h antes)", "xi_l": [], "xi_v": [], "encontrado": False}

def buscar_equipo_global(db, texto):
    q = texto.strip().lower()
    if not q:
        return None
    for cod, info in db.items():
        eqs = info["df"]["HomeTeam"].dropna().unique()
        for e in eqs:
            if q == str(e).lower():
                return (e, cod, info["nombre"], info["perfil"], info["df"])
    for cod, info in db.items():
        eqs = info["df"]["HomeTeam"].dropna().unique()
        for e in eqs:
            if q in str(e).lower():
                return (e, cod, info["nombre"], info["perfil"], info["df"])
    return None

def time_decay_anti_inflacion(serie, default_val=0.0, podar_max=None):
    s = pd.to_numeric(pd.Series(serie), errors="coerce").dropna().values
    if len(s) == 0:
        return float(default_val), 0.0, False
    if podar_max is not None:
        s = np.clip(s, None, podar_max)
    n = len(s)
    pesos = np.exp(np.linspace(-0.85, 0.0, n))
    pesos /= pesos.sum()
    ewm_val = float(np.sum(s * pesos))
    mediana = float(np.median(s))
    std_val = float(np.std(s))
    if mediana > 0 and (ewm_val - mediana) / mediana > 0.25:
        return mediana, std_val, True
    return ewm_val, std_val, False

def calibrar(val, media_liga):
    return (val * 0.80) + (media_liga * 0.20)

def matriz_poisson_dc(lam_l, lam_v, rho=-0.10):
    max_g = 7
    p_1, p_x, p_2 = 0.0, 0.0, 0.0
    p_o15, p_o25, p_btts = 0.0, 0.0, 0.0
    for i in range(max_g):
        for j in range(max_g):
            prob = ((lam_l ** i) * math.exp(-lam_l) / math.factorial(i)) * ((lam_v ** j) * math.exp(-lam_v) / math.factorial(j))
            if i == 0 and j == 0: prob *= max(0.0, 1.0 - lam_l * lam_v * rho)
            elif i == 1 and j == 0: prob *= max(0.0, 1.0 + lam_v * rho)
            elif i == 0 and j == 1: prob *= max(0.0, 1.0 + lam_l * rho)
            elif i == 1 and j == 1: prob *= max(0.0, 1.0 - rho)
            if i > j: p_1 += prob
            elif i == j: p_x += prob
            else: p_2 += prob
            if (i + j) >= 2: p_o15 += prob
            if (i + j) >= 3: p_o25 += prob
            if i >= 1 and j >= 1: p_btts += prob
    tot = p_1 + p_x + p_2
    if tot > 0:
        p_1 /= tot; p_x /= tot; p_2 /= tot
    return {
        "p1": p_1 * 100.0, "px": p_x * 100.0, "p2": p_2 * 100.0,
        "p1x": (p_1 + p_x) * 100.0, "px2": (p_2 + p_x) * 100.0,
        "po15": p_o15 * 100.0, "po25": p_o25 * 100.0, "pbtts": p_btts * 100.0
    }

def simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c, n_sims=10000):
    rng = np.random.default_rng(42)
    sim_gl = rng.poisson(lam_l, n_sims)
    sim_gv = rng.poisson(lam_v, n_sims)
    if vol_cor > 0.5 and (vol_cor ** 2) > cor_tot:
        p_nb = cor_tot / (vol_cor ** 2)
        n_nb = max(1.0, (cor_tot ** 2) / ((vol_cor ** 2) - cor_tot))
        sim_cor = rng.negative_binomial(n_nb, p_nb, n_sims)
    else:
        sim_cor = rng.poisson(max(1.0, cor_tot), n_sims)
    p_cor_mc = float(np.mean(sim_cor > um_c)) * 100.0
    p_combo_1x_o15 = float(np.mean((sim_gl >= sim_gv) & ((sim_gl + sim_gv) >= 2))) * 100.0
    p_combo_1x_cor = float(np.mean((sim_gl >= sim_gv) & (sim_cor > um_c))) * 100.0
    return {"p_cor_mc": p_cor_mc, "p_1x_o15": p_combo_1x_o15, "p_1x_cor": p_combo_1x_cor}

def extraer_condicion(sub, eq, es_local_fijo):
    gf, gc, rf, rc, sf, sc, cf, cc, tf, ff, ht_gol, pts = [], [], [], [], [], [], [], [], [], [], [], []
    for _, r in sub.iterrows():
        g_f = float(r["FTHG"] if es_local_fijo else r["FTAG"])
        g_c = float(r["FTAG"] if es_local_fijo else r["FTHG"])
        gf.append(g_f); gc.append(g_c)
        pts.append(3.0 if g_f > g_c else (1.0 if g_f == g_c else 0.0))
        if "HS" in r and pd.notna(r["HS"]) and pd.notna(r["AS"]):
            rf.append(float(r["HS"] if es_local_fijo else r["AS"]))
            rc.append(float(r["AS"] if es_local_fijo else r["HS"]))
        if "HST" in r and pd.notna(r["HST"]) and pd.notna(r["AST"]):
            sf.append(float(r["HST"] if es_local_fijo else r["AST"]))
            sc.append(float(r["AST"] if es_local_fijo else r["HST"]))
        if "HC" in r and pd.notna(r["HC"]) and pd.notna(r["AC"]):
            cf.append(float(r["HC"] if es_local_fijo else r["AC"]))
            cc.append(float(r["AC"] if es_local_fijo else r["HC"]))
        if "HY" in r and pd.notna(r["HY"]) and pd.notna(r["AY"]):
            tf.append(float(r["HY"] if es_local_fijo else r["AY"]))
        if "HF" in r and pd.notna(r["HF"]) and pd.notna(r["AF"]):
            ff.append(float(r["HF"] if es_local_fijo else r["AF"]))
        if "HTHG" in r and pd.notna(r["HTHG"]) and pd.notna(r["HTAG"]):
            ht_gol.append(1.0 if (float(r["HTHG"]) + float(r["HTAG"])) >= 1 else 0.0)
    return {"gf": gf, "gc": gc, "rf": rf, "rc": rc, "sf": sf, "sc": sc, "cf": cf, "cc": cc, "tf": tf, "ff": ff, "ht": ht_gol, "pts": pts}

def analizar_cruce_general(df_l, df_v, local, visita, perf_l, perf_v, contexto="Liga Normal", bajas_fav=0, alineacion="XI Titular Confirmado", arbitro="Normal / Promedio"):
    pl = PERFILES[perf_l]
    pv = PERFILES[perf_v]
    p_avg = {k: (pl[k] + pv[k]) / 2.0 for k in pl}

    sub_l = df_l[df_l["HomeTeam"] == local].tail(8)
    sub_v = df_v[df_v["AwayTeam"] == visita].tail(8)
    if len(sub_l) < 4:
        sub_l = df_l[(df_l["HomeTeam"] == local) | (df_l["AwayTeam"] == local)].tail(8)
    if len(sub_v) < 4:
        sub_v = df_v[(df_v["HomeTeam"] == visita) | (df_v["AwayTeam"] == visita)].tail(8)

    dl = extraer_condicion(sub_l, local, True)
    dv = extraer_condicion(sub_v, visita, False)

    gf_l, _, _ = time_decay_anti_inflacion(dl["gf"], pl["g"], podar_max=3)
    gc_l, _, _ = time_decay_anti_inflacion(dl["gc"], pl["g"], podar_max=3)
    gf_v, _, _ = time_decay_anti_inflacion(dv["gf"], pv["g"], podar_max=3)
    gc_v, _, _ = time_decay_anti_inflacion(dv["gc"], pv["g"], podar_max=3)

    lam_l = (calibrar(gf_l, pl["g"]) * calibrar(gc_v, pv["g"])) / p_avg["g"]
    lam_v = (calibrar(gf_v, pv["g"]) * calibrar(gc_l, pl["g"])) / p_avg["g"]

    if "Final" in contexto:
        lam_l *= 0.80; lam_v *= 0.80
    if "Rotacion" in alineacion:
        lam_l *= 0.88; lam_v *= 0.88
    elif "Bajas Clave" in alineacion:
        lam_l *= 1.12; lam_v *= 1.12

    goles_tot = lam_l + lam_v
    mp = matriz_poisson_dc(lam_l, lam_v, rho=-0.10)

    ff_l, _, _ = time_decay_anti_inflacion(dl["ff"], pl["f"])
    ff_v, _, _ = time_decay_anti_inflacion(dv["ff"], pv["f"])
    fal_tot = calibrar(ff_l, pl["f"]) + calibrar(ff_v, pv["f"])
    factor_pace = 0.90 if fal_tot > 27.0 else (1.06 if fal_tot < 21.0 else 1.0)
    if "Permisivo" in arbitro:
        factor_pace *= 1.05

    rf_l, _, _ = time_decay_anti_inflacion(dl["rf"], pl["r"])
    rc_l, _, _ = time_decay_anti_inflacion(dl["rc"], pl["r"])
    rf_v, _, _ = time_decay_anti_inflacion(dv["rf"], pv["r"])
    rc_v, _, _ = time_decay_anti_inflacion(dv["rc"], pv["r"])
    rem_tot = (((calibrar(rf_l, pl["r"]) * calibrar(rc_v, pv["r"])) / p_avg["r"]) + ((calibrar(rf_v, pv["r"]) * calibrar(rc_l, pl["r"])) / p_avg["r"])) * factor_pace

    sf_l, _, _ = time_decay_anti_inflacion(dl["sf"], pl["sot"])
    sc_l, _, _ = time_decay_anti_inflacion(dl["sc"], pl["sot"])
    sf_v, _, _ = time_decay_anti_inflacion(dv["sf"], pv["sot"])
    sc_v, _, _ = time_decay_anti_inflacion(dv["sc"], pv["sot"])
    sot_l = (calibrar(sf_l, pl["sot"]) * calibrar(sc_v, pv["sot"])) / p_avg["sot"]
    sot_v = (calibrar(sf_v, pv["sot"]) * calibrar(sc_l, pl["sot"])) / p_avg["sot"]
    sot_tot = (sot_l + sot_v) * factor_pace

    cf_l, std_cl, _ = time_decay_anti_inflacion(dl["cf"], pl["c"])
    cc_l, _, _ = time_decay_anti_inflacion(dl["cc"], pl["c"])
    cf_v, std_cv, _ = time_decay_anti_inflacion(dv["cf"], pv["c"])
    cc_v, _, _ = time_decay_anti_inflacion(dv["cc"], pv["c"])
    volatilidad_cor = (std_cl + std_cv) / 2.0
    if "Asedio" in contexto:
        cor_tot = ((cf_l + cc_v + cf_v + cc_l) / 2.0) * factor_pace
    else:
        cor_tot = (((calibrar(cf_l, pl["c"]) * calibrar(cc_v, pv["c"])) / p_avg["c"]) + ((calibrar(cf_v, pv["c"]) * calibrar(cc_l, pl["c"])) / p_avg["c"])) * factor_pace

    tf_l, _, _ = time_decay_anti_inflacion(dl["tf"], pl["t"])
    tf_v, _, _ = time_decay_anti_inflacion(dv["tf"], pv["t"])
    tar_tot = (calibrar(tf_l, pl["t"]) + calibrar(tf_v, pv["t"])) * (1.25 if "Tarjetero" in arbitro else 1.0)

    ipo_l = sot_l + (cf_l * 0.25) + ((sot_l / max(rf_l, 1.0)) * 2.0)
    ipo_v = sot_v + (cf_v * 0.25) + ((sot_v / max(rf_v, 1.0)) * 2.0)
    ipa_l = (ipo_l + sc_v) / 2.0
    ipa_v = (ipo_v + sc_l) / 2.0
    ica_l = ((sot_l / max(rf_l, 1.0)) * 50.0) + ((lam_l / max(sot_l, 0.5)) * 50.0)
    ica_v = ((sot_v / max(rf_v, 1.0)) * 50.0) + ((lam_v / max(sot_v, 0.5)) * 50.0)

    h2h = df_l[((df_l["HomeTeam"] == local) & (df_l["AwayTeam"] == visita)) | ((df_l["HomeTeam"] == visita) & (df_l["AwayTeam"] == local))].tail(5)
    h2h_pts_l, h2h_pts_v = 1.5, 1.5
    if len(h2h) > 0:
        pl_h, pv_h = [], []
        for _, r in h2h.iterrows():
            gl_h = float(r["FTHG"] if r["HomeTeam"] == local else r["FTAG"])
            gv_h = float(r["FTAG"] if r["HomeTeam"] == local else r["FTHG"])
            pl_h.append(3.0 if gl_h > gv_h else (1.0 if gl_h == gv_h else 0.0))
            pv_h.append(3.0 if gv_h > gl_h else (1.0 if gv_h == gl_h else 0.0))
        h2h_pts_l, h2h_pts_v = float(np.mean(pl_h)), float(np.mean(pv_h))

    pts_l_avg = float(np.mean(dl["pts"])) if len(dl["pts"]) > 0 else 1.5
    pts_v_avg = float(np.mean(dv["pts"])) if len(dv["pts"]) > 0 else 1.5
    tend_l = (float(np.mean(dl["pts"][-3:])) * 2.0 + pts_l_avg) / 3.0 if len(dl["pts"]) >= 3 else pts_l_avg
    tend_v = (float(np.mean(dv["pts"][-3:])) * 2.0 + pts_v_avg) / 3.0 if len(dv["pts"]) >= 3 else pts_v_avg

    ifr_l = min(100.0, max(0.0, (pts_l_avg / 3.0 * 35.0) + (tend_l / 3.0 * 30.0) + (h2h_pts_l / 3.0 * 20.0) + (min(ipa_l, 10.0) / 10.0 * 15.0)))
    ifr_v = min(100.0, max(0.0, (pts_v_avg / 3.0 * 35.0) + (tend_v / 3.0 * 30.0) + (h2h_pts_v / 3.0 * 20.0) + (min(ipa_v, 10.0) / 10.0 * 15.0)))
    if bajas_fav >= 5:
        if ifr_l >= ifr_v: ifr_l = max(0.0, ifr_l - 15.0)
        else: ifr_v = max(0.0, ifr_v - 15.0)

    g_tot_l = [a + b for a, b in zip(dl["gf"], dl["gc"])]
    g_tot_v = [a + b for a, b in zip(dv["gf"], dv["gc"])]
    um_g = 1.5
    rep_gl = float(np.mean([1 if x > 1.5 else 0 for x in g_tot_l])) * 100.0 if len(g_tot_l) > 0 else 0.0
    rep_gv = float(np.mean([1 if x > 1.5 else 0 for x in g_tot_v])) * 100.0 if len(g_tot_v) > 0 else 0.0
    rep_g = (rep_gl + rep_gv) / 2.0
    prob_g_poisson = mp["po15"]
    ok_g = (prob_g_poisson >= 80.0) and (rep_gl >= 75.0 and rep_gv >= 75.0) and (rep_g >= 82.0)

    c_tot_l = [a + b for a, b in zip(dl["cf"], dl["cc"])]
    c_tot_v = [a + b for a, b in zip(dv["cf"], dv["cc"])]
    ok_c, um_c, rep_c, rep_cl, rep_cv = False, 6.5, 0.0, 0.0, 0.0
    if len(c_tot_l) > 0 and len(c_tot_v) > 0:
        margen_bn = 1.25 if volatilidad_cor > 3.2 else 1.18
        um_c = min(6.5, math.floor((cor_tot / margen_bn) * 2.0) / 2.0)
        rep_cl = float(np.mean([1 if x > um_c else 0 for x in c_tot_l])) * 100.0
        rep_cv = float(np.mean([1 if x > um_c else 0 for x in c_tot_v])) * 100.0
        rep_c = (rep_cl + rep_cv) / 2.0
        ok_c = (rep_cl >= 75.0 and rep_cv >= 75.0) and (rep_c >= 80.0)

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, volatilidad_cor, um_c)

    brecha_ifr = ifr_l - ifr_v
    ok_1x = (brecha_ifr >= 16.0) and (mp["p1x"] >= 81.0) and ("Final" not in contexto)
    ok_x2 = (brecha_ifr <= -25.0) and (mp["px2"] >= 83.0) and ("Final" not in contexto)
    ok_1x2 = ok_1x or ok_x2

    return {
        "dl": dl, "dv": dv, "lam_l": lam_l, "lam_v": lam_v, "goles_tot": goles_tot, "mp": mp, "mc": mc,
        "rem_tot": rem_tot, "sot_tot": sot_tot, "cor_tot": cor_tot, "tar_tot": tar_tot, "vol_cor": volatilidad_cor,
        "rf_l": rf_l, "rf_v": rf_v, "cf_l": cf_l, "cf_v": cf_v,
        "ifr_l": ifr_l, "ifr_v": ifr_v, "ipa_l": ipa_l, "ipa_v": ipa_v, "ica_l": ica_l, "ica_v": ica_v,
        "um_g": um_g, "rep_g": rep_g, "rep_gl": rep_gl, "rep_gv": rep_gv, "prob_g_poisson": prob_g_poisson, "ok_g": ok_g,
        "um_c": um_c, "rep_c": rep_c, "rep_cl": rep_cl, "rep_cv": rep_cv, "ok_c": ok_c,
        "brecha_ifr": brecha_ifr, "ok_1x": ok_1x, "ok_x2": ok_x2, "ok_1x2": ok_1x2
    }

def dibujar_cancha_tactica(local, visita, res, info_espn):
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(8, 4.6))
    fig.patch.set_facecolor("#050505")
    ax.set_facecolor("#07140b")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")

    cancha = patches.Rectangle((4, 4), 92, 54, linewidth=1.5, edgecolor="#00ff41", facecolor="none", alpha=0.55)
    ax.add_patch(cancha)
    ax.plot([50, 50], [4, 58], color="#00ff41", linewidth=1.2, alpha=0.55)
    circ = patches.Circle((50, 31), 8, linewidth=1.2, edgecolor="#00ff41", facecolor="none", alpha=0.55)
    ax.add_patch(circ)
    ax.add_patch(patches.Rectangle((4, 17), 12, 28, linewidth=1.2, edgecolor="#00ff41", facecolor="none", alpha=0.55))
    ax.add_patch(patches.Rectangle((84, 17), 12, 28, linewidth=1.2, edgecolor="#00ff41", facecolor="none", alpha=0.55))

    ax.text(50, 62, f"ARBITRO: {info_espn['arbitro']}  |  xG: {res['lam_l']:.2f} - {res['lam_v']:.2f}", color="#fde047", fontsize=9.5, fontweight="bold", ha="center")

    xi_l = info_espn.get("xi_l", [])
    xi_v = info_espn.get("xi_v", [])

    if len(xi_l) >= 11 and len(xi_v) >= 11:
        pos_l = [(9, 31), (20, 50), (20, 37), (20, 25), (20, 12), (33, 45), (33, 31), (33, 17), (44, 47), (44, 31), (44, 15)]
        pos_v = [(91, 31), (80, 50), (80, 37), (80, 25), (80, 12), (67, 45), (67, 31), (67, 17), (56, 47), (56, 31), (56, 15)]
        for (x, y), nom in zip(pos_l, xi_l[:11]):
            ax.plot(x, y, "o", color="#00ff41", markersize=6)
            ax.text(x, y - 2.6, nom[:10], color="#e5e7eb", fontsize=7, ha="center", fontweight="bold")
        for (x, y), nom in zip(pos_v, xi_v[:11]):
            ax.plot(x, y, "o", color="#38bdf8", markersize=6)
            ax.text(x, y - 2.6, nom[:10], color="#e5e7eb", fontsize=7, ha="center", fontweight="bold")
    else:
        ax.add_patch(patches.Circle((25, 36), 6.5, color="#00ff41", alpha=0.22))
        ax.add_patch(patches.Circle((25, 36), 6.5, edgecolor="#00ff41", facecolor="none", linewidth=2))
        ax.text(25, 36, local[:3].upper(), color="#00ff41", fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(25, 25, f"{local}\nIFR: {res['ifr_l']:.0f} | IPA: {res['ipa_l']:.1f}", color="#e5e7eb", fontsize=9, fontweight="bold", ha="center", va="top")

        ax.add_patch(patches.Circle((75, 36), 6.5, color="#38bdf8", alpha=0.22))
        ax.add_patch(patches.Circle((75, 36), 6.5, edgecolor="#38bdf8", facecolor="none", linewidth=2))
        ax.text(75, 36, visita[:3].upper(), color="#38bdf8", fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(75, 25, f"{visita}\nIFR: {res['ifr_v']:.0f} | IPA: {res['ipa_v']:.1f}", color="#e5e7eb", fontsize=9, fontweight="bold", ha="center", va="top")
        ax.text(50, 13, "XI titulares oficiales aparecen en cancha 1h antes", color="#9ca3af", fontsize=7.5, ha="center")

    ax.text(50, 6.5, f"REMATES: {res['rem_tot']:.1f}  |  CORNERS: {res['cor_tot']:.1f}  |  TARJETAS: {res['tar_tot']:.1f}", color="#9ca3af", fontsize=8.5, ha="center")
    return fig

def render_card(titulo, pick, pct, aprobado, detalle, stake="", cuota_casa=0.0):
    badge = f'<span class="badge-ok">APROBADA - {stake}</span>' if aprobado else '<span class="badge-no">NO APROBADA</span>'
    card_class = "card-ok" if aprobado else "card-no"
    pick_class = "card-pick-ok" if aprobado else "card-pick-no"
    pct_class = "card-pct-ok" if aprobado else "card-pct-no"
    cuota_justa = 100.0 / max(pct, 1.0)
    cuota_valor = cuota_justa * 1.04
    ev_html = ""
    if aprobado:
        if cuota_casa > 1.0:
            prob_dec = pct / 100.0
            edge = ((prob_dec * cuota_casa) - 1.0) * 100.0
            kelly = max(0.0, ((prob_dec * (cuota_casa - 1.0)) - (1.0 - prob_dec)) / (cuota_casa - 1.0)) * 25.0
            if edge > 0:
                ev_html = f'<div class="card-ev">🔥 VALOR +EV: +{edge:.1f}% · Kelly 1/4: {min(4.0, kelly):.1f}% banca (Justa: {cuota_justa:.2f})</div>'
            else:
                ev_html = f'<div class="card-ev">⚠️ CUOTA RECORTADA ({cuota_casa:.2f} < Justa {cuota_justa:.2f})</div>'
        else:
            ev_html = f'<div class="card-ev">🎯 Cuota Justa: {cuota_justa:.2f} · Entrar si casa paga >= {cuota_valor:.2f}</div>'
    st.markdown(f"""
    <div class="{card_class}">
        <div class="card-row"><span class="card-title">{titulo}</span>{badge}</div>
        <div class="card-row"><span class="{pick_class}">{pick}</span><span class="{pct_class}">{pct:.0f}%</span></div>
        <div class="card-sub">{detalle}</div>
        {ev_html}
    </div>
    """, unsafe_allow_html=True)

st.title("🐺 LEVIATAN TLP 2027 · PRO")
st.caption("root@leviatan:~# XI en Cancha · Arbitro Live · Auditoria Total")

tab1, tab2, tab3, tab4 = st.tabs(["🔍 Buscador Pro", "🌐 Ficha Manual", "🗂️ Base Propia", "🧪 Backtest"])

with tab1:
    c_top1, c_top2 = st.columns([3, 1])
    with c_top1:
        st.caption("Escribi los equipos directo (detecta liga, XI y arbitro solo):")
    with c_top2:
        if st.button("🔄 Sync"):
            st.cache_data.clear()

    db_ligas = cargar_todas_las_ligas()

    c_in1, c_in2 = st.columns(2)
    with c_in1:
        txt_local = st.text_input("Equipo Local:", "Arsenal")
    with c_in2:
        txt_visita = st.text_input("Equipo Visita:", "Aston Villa")

    c_p1, c_p2 = st.columns(2)
    with c_p1:
        alineacion_sel = st.selectbox("Ajuste XI:", ["XI Titular Confirmado", "Rotacion / Suplentes (-12% gol)", "Bajas Clave en Defensa (+12% gol)"])
    with c_p2:
        arbitro_sel = st.selectbox("Ajuste Arbitro:", ["Normal / Promedio", "Tarjetero / Estricto (+25% tar)", "Permisivo / Fluido (+5% ritmo)"])

    c_p3, c_p4 = st.columns(2)
    with c_p3:
        contexto = st.selectbox("Contexto:", ["Liga Normal", "Final / Eliminatoria (-20% vol.)", "Asedio Local Top-5 vs Zona Baja"])
    with c_p4:
        bajas_fav = st.number_input("Bajas en favorito:", 0, 15, 0)

    with st.expander("💰 Comparador de Cuotas del Casino (+EV / Kelly)"):
        q1, q2, q3 = st.columns(3)
        cuota_g_in = q1.number_input("Cuota Over 1.5:", 0.0, 10.0, 0.0, step=0.05)
        cuota_c_in = q2.number_input("Cuota Corners:", 0.0, 10.0, 0.0, step=0.05)
        cuota_1x_in = q3.number_input("Cuota 1X / X2:", 0.0, 10.0, 0.0, step=0.05)

    if st.button("🚀 ESCANEAR Y EJECUTAR LEVIATAN", type="primary", use_container_width=True):
        enc_l = buscar_equipo_global(db_ligas, txt_local)
        enc_v = buscar_equipo_global(db_ligas, txt_visita)
        if not enc_l or not enc_v:
            st.error("No encontre uno de los equipos en las 14 ligas europeas (proba en 'Ficha Manual' para Egipto/Arabia/Copas).")
        else:
            nom_l, cod_l, lig_nom_l, perf_l, df_l = enc_l
            nom_v, cod_v, lig_nom_v, perf_v, df_v = enc_v
            es_interliga = cod_l != cod_v
            etiqueta_comp = f"🌐 CRUCE INTERLIGA: {lig_nom_l} vs {lig_nom_v}" if es_interliga else f"🏆 {lig_nom_l}"
            res = analizar_cruce_general(df_l, df_v, nom_l, nom_v, perf_l, perf_v, contexto, bajas_fav, alineacion_sel, arbitro_sel)
            info_espn = buscar_xi_arbitro_espn(cod_l, nom_l, nom_v)
            st.session_state["ultimo_analisis"] = {
                "liga": f"{cod_l}-{cod_v}" if es_interliga else cod_l,
                "etiqueta": etiqueta_comp,
                "fecha": datetime.date.today().strftime("%d/%m/%Y"),
                "partido": f"{nom_l} vs {nom_v}",
                "local": nom_l,
                "visita": nom_v,
                "res": res,
                "info_espn": info_espn
            }

    if "ultimo_analisis" in st.session_state:
        ua = st.session_state["ultimo_analisis"]
        res = ua["res"]
        mp = res["mp"]
        mc = res["mc"]
        nom_l, nom_v = ua["local"], ua["visita"]
        info_espn = ua.get("info_espn", {"arbitro": "Pendiente", "xi_l": [], "xi_v": []})

        st.markdown(f"""
        <div class="match-banner">
            <div style="font-size:11px; color:#00ff41; font-weight:800;">{ua['etiqueta']} · FECHA: {ua['fecha']}</div>
            <div style="font-size:18px; font-weight:900; color:#ffffff; margin-top:4px;">{nom_l}  🆚  {nom_v}</div>
            <div style="font-size:11px; color:#fde047; margin-top:4px;">Arbitro: {info_espn['arbitro']} · XI: {'Confirmados' if len(info_espn.get('xi_l',[]))>=11 else 'Pendiente 1h antes'}</div>
        </div>
        """, unsafe_allow_html=True)

        st.pyplot(dibujar_cancha_tactica(nom_l, nom_v, res, info_espn))

        m1, m2, m3 = st.columns(3)
        m1.metric("Poisson 1 / X / 2", f"{mp['p1']:.0f}% / {mp['px']:.0f}% / {mp['p2']:.0f}%", f"1X: {mp['p1x']:.0f}% · X2: {mp['px2']:.0f}%")
        m2.metric("Monte Carlo Combo", f"1X+O1.5: {mc['p_1x_o15']:.0f}%", f"1X+Cor: {mc['p_1x_cor']:.0f}%")
        m3.metric("Tarjetas Est.", f"{res['tar_tot']:.1f} amarillas", f"ICA: {res['ica_l']:.0f} vs {res['ica_v']:.0f}")

        st.subheader("Tarjetas + Seleccion de Lineas Apostadas")
        lineas_elegidas = []

        # 1. Goles
        lbl_g = f"Goles Over {res['um_g']}"
        render_card("GOLES TOTALES (PISO 1.5)", f"OVER {res['um_g']}", min(res["rep_g"], res["prob_g_poisson"]), res["ok_g"], f"Poisson: {res['prob_g_poisson']:.0f}% · Casa/Fuera ind.: {res['rep_gl']:.0f}% / {res['rep_gv']:.0f}%", "Stake 3%", cuota_g_in)
        if st.checkbox(f"Marcar apostada: {lbl_g}", value=res["ok_g"], key="chk_g"):
            lineas_elegidas.append(lbl_g)

        # 2. Corners
        lbl_c = f"Corners Over {res['um_c']}"
        render_card("CORNERS TOTALES (TECHO 6.5)", f"OVER {res['um_c']}", res["rep_c"], res["ok_c"], f"Monte Carlo: {mc['p_cor_mc']:.0f}% · Casa/Fuera ind.: {res['rep_cl']:.0f}% / {res['rep_cv']:.0f}%", "Stake 3%", cuota_c_in)
        if st.checkbox(f"Marcar apostada: {lbl_c}", value=res["ok_c"], key="chk_c"):
            lineas_elegidas.append(lbl_c)

        # 3. Goles 1T
        dl, dv = res["dl"], res["dv"]
        if len(dl["ht"]) > 0 and len(dv["ht"]) > 0:
            rep_ht = (float(np.mean(dl["ht"])) + float(np.mean(dv["ht"]))) * 50.0
            ok_ht = rep_ht >= (85.0 if "Final" in contexto else 80.0)
            render_card("GOLES 1ER TIEMPO", "OVER 0.5 1T", rep_ht, ok_ht, f"Gol antes del descanso en {rep_ht:.0f}% (casa/fuera)", "Stake 2%")
            if st.checkbox("Marcar apostada: Over 0.5 1T", value=ok_ht, key="chk_ht"):
                lineas_elegidas.append("Over 0.5 1T")

        # 4. Resultado 1X / X2 (siempre visible para permitir tildar manualmente aunque este bloqueado)
        fav_loc = res["brecha_ifr"] >= 0
        pick_1x2 = f"1X {nom_l}" if fav_loc else f"X2 {nom_v}"
        prob_1x2 = mp["p1x"] if fav_loc else mp["px2"]
        render_card("RESULTADO (DOBLE OPORTUNIDAD)", f"DOBLE OPORTUNIDAD {pick_1x2}", prob_1x2, res["ok_1x2"], f"Poisson-DC: {prob_1x2:.0f}% · Brecha IFR: {res['brecha_ifr']:+.0f} pts", "Stake 3%", cuota_1x_in)
        if st.checkbox(f"Marcar apostada: {pick_1x2}", value=res["ok_1x2"], key="chk_1x2"):
            lineas_elegidas.append(pick_1x2)

        extra_pick = st.text_input("Agregar otra linea manual (opcional):", "")
        if extra_pick.strip():
            lineas_elegidas.append(extra_pick.strip())

        # Boton APOSTADO siempre visible (haya o no lineas aprobadas)
        if st.button("✅ APOSTADO — GUARDAR EN AUDITORIA (1-CLIC)", type="primary", use_container_width=True):
            hoy_str = datetime.date.today().strftime("%Y-%m-%d")
            sel_final = " + ".join(lineas_elegidas) if len(lineas_elegidas) > 0 else "Apostado Manual (Sin linea tildada)"
            nueva_fila = pd.DataFrame([{
                "Fecha": hoy_str,
                "Liga": ua["liga"],
                "Partido": ua["partido"],
                "Seleccion": sel_final,
                "Marcador": "-",
                "Estado": "⏳ PENDIENTE"
            }])
            st.session_state.base_propia = pd.concat([nueva_fila, st.session_state.base_propia], ignore_index=True)
            st.success(f"Registrado en Base Propia: {ua['partido']} -> {sel_final}")

with tab2:
    st.subheader("Calculadora Ficha Web (Egipto / Arabia / Copas)")
    liga_w = st.text_input("Competicion:", "Egipto_Premier")
    eq_l_w = st.text_input("Local:", "Al-Masry")
    eq_v_w = st.text_input("Visita:", "El Gouna")
    perfil_w = st.selectbox("Perfil de Liga:", ["C", "B", "A"])
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        gfl_w = st.number_input("GF Local:", 0.0, 5.0, 1.18)
        gcl_w = st.number_input("GC Local:", 0.0, 5.0, 1.18)
        rl_w = st.number_input("Remates Local:", 0.0, 30.0, 10.8)
        cl_w = st.number_input("Corners Local:", 0.0, 15.0, 4.6)
    with c_w2:
        gfv_w = st.number_input("GF Visita:", 0.0, 5.0, 0.60)
        gcv_w = st.number_input("GC Visita:", 0.0, 5.0, 1.60)
        rv_w = st.number_input("Remates Visita:", 0.0, 30.0, 8.9)
        cv_w = st.number_input("Corners Visita:", 0.0, 15.0, 3.5)

    if st.button("⚡ Calcular Ficha Manual"):
        pw = PERFILES[perfil_w]
        gl_p = (calibrar(gfl_w, pw["g"]) * calibrar(gcv_w, pw["g"])) / pw["g"]
        gv_p = (calibrar(gfv_w, pw["g"]) * calibrar(gcl_w, pw["g"])) / pw["g"]
        mp_w = matriz_poisson_dc(gl_p, gv_p)
        ct_p = calibrar(cl_w, pw["c"]) + calibrar(cv_w, pw["c"])
        st.session_state["ultima_manual"] = {
            "liga": liga_w,
            "partido": f"{eq_l_w} vs {eq_v_w}",
            "resumen": f"1X: {mp_w['p1x']:.0f}% | O1.5: {mp_w['po15']:.0f}% | Cor: {ct_p:.1f}"
        }
        st.success(f"**{eq_l_w} vs {eq_v_w}:** Goles **{gl_p+gv_p:.2f}** | Poisson **1X: {mp_w['p1x']:.0f}% (Justa {100/max(mp_w['p1x'],1):.2f}) · X2: {mp_w['px2']:.0f}% · O1.5: {mp_w['po15']:.0f}% (Justa {100/max(mp_w['po15'],1):.2f})** | Corners: **{ct_p:.1f}**")

    if "ultima_manual" in st.session_state:
        um = st.session_state["ultima_manual"]
        pick_m = st.text_input("Seleccion apostada para guardar:", um["resumen"])
        if st.button("✅ APOSTADO — GUARDAR FICHA MANUAL", use_container_width=True):
            hoy_str = datetime.date.today().strftime("%Y-%m-%d")
            nueva_m = pd.DataFrame([{
                "Fecha": hoy_str,
                "Liga": um["liga"],
                "Partido": um["partido"],
                "Seleccion": pick_m,
                "Marcador": "-",
                "Estado": "⏳ PENDIENTE"
            }])
            st.session_state.base_propia = pd.concat([nueva_m, st.session_state.base_propia], ignore_index=True)
            st.success(f"Registrado en Base Propia: {um['partido']}")

with tab3:
    st.subheader("🗂️ Base Propia & Auditoria en Vivo")
    df_bp = st.session_state.base_propia
    cerradas = df_bp[df_bp["Estado"].isin(["✅ VERDE", "❌ ROJO"])]
    verdes = len(df_bp[df_bp["Estado"] == "✅ VERDE"])
    tasa_bp = (verdes / len(cerradas) * 100.0) if len(cerradas) > 0 else 0.0

    b1, b2, b3 = st.columns(3)
    b1.metric("Jugadas Cerradas", len(cerradas))
    b2.metric("Aciertos Verdes", verdes)
    b3.metric("Acierto Real", f"{tasa_bp:.1f}%")

    st.dataframe(df_bp, use_container_width=True)

    st.markdown("### Auditar Partido Pendiente / Cerrado")
    if len(df_bp) > 0:
        opciones_idx = [f"{i} | {r['Partido']} ({r['Seleccion']}) [{r['Estado']}]" for i, r in df_bp.iterrows()]
        sel_aud = st.selectbox("Elegi el partido a liquidar:", opciones_idx)
        idx_aud = int(sel_aud.split(" | ")[0])
        c_a1, c_a2 = st.columns(2)
        marc_aud = c_a1.text_input("Marcador Final (ej. 2-0):", df_bp.loc[idx_aud, "Marcador"])
        est_aud = c_a2.selectbox("Resultado Real:", ["✅ VERDE", "❌ ROJO", "⏳ PENDIENTE"])
        if st.button("✅ ACTUALIZAR AUDITORIA", type="primary", use_container_width=True):
            st.session_state.base_propia.loc[idx_aud, "Marcador"] = marc_aud
            st.session_state.base_propia.loc[idx_aud, "Estado"] = est_aud
            st.rerun()

    st.download_button("⬇️ Descargar CSV Base Propia", st.session_state.base_propia.to_csv(index=False).encode("utf-8"), "BASE_PROPIA_LEVIATAN.csv", "text/csv")

with tab4:
    st.subheader("🧪 Laboratorio de Backtest Masivo (Hasta 1.000 Partidos)")
    liga_bt = st.selectbox("Liga a auditar en frio:", list(LIGAS_COD.keys()), key="sel_bt")
    n_test = st.slider("Cantidad de partidos reales a evaluar:", 50, 1000, 500, step=50)

    if st.button("🔬 CORRER BACKTEST FRANCOTIRADOR (1.000 JUEGOS)", type="primary", use_container_width=True):
        cod_bt, perf_bt = LIGAS_COD[liga_bt]
        with st.spinner("Descargando 3 temporadas reales y auditando partido por partido..."):
            df_bt = cargar_csv_historico(cod_bt).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
            if len(df_bt) <= 40:
                st.warning("No hay suficientes partidos descargados para esta liga.")
            else:
                eval_n = min(n_test, len(df_bt) - 30)
                inicio = len(df_bt) - eval_n
                registros = []
                for idx in range(inicio, len(df_bt)):
                    df_pasado = df_bt.iloc[max(0, idx - 160):idx]
                    fila = df_bt.iloc[idx]
                    loc, vis = fila["HomeTeam"], fila["AwayTeam"]
                    g_real = float(fila["FTHG"]) + float(fila["FTAG"])
                    cor_real = (float(fila["HC"]) + float(fila["AC"])) if ("HC" in fila and pd.notna(fila["HC"])) else np.nan
                    res_1x2 = "1" if fila["FTHG"] > fila["FT
