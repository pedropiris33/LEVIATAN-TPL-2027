import streamlit as st
import pandas as pd
import numpy as np
import math
import datetime
import urllib.request
import urllib.parse
import json
import io
import time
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
    "Austria - Bundesliga": ("AUT", "A"),
    "Dinamarca - Superliga": ("DNK", "A"),
    "Suiza - Super League": ("SWZ", "A"),
    "Polonia - Ekstraklasa": ("POL", "B"),
    "Suecia - Allsvenskan": ("SWE", "A"),
    "Noruega - Eliteserien": ("NOR", "A"),
    "Argentina - Liga Profesional": ("ARG", "C"),
    "Brasil - Serie A": ("BRA", "B"),
    "EE.UU. - MLS": ("USA", "A"),
    "Mexico - Liga MX": ("MEX", "B")
}

SLUGS_ESPN = [
    "aus.1", "eng.1", "eng.2", "eng.3", "eng.4", "eng.5", "esp.1", "esp.2",
    "ita.1", "ita.2", "ita.3", "ger.1", "ger.2", "fra.1", "fra.2",
    "bel.1", "por.1", "por.2", "ned.1", "sco.1", "tur.1", "gre.1",
    "egy.1", "sau.1", "jpn.1", "kor.1", "chn.1", "rsa.1",
    "arg.1", "bra.1", "chi.1", "col.1", "uru.1", "par.1", "per.1", "ecu.1",
    "usa.1", "mex.1", "aut.1", "den.1", "sui.1", "swe.1", "nor.1", "pol.1",
    "uefa.champions", "uefa.europa", "uefa.europa.conf",
    "conmebol.libertadores", "conmebol.sudamericana", "afc.champions", "caf.champions"
]

PERFIL_SLUG_WEB = {
    "aus.1": "A", "ned.1": "A", "ger.1": "A", "ger.2": "A", "eng.1": "A",
    "bel.1": "A", "usa.1": "A", "aut.1": "A", "den.1": "A", "sui.1": "A",
    "swe.1": "A", "nor.1": "A", "jpn.1": "A", "uefa.champions": "A",
    "esp.1": "B", "ita.1": "B", "fra.1": "B", "por.1": "B", "bra.1": "B",
    "mex.1": "B", "tur.1": "B", "eng.2": "B", "eng.3": "B", "sau.1": "B",
    "chi.1": "B", "col.1": "B", "kor.1": "B", "conmebol.libertadores": "B",
    "egy.1": "C", "arg.1": "C", "ita.2": "C", "ita.3": "C", "esp.2": "C",
    "fra.2": "C", "gre.1": "C", "uru.1": "C", "par.1": "C", "per.1": "C",
    "ecu.1": "C", "rsa.1": "C", "conmebol.sudamericana": "C"
}

MAPA_LIGA_SLUG = {
    "E0": "eng.1", "E1": "eng.2", "E2": "eng.3", "E3": "eng.4", "EC": "eng.5",
    "SC0": "sco.1", "SC1": "sco.2", "SC2": "sco.3", "SC3": "sco.4",
    "I1": "ita.1", "I2": "ita.2", "SP1": "esp.1", "SP2": "esp.2",
    "D1": "ger.1", "D2": "ger.2", "F1": "fra.1", "F2": "fra.2",
    "B1": "bel.1", "P1": "por.1", "N1": "ned.1", "G1": "gre.1", "T1": "tur.1",
    "AUT": "aut.1", "DNK": "den.1", "SWZ": "sui.1", "POL": "pol.1",
    "SWE": "swe.1", "NOR": "nor.1", "ARG": "arg.1", "BRA": "bra.1",
    "USA": "usa.1", "MEX": "mex.1"
}

PRIORIDAD_LIGAS = [
    "E0", "SP1", "I1", "D1", "F1", "E1", "P1", "N1", "B1",
    "SC0", "T1", "G1", "I2", "SP2", "D2", "F2", "E2", "E3",
    "EC", "AUT", "DNK", "SWZ", "POL", "SWE", "NOR", "ARG", "BRA", "USA", "MEX"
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
    "crystal palace": "crystal palace", "aston villa": "aston villa",
    "kaa gent": "gent", "royal antwerp": "antwerp", "kv mechelen": "mechelen",
    "sv zulte waregem": "waregem", "zulte waregem": "waregem",
    "rsc anderlecht": "anderlecht", "club brugge": "club brugge",
    "cercle brugge": "cercle brugge", "krc genk": "genk", "fcv dender": "dender",
    "oud-heverlee": "oud-heverlee leuven", "oh leuven": "oud-heverlee leuven",
    "union saint-gilloise": "union sg", "union sg": "union sg", "gilloise": "st. gilloise",
    "waasland-beveren": "waasland-beveren", "beveren": "waasland-beveren",
    "la louviere": "raal la louviere", "louviere": "raal la louviere",
    "standard liege": "standard", "standar": "standard",
    "inter milan": "inter", "ac milan": "milan", "hellas verona": "verona",
    "uc sampdoria": "sampdoria", "ac pisa": "pisa", "cesena fc": "cesena",
    "atletico madrid": "ath madrid", "athletic bilbao": "ath bilbao",
    "real betis": "betis", "real sociedad": "sociedad", "celta vigo": "celta",
    "fc porto": "porto", "cd nacional madeira": "nacional", "nacional madeira": "nacional",
    "gil vicente fc": "gil vicente", "fc arouca": "arouca", "cs maritimo": "maritimo",
    "sc braga": "sp braga", "sporting lisboa": "sp lisbon", "sporting cp": "sp lisbon",
    "cd santa clara": "santa clara", "cf estrela": "estrela",
    "basaksehir": "buyuksehyr", "river": "river plate", "boca": "boca juniors",
    "mantova fc": "mantova", "calcio padova": "padova", "fc sudtirol": "sudtirol",
    "carrarese calcio": "carrarese", "us cremonese": "cremonese", "ascoli calcio": "ascoli"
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
    if any(k in e for k in ["arsenal", "liverpool", "man united", "bayern", "benfica", "nottingham", "braga", "ajax", "standard", "river"]):
        return ("#DA291C", "#FFFFFF")
    if any(k in e for k in ["chelsea", "everton", "leicester", "rangers", "napoli", "inter", "porto", "boca", "gent", "sampdoria", "melbourne"]):
        return ("#034694", "#FFFFFF")
    if any(k in e for k in ["man city", "celta", "coventry", "wycombe"]):
        return ("#6CABDD", "#FFFFFF")
    if any(k in e for k in ["real madrid", "tottenham", "sevilla", "swansea", "preston", "derby", "leeds", "fulham"]):
        return ("#FFFFFF", "#111827")
    if any(k in e for k in ["dortmund", "villarreal", "watford", "oxford", "norwich", "hull", "wolves", "fenerbahce", "union sg", "mechelen", "wellington"]):
        return ("#FDE100", "#111827")
    if any(k in e for k in ["celtic", "betis", "sporting", "sp lisbon", "plymouth", "hibernian"]):
        return ("#00954C", "#FFFFFF")
    if any(k in e for k in ["juventus", "newcastle", "notts", "besiktas"]):
        return ("#111827", "#FFFFFF")
    return ("#2563EB", "#FFFFFF") if es_local else ("#DC2626", "#FFFFFF")

@st.cache_data(ttl=21600, show_spinner=False)
def cargar_csv_historico(cod):
    dfs = []
    p = chr(46)
    dom = f"https://www{p}football-data{p}co{p}uk"
    if cod in ["ARG", "BRA", "USA", "MEX", "AUT", "DNK", "SWZ", "POL", "SWE", "NOR"]:
        url = f"{dom}/new/{cod}.csv"
        for _ in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=7) as resp:
                    txt = resp.read().decode("latin-1", errors="ignore")
                df_t = pd.read_csv(io.StringIO(txt), on_bad_lines="skip")
                ren = {"Home": "HomeTeam", "Away": "AwayTeam", "HG": "FTHG", "AG": "FTAG"}
                df_t = df_t.rename(columns=ren)
                if not df_t.empty and "HomeTeam" in df_t.columns:
                    return df_t.tail(1500)
            except Exception:
                time.sleep(0.3)
        return pd.DataFrame()
    for temp in ["2627", "2526", "2425", "2324"]:
        url = f"{dom}/mmz4281/{temp}/{cod}.csv"
        for _ in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=7) as resp:
                    txt = resp.read().decode("latin-1", errors="ignore")
                df_t = pd.read_csv(io.StringIO(txt), on_bad_lines="skip")
                if not df_t.empty and "HomeTeam" in df_t.columns:
                    dfs.append(df_t)
                    break
            except Exception:
                time.sleep(0.3)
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
def calcular_h2h_btts(df, local, visita):
    if df is None or df.empty or "HomeTeam" not in df.columns:
        return None, 0
    sub = df[((df["HomeTeam"] == local) & (df["AwayTeam"] == visita)) | ((df["HomeTeam"] == visita) & (df["AwayTeam"] == local))].tail(5)
    if sub.empty:
        return None, 0
    g_h = sub["FTHG"].dropna().tolist()
    g_a = sub["FTAG"].dropna().tolist()
    n = min(len(g_h), len(g_a))
    if n == 0:
        return None, 0
    hits = sum(1 for i in range(n) if g_h[i] > 0 and g_a[i] > 0)
    return round((hits / float(n)) * 100.0, 1), n

def _buscar_en_competencia(df, cod, info, q_raw, q_alias):
    eqs = [str(e).strip() for e in pd.concat([df["HomeTeam"], df["AwayTeam"]]).dropna().unique()]
    mapa_limpio = {_limpiar_txt(e): e for e in eqs}
    if q_raw in mapa_limpio:
        return [(mapa_limpio[q_raw], cod, info["nombre"], info["perf"], df)]
    if q_alias in mapa_limpio:
        return [(mapa_limpio[q_alias], cod, info["nombre"], info["perf"], df)]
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
        return [(mapa_limpio[cercanos[0]], cod, info["nombre"], info["perf"], df)]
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

def _coincide_equipo_espn(nombre_csv, nombre_espn):
    a = _limpiar_txt(nombre_csv)
    b = _limpiar_txt(nombre_espn)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    tokens_a = {t for t in a.split() if len(t) >= 4 and t not in {"city", "united", "town", "club", "real", "sporting", "calcio"}}
    tokens_b = {t for t in b.split() if len(t) >= 4 and t not in {"city", "united", "town", "club", "real", "sporting", "calcio"}}
    if tokens_a and tokens_b and (tokens_a & tokens_b):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.72

def _host_espn():
    p = chr(46)
    return f"https://site{p}api{p}espn{p}com"

def _api_football_get(endpoint):
    key = str(st.secrets.get("API_FOOTBALL_KEY", "")).strip()
    if not key:
        return None
    p = chr(46)
    url = f"https://v3{p}football{p}api-sports{p}io/{endpoint}"
    try:
        req = urllib.request.Request(url, headers={"x-apisports-key": key, "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

@st.cache_data(ttl=1800)
def obtener_cartelera_espn(cod_liga=None):
    slugs = [MAPA_LIGA_SLUG[cod_liga]] if (cod_liga and cod_liga in MAPA_LIGA_SLUG) else ["eng.1", "eng.2", "eng.3", "eng.4", "esp.1", "ita.1", "ita.2", "ger.1", "fra.1", "bel.1", "por.1", "ned.1", "arg.1", "bra.1", "uefa.champions"]
    host = _host_espn()
    partidos = []
    vistos = set()
    for slug in slugs:
        try:
            req = urllib.request.Request(f"{host}/apis/site/v2/sports/soccer/{slug}/scoreboard", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                comps = ev.get("competitions", [])
                if not comps:
                    continue
                competitors = comps[0].get("competitors", [])
                if len(competitors) < 2:
                    continue
                eh, ea = "", ""
                for c in competitors:
                    tn = c.get("team", {}).get("displayName", "")
                    if c.get("homeAway") == "home":
                        eh = tn
                    elif c.get("homeAway") == "away":
                        ea = tn
                if eh and ea:
                    dt_raw = ev.get("date", "")
                    hora_arg = ""
                    try:
                        dt_utc = datetime.datetime.strptime(dt_raw[:16], "%Y-%m-%dT%H:%M")
                        dt_ar = dt_utc - datetime.timedelta(hours=3)
                        hora_arg = dt_ar.strftime("%d/%m %H:%M hs")
                    except Exception:
                        hora_arg = dt_raw[:10]
                    clave = f"{_limpiar_txt(eh)}-{_limpiar_txt(ea)}"
                    if clave not in vistos:
                        vistos.add(clave)
                        partidos.append((f"[{hora_arg}] {eh} vs {ea} ({slug})", eh, ea))
        except Exception:
            continue

    if not cod_liga and str(st.secrets.get("API_FOOTBALL_KEY", "")).strip():
        hoy_str = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d")
        af_data = _api_football_get(f"fixtures?date={hoy_str}&status=NS-1H-HT-2H")
        if af_data and af_data.get("response"):
            for fx in af_data["response"][:80]:
                eh = fx.get("teams", {}).get("home", {}).get("name", "")
                ea = fx.get("teams", {}).get("away", {}).get("name", "")
                lg_n = fx.get("league", {}).get("name", "")
                ct_n = fx.get("league", {}).get("country", "")
                dt_raw = fx.get("fixture", {}).get("date", "")
                hora_arg = ""
                try:
                    dt_utc = datetime.datetime.strptime(dt_raw[:16], "%Y-%m-%dT%H:%M")
                    dt_ar = dt_utc - datetime.timedelta(hours=3)
                    hora_arg = dt_ar.strftime("%d/%m %H:%M hs")
                except Exception:
                    hora_arg = dt_raw[:10]
                clave = f"{_limpiar_txt(eh)}-{_limpiar_txt(ea)}"
                if eh and ea and clave not in vistos:
                    vistos.add(clave)
                    partidos.append((f"[{hora_arg}] {eh} vs {ea} ({ct_n}: {lg_n})", eh, ea))
    return partidos

@st.cache_data(ttl=600)
def buscar_contexto_espn(cod_liga, local, visita):
    slugs = [MAPA_LIGA_SLUG[cod_liga]] if cod_liga in MAPA_LIGA_SLUG else ([cod_liga] if "." in str(cod_liga) else SLUGS_ESPN)
    host = _host_espn()
    res = {
        "arbitro": "Pendiente", "xi_confirmado": False,
        "xi_l": [], "xi_v": [], "bajas_l": [], "bajas_v": [],
        "penal_of_l": 1.0, "penal_def_l": 1.0, "penal_of_v": 1.0, "penal_def_v": 1.0,
        "fecha_partido": datetime.datetime.now().strftime("%Y-%m-%d"),
        "slug_encontrado": slugs[0] if slugs else "eng.1",
        "racha_l": "", "racha_v": "", "tabla_l": "", "tabla_v": "", "h2h_web": []
    }
    for slug in slugs:
        base_api = f"{host}/apis/site/v2/sports/soccer/{slug}"
        try:
            req = urllib.request.Request(f"{base_api}/scoreboard", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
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
                    res["slug_encontrado"] = slug
                    break
            if ev_id:
                req2 = urllib.request.Request(f"{base_api}/summary?event={ev_id}", headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req2, timeout=4) as resp2:
                    sdata = json.loads(resp2.read().decode("utf-8"))
                offs = sdata.get("gameInfo", {}).get("officials", [])
                if offs:
                    res["arbitro"] = offs[0].get("displayName", "Pendiente")
                for r in sdata.get("rosters", [])[:2]:
                    tm_nom = r.get("team", {}).get("displayName", "")
                    es_loc = (r.get("homeAway") == "home") or _coincide_equipo_espn(local, tm_nom)
                    titulares, suplentes = [], []
                    for ath in r.get("roster", []):
                        a_info = ath.get("athlete", {})
                        num = str(a_info.get("jersey", ath.get("jersey", "")))
                        ape = a_info.get("shortName", a_info.get("displayName", "")).split()[-1]
                        pos = a_info.get("position", {}).get("abbreviation", "")
                        if ath.get("starter", False):
                            titulares.append((num, ape, pos))
                        else:
                            suplentes.append((num, ape, pos))
                    lista_final = titulares[:11] if len(titulares) >= 11 else (titulares + suplentes)[:11]
                    if es_loc:
                        res["xi_l"] = lista_final
                        if len(titulares) >= 11:
                            res["xi_confirmado"] = True
                    else:
                        res["xi_v"] = lista_final
                break
        except Exception:
            continue
    return res

@st.cache_data(ttl=1800)
def buscar_respaldo_web_espn(local, visita):
    host = _host_espn()
    for slug in SLUGS_ESPN:
        base_api = f"{host}/apis/site/v2/sports/soccer/{slug}"
        try:
            req = urllib.request.Request(f"{base_api}/scoreboard", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                comps = ev.get("competitions", [])
                if not comps:
                    continue
                competitors = comps[0].get("competitors", [])
                if len(competitors) < 2:
                    continue
                eh, ea, id_h, id_a = "", "", None, None
                for c in competitors:
                    t_obj = c.get("team", {})
                    t_name = t_obj.get("displayName", "")
                    if c.get("homeAway") == "home":
                        eh, id_h = t_name, t_obj.get("id")
                    elif c.get("homeAway") == "away":
                        ea, id_a = t_name, t_obj.get("id")
                if _coincide_equipo_espn(local, eh) and _coincide_equipo_espn(visita, ea):
                    def _hist_tm(tid):
                        gf, gc, pts_5 = [], [], []
                        r_s = urllib.request.Request(f"{base_api}/teams/{tid}/schedule", headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(r_s, timeout=4) as rs:
                            s_json = json.loads(rs.read().decode("utf-8"))
                        completados = [e_p for e_p in s_json.get("events", []) if e_p.get("competitions", [{}])[0].get("status", {}).get("type", {}).get("completed", False)]
                        for e_p in completados[-6:]:
                            cp = e_p.get("competitions", [{}])[0]
                            sc_v, opp_v = None, None
                            for cm in cp.get("competitors", []):
                                if str(cm.get("team", {}).get("id")) == str(tid):
                                    sc_v = float(cm.get("score", {}).get("value", 1))
                                else:
                                    opp_v = float(cm.get("score", {}).get("value", 1))
                            if sc_v is not None and opp_v is not None:
                                gf.append(sc_v)
                                gc.append(opp_v)
                                pts_5.append(3 if sc_v > opp_v else (1 if sc_v == opp_v else 0))
                        return gf, gc, pts_5
                    gfl, gcl, ptsl = _hist_tm(id_h)
                    gfv, gcv, ptsv = _hist_tm(id_a)
                    perf_w = PERFIL_SLUG_WEB.get(slug, "B")
                    if len(gfl) >= 2 and len(gfv) >= 2:
                        return {"ok": True, "slug": slug, "perf": perf_w, "local": eh, "visita": ea, "gfl": gfl, "gcl": gcl, "gfv": gfv, "gcv": gcv, "ptsl": ptsl, "ptsv": ptsv, "reml": [], "remv": [], "sotl": [], "sotv": [], "corl": [], "corv": []}
        except Exception:
            continue

    if str(st.secrets.get("API_FOOTBALL_KEY", "")).strip():
        def _buscar_af_tm(nombre_eq):
            q_enc = urllib.parse.quote(_limpiar_txt(nombre_eq))
            dt_t = _api_football_get(f"teams?search={q_enc}")
            if not dt_t or not dt_t.get("response"):
                palabras = [w for w in _limpiar_txt(nombre_eq).split() if len(w) >= 4]
                if palabras:
                    dt_t = _api_football_get(f"teams?search={urllib.parse.quote(palabras[0])}")
            if not dt_t or not dt_t.get("response"):
                return None, nombre_eq, "B"
            tm_obj = dt_t["response"][0]["team"]
            tid = tm_obj["id"]
            t_nom = tm_obj["name"]
            pais = _limpiar_txt(tm_obj.get("country", ""))
            perf_p = "C" if any(k in pais for k in ["egypt", "argentina", "greece", "uruguay"]) else ("A" if any(k in pais for k in ["australia", "germany", "netherlands", "england", "usa"]) else "B")
            return tid, t_nom, perf_p

        id_l, nom_l_af, perf_l_af = _buscar_af_tm(local)
        id_v, nom_v_af, _ = _buscar_af_tm(visita)
        if id_l and id_v:
            def _ultimos_af(tid):
                gf, gc, pts_a, rem_a, sot_a, cor_a = [], [], [], [], [], []
                fx_d = _api_football_get(f"fixtures?team={tid}&last=6&status=FT")
                if fx_d and fx_d.get("response"):
                    for f_item in reversed(fx_d["response"]):
                        is_h = (f_item["teams"]["home"]["id"] == tid)
                        gh = float(f_item["goals"]["home"] or 0)
                        ga = float(f_item["goals"]["away"] or 0)
                        g_f = gh if is_h else ga
                        g_c = ga if is_h else gh
                        gf.append(g_f)
                        gc.append(g_c)
                        pts_a.append(3 if g_f > g_c else (1 if g_f == g_c else 0))
                    for f_item in fx_d["response"][:3]:
                        fid = f_item["fixture"]["id"]
                        st_d = _api_football_get(f"fixtures/statistics?fixture={fid}")
                        if st_d and st_d.get("response"):
                            rt_j, st_j, ct_j = 0.0, 0.0, 0.0
                            for tm_st in st_d["response"]:
                                for item_s in tm_st.get("statistics", []):
                                    tp = item_s.get("type", "")
                                    vl = item_s.get("value") or 0
                                    if isinstance(vl, (int, float)):
                                        if tp == "Total Shots":
                                            rt_j += float(vl)
                                        elif tp == "Shots on Goal":
                                            st_j += float(vl)
                                        elif tp == "Corner Kicks":
                                            ct_j += float(vl)
                            if rt_j > 0:
                                rem_a.append(rt_j)
                            if st_j > 0:
                                sot_a.append(st_j)
                            if ct_j > 0:
                                cor_a.append(ct_j)
                return gf, gc, pts_a, rem_a, sot_a, cor_a

            gfl, gcl, ptsl, reml, sotl, corl = _ultimos_af(id_l)
            gfv, gcv, ptsv, remv, sotv, corv = _ultimos_af(id_v)
            if len(gfl) >= 2 and len(gfv) >= 2:
                return {"ok": True, "slug": "API-FOOTBALL", "perf": perf_l_af, "local": nom_l_af, "visita": nom_v_af, "gfl": gfl, "gcl": gcl, "gfv": gfv, "gcv": gcv, "ptsl": ptsl, "ptsv": ptsv, "reml": reml, "remv": remv, "sotl": sotl, "sotv": sotv, "corl": corl, "corv": corv}
    return {"ok": False}

def winsorizar_y_tendencia(serie, media_liga, min_muestra=4):
    if not serie:
        return media_liga, 1.0, 0
    arr = np.array(serie, dtype=float)
    n = len(arr)
    if n >= 4:
        q20, q80 = np.percentile(arr, [20, 80])
        med = float(np.median(arr))
        techo = max(med * 1.22, q80)
        piso = min(med * 0.78, q20)
        arr = np.clip(arr, piso, techo)
    pesos = np.array([0.88 ** (n - 1 - i) for i in range(n)])
    pesos /= pesos.sum()
    media_pond = float(np.sum(arr * pesos))
    if n >= 3:
        media_pond = media_pond * 0.65 + float(np.median(arr)) * 0.35
    std_val = float(np.std(arr)) if n > 1 else 1.0
    if n < min_muestra:
        peso_real = n / float(min_muestra)
        media_pond = media_pond * peso_real + media_liga * (1.0 - peso_real)
    return media_pond, std_val, n

def calibrar(valor, media_liga, peso_regresion=0.18):
    return valor * (1.0 - peso_regresion) + media_liga * peso_regresion

@st.cache_data(ttl=21600)
def ejecutar_backtesting_global(_db):
    tot = 0
    o15_ok, o15_n = 0, 0
    u35_ok, u35_n = 0, 0
    cor_o75_ok, cor_o75_n = 0, 0
    cor_u105_ok, cor_u105_n = 0, 0
    sot_o65_ok, sot_o65_n = 0, 0
    for cod, info in _db.items():
        df = info["df"].tail(250)
        if not {"FTHG", "FTAG"}.issubset(df.columns):
            continue
        g_tot = (df["FTHG"] + df["FTAG"]).dropna()
        tot += len(g_tot)
        o15_n += len(g_tot)
        o15_ok += int((g_tot > 1.5).sum())
        u35_n += len(g_tot)
        u35_ok += int((g_tot < 3.5).sum())
        if {"HC", "AC"}.issubset(df.columns):
            c_tot = (df["HC"] + df["AC"]).dropna()
            cor_o75_n += len(c_tot)
            cor_o75_ok += int((c_tot > 7.5).sum())
            cor_u105_n += len(c_tot)
            cor_u105_ok += int((c_tot < 10.5).sum())
        if {"HST", "AST"}.issubset(df.columns):
            s_tot = (df["HST"] + df["AST"]).dropna()
            sot_o65_n += len(s_tot)
            sot_o65_ok += int((s_tot > 6.5).sum())
    return {
        "total": tot,
        "o15": round((o15_ok / max(1, o15_n)) * 100.0, 1),
        "u35": round((u35_ok / max(1, u35_n)) * 100.0, 1),
        "cor_o75": round((cor_o75_ok / max(1, cor_o75_n)) * 100.0, 1),
        "cor_u105": round((cor_u105_ok / max(1, cor_u105_n)) * 100.0, 1),
        "sot_o65": round((sot_o65_ok / max(1, sot_o65_n)) * 100.0, 1)
    }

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
    p00_1t = math.exp(-(lam_l * 0.45 + lam_v * 0.45)) * 100.0
    po05_1t = 100.0 - p00_1t
    return {
        "p1": p1, "px": px, "p2": p2,
        "p1x": p1 + px, "px2": px + p2,
        "p00": p00, "po05": po05, "po15": po15,
        "btts_si": btts_si, "btts_no": btts_no,
        "po05_1t": po05_1t
    }

def simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c, n_sims=10000):
    rng = np.random.default_rng(123)
    gl = rng.poisson(max(0.05, lam_l), n_sims)
    gv = rng.poisson(max(0.05, lam_v), n_sims)
    gt = gl + gv
    gl_1t = rng.poisson(max(0.02, lam_l * 0.45), n_sims)
    gv_1t = rng.poisson(max(0.02, lam_v * 0.45), n_sims)
    sigma_c = max(1.6, vol_cor)
    ct = rng.normal(cor_tot, sigma_c, n_sims)
    mc_btts = float(np.mean((gl >= 1) & (gv >= 1))) * 100.0
    return {
        "mc_o15": float(np.mean(gt > 1.5)) * 100.0,
        "mc_1x": float(np.mean(gl >= gv)) * 100.0,
        "mc_x2": float(np.mean(gv >= gl)) * 100.0,
        "mc_cor_over": float(np.mean(ct > um_c)) * 100.0,
        "mc_cor_under": float(np.mean(ct < 10.5)) * 100.0,
        "mc_btts_si": mc_btts,
        "mc_btts_no": 100.0 - mc_btts,
        "mc_o05_1t": float(np.mean((gl_1t + gv_1t) >= 1)) * 100.0
    }
