import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json
import matplotlib.pyplot as plt
import matplotlib.patches as patches

st.set_page_config(
    page_title="LEVIATAN TLP 2027",
    page_icon="🐺",
    layout="centered"
)

CSS_KALI = """
<style>
.stApp {
    background-color: #000000;
    font-family: 'Courier New', monospace;
    color: #e5e7eb;
}
h1, h2, h3, p, label, .stMarkdown, button {
    font-family: 'Courier New', monospace !important;
    color: #e5e7eb !important;
}
.match-banner {
    background: #0d1117;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 14px;
    text-align: center;
    margin-bottom: 14px;
}
.card-ok {
    background-color: #050a07;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 4px;
    border: 1px solid #00ff41;
    border-left: 6px solid #00ff41;
}
.card-no {
    background-color: #0c0406;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 4px;
    border: 1px solid #7f1d1d;
    border-left: 6px solid #ff2a55;
}
.card-title {
    font-size: 11px;
    font-weight: 700;
    color: #9ca3af;
    text-transform: uppercase;
}
.card-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 4px;
}
.card-pick-ok {
    font-size: 18px;
    font-weight: 800;
    color: #00ff41;
}
.card-pick-no {
    font-size: 18px;
    font-weight: 800;
    color: #ff2a55;
}
.card-pct-ok {
    font-size: 19px;
    font-weight: 800;
    color: #00ff41;
}
.card-pct-no {
    font-size: 19px;
    font-weight: 800;
    color: #ff2a55;
}
.card-sub {
    font-size: 12px;
    color: #cbd5e1;
    margin-top: 4px;
}
.card-ev {
    font-size: 11px;
    font-weight: 700;
    color: #00ff41;
    border: 1px dashed #00ff41;
    padding: 3px 8px;
    border-radius: 4px;
    margin-top: 6px;
    display: inline-block;
}
.badge-ok {
    color: #00ff41;
    border: 1px solid #00ff41;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 800;
}
.badge-no {
    color: #ff2a55;
    border: 1px solid #ff2a55;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 800;
}
</style>
"""
st.markdown(CSS_KALI, unsafe_allow_html=True)

CODIGOS = [
    ("Premier League (ENG)", "E0", "A", "eng.1"),
    ("Championship (ENG)", "E1", "B", "eng.2"),
    ("League One (ENG)", "E2", "B", "eng.3"),
    ("LaLiga (ESP)", "SP1", "B", "esp.1"),
    ("Segunda Div (ESP)", "SP2", "C", "esp.2"),
    ("Serie A (ITA)", "I1", "B", "ita.1"),
    ("Serie B (ITA)", "I2", "C", "ita.2"),
    ("Bundesliga (GER)", "D1", "A", "ger.1"),
    ("Ligue 1 (FRA)", "F1", "B", "fra.1"),
    ("Primeira Liga (POR)", "P1", "B", "por.1"),
    ("Eredivisie (NED)", "N1", "A", "ned.1"),
    ("Jupiler League (BEL)", "B1", "A", "bel.1"),
    ("Superliga (GRE)", "G1", "C", "gre.1"),
    ("Super Lig (TUR)", "T1", "A", "tur.1"),
]

BASE_FD = "https://www." + "football-data.co.uk/mmz4281/"
LIGAS_COD = {n: (c, p) for n, c, p, _ in CODIGOS}
ESPN_SLUGS = {c: s for _, c, _, s in CODIGOS}

PERFILES = {
    "A": {"g": 1.50, "r": 13.5, "sot": 4.8, "c": 5.2, "t": 2.1, "f": 11.5},
    "B": {"g": 1.35, "r": 12.0, "sot": 4.2, "c": 4.9, "t": 2.2, "f": 12.5},
    "C": {"g": 1.10, "r": 10.2, "sot": 3.5, "c": 4.5, "t": 2.5, "f": 13.5},
}

if "base_propia" not in st.session_state:
    st.session_state.base_propia = pd.DataFrame([
        {
            "Fecha": "2026-12-23",
            "Liga": "Egipto_Premier",
            "Partido": "Al-Masry vs El Gouna",
            "Seleccion": "1X Al-Masry",
            "Marcador": "5-2",
            "Estado": "VERDE"
        },
        {
            "Fecha": "2026-12-23",
            "Liga": "Escocia_Champ",
            "Partido": "Ayr United vs Morton",
            "Seleccion": "1X Ayr United",
            "Marcador": "1-0",
            "Estado": "VERDE"
        }
    ])


@st.cache_data(ttl=3600)
def cargar_todas_las_ligas():
    db = {}
    for nom, cod, perf, _ in CODIGOS:
        for temp in ["2627", "2526"]:
            try:
                url = BASE_FD + temp + "/" + cod + ".csv"
                d = pd.read_csv(url, encoding="latin1")
                if len(d) > 0 and "HomeTeam" in d.columns:
                    db[cod] = {"nombre": nom, "perfil": perf, "df": d}
                    break
            except Exception:
                pass
    return db


@st.cache_data(ttl=3600)
def cargar_csv_historico(cod):
    frames = []
    for temp in ["2425", "2526", "2627"]:
        try:
            url = BASE_FD + temp + "/" + cod + ".csv"
            d = pd.read_csv(url, encoding="latin1")
            frames.append(d)
        except Exception:
            pass
    if len(frames) == 0:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def buscar_xi_arbitro_espn(cod_liga, local, visita):
    slug = ESPN_SLUGS.get(cod_liga, "eng.1")
    slugs = [slug, "uefa.champions", "uefa.europa"]
    loc_q = local.lower()[:5]
    vis_q = visita.lower()[:5]
    base_e = "https://espn.com"
    tz_arg = datetime.timezone(datetime.timedelta(hours=-3))
    hoy = datetime.datetime.now(tz_arg)
    f_ini = hoy.strftime("%Y%m%d")
    f_fin = (hoy + datetime.timedelta(days=10)).strftime("%Y%m%d")
    for sl in slugs:
        try:
            url = f"{base_e}{sl}/scoreboard?dates={f_ini}-{f_fin}"
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                teams = comp.get("competitors", [])
                if len(teams) < 2:
                    continue
                t0 = teams[0].get("team", {}).get("displayName", "").lower()
                t1 = teams[1].get("team", {}).get("displayName", "").lower()
                ok_l = (loc_q in t0) or (loc_q in t1)
                ok_v = (vis_q in t0) or (vis_q in t1)
                if ok_l and ok_v:
                    dt_str = ev.get("date", "")
                    fecha_arg = "Prox. Fecha"
                    if dt_str:
                        dt_clean = dt_str.replace("Z", "+00:00")
                        dt_utc = datetime.datetime.fromisoformat(dt_clean)
                        dt_arg = dt_utc.astimezone(tz_arg)
                        fecha_arg = dt_arg.strftime("%d/%m/%Y · %H:%M ARG")
                    ev_id = ev.get("id")
                    url_s = f"{base_e}{sl}/summary?event={ev_id}"
                    req2 = urllib.request.Request(
                        url_s, headers={"User-Agent": "Mozilla/5.0"}
                    )
                    with urllib.request.urlopen(req2, timeout=4) as resp2:
                        sdata = json.loads(resp2.read().decode("utf-8"))
                    offs = sdata.get("gameInfo", {}).get("officials", [])
                    arb = offs[0].get("displayName", "No conf.") if offs else "No conf."
                    xi_l, xi_v = [], []
                    for ros in sdata.get("rosters", []):
                        ha = ros.get("homeAway", "")
                        tits = []
                        for p in ros.get("roster", []):
                            if p.get("starter"):
                                ath = p.get("athlete", {})
                                tits.append(ath.get("lastName", ""))
                        if ha == "home":
                            xi_l = tits[:11]
                        elif ha == "away":
                            xi_v = tits[:11]
                    return {
                        "arbitro": arb,
                        "xi_l": xi_l,
                        "xi_v": xi_v,
                        "fecha_partido": fecha_arg
                    }
        except Exception:
            pass
    return {
        "arbitro": "Pendiente (1h antes)",
        "xi_l": [],
        "xi_v": [],
        "fecha_partido": "Prox. Fecha"
    }


def buscar_equipo_global(db, texto):
    q = texto.strip().lower()
    prefs = ["afc ", "fc ", "ac ", "cf ", "cd ", "sc ", "ud ", "as ", "ss "]
    for pref in prefs:
        if q.startswith(pref):
            q = q[len(pref):].strip()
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
            pl = (lam_l ** i) * math.exp(-lam_l) / math.factorial(i)
            pv = (lam_v ** j) * math.exp(-lam_v) / math.factorial(j)
            prob = pl * pv
            if i == 0 and j == 0:
                prob *= max(0.0, 1.0 - lam_l * lam_v * rho)
            elif i == 1 and j == 0:
                prob *= max(0.0, 1.0 + lam_v * rho)
            elif i == 0 and j == 1:
                prob *= max(0.0, 1.0 + lam_l * rho)
            elif i == 1 and j == 1:
                prob *= max(0.0, 1.0 - rho)
            if i > j:
                p_1 += prob
            elif i == j:
                p_x += prob
            else:
                p_2 += prob
            if (i + j) >= 2:
                p_o15 += prob
            if (i + j) >= 3:
                p_o25 += prob
            if i >= 1 and j >= 1:
                p_btts += prob
    tot = p_1 + p_x + p_2
    if tot > 0:
        p_1 /= tot
        p_x /= tot
        p_2 /= tot
    return {
        "p1": p_1 * 100.0,
        "px": p_x * 100.0,
        "p2": p_2 * 100.0,
        "p1x": (p_1 + p_x) * 100.0,
        "px2": (p_2 + p_x) * 100.0,
        "po15": p_o15 * 100.0,
        "po25": p_o25 * 100.0,
        "pbtts": p_btts * 100.0,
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
    c1 = (sim_gl >= sim_gv) & ((sim_gl + sim_gv) >= 2)
    c2 = (sim_gl >= sim_gv) & (sim_cor > um_c)
    return {
        "p_cor_mc": p_cor_mc,
        "p_1x_o15": float(np.mean(c1)) * 100.0,
        "p_1x_cor": float(np.mean(c2)) * 100.0
    }


def extraer_condicion(sub, eq, es_local_fijo):
    gf, gc, rf, rc, sf, sc = [], [], [], [], [], []
    cf, cc, tf, ff, ht_gol, pts = [], [], [], [], [], []
    for _, r in sub.iterrows():
        g_f = float(r["FTHG"] if es_local_fijo else r["FTAG"])
        g_c = float(r["FTAG"] if es_local_fijo else r["FTHG"])
        gf.append(g_f)
        gc.append(g_c)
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
    return {
        "gf": gf, "gc": gc, "rf": rf, "rc": rc,
        "sf": sf, "sc": sc, "cf": cf, "cc": cc,
        "tf": tf, "ff": ff, "ht": ht_gol, "pts": pts
    }


def analizar_cruce_general(df_l, df_v, local, visita, perf_l, perf_v, contexto="Liga Normal", bajas_fav=0, alineacion="XI Titular", arbitro="Normal"):
    pl = PERFILES[perf_l]
    pv = PERFILES[perf_v]
    p_avg = {k: (pl[k] + pv[k]) / 2.0 for k in pl}

    sub_l = df_l[df_l["HomeTeam"] == local].tail(8)
    sub_v = df_v[df_v["AwayTeam"] == visita].tail(8)
    if len(sub_l) < 4:
        cond_l = (df_l["HomeTeam"] == local) | (df_l["AwayTeam"] == local)
        sub_l = df_l[cond_l].tail(8)
    if len(sub_v) < 4:
        cond_v = (df_v["HomeTeam"] == visita) | (df_v["AwayTeam"] == visita)
        sub_v = df_v[cond_v].tail(8)

    dl = extraer_condicion(sub_l, local, True)
    dv = extraer_condicion(sub_v, visita, False)

    gf_l, _, _ = time_decay_anti_inflacion(dl["gf"], pl["g"], podar_max=3)
    gc_l, _, _ = time_decay_anti_inflacion(dl["gc"], pl["g"], podar_max=3)
    gf_v, _, _ = time_decay_anti_inflacion(dv["gf"], pv["g"], podar_max=3)
    gc_v, _, _ = time_decay_anti_inflacion(dv["gc"], pv["g"], podar_max=3)

    lam_l = (calibrar(gf_l, pl["g"]) * calibrar(gc_v, pv["g"])) / p_avg["g"]
    lam_v = (calibrar(gf_v, pv["g"]) * calibrar(gc_l, pl["g"])) / p_avg["g"]

    if "Final" in contexto:
        lam_l *= 0.80
        lam_v *= 0.80
    if "Rotacion" in alineacion:
        lam_l *= 0.88
        lam_v *= 0.88
    elif "Bajas" in alineacion:
        lam_l *= 1.12
        lam_v *= 1.12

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
    r1 = (calibrar(rf_l, pl["r"]) * calibrar(rc_v, pv["r"])) / p_avg["r"]
    r2 = (calibrar(rf_v, pv["r"]) * calibrar(rc_l, pl["r"])) / p_avg["r"]
    rem_tot = (r1 + r2) * factor_pace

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
        c1 = (calibrar(cf_l, pl["c"]) * calibrar(cc_v, pv["c"])) / p_avg["c"]
        c2 = (calibrar(cf_v, pv["c"]) * calibrar(cc_l, pl["c"])) / p_avg["c"]
        cor_tot = (c1 + c2) * factor_pace

    tf_l, _, _ = time_decay_anti_inflacion(dl["tf"], pl["t"])
    tf_v, _, _ = time_decay_anti_inflacion(dv["tf"], pv["t"])
    mult_t = 1.25 if "Tarjetero" in arbitro else 1.0
    tar_tot = (calibrar(tf_l, pl["t"]) + calibrar(tf_v, pv["t"])) * mult_t

    ipo_l = sot_l + (cf_l * 0.25) + ((sot_l / max(rf_l, 1.0)) * 2.0)
    ipo_v = sot_v + (cf_v * 0.25) + ((sot_v / max(rf_v, 1.0)) * 2.0)
    ipa_l = (ipo_l + sc_v) / 2.0
    ipa_v = (ipo_v + sc_l) / 2.0
    ica_l = ((sot_l / max(rf_l, 1.0)) * 50.0) + ((lam_l / max(sot_l, 0.5)) * 50.0)
    ica_v = ((sot_v / max(rf_v, 1.0)) * 50.0) + ((lam_v / max(sot_v, 0.5)) * 50.0)

    c_h1 = (df_l["HomeTeam"] == local) & (df_l["AwayTeam"] == visita)
    c_h2 = (df_l["HomeTeam"] == visita) & (df_l["AwayTeam"] == local)
    h2h = df_l[c_h1 | c_h2].tail(5)
    h2h_pts_l, h2h_pts_v = 1.5, 1.5
    if len(h2h) > 0:
        pl_h, pv_h = [], []
        for _, r in h2h.iterrows():
            gl_h = float(r["FTHG"] if r["HomeTeam"] == local else r["FTAG"])
            gv_h = float(r["FTAG"] if r["HomeTeam"] == local else r["FTHG"])
            pl_h.append(3.0 if gl_h > gv_h else (1.0 if gl_h == gv_h else 0.0))
            pv_h.append(3.0 if gv_h > gl_h else (1.0 if gv_h == gl_h else 0.0))
        h2h_pts_l = float(np.mean(pl_h))
        h2h_pts_v = float(np.mean(pv_h))

    pts_l_avg = float(np.mean(dl["pts"])) if len(dl["pts"]) > 0 else 1.5
    pts_v_avg = float(np.mean(dv["pts"])) if len(dv["pts"]) > 0 else 1.5
    tend_l = (float(np.mean(dl["pts"][-3:])) * 2.0 + pts_l_avg) / 3.0 if len(dl["pts"]) >= 3 else pts_l_avg
    tend_v = (float(np.mean(dv["pts"][-3:])) * 2.0 + pts_v_avg) / 3.0 if len(dv["pts"]) >= 3 else pts_v_avg

    raw_l = (pts_l_avg / 3.0 * 35.0) + (tend_l / 3.0 * 30.0) + (h2h_pts_l / 3.0 * 20.0) + (min(ipa_l, 10.0) / 10.0 * 15.0)
    raw_v = (pts_v_avg / 3.0 * 35.0) + (tend_v / 3.0 * 30.0) + (h2h_pts_v / 3.0 * 20.0) + (min(ipa_v, 10.0) / 10.0 * 15.0)
    ifr_l = min(100.0, max(0.0, raw_l))
    ifr_v = min(100.0, max(0.0, raw_v))
    if bajas_fav >= 5:
        if ifr_l >= ifr_v:
            ifr_l = max(0.0, ifr_l - 15.0)
        else:
            ifr_v = max(0.0, ifr_v - 15.0)

    g_tot_l = [a + b for a, b in zip(dl["gf"], dl["gc"])]
    g_tot_v = [a + b for a, b in zip(dv["gf"], dv["gc"])]
    um_g = 1.5
    rep_gl = float(np.mean([1 if x > 1.5 else 0 for x in g_tot_l])) * 100.0 if len(g_tot_l) > 0 else 0.0
    rep_gv = float(np.mean([1 if x > 1.5 else 0 for x in g_tot_v])) * 100.0 if len(g_tot_v) > 0 else 0.0
    rep_g = (rep_gl + rep_gv) / 2.0
    prob_g_poisson = mp["po15"]
    ok_g = (prob_g_poisson >= 80.0) and (rep_gl >= 75.0) and (rep_gv >= 75.0) and (rep_g >= 82.0)

    c_tot_l = [a + b for a, b in zip(dl["cf"], dl["cc"])]
    c_tot_v = [a + b for a, b in zip(dv["cf"], dv["cc"])]
    ok_c, um_c, rep_c, rep_cl, rep_cv = False, 6.5, 0.0, 0.0, 0.0
    if len(c_tot_l) > 0 and len(c_tot_v) > 0:
        margen_bn = 1.25 if volatilidad_cor > 3.2 else 1.18
        um_c = min(6.5, math.floor((cor_tot / margen_bn) * 2.0) / 2.0)
        rep_cl = float(np.mean([1 if x > um_c else 0 for x in c_tot_l])) * 100.0
        rep_cv = float(np.mean([1 if x > um_c else 0 for x in c_tot_v])) * 100.0
        rep_c = (rep_cl + rep_cv) / 2.0
        ok_c = (rep_cl >= 75.0) and (rep_cv >= 75.0) and (rep_c >= 80.0)

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, volatilidad_cor, um_c)

    brecha_ifr = ifr_l - ifr_v
    ok_1x = (brecha_ifr >= 16.0) and (mp["p1x"] >= 81.0) and ("Final" not in contexto)
    ok_x2 = (brecha_ifr <= -25.0) and (mp["px2"] >= 83.0) and ("Final" not in contexto)
    ok_1x2 = ok_1x or ok_x2

    return {
        "dl": dl, "dv": dv, "lam_l": lam_l, "lam_v": lam_v,
        "goles_tot": goles_tot, "mp": mp, "mc": mc,
        "rem_tot": rem_tot, "sot_tot": sot_tot,
        "cor_tot": cor_tot, "tar_tot": tar_tot,
        "rf_l": rf_l, "rf_v": rf_v, "cf_l": cf_l, "cf_v": cf_v,
        "ifr_l": ifr_l, "ifr_v": ifr_v,
        "ipa_l": ipa_l, "ipa_v": ipa_v,
        "ica_l": ica_l, "ica_v": ica_v,
        "um_g": um_g, "rep_g": rep_g,
        "rep_gl": rep_gl, "rep_gv": rep_gv,
        "prob_g_poisson": prob_g_poisson, "ok_g": ok_g,
        "um_c": um_c, "rep_c": rep_c,
        "rep_cl": rep_cl, "rep_cv": rep_cv, "ok_c": ok_c,
        "brecha_ifr": brecha_ifr, "ok_1x": ok_1x,
        "ok_x2": ok_x2, "ok_1x2": ok_1x2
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

    titulo_c = f"ARB: {info_espn['arbitro']} | xG: {res['lam_l']:.2f} - {res['lam_v']:.2f}"
    ax.text(50, 62, titulo_c, color="#fde047", fontsize=9.5, fontweight="bold", ha="center")

    xi_l = info_espn.get("xi_l", [])
    xi_v = info_espn.get("xi_v", [])

    if len(xi_l) >= 11 and len(xi_v) >= 11:
        pos_l = [(9, 31), (20, 50), (20, 37), (20, 25), (20, 12), (33, 45), (33, 31), (33, 17), (44, 47), (44, 31), (44, 15)]
        pos_v = [(91, 31), (80, 50), (80, 37), (80, 25), (80, 12), (67, 45), (67, 31), (67, 17), (56, 47), (56, 31), (56, 15)]
        for (x, y), nom in zip(pos_l, xi_l[:11]):
            ax.plot(x, y, "o", color="#00ff41", markersize=6)
            ax.text(x, y - 2.6, nom[:10], color="#e5e7eb", fontsize=7, ha="center")
        for (x, y), nom in zip(pos_v, xi_v[:11]):
            ax.plot(x, y, "o", color="#38bdf8", markersize=6)
            ax.text(x, y - 2.6, nom[:10], color="#e5e7eb", fontsize=7, ha="center")
    else:
        ax.add_patch(patches.Circle((25, 36), 6.5, color="#00ff41", alpha=0.22))
        ax.text(25, 36, local[:3].upper(), color="#00ff41", fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(25, 25, f"{local}\nIFR: {res['ifr_l']:.0f} | IPA: {res['ipa_l']:.1f}", color="#e5e7eb", fontsize=9, ha="center", va="top")

        ax.add_patch(patches.Circle((75, 36), 6.5, color="#38bdf8", alpha=0.22))
        ax.text(75, 36, visita[:3].upper(), color="#38bdf8", fontsize=13, fontweight="bold", ha="center", va="center")
        ax.text(75, 25, f"{visita}\nIFR: {res['ifr_v']:.0f} | IPA: {res['ipa_v']:.1f}", color="#e5e7eb", fontsize=9, ha="center", va="top")
        ax.text(50, 13, "XI oficiales aparecen 1h antes", color="#9ca3af", fontsize=7.5, ha="center")

    pie_c = f"REM: {res['rem_tot']:.1f} | COR: {res['cor_tot']:.1f} | TAR: {res['tar_tot']:.1f}"
    ax.text(50, 6.5, pie_c, color="#9ca3af", fontsize=8.5, ha="center")
    return fig


def render_card(titulo, pick, pct, aprobado, detalle, stake="", cuota_casa=0.0):
    badge = f'<span class="badge-ok">APROBADA - {stake}</span>' if aprobado else '<span class="badge-no">NO APROBADA</span>'
    c_cls = "card-ok" if aprobado else "card-no"
    p_cls = "card-pick-ok" if aprobado else "card-pick-no"
    pct_cls = "card-pct-ok" if aprobado else "card-pct-no"
    c_justa = 100.0 / max(pct, 1.0)
    c_valor = c_justa * 1.04
    ev_html = ""
    if aprobado:
        if cuota_casa > 1.0:
            p_dec = pct / 100.0
            edge = ((p_dec * cuota_casa) - 1.0) * 100.0
            if edge > 0:
                ev_html = f'<div class="card-ev">VALOR +EV: +{edge:.1f}% (Justa: {c_justa:.2f})</div>'
            else:
                ev_html = f'<div class="card-ev">CUOTA RECORTADA (Justa: {c_justa:.2f})</div>'
        else:
            ev_html = f'<div class="card-ev">Justa: {c_justa:.2f} | Valor: >= {c_valor:.2f}</div>'
    html = f"""
    <div class="{c_cls}">
        <div class="card-row"><span class="card-title">{titulo}</span>{badge}</div>
        <div class="card-row"><span class="{p_cls}">{pick}</span><span class="{pct_cls}">{pct:.0f}%</span></div>
        <div class="card-sub">{detalle}</div>
        {ev_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


st.title("🐺 LEVIATAN TLP 2027")
st.caption("root@leviatan:~# XI Live | Arbitro | Auditoria")

tab1, tab2, tab3, tab4 = st.tabs([
    "🔍 Buscador",
    "🌐 Manual",
    "🗂️ Base Propia",
    "🧪 Backtest"
])

with tab1:
    c_t1, c_t2 = st.columns([3, 1])
    with c_t1:
        st.caption("Escribi los equipos directo:")
    with c_t2:
        if st.button("🔄 Sync"):
            st.cache_data.clear()

    db_ligas = cargar_todas_las_ligas()

    c_in1, c_in2 = st.columns(2)
    with c_in1:
        txt_local = st.text_input("Local:", "Arsenal")
    with c_in2:
        txt_visita = st.text_input("Visita:", "Aston Villa")

    c_p1, c_p2 = st.columns(2)
    with c_p1:
        alin_sel = st.selectbox("Ajuste XI:", ["XI Titular", "Rotacion (-12%)", "Bajas Def (+12%)"])
    with c_p2:
        arb_sel = st.selectbox("Ajuste Arbitro:", ["Normal", "Tarjetero (+25%)", "Permisivo (+5%)"])

    c_p3, c_p4 = st.columns(2)
    with c_p3:
        contexto = st.selectbox("Contexto:", ["Liga Normal", "Final (-20%)", "Asedio Local"])
    with c_p4:
        bajas_fav = st.number_input("Bajas fav:", 0, 15, 0)

    with st.expander("💰 Comparador de Cuotas (+EV)"):
        q1, q2, q3 = st.columns(3)
        cuota_g_in = q1.number_input("Cuota O1.5:", 0.0, 10.0, 0.0, step=0.05)
        cuota_c_in = q2.number_input("Cuota Cor:", 0.0, 10.0, 0.0, step=0.05)
        cuota_1x_in = q3.number_input("Cuota 1X/X2:", 0.0, 10.0, 0.0, step=0.05)

    if st.button("🚀 ESCANEAR Y EJECUTAR", type="primary", use_container_width=True):
        enc_l = buscar_equipo_global(db_ligas, txt_local)
        enc_v = buscar_equipo_global(db_ligas, txt_visita)
        if not enc_l or not enc_v:
            st.error("Equipo no encontrado en ligas auto (usa pestaña Manual).")
        else:
            nom_l, cod_l, lig_l, perf_l, df_l = enc_l
            nom_v, cod_v, lig_v, perf_v, df_v = enc_v
            es_inter = cod_l != cod_v
            etiq = f"INTERLIGA: {lig_l} vs {lig_v}" if es_inter else lig_l
            res = analizar_cruce_general(
                df_l, df_v, nom_l, nom_v, perf_l, perf_v,
                contexto, bajas_fav, alin_sel, arb_sel
            )
            info_e = buscar_xi_arbitro_espn(cod_l, nom_l, nom_v)
            st.session_state["ultimo_analisis"] = {
                "liga": f"{cod_l}-{cod_v}" if es_inter else cod_l,
                "etiqueta": etiq,
                "fecha": info_e.get("fecha_partido", "Prox. Fecha"),
                "partido": f"{nom_l} vs {nom_v}",
                "local": nom_l,
                "visita": nom_v,
                "res": res,
                "info_espn": info_e
            }

    if "ultimo_analisis" in st.session_state:
        ua = st.session_state["ultimo_analisis"]
        res = ua["res"]
        mp = res["mp"]
        mc = res["mc"]
        nom_l, nom_v = ua["local"], ua["visita"]
        info_e = ua.get("info_espn", {"arbitro": "Pendiente", "xi_l": [], "xi_v": []})

        banner = f"""
        <div class="match-banner">
            <div style="font-size:11px; color:#00ff41; font-weight:800;">{ua['etiqueta']} · {ua['fecha']}</div>
            <div style="font-size:18px; font-weight:900; color:#ffffff; margin-top:4px;">{nom_l} vs {nom_v}</div>
            <div style="font-size:11px; color:#fde047; margin-top:4px;">Arb: {info_e['arbitro']}</div>
        </div>
        """
        st.markdown(banner, unsafe_allow_html=True)
        st.pyplot(dibujar_cancha_tactica(nom_l, nom_v, res, info_e))

        m1, m2, m3 = st.columns(3)
        m1.metric("1 / X / 2", f"{mp['p1']:.0f}/{mp['px']:.0f}/{mp['p2']:.0f}%", f"1X: {mp['p1x']:.0f}%")
        m2.metric("MC Combo", f"1X+O1.5: {mc['p_1x_o15']:.0f}%", f"1X+Cor: {mc['p_1x_cor']:.0f}%")
        m3.metric("Tarjetas", f"{res['tar_tot']:.1f}", f"ICA: {res['ica_l']:.0f}-{res['ica_v']:.0f}")

        st.subheader("Seleccion de Lineas Apostadas")
        elegidas = []

        lbl_g = f"Goles Over {res['um_g']}"
        det_g = f"Poisson: {res['prob_g_poisson']:.0f}% · Ind: {res['rep_gl']:.0f}%/{res['rep_gv']:.0f}%"
        render_card("GOLES TOTALES", f"OVER {res['um_g']}", min(res["rep_g"], res["prob_g_poisson"]), res["ok_g"], det_g, "Stake 3%", cuota_g_in)
        if st.checkbox(f"Apostada: {lbl_g}", value=res["ok_g"], key="chk_g"):
            elegidas.append(lbl_g)

        lbl_c = f"Corners Over {res['um_c']}"
        det_c = f"MC: {mc['p_cor_mc']:.0f}% · Ind: {res['rep_cl']:.0f}%/{res['rep_cv']:.0f}%"
        render_card("CORNERS TOTALES", f"OVER {res['um_c']}", res["rep_c"], res["ok_c"], det_c, "Stake 3%", cuota_c_in)
        if st.checkbox(f"Apostada: {lbl_c}", value=res["ok_c"], key="chk_c"):
            elegidas.append(lbl_c)

        dl, dv = res["dl"], res["dv"]
        if len(dl["ht"]) > 0 and len(dv["ht"]) > 0:
            rep_ht = (float(np.mean(dl["ht"])) + float(np.mean(dv["ht"]))) * 50.0
            ok_ht = rep_ht >= (85.0 if "Final" in contexto else 80.0)
            render_card("GOLES 1ER TIEMPO", "OVER 0.5 1T", rep_ht, ok_ht, f"Gol 1T: {rep_ht:.0f}%", "Stake 2%")
            if st.checkbox("Apostada: Over 0.5 1T", value=ok_ht, key="chk_ht"):
                elegidas.append("Over 0.5 1T")

        fav_loc = res["brecha_ifr"] >= 0
        pick_1x2 = f"1X {nom_l}" if fav_loc else f"X2 {nom_v}"
        prob_1x2 = mp["p1x"] if fav_loc else mp["px2"]
        det_1x = f"Poisson: {prob_1x2:.0f}% · Brecha: {res['brecha_ifr']:+.0f}"
        render_card("DOBLE OPORTUNIDAD", pick_1x2, prob_1x2, res["ok_1x2"], det_1x, "Stake 3%", cuota_1x_in)
        if st.checkbox(f"Apostada: {pick_1x2}", value=res["ok_1x2"], key="chk_1x2"):
            elegidas.append(pick_1x2)

        extra_p = st.text_input("Otra linea manual (opcional):", "")
        if extra_p.strip():
            elegidas.append(extra_p.strip())

        if st.button("✅ APOSTADO — GUARDAR EN AUDITORIA", type="primary", use_container_width=True):
            sel_f = " + ".join(elegidas) if len(elegidas) > 0 else "Apostado Manual"
            nueva = pd.DataFrame([{
                "Fecha": ua["fecha"],
                "Liga": ua["liga"],
                "Partido": ua["partido"],
                "Seleccion": sel_f,
                "Marcador": "-",
                "Estado": "PENDIENTE"
            }])
            st.session_state.base_propia = pd.concat([nueva, st.session_state.base_propia], ignore_index=True)
            st.success(f"Guardado: {ua['partido']} -> {sel_f}")

with tab2:
    st.subheader("Calculadora Ficha Web")
    liga_w = st.text_input("Liga:", "Egipto_Premier")
    eq_l_w = st.text_input("Local:", "Al-Masry")
    eq_v_w = st.text_input("Visita:", "El Gouna")
    perfil_w = st.selectbox("Perfil:", ["C", "B", "A"])
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        gfl_w = st.number_input("GF Local:", 0.0, 5.0, 1.18)
        gcl_w = st.number_input("GC Local:", 0.0, 5.0, 1.18)
        rl_w = st.number_input("Rem Local:", 0.0, 30.0, 10.8)
        cl_w = st.number_input("Cor Local:", 0.0, 15.0, 4.6)
    with c_w2:
        gfv_w = st.number_input("GF Visita:", 0.0, 5.0, 0.60)
        gcv_w = st.number_input("GC Visita:", 0.0, 5.0, 1.60)
        rv_w = st.number_input("Rem Visita:", 0.0, 30.0, 8.9)
        cv_w = st.number_input("Cor Visita:", 0.0, 15.0, 3.5)

    if st.button("⚡ Calcular Ficha"):
        pw = PERFILES[perfil_w]
        gl_p = (calibrar(gfl_w, pw["g"]) * calibrar(gcv_w, pw["g"])) / pw["g"]
        gv_p = (calibrar(gfv_w, pw["g"]) * calibrar(gcl_w, pw["g"])) / pw["g"]
        mp_w = matriz_poisson_dc(gl_p, gv_p)
        ct_p = calibrar(cl_w, pw["c"]) + calibrar(cv_w, pw["c"])
        res_m = f"1X: {mp_w['p1x']:.0f}% | O1.5: {mp_w['po15']:.0f}% | Cor: {ct_p:.1f}"
        st.session_state["ultima_manual"] = {
            "liga": liga_w,
            "partido": f"{eq_l_w} vs {eq_v_w}",
            "resumen": res_m
        }
        st.success(f"{eq_l_w} vs {eq_v_w}: Goles {gl_p+gv_p:.2f} | {res_m}")

    if "ultima_manual" in st.session_state:
        um = st.session_state["ultima_manual"]
        pick_m = st.text_input("Linea apostada:", um["resumen"])
        if st.button("✅ APOSTADO — GUARDAR MANUAL", use_container_width=True):
            tz_arg = datetime.timezone(datetime.timedelta(hours=-3))
            hoy_s = datetime.datetime.now(tz_arg).strftime("%Y-%m-%d")
            nueva_m = pd.DataFrame([{
                "Fecha": hoy_s,
                "Liga": um["liga"],
                "Partido": um["partido"],
                "Seleccion": pick_m,
                "Marcador": "-",
                "Estado": "PENDIENTE"
            }])
            st.session_state.base_propia = pd.concat([nueva_m, st.session_state.base_propia], ignore_index=True)
            st.success(f"Guardado: {um['partido']}")

with tab3:
    st.subheader("🗂️ Base Propia & Auditoria")
    df_bp = st.session_state.base_propia
    cerradas = df_bp[df_bp["Estado"].isin(["VERDE", "ROJO"])]
    verdes = len(df_bp[df_bp["Estado"] == "VERDE"])
    tasa_bp = (verdes / len(cerradas) * 100.0) if len(cerradas) > 0 else 0.0

    b1, b2, b3 = st.columns(3)
    b1.metric("Cerradas", len(cerradas))
    b2.metric("Verdes", verdes)
    b3.metric("Acierto %", f"{tasa_bp:.1f}%")

    st.dataframe(df_bp, use_container_width=True)

    if len(df_bp) > 0:
        opts = [f"{i} | {r['Partido']} ({r['Seleccion']})" for i, r in df_bp.iterrows()]
        sel_a = st.selectbox("Partido a liquidar:", opts)
        idx_a = int(sel_a.split(" | ")[0])
        ca1, ca2 = st.columns(2)
        marc_a = ca1.text_input("Marcador:", df_bp.loc[idx_a, "Marcador"])
        est_a = ca2.selectbox("Estado:", ["VERDE", "ROJO", "PENDIENTE"])
        if st.button("✅ LIQUIDAR", type="primary", use_container_width=True):
            st.session_state.base_propia.loc[idx_a, "Marcador"] = marc_a
            st.session_state.base_propia.loc[idx_a, "Estado"] = est_a
            st.rerun()

    csv_b = st.session_state.base_propia.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Descargar CSV", csv_b, "BASE_PROPIA.csv", "text/csv")

with tab4:
    st.subheader("🧪 Backtest Masivo")
    liga_bt = st.selectbox("Liga:", list(LIGAS_COD.keys()), key="sel_bt")
    n_test = st.slider("Partidos:", 50, 1000, 500, step=50)

    if st.button("🔬 CORRER BACKTEST", type="primary", use_container_width=True):
        cod_bt, perf_bt = LIGAS_COD[liga_bt]
        with st.spinner("Auditando..."):
            df_raw = cargar_csv_historico(cod_bt)
            cols_req = ["HomeTeam", "AwayTeam", "FTHG", "FTAG"]
            df_bt = df_raw.dropna(subset=cols_req).reset_index(drop=True)
            if len(df_bt) <= 40:
                st.warning("Pocos datos.")
            else:
                eval_n = min(n_test, len(df_bt) - 30)
                inicio = len(df_bt) - eval_n
                regs = []
                for idx in range(inicio, len(df_bt)):
                    df_pas = df_bt.iloc[max(0, idx - 160):idx]
                    f = df_bt.iloc[idx]
                    loc = f["HomeTeam"]
                    vis = f["AwayTeam"]
                    hg = float(f["FTHG"])
                    ag = float(f["FTAG"])
                    g_r = hg + ag
                    has_c = ("HC" in f) and pd.notna(f["HC"])
                    c_r = (float(f["HC"]) + float(f["AC"])) if has_c else np.nan
                    r12 = "1" if hg > ag else ("X" if hg == ag else "2")
                    m_s = f"{int(hg)}-{int(ag)}"

                    r = analizar_cruce_general(
                        df_pas, df_pas, loc, vis, perf_bt, perf_bt
                    )
                    if r["ok_g"]:
                        regs.append({
                            "Partido": f"{loc} vs {vis}",
                            "Mercado": f"Goles Over {r['um_g']}",
                            "Real": m_s,
                            "Acierto": g_r > r["um_g"]
                        })
                    if r["ok_c"] and pd.notna(c_r):
                        regs.append({
                            "Partido": f"{loc} vs {vis}",
                            "Mercado": f"Corners Over {r['um_c']}",
                            "Real": f"{int(c_r)} cor",
                            "Acierto": c_r > r["um_c"]
                        })
                    if r["ok_1x"]:
                        regs.append({
                            "Partido": f"{loc} vs {vis}",
                            "Mercado": f"1X ({loc})",
                            "Real": m_s,
                            "Acierto": r12 in ["1", "X"]
                        })
                    elif r["ok_x2"]:
                        regs.append({
                            "Partido": f"{loc} vs {vis}",
                            "Mercado": f"X2 ({vis})",
                            "Real": m_s,
                            "Acierto": r12 in ["2", "X"]
                        })

                if len(regs) == 0:
                    st.info("0 aprobadas.")
                else:
                    df_r = pd.DataFrame(regs)
                    tasa = df_r["Acierto"].mean() * 100.0
                    cm1, cm2, cm3 = st.columns(3)
                    cm1.metric("Evaluados", eval_n)
                    cm2.metric("Aprobadas", len(df_r))
                    cm3.metric("Acierto %", f"{tasa:.1f}%")

                    res_m = df_r.groupby("Mercado")["Acierto"].agg(
                        ["count", "sum", "mean"]
                    ).reset_index()
                    res_m["%"] = (res_m["mean"] * 100).round(1)
                    res_m.columns = ["Mercado", "Jug", "Ok", "Med", "%"]
                    st.dataframe(
                        res_m[["Mercado", "Jug", "Ok", "%"]],
                        use_container_width=True
                    )
