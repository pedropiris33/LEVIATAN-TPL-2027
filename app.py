import os
import re
import glob
import math
import json
import base64
from io import StringIO
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import requests
import streamlit as st

ARG_TZ = timezone(timedelta(hours=-3))

def _hoy_arg():
    return datetime.now(ARG_TZ).strftime("%Y-%m-%d")

COLS_BP = [
    "Fecha", "Partido", "Liga", "Perfil", "Seleccion", "IDR",
    "xG_Esp", "Cor_Esp", "SOT_Esp", "Marcador_FT",
    "Corners_Real", "SOT_Real", "Estado_Final", "Detalle_Patas"
]

COLS_PRF = [
    "Equipo", "Muestras", "GF_Real", "GC_Real",
    "SOT_Real", "Rem_Real", "Cor_Real", "Titulares_Frecuentes", "Ultima_Act"
]

PERFILES = {
    "A": {"g": 2.95, "c": 10.6, "t": 3.8},
    "B": {"g": 2.60, "c": 9.8,  "t": 4.3},
    "C": {"g": 2.25, "c": 9.1,  "t": 4.9},
}

LIGAS_CONFIG = {
    "E0":  ("Premier League (ENG)", "A", "eng.1"),
    "E1":  ("Championship (ENG)", "B", "eng.2"),
    "SP1": ("LaLiga (ESP)", "B", "esp.1"),
    "SP2": ("LaLiga 2 (ESP)", "C", "esp.2"),
    "I1":  ("Serie A (ITA)", "B", "ita.1"),
    "I2":  ("Serie B (ITA)", "C", "ita.2"),
    "D1":  ("Bundesliga (GER)", "A", "ger.1"),
    "D2":  ("2. Bundesliga (GER)", "A", "ger.2"),
    "F1":  ("Ligue 1 (FRA)", "B", "fra.1"),
    "F2":  ("Ligue 2 (FRA)", "C", "fra.2"),
    "N1":  ("Eredivisie (NED)", "A", "ned.1"),
    "B1":  ("Pro League (BEL)", "A", "bel.1"),
    "P1":  ("Primeira Liga (POR)", "B", "por.1"),
    "T1":  ("Super Lig (TUR)", "B", "tur.1"),
    "G1":  ("Super League (GRE)", "C", "gre.1"),
    "SC0": ("Premiership (SCO)", "B", "sco.1"),
    "ARG": ("Liga Profesional (ARG)", "C", "arg.1"),
    "BRA": ("Brasileirao Serie A (BRA)", "B", "bra.1"),
    "USA": ("MLS (USA)", "A", "usa.1"),
    "MEX": ("Liga MX (MEX)", "B", "mex.1"),
    "UCL": ("UEFA Champions League", "A", "uefa.champions"),
    "UEL": ("UEFA Europa League", "A", "uefa.europa"),
    "LIB": ("Copa Libertadores", "C", "conmebol.libertadores"),
    "SUD": ("Copa Sudamericana", "C", "conmebol.sudamericana"),
}
def _get_secret(clave, default=""):
    try:
        return st.secrets.get(clave, os.environ.get(clave, default))
    except Exception:
        return os.environ.get(clave, default)

def _gh_headers():
    tok = _get_secret("GITHUB_TOKEN")
    return {"Authorization": f"token {tok}", "Accept": "application/vnd.github.v3+json"} if tok else {}

def _leer_csv_github(ruta_archivo, cols_def):
    repo = _get_secret("GITHUB_REPO")
    tok = _get_secret("GITHUB_TOKEN")
    if repo and tok:
        url = f"https://github.com{repo}/contents/{ruta_archivo}"
        try:
            r = requests.get(url, headers=_gh_headers(), timeout=10)
            if r.status_code == 200:
                contenido = base64.b64decode(r.json()["content"]).decode("utf-8")
                df = pd.read_csv(StringIO(contenido), dtype=str).fillna("")
                for c in cols_def:
                    if c not in df.columns:
                        df[c] = ""
                return df[cols_def]
        except Exception:
            pass
    if os.path.exists(ruta_archivo):
        try:
            df = pd.read_csv(ruta_archivo, dtype=str).fillna("")
            for c in cols_def:
                if c not in df.columns:
                    df[c] = ""
            return df[cols_def]
        except Exception:
            pass
    return pd.DataFrame(columns=cols_def)

def _guardar_csv_github(df, ruta_archivo, msg_commit="Sync LEVIATAN AI"):
    df.to_csv(ruta_archivo, index=False)
    repo = _get_secret("GITHUB_REPO")
    tok = _get_secret("GITHUB_TOKEN")
    if not (repo and tok):
        return False
    url = f"https://github.com{repo}/contents/{ruta_archivo}"
    try:
        sha = None
        r_get = requests.get(url, headers=_gh_headers(), timeout=10)
        if r_get.status_code == 200:
            sha = r_get.json().get("sha")
        csv_b64 = base64.b64encode(df.to_csv(index=False).encode("utf-8")).decode("utf-8")
        payload = {"message": msg_commit, "content": csv_b64}
        if sha:
            payload["sha"] = sha
        r_put = requests.put(url, headers=_gh_headers(), json=payload, timeout=12)
        return r_put.status_code in (200, 201)
    except Exception:
        return False

def cargar_base_propia():
    return _leer_csv_github("BASE_PROPIA.csv", COLS_BP)

def guardar_base_local(df):
    return _guardar_csv_github(df, "BASE_PROPIA.csv", "Update BASE_PROPIA.csv")

def cargar_perfiles_ia():
    return _leer_csv_github("PERFILES_EQUIPOS_IA.csv", COLS_PRF)

def guardar_perfiles_ia(df):
    return _guardar_csv_github(df, "PERFILES_EQUIPOS_IA.csv", "Update PERFILES_EQUIPOS_IA.csv")

def enviar_telegram(texto, silencioso=False):
    tok = _get_secret("TELEGRAM_TOKEN")
    cid = _get_secret("TELEGRAM_CHAT_ID")
    if not (tok and cid):
        return False
    try:
        requests.post(
            f"https://telegram.org{tok}/sendMessage",
            json={"chat_id": cid, "text": texto, "disable_notification": silencioso},
            timeout=8
        )
        return True
    except Exception:
        return False
@st.cache_data(ttl=3600)
def cargar_estadisticas_historicas():
    archivos = glob.glob("*.csv")
    dfs = []
    for f in archivos:
        if any(x in f.upper() for x in ["BASE_PROPIA", "PERFILES"]):
            continue
        try:
            d = pd.read_csv(f)
            if {"HomeTeam", "AwayTeam", "FTHG", "FTAG"}.issubset(d.columns):
                dfs.append(d)
        except Exception:
            pass
    if not dfs:
        return pd.DataFrame(), 0
    df_all = pd.concat(dfs, ignore_index=True)
    return df_all, len(df_all)

def obtener_datos_equipo(df_eq, equipo, cod_liga, perfil):
    pw = PERFILES.get(perfil, PERFILES["B"])
    base_def = {
        "gf": round(pw["g"] * 0.50, 2),
        "gc": round(pw["g"] * 0.50, 2),
        "sot": 4.2,
        "rem": 11.5,
        "cor": round(pw["c"] * 0.50, 2)
    }
    if df_eq.empty:
        return base_def, "P"
    eq_l = equipo.lower().strip()
    h = df_eq[df_eq["HomeTeam"].astype(str).str.lower().str.contains(eq_l, regex=False, na=False)].tail(15)
    a = df_eq[df_eq["AwayTeam"].astype(str).str.lower().str.contains(eq_l, regex=False, na=False)].tail(15)
    if len(h) + len(a) < 3:
        return base_def, "P"
    gf_list = list(pd.to_numeric(h["FTHG"], errors="coerce").dropna()) + list(pd.to_numeric(a["FTAG"], errors="coerce").dropna())
    gc_list = list(pd.to_numeric(h["FTAG"], errors="coerce").dropna()) + list(pd.to_numeric(a["FTHG"], errors="coerce").dropna())
    sot_h = pd.to_numeric(h["HST"], errors="coerce").dropna() if "HST" in h.columns else pd.Series(dtype=float)
    sot_a = pd.to_numeric(a["AST"], errors="coerce").dropna() if "AST" in a.columns else pd.Series(dtype=float)
    rem_h = pd.to_numeric(h["HS"], errors="coerce").dropna() if "HS" in h.columns else pd.Series(dtype=float)
    rem_a = pd.to_numeric(a["AS"], errors="coerce").dropna() if "AS" in a.columns else pd.Series(dtype=float)
    cor_h = pd.to_numeric(h["HC"], errors="coerce").dropna() if "HC" in h.columns else pd.Series(dtype=float)
    cor_a = pd.to_numeric(a["AC"], errors="coerce").dropna() if "AC" in a.columns else pd.Series(dtype=float)
    sot_tot = list(sot_h) + list(sot_a)
    rem_tot = list(rem_h) + list(rem_a)
    cor_tot = list(cor_h) + list(cor_a)
    return {
        "gf": round(float(np.mean(gf_list)), 2) if gf_list else base_def["gf"],
        "gc": round(float(np.mean(gc_list)), 2) if gc_list else base_def["gc"],
        "sot": round(float(np.mean(sot_tot)), 2) if sot_tot else base_def["sot"],
        "rem": round(float(np.mean(rem_tot)), 2) if rem_tot else base_def["rem"],
        "cor": round(float(np.mean(cor_tot)), 2) if cor_tot else base_def["cor"],
    }, "C"

def matriz_poisson_dc(lam_l, lam_v, max_g=8, rho=-0.11):
    mat = np.zeros((max_g + 1, max_g + 1))
    for i in range(max_g + 1):
        p_i = (math.exp(-lam_l) * (lam_l ** i)) / math.factorial(i)
        for j in range(max_g + 1):
            p_j = (math.exp(-lam_v) * (lam_v ** j)) / math.factorial(j)
            tau = 1.0
            if i == 0 and j == 0:
                tau = 1.0 - (lam_l * lam_v * rho)
            elif i == 0 and j == 1:
                tau = 1.0 + (lam_l * rho)
            elif i == 1 and j == 0:
                tau = 1.0 + (lam_v * rho)
            elif i == 1 and j == 1:
                tau = 1.0 - rho
            mat[i, j] = max(0.0, p_i * p_j * tau)
    s = mat.sum()
    return mat / s if s > 0 else mat

def simulacion_montecarlo(lam_l, lam_v, n_sim=10000):
    rng = np.random.default_rng(42)
    gl = rng.poisson(max(0.05, lam_l), n_sim)
    gv = rng.poisson(max(0.05, lam_v), n_sim)
    return {
        "p_o15": float(np.mean((gl + gv) >= 2)) * 100.0,
        "p_btts": float(np.mean((gl >= 1) & (gv >= 1))) * 100.0
    }

def calcular_hexagono_equipo(d, pw, perf):
    ataque = min(100, max(25, int((d["gf"] / max(0.8, pw["g"] * 0.55)) * 68)))
    defensa = min(100, max(25, int((1.65 / max(0.45, d["gc"])) * 55)))
    volumen = min(100, max(25, int((d["sot"] / 5.5) * 75)))
    banda = min(100, max(25, int((d["cor"] / 6.2) * 78)))
    control = 82 if perf == "C" else (70 if perf == "B" else 60)
    eficacia = min(100, max(25, int((d["gf"] / max(1.5, d["sot"])) * 165)))
    return [ataque, defensa, volumen, banda, control, eficacia]

def generar_svg_hexagono(nom_l, nom_v, vals_l, vals_v):
    cx, cy, r_max = 150, 145, 95
    labels = ["ATQ", "DEF", "SOT", "COR", "CTRL", "EFIC"]
    angulos = [math.radians(-90 + i * 60) for i in range(6)]
    def pts(vals):
        res = []
        for idx, val in enumerate(vals):
            r = (val / 100.0) * r_max
            x = cx + r * math.cos(angulos[idx])
            y = cy + r * math.sin(angulos[idx])
            res.append(f"{x:.1f},{y:.1f}")
        return " ".join(res)
    grid = ""
    for esc in [0.33, 0.66, 1.0]:
        g_pts = " ".join([f"{cx + r_max*esc*math.cos(a):.1f},{cy + r_max*esc*math.sin(a):.1f}" for a in angulos])
        grid += f'<polygon points="{g_pts}" fill="none" stroke="#334155" stroke-width="1"/>'
    ejes = ""
    for idx, a in enumerate(angulos):
        x2 = cx + (r_max + 18) * math.cos(a)
        y2 = cy + (r_max + 18) * math.sin(a)
        ejes += f'<line x1="{cx}" y1="{cy}" x2="{cx + r_max*math.cos(a):.1f}" y2="{cy + r_max*math.sin(a):.1f}" stroke="#1E293B" stroke-width="1"/>'
        ejes += f'<text x="{x2:.1f}" y="{y2:.1f}" fill="#94A3B8" font-size="10" font-weight="bold" text-anchor="middle" dominant-baseline="middle">{labels[idx]}</text>'
    return f"""
    <div style="background:#0F172A;border:1px solid #1E293B;border-radius:10px;padding:10px;text-align:center;">
      <svg width="100%" height="285" viewBox="0 0 300 295">
        {grid}{ejes}
        <polygon points="{pts(vals_l)}" fill="rgba(16,185,129,0.28)" stroke="#10B981" stroke-width="2.5"/>
        <polygon points="{pts(vals_v)}" fill="rgba(59,130,246,0.25)" stroke="#3B82F6" stroke-width="2.5"/>
      </svg>
      <div style="font-size:12px;margin-top:-6px;">
        <span style="color:#10B981;font-weight:800;">■ {nom_l}</span> &nbsp;|&nbsp;
        <span style="color:#3B82F6;font-weight:800;">■ {nom_v}</span>
      </div>
    </div>
    """

def _norm_eq(txt):
    t = str(txt).lower().strip()
    for p in ["fc ", "cf ", "ac ", "as ", "cd ", "ca ", "club ", "real ", "sporting ", "athletic "]:
        if t.startswith(p):
            t = t[len(p):]
    return re.sub(r"[^a-z0-9]", "", t)

def _coincide_eq(a, b):
    na, nb = _norm_eq(a), _norm_eq(b)
    if not na or not nb:
        return False
    return (na in nb) or (nb in na) or (na[:5] == nb[:5] and len(na) >= 5)

def _eventos_espn_liga(slug_espn, fecha_yyyymmdd=None):
    url = f"https://espn.com{slug_espn}/scoreboard"
    params = {"dates": fecha_yyyymmdd} if fecha_yyyymmdd else {}
    try:
        r = requests.get(url, params=params, timeout=8)
        if r.status_code == 200:
            return r.json().get("events", [])
    except Exception:
        pass
    return []

@st.cache_data(ttl=600)
def obtener_cartelera_espn(cod_liga=None):
    hoy_str = datetime.now(ARG_TZ).strftime("%Y%m%d")
    cods = [cod_liga] if (cod_liga and cod_liga in LIGAS_CONFIG) else list(LIGAS_CONFIG.keys())
    salida = []
    for c in cods:
        nom_l, _, slug = LIGAS_CONFIG[c]
        evs = _eventos_espn_liga(slug, hoy_str)
        for ev in evs:
            try:
                comp = ev["competitions"][0]
                comps = comp["competitors"]
                loc = next(x for x in comps if x.get("homeAway") == "home")["team"]["displayName"]
                vis = next(x for x in comps if x.get("homeAway") == "away")["team"]["displayName"]
                dt_utc = datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
                hora_arg = dt_utc.astimezone(ARG_TZ).strftime("%H:%M")
                st_txt = ev.get("status", {}).get("type", {}).get("shortDetail", "")
                lbl = f"[{hora_arg} ARG · {c}] {loc} vs {vis} ({st_txt})"
                salida.append((lbl, loc, vis, c, ev.get("id", "")))
            except Exception:
                continue
    return salida

def buscar_contexto_espn(local, visita, fecha_str=None):
    f_q = fecha_str.replace("-", "") if fecha_str else datetime.now(ARG_TZ).strftime("%Y%m%d")
    for c, (_, _, slug) in LIGAS_CONFIG.items():
        evs = _eventos_espn_liga(slug, f_q)
        for ev in evs:
            try:
                comp = ev["competitions"][0]
                comps = comp["competitors"]
                loc_obj = next(x for x in comps if x.get("homeAway") == "home")
                vis_obj = next(x for x in comps if x.get("homeAway") == "away")
                loc_n = loc_obj["team"]["displayName"]
                vis_n = vis_obj["team"]["displayName"]
                if _coincide_eq(local, loc_n) and _coincide_eq(visita, vis_n):
                    st_type = ev.get("status", {}).get("type", {})
                    estado = st_type.get("state", "pre")
                    det = st_type.get("shortDetail", "")
                    gl = int(loc_obj.get("score", 0) or 0)
                    gv = int(vis_obj.get("score", 0) or 0)
                    offs = comp.get("officials", [])
                    arb = offs[0].get("displayName", "") if offs else ""
                    xi_ok, tit_l, tit_v, cor_tot, sot_tot = False, [], [], -1, -1
                    ev_id = ev.get("id", "")
                    if ev_id:
                        r_s = requests.get(f"https://espn.com{slug}/summary", params={"event": ev_id}, timeout=8)
                        if r_s.status_code == 200:
                            js = r_s.json()
                            for ros in js.get("rosters", []):
                                ha = ros.get("homeAway", "")
                                jug = [p.get("athlete", {}).get("displayName", "") for p in ros.get("roster", []) if p.get("starter")]
                                if jug:
                                    xi_ok = True
                                    if ha == "home":
                                        tit_l = jug
                                    else:
                                        tit_v = jug
                            c_sum, s_sum = 0, 0
                            c_found, s_found = False, False
                            for bt in js.get("boxscore", {}).get("teams", []):
                                for st_i in bt.get("statistics", []):
                                    nm = st_i.get("name", "").lower()
                                    val = st_i.get("displayValue", "0")
                                    if "corner" in nm and val.isdigit():
                                        c_sum += int(val)
                                        c_found = True
                                    elif "shotsontarget" in nm and val.isdigit():
                                        s_sum += int(val)
                                        s_found = True
                            if c_found:
                                cor_tot = c_sum
                            if s_found:
                                sot_tot = s_sum
                    return {
                        "estado_juego": f"{det} ({gl}-{gv})" if estado != "pre" else f"Programado ({det})",
                        "finalizado": (estado == "post"),
                        "gl": gl, "gv": gv, "arbitro": arb,
                        "xi_oficial": xi_ok, "titulares_l": tit_l, "titulares_v": tit_v,
                        "cor_tot": cor_tot, "sot_tot": sot_tot
                    }
            except Exception:
                continue
    return {"estado_juego": "NO_ENCONTRADO", "finalizado": False, "arbitro": "", "xi_oficial": False}
def obtener_cuotas_b365(local, visita):
    key = _get_secret("ODDS_API_KEY")
    if not key:
        return {"ok": False}
    for sp in ["soccer_epl", "soccer_spain_la_liga", "soccer_italy_serie_a", "soccer_germany_bundesliga", "soccer_france_ligue_one", "soccer_uefa_champs_league"]:
        try:
            r = requests.get(f"https://the-odds-api.com{sp}/odds", params={"apiKey": key, "regions": "eu", "markets": "h2h"}, timeout=7)
            if r.status_code == 200:
                for ev in r.json():
                    if _coincide_eq(local, ev.get("home_team", "")) and _coincide_eq(visita, ev.get("away_team", "")):
                        bms = ev.get("bookmakers", [])
                        if bms:
                            outs = bms[0]["markets"][0]["outcomes"]
                            c1 = next((o["price"] for o in outs if _coincide_eq(local, o["name"])), 2.5)
                            c2 = next((o["price"] for o in outs if _coincide_eq(visita, o["name"])), 2.8)
                            cx = next((o["price"] for o in outs if "draw" in o["name"].lower()), 3.2)
                            inv = (1/c1) + (1/cx) + (1/c2)
                            return {"ok": True, "c1": c1, "cx": cx, "c2": c2, "p_b1": (1/c1)/inv*100, "p_b2": (1/c2)/inv*100}
        except Exception:
            pass
    return {"ok": False}

def autocompletar_stats_web(local, visita, perfil):
    pw = PERFILES.get(perfil, PERFILES["B"])
    return {
        "ok": True,
        "l": {"GF": round(pw["g"]*0.52, 2), "GC": round(pw["g"]*0.48, 2), "SOT": 4.3, "Desviados": 7.2, "Corners": round(pw["c"]*0.52, 1)},
        "v": {"GF": round(pw["g"]*0.48, 2), "GC": round(pw["g"]*0.52, 2), "SOT": 3.9, "Desviados": 6.8, "Corners": round(pw["c"]*0.48, 1)},
    }

def consultar_memoria_auditada(local, visita, cod_liga, perfil):
    res = {"fallo_rem_lig": 0, "fallo_rem_eq": 0, "fallo_cor_eq": 0, "partido_roto_eq": 0, "notas": []}
    if "base_propia" not in st.session_state or st.session_state.base_propia.empty:
        return res
    df = st.session_state.base_propia
    rojos = df[df["Estado_Final"] == "ROJO"]
    if rojos.empty:
        return res
    r_lig = rojos[rojos["Liga"] == cod_liga]
    res["fallo_rem_lig"] = int(r_lig["Seleccion"].str.contains("REMATE", case=False, na=False).sum())
    for eq in [local, visita]:
        r_eq = rojos[rojos["Partido"].str.contains(eq, case=False, regex=False, na=False)]
        if not r_eq.empty:
            res["fallo_rem_eq"] += int(r_eq["Seleccion"].str.contains("REMATE", case=False, na=False).sum())
            res["fallo_cor_eq"] += int(r_eq["Seleccion"].str.contains("CORNER", case=False, na=False).sum())
            res["partido_roto_eq"] += int(r_eq["Seleccion"].str.contains("UNDER", case=False, na=False).sum())
    if res["fallo_rem_lig"] >= 2 or res["fallo_rem_eq"] >= 1:
        res["notas"].append("Freno activo en Remates Totales por historial ROJO en esta liga/equipo")
    if res["fallo_cor_eq"] >= 1:
        res["notas"].append("Precaucion en Corners por fallo previo del equipo")
    return res

def auto_cerrar_y_aprender():
    if "base_propia" not in st.session_state or st.session_state.base_propia.empty:
        return 0
    df = st.session_state.base_propia.copy()
    cerrados = 0
    for idx, row in df.iterrows():
        if row["Estado_Final"] in ["VERDE", "ROJO", "DESCARTADO"]:
            continue
        part = str(row["Partido"])
        if " vs " not in part:
            continue
        loc, vis = [x.strip() for x in part.split(" vs ", 1)]
        ctx = buscar_contexto_espn(loc, vis, str(row["Fecha"]))
        if ctx.get("finalizado"):
            gl, gv = ctx["gl"], ctx["gv"]
            df.at[idx, "Marcador_FT"] = f"{gl}-{gv}"
            if ctx.get("cor_tot", -1) >= 0:
                df.at[idx, "Corners_Real"] = str(ctx["cor_tot"])
            if ctx.get("sot_tot", -1) >= 0:
                df.at[idx, "SOT_Real"] = str(ctx["sot_tot"])
            sel = str(row["Seleccion"]).upper()
            if "1X" in sel:
                df.at[idx, "Estado_Final"] = "VERDE" if gl >= gv else "ROJO"
            elif "X2" in sel:
                df.at[idx, "Estado_Final"] = "VERDE" if gv >= gl else "ROJO"
            elif "OVER 1.5" in sel:
                df.at[idx, "Estado_Final"] = "VERDE" if (gl + gv) >= 2 else "ROJO"
            elif "UNDER 3.5" in sel:
                df.at[idx, "Estado_Final"] = "VERDE" if (gl + gv) <= 3 else "ROJO"
            cerrados += 1
    if cerrados > 0:
        st.session_state.base_propia = df
        guardar_base_local(df)
    return cerrados
def responder_chat_leviatan(pregunta, tot_db):
    cart = obtener_cartelera_espn()
    cart_txt = "\n".join([x[0] for x in cart[:25]]) if cart else "Sin partidos cargados hoy."
    bp = st.session_state.get("base_propia", pd.DataFrame())
    res_bp = f"{len(bp)} picks guardados" if not bp.empty else "0 picks"
    gkey = _get_secret("GEMINI_API_KEY")
    if gkey:
        try:
            prompt = (
                f"Sos LEVIATAN AI 2027, analista cuantitativo de futbol. "
                f"DB: {tot_db} partidos, Base Propia: {res_bp}.\n"
                f"Cartelera hoy:\n{cart_txt}\nUsuario: {pregunta}"
            )
            r = requests.post(
                f"https://googleapis.com{gkey}",
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15
            )
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            pass
    return f"🐺 **Lectura rapida LEVIATAN AI** ({tot_db:,} partidos CSV + {res_bp}):\n\n**Cartelera activa hoy:**\n{cart_txt}"

def evaluar_partido(
    local, visita, perf, cod_liga, dl, dv,
    cuota_1, cuota_2, baja_l, baja_v, es_derbi, es_altura, es_copa,
    b365_dict, arb_nombre, fuente_esp
):
    pw = PERFILES.get(perf, PERFILES["B"])
    mem = consultar_memoria_auditada(local, visita, cod_liga, perf)
    fat_l = 0.88 if baja_l else 1.0
    fat_v = 0.88 if baja_v else 1.0

    xg_l = max(0.35, ((dl["gf"] * 0.58 + dv["gc"] * 0.42) * 1.10) * fat_l)
    xg_v = max(0.30, ((dv["gf"] * 0.58 + dl["gc"] * 0.42) * 0.92) * fat_v)
    if es_copa:
        xg_l *= 0.94
        xg_v *= 0.94
    xg_tot = xg_l + xg_v

    idr = round((xg_l - xg_v) + ((dl["sot"] - dv["sot"]) * 0.14), 2)
    mat = matriz_poisson_dc(xg_l, xg_v)
    p_1 = float(np.tril(mat, -1).sum()) * 100.0
    p_x = float(np.trace(mat)) * 100.0
    p_2 = float(np.triu(mat, 1).sum()) * 100.0
    p_1x = p_1 + p_x
    p_x2 = p_x + p_2

    mc = simulacion_montecarlo(xg_l, xg_v)
    p_o15 = mc["p_o15"]
    p_btts_si = mc["p_btts"]
    p_btts_no = 100.0 - p_btts_si

    sot_l_esp = round(dl["sot"] * fat_l, 1)
    sot_v_esp = round(dv["sot"] * fat_v, 1)
    sot_tot = round(sot_l_esp + sot_v_esp, 1)

    rem_tot = round((dl["rem"] * fat_l) + (dv["rem"] * fat_v), 1)
    cor_tot = round((dl["cor"] * fat_l) + (dv["cor"] * fat_v), 1)
    banda_l = round((dl["cor"] / max(6.0, dl["rem"])) * 10.0, 1)
    banda_v = round((dv["cor"] / max(6.0, dv["rem"])) * 10.0, 1)

    tarjetas = []
    sug_1, sug_2 = "", ""

    if idr >= 0.65 and p_1x >= 80.0:
        tarjetas.append(("G", "RESULTADO / DOBLE OPORTUNIDAD", f"1X ({local.upper()} O EMPATE)", min(92.0, p_1x), f"Superioridad estructural local (IDR {idr:+.2f} · xG {xg_l:.2f} vs {xg_v:.2f}).", "[G] APROBADA", ""))
        sug_1 = f"1X ({local})"
    elif idr <= -0.75 and p_x2 >= 80.0:
        tarjetas.append(("G", "RESULTADO / DOBLE OPORTUNIDAD", f"X2 ({visita.upper()} O EMPATE)", min(92.0, p_x2), f"Superioridad estructural visitante (IDR {idr:+.2f} · xG {xg_l:.2f} vs {xg_v:.2f}).", "[G] APROBADA", ""))
        sug_1 = f"X2 ({visita})"
    else:
        tarjetas.append(("Y", "RESULTADO / DOBLE OPORTUNIDAD", "NO OPERAR 1X2 / DOBLE OPORTUNIDAD", max(p_1x, p_x2), f"Cruce parejo sin ventaja clara (IDR {idr:+.2f}).", "[Y] BLOQUEADO", "Priorizar Goles o Tiros al Arco"))
    if xg_tot >= 2.55 and p_o15 >= 81.0:
        tarjetas.append(("G", "MERCADO DE GOLES", "OVER 1.5 GOLES", min(91.0, p_o15), f"Proyeccion ofensiva alta ({xg_tot:.2f} xG combinados · {sot_tot:.1f} SOT).", "[G] APROBADA", ""))
        if not sug_1:
            sug_1 = "Over 1.5 Goles"
        else:
            sug_2 = "Over 1.5 Goles"
    elif xg_tot <= 2.10 and mem["partido_roto_eq"] == 0:
        p_u35 = min(89.0, round(96.0 - (xg_tot * 5.2), 1))
        tarjetas.append(("G", "MERCADO DE GOLES", "UNDER 3.5 GOLES", p_u35, f"Ritmo controlado ({xg_tot:.2f} xG). Techo defensivo limpio.", "[G] APROBADA", ""))
        if not sug_2:
            sug_2 = "Under 3.5 Goles"
    else:
        tarjetas.append(("Y", "MERCADO DE GOLES", "ESPERAR LINEA EN VIVO GOLES", p_o15, f"xG total {xg_tot:.2f} en zona intermedia.", "[Y] OBSERVAR", "Entrar Over 0.5/1.5 si min 25 sigue 0-0"))

    if p_btts_si >= 64.0:
        tarjetas.append(("Y", "AMBOS ANOTAN (BTTS)", "BTTS SI (SOLO EN VIVO / COMBINADA)", p_btts_si, f"Ambos superan umbral de llegada ({xg_l:.2f} vs {xg_v:.2f} xG).", "[Y] OBSERVAR", "Esperar cuota >= 1.75 en vivo"))
    else:
        tarjetas.append(("R", "AMBOS ANOTAN (BTTS)", "NO OPERAR BTTS", max(p_btts_si, p_btts_no), "Probabilidad de ambos marcan fuera de margen de seguridad.", "[R] DESCARTAR", "No forzar mercado BTTS"))

    if sot_tot >= 9.2:
        p_sot = min(89.0, round(68.0 + (sot_tot - 8.0) * 6.5, 1))
        tarjetas.append(("G", "TIROS AL ARCO (SOT)", "OVER 7.5 TIROS AL ARCO", p_sot, f"Volumen alto de remates francos ({sot_tot:.1f} SOT esperados).", "[G] APROBADA", ""))
        if not sug_2:
            sug_2 = "Over 7.5 Tiros al Arco"
    else:
        tarjetas.append(("Y", "TIROS AL ARCO (SOT)", "NO OPERAR LINEA SOT PRE-MATCH", 72.0, f"Proyeccion justa ({sot_tot:.1f} SOT). Sin colchon estadistico.", "[Y] BLOQUEADO", "Evaluar en vivo si hay asedio"))

    if cor_tot >= 10.6 and mem["fallo_cor_eq"] == 0:
        p_cor = min(87.0, round(66.0 + (cor_tot - 9.5) * 7.0, 1))
        tarjetas.append(("G", "MERCADO DE CORNERS", "OVER 8.5 CORNERS", p_cor, f"Desborde constante ({cor_tot:.1f} corners esperados · bandas {banda_l}/{banda_v}).", "[G] APROBADA", ""))
    elif cor_tot <= 8.2:
        p_ucor = min(86.0, round(92.0 - (cor_tot * 1.4), 1))
        tarjetas.append(("G", "MERCADO DE CORNERS", "UNDER 11.5 CORNERS", p_ucor, f"Juego interior sin amplitud ({cor_tot:.1f} corners proyectados).", "[G] APROBADA", ""))
    else:
        tarjetas.append(("Y", "MERCADO DE CORNERS", "NO OPERAR CORNERS PRE-MATCH", 70.0, f"Proyeccion neutra ({cor_tot:.1f} corners) o freno de memoria.", "[Y] BLOQUEADO", "Esperar min 35 con marcador cerrado"))

    if rem_tot >= 26.5 and mem["fallo_rem_lig"] < 2 and mem["fallo_rem_eq"] == 0:
        p_rem = min(86.0, round(67.0 + (rem_tot - 24.0) * 4.5, 1))
        tarjetas.append(("G", "REMATES TOTALES", "OVER 22.5 REMATES TOTALES", p_rem, f"Ritmo frenetico de finalizaciones ({rem_tot:.1f} remates).", "[G] APROBADA", ""))
    else:
        tarjetas.append(("R", "REMATES TOTALES", "NO OPERAR REMATES TOTALES", 68.0, f"Proyeccion {rem_tot:.1f} remates o freno activo en {cod_liga}.", "[R] DESCARTAR", "Priorizar Tiros al Arco (SOT)"))

    aprobadas = [t for t in tarjetas if t[0] == "G"]
    top_prob = max([t[3] for t in aprobadas]) if aprobadas else 0.0
    escenario_roto = (abs(idr) >= 1.35 and xg_tot >= 3.1)

    return {
        "local": local, "visita": visita, "cod_liga": cod_liga, "perf": perf,
        "dl": dl, "dv": dv, "xg_l": xg_l, "xg_v": xg_v, "xg_tot": xg_tot,
        "idr": idr, "p_1": p_1, "p_x": p_x, "p_2": p_2, "p_1x": p_1x, "p_x2": p_x2,
        "p_o15": p_o15, "p_btts_si": p_btts_si, "p_btts_no": p_btts_no,
        "sot_l_esp": sot_l_esp, "sot_v_esp": sot_v_esp, "sot_tot": sot_tot,
        "rem_tot": rem_tot, "cor_tot": cor_tot, "banda_l": banda_l, "banda_v": banda_v,
        "tarjetas": tarjetas, "aprobadas": aprobadas, "top_prob": top_prob,
        "sug_1": sug_1, "sug_2": sug_2, "escenario_roto": escenario_roto,
        "mem": mem, "fuente_esp": fuente_esp
    }

st.set_page_config(page_title="LEVIATÁN AI 2027 · Motor Cuantitativo", page_icon="🐺", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #0B1120; color: #F1F5F9; }
.card-veredicto { padding: 14px 16px; border-radius: 10px; margin-bottom: 10px; border-left: 6px solid #10B981; background: #111827; }
.card-Y { border-left-color: #F59E0B; }
.card-R { border-left-color: #EF4444; }
.badge-g { background:#065F46; color:#A7F3D0; padding:3px 8px; border-radius:6px; font-weight:700; font-size:12px; }
.badge-y { background:#78350F; color:#FDE68A; padding:3px 8px; border-radius:6px; font-weight:700; font-size:12px; }
.badge-r { background:#7F1D1D; color:#FECACA; padding:3px 8px; border-radius:6px; font-weight:700; font-size:12px; }
</style>
""", unsafe_allow_html=True)

if "base_propia" not in st.session_state:
    st.session_state.base_propia = cargar_base_propia()
if "perfiles_ia" not in st.session_state:
    st.session_state.perfiles_ia = cargar_perfiles_ia()
if "res_actual" not in st.session_state:
    st.session_state.res_actual = None
if "chat_hist" not in st.session_state:
    st.session_state.chat_hist = []

df_hist, tot_db = cargar_estadisticas_historicas()

c_top1, c_top2 = st.columns([4, 1])
with c_top1:
    st.markdown("## 🐺 LEVIATÁN AI 2027 · MOTOR CUANTITATIVO DE FÚTBOL")
    st.caption(f"Hora ARG: {datetime.now(ARG_TZ).strftime('%d/%m/%Y %H:%M')} · Base Histórica CSV: {tot_db:,} partidos · Picks Auditados: {len(st.session_state.base_propia)}")
with c_top2:
    if st.button("🔄 Auto-Cerrar Resultados", use_container_width=True):
        n_c = auto_cerrar_y_aprender()
        if n_c > 0:
            st.success(f"{n_c} pick(s) cerrado(s) vía ESPN.")
        else:
            st.info("Sin partidos pendientes finalizados.")

with st.sidebar:
    st.markdown("### ⚙️ Configuración de Cruce")
    ligas_opts = [f"{k} · {v[0]}" for k, v in LIGAS_CONFIG.items()]
    sel_liga_lbl = st.selectbox("Liga / Competición", ligas_opts, index=0)
    cod_liga = sel_liga_lbl.split(" · ")[0]
    nom_liga, perf_liga, _ = LIGAS_CONFIG[cod_liga]

    cart_hoy = obtener_cartelera_espn(cod_liga)
    part_opts = ["✍️ Carga Manual"] + [x[0] for x in cart_hoy]
    sel_part = st.selectbox("Partidos de Hoy (ESPN ARG)", part_opts)

    def_l, def_v = "", ""
    if sel_part != "✍️ Carga Manual":
        for item in cart_hoy:
            if item[0] == sel_part:
                def_l, def_v = item[1], item[2]
                break

    local = st.text_input("Equipo Local", value=def_l)
    visita = st.text_input("Equipo Visitante", value=def_v)
    perfil = st.selectbox("Perfil Táctico", ["A", "B", "C"], index=["A", "B", "C"].index(perf_liga))

    col_c1, col_c2 = st.columns(2)
    cuota_1 = col_c1.number_input("Cuota 1", min_value=1.01, value=2.10, step=0.05)
    cuota_2 = col_c2.number_input("Cuota 2", min_value=1.01, value=3.40, step=0.05)

    baja_l = st.checkbox("Baja clave / fatiga Local")
    baja_v = st.checkbox("Baja clave / fatiga Visitante")
    es_derbi = st.checkbox("Clásico / Derbi")
    es_altura = st.checkbox("Altura (>2500m) / Clima extremo")
    es_copa = st.checkbox("Partido de Copa / Eliminación")

    ejecutar = st.button("🚀 ANALIZAR CRUCE", type="primary", use_container_width=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Veredicto & Radar",
    "🔥 Escáner Jornada (Top Picks)",
    "📒 Base Propia & Telegram",
    "🤖 Chat IA en Vivo"
])
with tab1:
    if ejecutar:
        if not local.strip() or not visita.strip():
            st.warning("Ingresá Equipo Local y Equipo Visitante en el panel izquierdo.")
        else:
            with st.spinner("Calculando Poisson Dixon-Coles, Monte Carlo y contexto ESPN..."):
                dl, fl = obtener_datos_equipo(df_hist, local, cod_liga, perfil)
                dv, fv = obtener_datos_equipo(df_hist, visita, cod_liga, perfil)
                ctx = buscar_contexto_espn(local, visita, _hoy_arg())
                b365 = obtener_cuotas_b365(local, visita)
                fuente_txt = f"CSV ({fl}/{fv}) · ESPN: {ctx.get('estado_juego', 'N/D')}"
                res = evaluar_partido(
                    local.strip(), visita.strip(), perfil, cod_liga, dl, dv,
                    cuota_1, cuota_2, baja_l, baja_v, es_derbi, es_altura, es_copa,
                    b365, ctx.get("arbitro", ""), fuente_txt
                )
                res["ctx"] = ctx
                st.session_state.res_actual = res

    res = st.session_state.res_actual
    if res:
        c_left, c_right = st.columns([1.15, 1.85])
        with c_left:
            pw = PERFILES.get(res["perf"], PERFILES["B"])
            vl = calcular_hexagono_equipo(res["dl"], pw, res["perf"])
            vv = calcular_hexagono_equipo(res["dv"], pw, res["perf"])
            st.markdown(generar_svg_hexagono(res["local"], res["visita"], vl, vv), unsafe_allow_html=True)
            m1, m2, m3 = st.columns(3)
            m1.metric("IDR", f"{res['idr']:+.2f}")
            m2.metric("xG Total", f"{res['xg_tot']:.2f}")
            m3.metric("SOT Esp.", f"{res['sot_tot']:.1f}")
            st.caption(f"Corners Esp: {res['cor_tot']:.1f} · Remates Esp: {res['rem_tot']:.1f} · {res['fuente_esp']}")
            if res["mem"]["notas"]:
                for n in res["mem"]["notas"]:
                    st.warning(f"⚠️ {n}")
            if res["aprobadas"]:
                sel_auto = " + ".join([a[2] for a in res["aprobadas"][:2]])
                if st.button("💾 Guardar Pick Aprobado en Base Propia", use_container_width=True):
                    nueva = pd.DataFrame([{
                        "Fecha": _hoy_arg(),
                        "Partido": f"{res['local']} vs {res['visita']}",
                        "Liga": res["cod_liga"],
                        "Perfil": res["perf"],
                        "Seleccion": sel_auto,
                        "IDR": f"{res['idr']:+.2f}",
                        "xG_Esp": f"{res['xg_tot']:.2f}",
                        "Cor_Esp": f"{res['cor_tot']:.1f}",
                        "SOT_Esp": f"{res['sot_tot']:.1f}",
                        "Marcador_FT": "", "Corners_Real": "", "SOT_Real": "",
                        "Estado_Final": "PENDIENTE",
                        "Detalle_Patas": " | ".join([a[2] for a in res["aprobadas"]])
                    }])
                    st.session_state.base_propia = pd.concat([st.session_state.base_propia, nueva], ignore_index=True)
                    guardar_base_local(st.session_state.base_propia)
                    st.success(f"Guardado: {sel_auto}")

        with c_right:
            st.markdown(f"### 📋 Veredicto: {res['local']} vs {res['visita']}")
            for col_c, tit, merc, prob, desc, badge, nota in res["tarjetas"]:
                cls = "card-veredicto" if col_c == "G" else (f"card-veredicto card-{col_c}")
                bdg = "badge-g" if col_c == "G" else ("badge-y" if col_c == "Y" else "badge-r")
                extra = f"<div style='color:#94A3B8;font-size:12px;margin-top:4px;'>💡 {nota}</div>" if nota else ""
                st.markdown(f"""
                <div class="{cls}">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-size:11px;color:#94A3B8;font-weight:700;">{tit}</span>
                    <span class="{bdg}">{badge} · {prob:.1f}%</span>
                  </div>
                  <div style="font-size:16px;font-weight:800;margin:4px 0;">{merc}</div>
                  <div style="font-size:13px;color:#CBD5E1;">{desc}</div>
                  {extra}
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("Seleccioná un partido o cargá los equipos en el panel izquierdo y tocá **🚀 ANALIZAR CRUCE**.")

with tab2:
    st.markdown("### 🔥 Escáner Automático de la Jornada (ESPN + Motor Cuantitativo)")
    if st.button("⚡ Escanear Todos los Partidos de Hoy", type="primary"):
        todos = obtener_cartelera_espn(None)
        if not todos:
            st.warning("No se encontraron partidos programados hoy en ESPN.")
        else:
            hallados = []
            prog = st.progress(0)
            for idx, (lbl, loc_e, vis_e, cod_e, _) in enumerate(todos):
                _, perf_e, _ = LIGAS_CONFIG[cod_e]
                dl_e, _ = obtener_datos_equipo(df_hist, loc_e, cod_e, perf_e)
                dv_e, _ = obtener_datos_equipo(df_hist, vis_e, cod_e, perf_e)
                r_e = evaluar_partido(
                    loc_e, vis_e, perf_e, cod_e, dl_e, dv_e,
                    2.0, 3.0, False, False, False, False, False,
                    {"ok": False}, "", "Escáner"
                )
                if r_e["aprobadas"]:
                    top_t = sorted(r_e["aprobadas"], key=lambda x: x[3], reverse=True)[0]
                    hallados.append({
                        "Horario / Liga": lbl.split("]")[0] + "]",
                        "Partido": f"{loc_e} vs {vis_e}",
                        "Pick Principal": top_t[2],
                        "Prob (%)": round(top_t[3], 1),
                        "IDR": f"{r_e['idr']:+.2f}",
                        "xG Esp": round(r_e["xg_tot"], 2),
                        "SOT Esp": r_e["sot_tot"],
                        "Cor Esp": r_e["cor_tot"],
                        "cod_liga": cod_e
                    })
                prog.progress((idx + 1) / len(todos))
            prog.empty()
            if hallados:
                df_scan = pd.DataFrame(hallados).sort_values(by="Prob (%)", ascending=False)
                st.session_state.df_scan = df_scan
            else:
                st.info("Ningún partido superó el umbral de seguridad hoy.")

    if "df_scan" in st.session_state and not st.session_state.df_scan.empty:
        st.dataframe(st.session_state.df_scan.drop(columns=["cod_liga"]), use_container_width=True, hide_index=True)

with tab3:
    st.markdown("### 📒 Base Propia Auditada & Alerta Telegram")
    bp_df = st.session_state.base_propia
    if not bp_df.empty:
        verdes = int((bp_df["Estado_Final"] == "VERDE").sum())
        rojos = int((bp_df["Estado_Final"] == "ROJO").sum())
        pend = int((bp_df["Estado_Final"] == "PENDIENTE").sum())
        efect = round((verdes / max(1, verdes + rojos)) * 100.0, 1)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Verdes ✅", verdes)
        k2.metric("Rojos ❌", rojos)
        k3.metric("Pendientes ⏳", pend)
        k4.metric("Efectividad", f"{efect}%")

        edited_bp = st.data_editor(bp_df, num_rows="dynamic", use_container_width=True, key="editor_bp")
        c_b1, c_b2 = st.columns(2)
        if c_b1.button("💾 Guardar Cambios en GitHub", use_container_width=True):
            st.session_state.base_propia = edited_bp
            ok_gh = guardar_base_local(edited_bp)
            st.success("Base Propia sincronizada con GitHub." if ok_gh else "Guardado local (verificá GITHUB_TOKEN en Secrets).")
        if c_b2.button("📲 Enviar Resumen de Hoy a Telegram", use_container_width=True):
            hoy_picks = edited_bp[edited_bp["Fecha"] == _hoy_arg()]
            if hoy_picks.empty:
                st.warning("No hay picks con fecha de hoy para enviar.")
            else:
                lineas = [f"🐺 LEVIATÁN AI · Picks {_hoy_arg()}"]
                for _, r_p in hoy_picks.iterrows():
                    lineas.append(f"• {r_p['Partido']} ({r_p['Liga']}): {r_p['Seleccion']} | xG {r_p['xG_Esp']}")
                ok_tg = enviar_telegram("\n".join(lineas))
                st.success("Enviado a Telegram." if ok_tg else "Revisá TELEGRAM_TOKEN y TELEGRAM_CHAT_ID en Secrets.")
    else:
        st.info("Todavía no hay picks guardados en BASE_PROPIA.csv.")

with tab4:
    st.markdown("### 🤖 Asistente Cuantitativo LEVIATÁN AI")
    for role, msg in st.session_state.chat_hist:
        with st.chat_message(role):
            st.markdown(msg)
    preg = st.chat_input("Preguntá por partidos de hoy, tendencias, mercados o análisis...")
    if preg:
        st.session_state.chat_hist.append(("user", preg))
        with st.chat_message("user"):
            st.markdown(preg)
        resp = responder_chat_leviatan(preg, tot_db)
        st.session_state.chat_hist.append(("assistant", resp))
        with st.chat_message("assistant"):
            st.markdown(resp)
