import streamlit as st
import pandas as pd
import numpy as np
import math
import io
import datetime
import urllib.request
import json

COLORES_EQUIPOS = {
    "arsenal": ("#EF0107", "#FFFFFF"), "aston villa": ("#670E36", "#95BFE5"),
    "bournemouth": ("#DA291C", "#000000"), "brighton": ("#0057B8", "#FFFFFF"),
    "chelsea": ("#034694", "#FFFFFF"), "liverpool": ("#C8102E", "#FFFFFF"),
    "man city": ("#6CABDD", "#FFFFFF"), "man united": ("#DA291C", "#FBE122"),
    "tottenham": ("#FFFFFF", "#132257"), "hull": ("#F5A12D", "#000000"),
    "real madrid": ("#FFFFFF", "#FEBE10"), "barcelona": ("#A50044", "#004D98"),
    "inter": ("#010E80", "#000000"), "milan": ("#FB090B", "#000000"),
    "juventus": ("#FFFFFF", "#000000"), "bayern munich": ("#DC052D", "#FFFFFF"),
    "paris sg": ("#004170", "#DA291C"), "celtic": ("#018749", "#FFFFFF"),
    "rangers": ("#1B458F", "#FFFFFF"), "galatasaray": ("#A90432", "#FDB912"),
    "boca": ("#003B94", "#F3B229"), "river": ("#FFFFFF", "#E30613"),
    "racing": ("#6CABDD", "#FFFFFF"), "independiente": ("#E30613", "#FFFFFF"),
    "flamengo": ("#C8102E", "#000000"), "palmeiras": ("#006437", "#FFFFFF"),
}

CODIGOS = [
    ("Premier League (ENG)", "E0", "A", "eng.1"),
    ("Championship (ENG)", "E1", "B", "eng.2"),
    ("League One (ENG)", "E2", "B", "eng.3"),
    ("Premiership (SCO)", "SC0", "B", "sco.1"),
    ("Championship (SCO)", "SC1", "B", "sco.2"),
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

LIGAS_AMERICA = [
    ("Liga Profesional (ARG)", "ARG", "C", "arg.1"),
    ("Brasileirao Serie A (BRA)", "BRA", "B", "bra.1"),
    ("MLS (USA)", "USA", "A", "usa.1"),
    ("Liga MX (MEX)", "MEX", "A", "mex.1"),
]

BASE_FD = "https://www." + "football-data.co.uk/"
LIGAS_COD = {n: (c, p) for n, c, p, _ in CODIGOS}
ESPN_SLUGS = {c: s for _, c, _, s in (CODIGOS + LIGAS_AMERICA)}

PERFILES = {
    "A": {"g": 1.50, "r": 13.5, "sot": 4.8, "c": 5.2, "t": 2.1, "f": 11.5},
    "B": {"g": 1.35, "r": 12.0, "sot": 4.2, "c": 4.9, "t": 2.2, "f": 12.5},
    "C": {"g": 1.10, "r": 10.2, "sot": 3.5, "c": 4.5, "t": 2.5, "f": 13.5},
}

def obtener_colores_camiseta(equipo, es_local=True):
    q = equipo.strip().lower()
    for k, v in COLORES_EQUIPOS.items():
        if k in q or q in k: return v
    return ("#00ff41", "#ffffff") if es_local else ("#38bdf8", "#ffffff")

def leer_csv_web(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        raw = resp.read()
    for enc in ["utf-8-sig", "latin1"]:
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc, on_bad_lines="skip")
        except Exception:
            pass
    return pd.DataFrame()

@st.cache_data(ttl=3600)
def cargar_todas_las_ligas():
    db = {}
    for nom, cod, perf, _ in CODIGOS:
        for temp in ["2627", "2526"]:
            try:
                d = leer_csv_web(f"{BASE_FD}mmz4281/{temp}/{cod}.csv")
                if len(d) > 0 and "HomeTeam" in d.columns:
                    db[cod] = {"nombre": nom, "perfil": perf, "df": d}; break
            except Exception: pass
    for nom, cod, perf, _ in LIGAS_AMERICA:
        try:
            d = leer_csv_web(f"{BASE_FD}new/{cod}.csv")
            d.columns = [str(c).strip() for c in d.columns]
            ren = {}
            for c in d.columns:
                cl = c.lower()
                if cl in ["home", "hometeam"]: ren[c] = "HomeTeam"
                elif cl in ["away", "awayteam"]: ren[c] = "AwayTeam"
                elif cl in ["hg", "fthg"]: ren[c] = "FTHG"
                elif cl in ["ag", "ftag"]: ren[c] = "FTAG"
            d = d.rename(columns=ren)
            if {"HomeTeam", "AwayTeam", "FTHG", "FTAG"}.issubset(d.columns):
                d = d.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
                if len(d) > 0:
                    db[cod] = {"nombre": nom, "perfil": perf, "df": d.tail(500)}
        except Exception: pass
    return db

@st.cache_data(ttl=3600)
def cargar_csv_historico(cod):
    frames = []
    for temp in ["2425", "2526", "2627"]:
        try:
            frames.append(leer_csv_web(f"{BASE_FD}mmz4281/{temp}/{cod}.csv"))
        except Exception: pass
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

@st.cache_data(ttl=1800)
def obtener_atacantes_espn(slug, equipo_nombre, xg_eq, sot_eq):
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
                    nom = ath.get("displayName", "")
                    num = str(ath.get("jersey", ""))
                    st_dict = {}
                    for cat in ath.get("statistics", {}).get("splits", {}).get("categories", []):
                        for s in cat.get("stats", []): st_dict[s.get("name", "")] = float(s.get("value", 0))
                    app = max(st_dict.get("appearances", 0), 1.0)
                    sh = st_dict.get("totalShots", 0)
                    sot = st_dict.get("shotsOnTarget", 0)
                    gl = st_dict.get("totalGoals", 0)
                    if sh > 0 or sot > 0 or pos in ["F", "FW", "ST", "CF"]:
                        jugs.append({"num": num, "nom": nom, "pos": pos, "sh_p": sh / app, "sot_p": sot / app, "gl_p": gl / app, "apps": st_dict.get("appearances", 0)})
    except Exception:
        pass
    jugs = sorted(jugs, key=lambda x: (x["sot_p"] * 2.0 + x["sh_p"] + x["gl_p"] * 3.0), reverse=True)[:3]
    res_j = []
    pesos = [0.34, 0.24, 0.18]
    for i, j in enumerate(jugs):
        lam_sot = j["sot_p"] if j["apps"] >= 3 and j["sot_p"] > 0 else max(0.45, sot_eq * pesos[i])
        lam_rem = j["sh_p"] if j["apps"] >= 3 and j["sh_p"] > 0 else max(1.40, lam_sot * 2.4)
        lam_gl = j["gl_p"] if j["apps"] >= 3 and j["gl_p"] > 0 else max(0.18, xg_eq * pesos[i])
        p_1sot = (1.0 - math.exp(-lam_sot)) * 100.0
        p_2sot = (1.0 - math.exp(-lam_sot) * (1.0 + lam_sot)) * 100.0
        p_2rem = (1.0 - math.exp(-lam_rem) * (1.0 + lam_rem)) * 100.0
        p_gol = (1.0 - math.exp(-lam_gl)) * 100.0
        res_j.append({"num": j["num"], "nom": j["nom"], "pos": j["pos"], "p_1sot": p_1sot, "p_2sot": p_2sot, "p_2rem": p_2rem, "p_gol": p_gol})
    return res_j

def buscar_xi_arbitro_espn(cod_liga, local, visita):
    slug = ESPN_SLUGS.get(cod_liga, "eng.1")
    loc_q, vis_q = local.lower()[:5], visita.lower()[:5]
    base_e = "https://espn.com"
    tz_arg = datetime.timezone(datetime.timedelta(hours=-3))
    hoy = datetime.datetime.now(tz_arg)
    f_ini, f_fin = hoy.strftime("%Y%m%d"), (hoy + datetime.timedelta(days=10)).strftime("%Y%m%d")
    for sl in list(dict.fromkeys([slug, "uefa.champions", "conmebol.libertadores"])):
        try:
            req = urllib.request.Request(f"{base_e}{sl}/scoreboard?dates={f_ini}-{f_fin}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp: data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                teams = comp.get("competitors", [])
                if len(teams) < 2: continue
                t0, t1 = teams[0].get("team", {}).get("displayName", "").lower(), teams[1].get("team", {}).get("displayName", "").lower()
                if ((loc_q in t0) or (loc_q in t1)) and ((vis_q in t0) or (vis_q in t1)):
                    dt_str = ev.get("date", "")
                    f_arg = datetime.datetime.fromisoformat(dt_str.replace("Z", "+00:00")).astimezone(tz_arg).strftime("%d/%m/%Y · %H:%M ARG") if dt_str else "Prox. Fecha"
                    req2 = urllib.request.Request(f"{base_e}{sl}/summary?event={ev.get('id')}", headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req2, timeout=4) as resp2: sdata = json.loads(resp2.read().decode("utf-8"))
                    offs = sdata.get("gameInfo", {}).get("officials", [])
                    arb = offs[0].get("displayName", "No conf.") if offs else "No conf."
                    xi_l, xi_v = [], []
                    for ros in sdata.get("rosters", []):
                        tits = [(str(p.get("jersey", "")), p.get("athlete", {}).get("lastName", "")) for p in ros.get("roster", []) if p.get("starter")]
                        if ros.get("homeAway") == "home": xi_l = tits[:11]
                        elif ros.get("homeAway") == "away": xi_v = tits[:11]
                    return {"arbitro": arb, "xi_l": xi_l, "xi_v": xi_v, "fecha_partido": f_arg, "slug": sl}
        except Exception: pass
    return {"arbitro": "Pendiente (1h antes)", "xi_l": [], "xi_v": [], "fecha_partido": "Prox. Fecha", "slug": slug}

def buscar_equipo_global(db, texto):
    q = texto.strip().lower()
    for pref in ["afc ", "fc ", "ac ", "cf ", "cd ", "sc ", "ud ", "as ", "ss ", "ca "]:
        if q.startswith(pref): q = q[len(pref):].strip()
    if not q: return None
    for cod, info in db.items():
        for e in info["df"]["HomeTeam"].dropna().unique():
            if q == str(e).lower(): return (e, cod, info["nombre"], info["perfil"], info["df"])
    for cod, info in db.items():
        for e in info["df"]["HomeTeam"].dropna().unique():
            if q in str(e).lower(): return (e, cod, info["nombre"], info["perfil"], info["df"])
    prim = q.split()[0]
    if len(prim) >= 4:
        for cod, info in db.items():
            for e in info["df"]["HomeTeam"].dropna().unique():
                if prim in str(e).lower(): return (e, cod, info["nombre"], info["perfil"], info["df"])
    return None

def time_decay_anti_inflacion(serie, default_val=0.0, podar_max=None):
    s = pd.to_numeric(pd.Series(serie), errors="coerce").dropna().values
    if len(s) == 0: return float(default_val), 0.0, False
    if podar_max is not None: s = np.clip(s, None, podar_max)
    pesos = np.exp(np.linspace(-0.85, 0.0, len(s))); pesos /= pesos.sum()
    ewm_val, mediana, std_val = float(np.sum(s * pesos)), float(np.median(s)), float(np.std(s))
    return (mediana, std_val, True) if (mediana > 0 and (ewm_val - mediana) / mediana > 0.25) else (ewm_val, std_val, False)

def calibrar(val, media_liga):
    return (val * 0.80) + (media_liga * 0.20)

def matriz_poisson_dc(lam_l, lam_v, rho=-0.10):
    p_1, p_x, p_2, p_o05, p_o15, p_o25, p_00 = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for i in range(7):
        for j in range(7):
            prob = ((lam_l ** i) * math.exp(-lam_l) / math.factorial(i)) * ((lam_v ** j) * math.exp(-lam_v) / math.factorial(j))
            if i == 0 and j == 0: prob *= max(0.0, 1.0 - lam_l * lam_v * rho); p_00 = prob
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
    if tot > 0: p_1 /= tot; p_x /= tot; p_2 /= tot
    return {"p1": p_1*100.0, "px": p_x*100.0, "p2": p_2*100.0, "p1x": (p_1+p_x)*100.0, "px2": (p_2+p_x)*100.0, "po05": p_o05*100.0, "po15": p_o15*100.0, "po25": p_o25*100.0, "p00": p_00*100.0}

def simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c, n_sims=10000):
    rng = np.random.default_rng(42)
    sim_gl, sim_gv = rng.poisson(lam_l, n_sims), rng.poisson(lam_v, n_sims)
    if vol_cor > 0.5 and (vol_cor ** 2) > cor_tot:
        sim_cor = rng.negative_binomial(max(1.0, (cor_tot**2)/((vol_cor**2)-cor_tot)), cor_tot/(vol_cor**2), n_sims)
    else:
        sim_cor = rng.poisson(max(1.0, cor_tot), n_sims)
    return {"p_cor_mc": float(np.mean(sim_cor > um_c))*100.0, "p_1x_o15": float(np.mean((sim_gl >= sim_gv) & ((sim_gl + sim_gv) >= 2)))*100.0, "p_1x_cor": float(np.mean((sim_gl >= sim_gv) & (sim_cor > um_c)))*100.0}
