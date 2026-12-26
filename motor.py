import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json

LIGAS_COD = {
    "Inglaterra - Premier League": ("E0", "A"),
    "Inglaterra - Championship": ("E1", "B"),
    "Inglaterra - League One": ("E2", "B"),
    "Inglaterra - League Two": ("E3", "B"),
    "Inglaterra - National League": ("EC", "B"),
    "Escocia - Premiership": ("SC0", "A"),
    "Escocia - Championship": ("SC1", "B"),
    "Escocia - League One": ("SC2", "B"),
    "Escocia - League Two": ("SC3", "B"),
    "Espana - LaLiga": ("SP1", "B"),
    "Espana - Segunda Division": ("SP2", "C"),
    "Italia - Serie A": ("I1", "B"),
    "Italia - Serie B": ("I2", "C"),
    "Alemania - Bundesliga": ("D1", "A"),
    "Alemania - 2. Bundesliga": ("D2", "A"),
    "Francia - Ligue 1": ("F1", "B"),
    "Francia - Ligue 2": ("F2", "C"),
    "Portugal - Primeira Liga": ("P1", "B"),
    "Paises Bajos - Eredivisie": ("N1", "A"),
    "Belgica - Pro League": ("B1", "A"),
    "Grecia - Super League": ("G1", "C"),
    "Turquia - Super Lig": ("T1", "B"),
    "Argentina - Liga Profesional": ("ARG", "C"),
    "Brasil - Serie A": ("BRA", "B"),
    "EE.UU. - MLS": ("USA", "A"),
    "Mexico - Liga MX": ("MEX", "B")
}

PERFILES = {
    "A": {"g": 2.95, "r": 25.0, "sot": 8.6, "c": 10.4, "t": 3.8, "f": 22.0},
    "B": {"g": 2.55, "r": 23.0, "sot": 7.8, "c": 9.8,  "t": 4.6, "f": 25.0},
    "C": {"g": 2.15, "r": 20.5, "sot": 6.8, "c": 9.0,  "t": 5.3, "f": 28.0}
}

ALIAS_EQUIPOS = {
    "wolverhampton": "wolves", "queens park": "qpr", "west bromwich": "west brom",
    "sheffield wednesday": "sheffield weds", "sheffield utd": "sheffield united",
    "nottingham forest": "nott'm forest", "manchester united": "man united",
    "manchester city": "man city", "milton keynes": "mk dons", "afc wimbledon": "wimbledon",
    "oxford united": "oxford", "peterborough united": "peterborough",
    "cambridge united": "cambridge", "carlisle united": "carlisle",
    "colchester united": "colchester", "newport county": "newport",
    "harrogate town": "harrogate", "crawley town": "crawley",
    "swindon town": "swindon", "mansfield town": "mansfield",
    "shrewsbury town": "shrewsbury", "northampton town": "northampton",
    "rotherham united": "rotherham", "bolton wanderers": "bolton",
    "wycombe wanderers": "wycombe", "burton albion": "burton",
    "charlton athletic": "charlton", "lincoln city": "lincoln",
    "huddersfield town": "huddersfield", "blackburn rovers": "blackburn",
    "preston north end": "preston", "stoke city": "stoke",
    "coventry city": "coventry", "norwich city": "norwich",
    "leicester city": "leicester", "ipswich town": "ipswich",
    "leeds united": "leeds", "west ham united": "west ham",
    "newcastle united": "newcastle", "tottenham hotspur": "tottenham",
    "brighton & hove": "brighton", "crystal palace": "crystal palace",
    "aston villa": "aston villa", "dundee united": "dundee united",
    "st johnstone": "st johnstone", "st mirren": "st mirren",
    "heart of midlothian": "hearts", "hibernian": "hibernian",
    "inter milan": "inter", "ac milan": "milan", "hellas verona": "verona",
    "atletico madrid": "ath madrid", "athletic bilbao": "ath bilbao",
    "real betis": "betis", "real sociedad": "sociedad", "celta vigo": "celta"
}

def obtener_colores_camiseta(equipo, es_local=True):
    e = equipo.lower()
    if any(k in e for k in ["arsenal", "liverpool", "man united", "bayern", "benfica", "river", "independiente", "america", "chivas", "nottingham", "charlton", "barnsley", "aberdeen", "wrexham"]):
        return ("#DA291C", "#FFFFFF")
    if any(k in e for k in ["chelsea", "everton", "leicester", "ips", "rangers", "porto", "napoli", "lazio", "inter", "atalanta", "boca", "racing", "cruz azul", "cardiff", "huddersfield", "millwall", "portsmouth", "peterborough", "stockport", "dundee"]):
        return ("#034694", "#FFFFFF")
    if any(k in e for k in ["man city", "celta", "belgrano", "temperley", "coventry", "wycombe"]):
        return ("#6CABDD", "#FFFFFF")
    if any(k in e for k in ["real madrid", "tottenham", "sevilla", "valencia", "lyon", "olympique", "swansea", "preston", "derby", "leeds", "fulham", "bolton"]):
        return ("#FFFFFF", "#111827")
    if any(k in e for k in ["barcelona", "psg", "san lorenzo", "basel", "palace"]):
        return ("#004D98", "#A50044")
    if any(k in e for k in ["dortmund", "villarreal", "penarol", "defensa", "watford", "burton", "oxford", "norwich"]):
        return ("#FDE100", "#111827")
    if any(k in e for k in ["celtic", "betis", "sporting", "palmeiras", "ferro", "banfield", "plymouth", "hibernian", "yeovil"]):
        return ("#00954C", "#FFFFFF")
    if any(k in e for k in ["juventus", "newcastle", "santos", "atletico mg", "notts", "st mirren"]):
        return ("#111827", "#FFFFFF")
    return ("#2563EB", "#FFFFFF") if es_local else ("#DC2626", "#FFFFFF")

@st.cache_data(ttl=21600)
def cargar_csv_historico(cod):
    if cod in ["ARG", "BRA", "USA", "MEX"]:
        url = f"https://football-data.co.uk{cod}.csv"
        try:
            df = pd.read_csv(url, on_bad_lines="skip")
            ren = {"Home": "HomeTeam", "Away": "AwayTeam", "HG": "FTHG", "AG": "FTAG"}
            df = df.rename(columns=ren)
            return df.tail(450)
        except Exception:
            return pd.DataFrame()
    dfs = []
    for temp in ["2627", "2526", "2425"]:
        url = f"https://football-data.co.uk{temp}/{cod}.csv"
        try:
            df_t = pd.read_csv(url, on_bad_lines="skip")
            if not df_t.empty and "HomeTeam" in df_t.columns:
                dfs.append(df_t)
        except Exception:
            pass
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)

@st.cache_data(ttl=21600)
def cargar_todas_las_ligas():
    db = {}
    for nombre_l, (cod, perf) in LIGAS_COD.items():
        df = cargar_csv_historico(cod)
        if not df.empty and "HomeTeam" in df.columns:
            db[cod] = {"nombre": nombre_l, "perf": perf, "df": df}
    return db

def _normalizar_busqueda(texto):
    q = texto.strip().lower()
    for largo, corto in ALIAS_EQUIPOS.items():
        if largo in q:
            return corto
    return q

def buscar_equipo_global(db, consulta):
    q_raw = consulta.strip().lower()
    if not q_raw:
        return None
    q_alias = _normalizar_busqueda(q_raw)
    for q in ([q_alias, q_raw] if q_alias != q_raw else [q_raw]):
        for cod, info in db.items():
            df = info["df"]
            eqs = pd.concat([df["HomeTeam"], df["AwayTeam"]]).dropna().unique()
            for eq in eqs:
                if str(eq).lower() == q:
                    return (str(eq), cod, info["nombre"], info["perf"], df)
        for cod, info in db.items():
            df = info["df"]
            eqs = pd.concat([df["HomeTeam"], df["AwayTeam"]]).dropna().unique()
            for eq in eqs:
                if q in str(eq).lower():
                    return (str(eq), cod, info["nombre"], info["perf"], df)
    return None
SLUGS_ESPN = {
    "E0": "eng.1", "E1": "eng.2", "E2": "eng.3", "E3": "eng.4", "EC": "eng.5",
    "SC0": "sco.1", "SC1": "sco.2", "SC2": "sco.3", "SC3": "sco.4",
    "SP1": "esp.1", "SP2": "esp.2", "I1": "ita.1", "I2": "ita.2",
    "D1": "ger.1", "D2": "ger.2", "F1": "fra.1", "F2": "fra.2",
    "P1": "por.1", "N1": "ned.1", "B1": "bel.1", "G1": "gre.1",
    "T1": "tur.1", "ARG": "arg.1", "BRA": "bra.1", "USA": "usa.1", "MEX": "mex.1"
}

@st.cache_data(ttl=600)
def buscar_xi_arbitro_espn(cod_liga, local, visita):
    slug = SLUGS_ESPN.get(cod_liga, "eng.1")
    url_sb = f"https://espn.com{slug}/scoreboard"
    res = {"arbitro": "Pendiente", "xi_l": [], "xi_v": [], "fecha_partido": datetime.datetime.now().strftime("%Y-%m-%d")}
    ql, qv = local.lower()[:4], visita.lower()[:4]
    try:
        req = urllib.request.Request(url_sb, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ev_id = None
        for ev in data.get("events", []):
            nom = ev.get("name", "").lower()
            if ql in nom or qv in nom:
                ev_id = ev.get("id")
                res["fecha_partido"] = ev.get("date", "")[:10]
                break
        if ev_id:
            url_sum = f"https://espn.com{slug}/summary?event={ev_id}"
            req2 = urllib.request.Request(url_sum, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req2, timeout=5) as resp2:
                sdata = json.loads(resp2.read().decode("utf-8"))
            offs = sdata.get("gameInfo", {}).get("officials", [])
            if offs:
                res["arbitro"] = offs[0].get("displayName", "Pendiente")
            rosters = sdata.get("rosters", [])
            for idx_r, r in enumerate(rosters[:2]):
                tm_nom = r.get("team", {}).get("displayName", "").lower()
                es_loc = (ql in tm_nom) or (idx_r == 0 and qv not in tm_nom)
                lista = []
                for ath in r.get("roster", []):
                    if ath.get("starter", False):
                        a_info = ath.get("athlete", {})
                        num = str(a_info.get("jersey", ath.get("jersey", "")))
                        ape = a_info.get("shortName", a_info.get("displayName", "")).split()[-1]
                        lista.append((num, ape))
                if es_loc:
                    res["xi_l"] = lista[:11]
                else:
                    res["xi_v"] = lista[:11]
    except Exception:
        pass
    return res

def time_decay_anti_inflacion(serie, media_liga, min_muestra=4):
    if not serie:
        return media_liga, 1.0, 0
    arr = np.array(serie, dtype=float)
    n = len(arr)
    pesos = np.array([0.88 ** (n - 1 - i) for i in range(n)])
    pesos /= pesos.sum()
    media_pond = float(np.sum(arr * pesos))
    std_val = float(np.std(arr)) if n > 1 else 1.0
    if n < min_muestra:
        peso_real = n / float(min_muestra)
        media_pond = media_pond * peso_real + media_liga * (1.0 - peso_real)
    return media_pond, std_val, n

def calibrar(valor, media_liga, peso_regresion=0.18):
    return valor * (1.0 - peso_regresion) + media_liga * peso_regresion

def matriz_poisson_dc(lam_l, lam_v, rho=-0.10):
    max_g = 9
    mat = np.zeros((max_g, max_g))
    for i in range(max_g):
        p_i = (math.exp(-lam_l) * (lam_l ** i)) / math.factorial(i)
        for j in range(max_g):
            p_j = (math.exp(-lam_v) * (lam_v ** j)) / math.factorial(j)
            tau = 1.0
            if i == 0 and j == 0:
                tau = max(0.1, 1.0 - lam_l * lam_v * rho)
            elif i == 0 and j == 1:
                tau = 1.0 + lam_l * rho
            elif i == 1 and j == 0:
                tau = 1.0 + lam_v * rho
            elif i == 1 and j == 1:
                tau = max(0.1, 1.0 - rho)
            mat[i, j] = p_i * p_j * tau
    mat /= mat.sum()
    p1 = float(np.tril(mat, -1).sum()) * 100.0
    px = float(np.trace(mat)) * 100.0
    p2 = float(np.triu(mat, 1).sum()) * 100.0
    p00 = float(mat[0, 0]) * 100.0
    p10 = float(mat[1, 0] + mat[0, 1]) * 100.0
    po05 = 100.0 - p00
    po15 = 100.0 - p00 - p10
    return {
        "p1": p1, "px": px, "p2": p2,
        "p1x": p1 + px, "px2": px + p2,
        "p00": p00, "po05": po05, "po15": po15
    }

def simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c, n_sims=10000):
    rng = np.random.default_rng(123)
    gl = rng.poisson(max(0.05, lam_l), n_sims)
    gv = rng.poisson(max(0.05, lam_v), n_sims)
    gt = gl + gv
    sigma_c = max(1.8, vol_cor)
    ct = rng.normal(cor_tot, sigma_c, n_sims)
    return {
        "mc_o15": float(np.mean(gt > 1.5)) * 100.0,
        "mc_1x": float(np.mean(gl >= gv)) * 100.0,
        "mc_x2": float(np.mean(gv >= gl)) * 100.0,
        "mc_cor": float(np.mean(ct > um_c)) * 100.0
    }
