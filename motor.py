import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json

COLORES_EQUIPOS = {
    "arsenal": ("#EF0107", "#FFFFFF"),
    "aston villa": ("#670E36", "#95BFE5"),
    "bournemouth": ("#DA291C", "#000000"),
    "brentford": ("#E30613", "#FFFFFF"),
    "brighton": ("#0057B8", "#FFFFFF"),
    "chelsea": ("#034694", "#FFFFFF"),
    "crystal palace": ("#1B458F", "#C4122E"),
    "everton": ("#003399", "#FFFFFF"),
    "fulham": ("#FFFFFF", "#000000"),
    "liverpool": ("#C8102E", "#FFFFFF"),
    "man city": ("#6CABDD", "#FFFFFF"),
    "man united": ("#DA291C", "#FBE122"),
    "newcastle": ("#241F20", "#FFFFFF"),
    "nott'm forest": ("#DD0000", "#FFFFFF"),
    "tottenham": ("#FFFFFF", "#132257"),
    "west ham": ("#7A263A", "#1BB1E7"),
    "wolves": ("#FDB913", "#231F20"),
    "real madrid": ("#FFFFFF", "#FEBE10"),
    "barcelona": ("#A50044", "#004D98"),
    "ath madrid": ("#CB3524", "#FFFFFF"),
    "sevilla": ("#F43333", "#FFFFFF"),
    "betis": ("#0BB363", "#FFFFFF"),
    "sociedad": ("#0067B1", "#FFFFFF"),
    "villarreal": ("#FFE667", "#005187"),
    "inter": ("#010E80", "#000000"),
    "milan": ("#FB090B", "#000000"),
    "juventus": ("#FFFFFF", "#000000"),
    "napoli": ("#12A0D7", "#FFFFFF"),
    "roma": ("#8E1F2F", "#F0BC42"),
    "lazio": ("#87D8F7", "#FFFFFF"),
    "atalanta": ("#1E71B8", "#000000"),
    "bayern munich": ("#DC052D", "#FFFFFF"),
    "dortmund": ("#FDE100", "#000000"),
    "leverkusen": ("#E32221", "#000000"),
    "rb leipzig": ("#DD0741", "#FFFFFF"),
    "paris sg": ("#004170", "#DA291C"),
    "marseille": ("#2FAEE0", "#FFFFFF"),
    "lyon": ("#FFFFFF", "#DA291C"),
    "monaco": ("#E51B22", "#FFFFFF"),
    "benfica": ("#FF0000", "#FFFFFF"),
    "porto": ("#003893", "#FFFFFF"),
    "sp lisbon": ("#008057", "#FFFFFF"),
    "ajax": ("#D2122E", "#FFFFFF"),
    "psv": ("#ED1C24", "#FFFFFF"),
    "feyenoord": ("#EE1C25", "#FFFFFF"),
    "olympiakos": ("#D81E05", "#FFFFFF"),
    "panathinaikos": ("#007A33", "#FFFFFF"),
    "aek": ("#F7D117", "#000000"),
    "paok": ("#000000", "#FFFFFF"),
    "galatasaray": ("#A90432", "#FDB912"),
    "fenerbahce": ("#FFED00", "#002D72"),
    "besiktas": ("#FFFFFF", "#000000"),
    "hull": ("#F5A12D", "#000000"),
    "leicester": ("#003090", "#FDBE11"),
    "leeds": ("#FFFFFF", "#1D428A"),
    "norwich": ("#FFF200", "#00A650"),
}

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

def obtener_colores_camiseta(equipo, es_local=True):
    q = equipo.strip().lower()
    for k, v in COLORES_EQUIPOS.items():
        if k in q or q in k:
            return v
    return ("#00ff41", "#ffffff") if es_local else ("#38bdf8", "#ffffff")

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
                if ((loc_q in t0) or (loc_q in t1)) and ((vis_q in t0) or (vis_q in t1)):
                    dt_str = ev.get("date", "")
                    fecha_arg = "Prox. Fecha"
                    if dt_str:
                        dt_utc = datetime.datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                        dt_arg = dt_utc.astimezone(tz_arg)
                        fecha_arg = dt_arg.strftime("%d/%m/%Y · %H:%M ARG")
                    ev_id = ev.get("id")
                    url_s = f"{base_e}{sl}/summary?event={ev_id}"
                    req2 = urllib.request.Request(url_s, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req2, timeout=4) as resp2:
                        sdata = json.loads(resp2.read().decode("utf-8"))
                    offs = sdata.get("gameInfo", {}).get("officials", [])
                    arb = offs[0].get("displayName", "No conf.") if offs else "No conf."
                    xi_l, xi_v = [], []
                    for ros in sdata.get("rosters", []):
                        ha = ros.get("homeAway", "")
                        tits = [p.get("athlete", {}).get("lastName", "") for p in ros.get("roster", []) if p.get("starter")]
                        if ha == "home":
                            xi_l = tits[:11]
                        elif ha == "away":
                            xi_v = tits[:11]
                    return {"arbitro": arb, "xi_l": xi_l, "xi_v": xi_v, "fecha_partido": fecha_arg}
        except Exception:
            pass
    return {"arbitro": "Pendiente (1h antes)", "xi_l": [], "xi_v": [], "fecha_partido": "Prox. Fecha"}

def buscar_equipo_global(db, texto):
    q = texto.strip().lower()
    for pref in ["afc ", "fc ", "ac ", "cf ", "cd ", "sc ", "ud ", "as ", "ss "]:
        if q.startswith(pref):
            q = q[len(pref):].strip()
    if not q:
        return None
    for cod, info in db.items():
        for e in info["df"]["HomeTeam"].dropna().unique():
            if q == str(e).lower():
                return (e, cod, info["nombre"], info["perfil"], info["df"])
    for cod, info in db.items():
        for e in info["df"]["HomeTeam"].dropna().unique():
            if q in str(e).lower():
                return (e, cod, info["nombre"], info["perfil"], info["df"])
    primera = q.split()[0]
    if len(primera) >= 4:
        for cod, info in db.items():
            for e in info["df"]["HomeTeam"].dropna().unique():
                if primera in str(e).lower():
                    return (e, cod, info["nombre"], info["perfil"], info["df"])
    return None

def time_decay_anti_inflacion(serie, default_val=0.0, podar_max=None):
    s = pd.to_numeric(pd.Series(serie), errors="coerce").dropna().values
    if len(s) == 0:
        return float(default_val), 0.0, False
    if podar_max is not None:
        s = np.clip(s, None, podar_max)
    pesos = np.exp(np.linspace(-0.85, 0.0, len(s)))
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
    p_1, p_x, p_2, p_o05, p_o15, p_o25, p_00 = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for i in range(7):
        for j in range(7):
            prob = ((lam_l ** i) * math.exp(-lam_l) / math.factorial(i)) * ((lam_v ** j) * math.exp(-lam_v) / math.factorial(j))
            if i == 0 and j == 0:
                prob *= max(0.0, 1.0 - lam_l * lam_v * rho)
                p_00 = prob
            elif i == 1 and j == 0: prob *= max(0.0, 1.0 + lam_v * rho)
            elif i == 0 and j == 1: prob *= max(0.0, 1.0 + lam_l * rho)
            elif i == 1 and j == 1: prob *= max(0.0, 1.0 - rho)
            if i > j: p_1 += prob
            elif i == j: p_x += prob
            else: p_2 += prob
            if (i + j) >= 1: p_o05 += prob
            if (i + j) >= 2: p_o15 += prob
            if (i + j) >= 3: p_o25 += prob
    tot = p_1 + p_x + p_2
    if tot > 0:
        p_1 /= tot; p_x /= tot; p_2 /= tot
    return {
        "p1": p_1 * 100.0, "px": p_x * 100.0, "p2": p_2 * 100.0,
        "p1x": (p_1 + p_x) * 100.0, "px2": (p_2 + p_x) * 100.0,
        "po05": p_o05 * 100.0, "po15": p_o15 * 100.0, "po25": p_o25 * 100.0,
        "p00": p_00 * 100.0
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
    return {
        "p_cor_mc": float(np.mean(sim_cor > um_c)) * 100.0,
        "p_1x_o15": float(np.mean((sim_gl >= sim_gv) & ((sim_gl + sim_gv) >= 2))) * 100.0,
        "p_1x_cor": float(np.mean((sim_gl >= sim_gv) & (sim_cor > um_c))) * 100.0
    }
