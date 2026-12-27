import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import json
import io
import difflib
import unicodedata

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
    "Italia - Serie A": ("I1", "B"),
    "Italia - Serie B": ("I2", "C"),
    "Espana - LaLiga": ("SP1", "B"),
    "Espana - Segunda Division": ("SP2", "C"),
    "Alemania - Bundesliga": ("D1", "A"),
    "Alemania - 2. Bundesliga": ("D2", "A"),
    "Francia - Ligue 1": ("F1", "B"),
    "Francia - Ligue 2": ("F2", "C"),
    "Belgica - Pro League": ("B1", "A"),
    "Portugal - Primeira Liga": ("P1", "B"),
    "Paises Bajos - Eredivisie": ("N1", "A"),
    "Grecia - Super League": ("G1", "C"),
    "Turquia - Super Lig": ("T1", "B"),
    "Argentina - Liga Profesional": ("ARG", "C"),
    "Brasil - Serie A": ("BRA", "B"),
    "EE.UU. - MLS": ("USA", "A"),
    "Mexico - Liga MX": ("MEX", "B")
}

PRIORIDAD_LIGAS = [
    "E0", "SP1", "I1", "D1", "F1", "E1", "P1", "N1", "B1",
    "SC0", "T1", "G1", "I2", "SP2", "D2", "F2", "E2", "E3",
    "EC", "SC1", "SC2", "SC3", "ARG", "BRA", "USA", "MEX"
]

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
    "cambridge united": "cambridge", "huddersfield town": "huddersfield",
    "blackburn rovers": "blackburn", "preston north end": "preston",
    "stoke city": "stoke", "coventry city": "coventry", "norwich city": "norwich",
    "leicester city": "leicester", "ipswich town": "ipswich",
    "leeds united": "leeds", "west ham united": "west ham",
    "newcastle united": "newcastle", "tottenham hotspur": "tottenham",
    "hull city": "hull", "swansea city": "swansea", "cardiff city": "cardiff",
    "bristol city": "bristol city", "birmingham city": "birmingham",
    "oud-heverlee": "oud-heverlee leuven", "oh leuven": "oud-heverlee leuven",
    "union saint-gilloise": "union sg", "union sg": "union sg", "gilloise": "st. gilloise",
    "waasland-beveren": "waasland-beveren", "beveren": "waasland-beveren",
    "la louviere": "raal la louviere", "louviere": "raal la louviere",
    "standard liege": "standard", "standar": "standard",
    "inter milan": "inter", "ac milan": "milan", "hellas verona": "verona",
    "atletico madrid": "ath madrid", "athletic bilbao": "ath bilbao",
    "real betis": "betis", "real sociedad": "sociedad", "celta vigo": "celta",
    "sporting lisboa": "sp lisbon", "sporting cp": "sp lisbon", "braga": "sp braga",
    "basaksehir": "buyuksehyr", "river": "river plate", "boca": "boca juniors"
}

def _limpiar_txt(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def _normalizar_busqueda(texto, cod_liga=None):
    q = _limpiar_txt(texto)
    if not q:
        return q
    if q == "arsenal":
        return "arsenal sarandi" if cod_liga == "ARG" else "arsenal"
    if q in ALIAS_EQUIPOS:
        return ALIAS_EQUIPOS[q]
    for largo, corto in sorted(ALIAS_EQUIPOS.items(), key=lambda x: -len(x[0])):
        if largo in q:
            return corto
    return q

def obtener_colores_camiseta(equipo, es_local=True):
    e = _limpiar_txt(equipo)
    if any(k in e for k in ["arsenal", "liverpool", "man united", "bayern", "benfica", "nottingham", "charlton", "barnsley", "aberdeen", "galatasaray", "braga", "ajax", "standard", "river"]):
        return ("#DA291C", "#FFFFFF")
    if any(k in e for k in ["chelsea", "everton", "leicester", "rangers", "napoli", "inter", "cardiff", "huddersfield", "millwall", "portsmouth", "porto", "boca"]):
        return ("#034694", "#FFFFFF")
    if any(k in e for k in ["man city", "celta", "coventry", "wycombe"]):
        return ("#6CABDD", "#FFFFFF")
    if any(k in e for k in ["real madrid", "tottenham", "sevilla", "swansea", "preston", "derby", "leeds", "fulham", "feyenoord"]):
        return ("#FFFFFF", "#111827")
    if any(k in e for k in ["dortmund", "villarreal", "watford", "oxford", "norwich", "hull", "wolverhampton", "wolves", "fenerbahce", "union sg", "beveren"]):
        return ("#FDE100", "#111827")
    if any(k in e for k in ["celtic", "betis", "sporting", "sp lisbon", "plymouth", "hibernian", "louviere"]):
        return ("#00954C", "#FFFFFF")
    if any(k in e for k in ["juventus", "newcastle", "notts", "st mirren", "besiktas"]):
        return ("#111827", "#FFFFFF")
    return ("#2563EB", "#FFFFFF") if es_local else ("#DC2626", "#FFFFFF")

@st.cache_data(ttl=21600)
def cargar_csv_historico(cod):
    dfs = []
    dom = "https://football-data.co.uk"
    if cod in ["ARG", "BRA", "USA", "MEX"]:
        url = "/".join([dom, "new", f"{cod}.csv"])
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                txt = resp.read().decode("latin-1", errors="ignore")
            df_t = pd.read_csv(io.StringIO(txt), on_bad_lines="skip")
            ren = {"Home": "HomeTeam", "Away": "AwayTeam", "HG": "FTHG", "AG": "FTAG"}
            df_t = df_t.rename(columns=ren)
            if not df_t.empty and "HomeTeam" in df_t.columns:
                return df_t.tail(450)
        except Exception:
            return pd.DataFrame()
    for temp in ["2627", "2526", "2425"]:
        url = "/".join([dom, "mmz4281", temp, f"{cod}.csv"])
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                txt = resp.read().decode("latin-1", errors="ignore")
            df_t = pd.read_csv(io.StringIO(txt), on_bad_lines="skip")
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
def _buscar_en_competencia(df, cod, info, q_raw, q_alias):
    eqs = [str(e).strip() for e in pd.concat([df["HomeTeam"], df["AwayTeam"]]).dropna().unique()]
    mapa_limpio = {_limpiar_txt(e): e for e in eqs}
    if q_raw in mapa_limpio:
        eq = mapa_limpio[q_raw]
        return [(eq, cod, info["nombre"], info["perf"], df)]
    if q_alias in mapa_limpio:
        eq = mapa_limpio[q_alias]
        return [(eq, cod, info["nombre"], info["perf"], df)]
    hits = []
    for limpio, orig in mapa_limpio.items():
        if q_raw == "arsenal" and cod == "ARG" and "sarandi" in limpio:
            continue
        palabras = limpio.split()
        if q_alias == palabras[0] or (len(q_alias) >= 5 and q_alias in limpio):
            hits.append((orig, cod, info["nombre"], info["perf"], df))
    if hits:
        return hits
    cercanos = difflib.get_close_matches(q_alias, list(mapa_limpio.keys()), n=1, cutoff=0.80)
    if cercanos:
        eq = mapa_limpio[cercanos[0]]
        return [(eq, cod, info["nombre"], info["perf"], df)]
    return []

def buscar_equipo_global(db, consulta, cod_liga=None):
    q_raw = _limpiar_txt(consulta)
    if not q_raw:
        return None
    if cod_liga and cod_liga in db:
        q_alias = _normalizar_busqueda(q_raw, cod_liga)
        cands = _buscar_en_competencia(db[cod_liga]["df"], cod_liga, db[cod_liga], q_raw, q_alias)
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            return {"ambiguo": True, "candidatos": cands}
        return None

    orden_cods = [c for c in PRIORIDAD_LIGAS if c in db] + [c for c in db if c not in PRIORIDAD_LIGAS]
    exactos = []
    for cod in orden_cods:
        q_alias = _normalizar_busqueda(q_raw, cod)
        eqs = [str(e).strip() for e in pd.concat([db[cod]["df"]["HomeTeam"], db[cod]["df"]["AwayTeam"]]).dropna().unique()]
        for eq in eqs:
            el = _limpiar_txt(eq)
            if el in (q_raw, q_alias):
                if q_raw == "arsenal" and cod == "ARG" and "sarandi" in el:
                    continue
                exactos.append((eq, cod, db[cod]["nombre"], db[cod]["perf"], db[cod]["df"]))
    if len(exactos) == 1:
        return exactos[0]
    if len(exactos) > 1:
        return {"ambiguo": True, "candidatos": exactos}

    parciales = []
    for cod in orden_cods:
        q_alias = _normalizar_busqueda(q_raw, cod)
        parciales.extend(_buscar_en_competencia(db[cod]["df"], cod, db[cod], q_raw, q_alias))

    vistos = set()
    unicos = []
    for c in parciales:
        clave = (c[0], c[1])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(c)
    if len(unicos) == 1:
        return unicos[0]
    if len(unicos) > 1:
        return {"ambiguo": True, "candidatos": unicos}
    return None

SLUGS_ESPN = {
    "E0": "eng.1", "E1": "eng.2", "E2": "eng.3", "E3": "eng.4", "EC": "eng.5",
    "SC0": "sco.1", "SC1": "sco.2", "SC2": "sco.3", "SC3": "sco.4",
    "I1": "ita.1", "I2": "ita.2",
    "SP1": "esp.1", "SP2": "esp.2",
    "D1": "ger.1", "D2": "ger.2",
    "F1": "fra.1", "F2": "fra.2",
    "B1": "bel.1", "P1": "por.1", "N1": "ned.1", "G1": "gre.1", "T1": "tur.1",
    "ARG": "arg.1", "BRA": "bra.1", "USA": "usa.1", "MEX": "mex.1"
}

def _coincide_equipo_espn(nombre_csv, nombre_espn):
    a = _limpiar_txt(nombre_csv)
    b = _limpiar_txt(nombre_espn)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    tokens_a = {t for t in a.split() if len(t) >= 4 and t not in {"city", "united", "town", "club", "real", "sporting"}}
    tokens_b = {t for t in b.split() if len(t) >= 4 and t not in {"city", "united", "town", "club", "real", "sporting"}}
    if tokens_a and tokens_b and (tokens_a & tokens_b):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.78

@st.cache_data(ttl=600)
def buscar_xi_arbitro_espn(cod_liga, local, visita):
    slug = SLUGS_ESPN.get(cod_liga, "eng.1")
    base_api = "/".join(["https://espn.com", "apis", "site", "v2", "sports", "soccer", slug])
    url_sb = "/".join([base_api, "scoreboard"])
    res = {"arbitro": "Pendiente", "xi_l": [], "xi_v": [], "fecha_partido": datetime.datetime.now().strftime("%Y-%m-%d")}
    try:
        req = urllib.request.Request(url_sb, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        ev_id = None
        for ev in data.get("events", []):
            comps = ev.get("competitions", [])
            if not comps:
                continue
            competitors = comps[0].get("competitors", [])
            if len(competitors) < 2:
                continue
            espn_home, espn_away = "", ""
            for c in competitors:
                t_name = c.get("team", {}).get("displayName", "") or c.get("team", {}).get("shortDisplayName", "")
                if c.get("homeAway") == "home":
                    espn_home = t_name
                elif c.get("homeAway") == "away":
                    espn_away = t_name
            if _coincide_equipo_espn(local, espn_home) and _coincide_equipo_espn(visita, espn_away):
                ev_id = ev.get("id")
                res["fecha_partido"] = ev.get("date", "")[:10]
                break
        if ev_id:
            url_sum = "/".join([base_api, f"summary?event={ev_id}"])
            req2 = urllib.request.Request(url_sum, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req2, timeout=5) as resp2:
                sdata = json.loads(resp2.read().decode("utf-8"))
            offs = sdata.get("gameInfo", {}).get("officials", [])
            if offs:
                res["arbitro"] = offs[0].get("displayName", "Pendiente")
            rosters = sdata.get("rosters", [])
            for r in rosters[:2]:
                tm_nom = r.get("team", {}).get("displayName", "")
                ha = r.get("homeAway", "")
                es_loc = (ha == "home") or _coincide_equipo_espn(local, tm_nom)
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
    btts_si = float(mat[1:, 1:].sum()) * 100.0
    btts_no = 100.0 - btts_si
    return {
        "p1": p1, "px": px, "p2": p2,
        "p1x": p1 + px, "px2": px + p2,
        "p00": p00, "po05": po05, "po15": po15,
        "btts_si": btts_si, "btts_no": btts_no
    }

def simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c, n_sims=10000):
    rng = np.random.default_rng(123)
    gl = rng.poisson(max(0.05, lam_l), n_sims)
    gv = rng.poisson(max(0.05, lam_v), n_sims)
    gt = gl + gv
    sigma_c = max(1.8, vol_cor)
    ct = rng.normal(cor_tot, sigma_c, n_sims)
    mc_btts = float(np.mean((gl >= 1) & (gv >= 1))) * 100.0
    return {
        "mc_o15": float(np.mean(gt > 1.5)) * 100.0,
        "mc_1x": float(np.mean(gl >= gv)) * 100.0,
        "mc_x2": float(np.mean(gv >= gl)) * 100.0,
        "mc_cor": float(np.mean(ct > um_c)) * 100.0,
        "mc_btts_si": mc_btts,
        "mc_btts_no": 100.0 - mc_btts
    }
