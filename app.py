import streamlit as st
import pandas as pd
import numpy as np
import math
import os
import base64
import datetime
import urllib.request
import urllib.parse
import urllib.error
import json
import io
import time
import xml.etree.ElementTree as ET
import unicodedata
import importlib
import motor

importlib.reload(motor)
from motor import (
    LIGAS_COD, PERFILES, cargar_todas_las_ligas,
    buscar_equipo_global, buscar_contexto_espn,
    buscar_respaldo_web_espn, calcular_h2h_btts,
    calcular_fuerza_mercado_b365, calcular_promedio_arbitro,
    calcular_adn_tactico, calcular_hexagono_tactico,
    winsorizar_y_tendencia, calibrar,
    ejecutar_backtesting_global,
    matriz_poisson_dc, simulacion_montecarlo,
    obtener_colores_camiseta, obtener_cartelera_espn
)

COLS_BP = ["Fecha", "Liga", "Partido", "Seleccion", "Contexto_XI", "Marcador_FT", "Corners_Real", "SOT_Real", "Detalle_Patas", "Estado_Final"]
COLS_EQ = ["Equipo", "Liga_Perfil", "PJ", "GF", "GC", "xG", "SOT", "Desviados", "Bloqueados", "Corners", "Amarillas", "Vallas_Inv", "Ultima_Act"]
COLS_PRF = ["Equipo", "Muestras", "GF_Real", "GC_Real", "SOT_Real", "Rem_Real", "Cor_Real", "Banda_Real", "Perfil_Conducta", "Jugadores_Clave", "Ultima_Act"]
ARCHIVO_BP = "BASE_PROPIA.csv"
ARCHIVO_EQ = "EQUIPOS_MANUAL.csv"
ARCHIVO_PRF = "PERFILES_IA.csv"

LOGO_TRILOBO_SVG = """
<svg viewBox="0 0 140 124" style="width:82px; height:74px; flex-shrink:0;">
  <defs>
    <linearGradient id="neonG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4ADE80"/>
      <stop offset="100%" stop-color="#16A34A"/>
    </linearGradient>
  </defs>
  <polygon points="70,4 134,36 122,100 70,120 18,100 6,36" fill="#090F1C" stroke="url(#neonG)" stroke-width="4.5"/>
  <polygon points="12,56 34,32 45,44 38,72 18,70" fill="#1E293B" stroke="#4ADE80" stroke-width="2.5"/>
  <polygon points="24,53 33,50 30,58" fill="#4ADE80"/>
  <polygon points="128,56 106,32 95,44 102,72 122,70" fill="#1E293B" stroke="#4ADE80" stroke-width="2.5"/>
  <polygon points="116,53 107,50 110,58" fill="#4ADE80"/>
  <polygon points="44,30 53,10 64,26 76,26 87,10 96,30 92,78 70,96 48,78" fill="#111827" stroke="#4ADE80" stroke-width="3"/>
  <polygon points="54,48 65,53 56,58" fill="#4ADE80"/>
  <polygon points="86,48 75,53 84,58" fill="#4ADE80"/>
  <polygon points="64,70 76,70 70,78" fill="#4ADE80"/>
  <text x="70" y="111" text-anchor="middle" fill="#4ADE80" font-size="12" font-weight="900" letter-spacing="1.6">LEVIATAN</text>
</svg>
"""

SEMILLA_HOY = """Fecha,Liga,Partido,Seleccion,Contexto_XI,Marcador_FT,Corners_Real,SOT_Real,Detalle_Patas,Estado_Final
2026-12-29,EGY1,ZED FC vs Smouha SC,1X ZED FC + UNDER 3.5 GOLES,XI Confirmado,1-0,8,6,1X:OK | U3.5:OK,VERDE
2026-12-29,EGY1,Modern Sport Club vs Al-Masry,X2 Al-Masry + UNDER 3.5 GOLES,XI Confirmado,0-0,7,5,X2:OK | U3.5:OK,VERDE
2026-12-29,E1,Wrexham FC vs Blackburn Rovers,UNDER 3.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,0-1,9,7,U3.5:OK | Cor:OK,VERDE
2026-12-29,EC,Forest Green Rovers vs Solihull Moors,OVER 1.5 GOLES + 1X Forest Green,XI Confirmado,6-0,10,11,O1.5:OK | 1X:OK,VERDE
2026-12-29,E1,Middlesbrough FC vs Bolton,OVER 6.5 SOT + OVER 7.5 CORNERS + OVER 1.5 GOLES,XI Confirmado,3-2,9,10,SOT:OK | Cor:OK | O1.5:OK,VERDE
2026-12-29,E1,Hull City vs Leeds United,OVER 1.5 GOLES + OVER 6.5 CORNERS + OVER 21.5 REMATES + OVER 5.5 SOT,XI Confirmado,0-5,8,9,O1.5:OK | Cor:OK | SOT:OK | Rem21.5:FALLO,ROJO
2026-12-29,E1,West Bromwich Albion vs Preston,UNDER 4.5 GOLES + UNDER 14.5 CORNERS + OVER 5.5 CORNERS,XI Confirmado,3-2,8,9,Cor5.5:OK | U4.5:FALLO(5g),ROJO
2026-12-29,E1,Norwich City vs Charlton,OVER 23.5 REMATES + OVER 5.5 SOT + OVER 6.5 CORNERS,XI Confirmado,2-0,8,7,SOT:OK | Cor:OK | Rem23.5:FALLO,ROJO
2026-12-29,E1,Watford vs Wolverhampton Wanderers,OVER 23.5 REMATES + OVER 6.5 SOT + OVER 6.5 CORNERS + OVER 1.5 GOLES,XI Confirmado,1-2,8,8,SOT:OK | Cor:OK | O1.5:OK | Rem23.5:FALLO,ROJO
2026-12-29,E1,Millwall FC vs Portsmouth FC,OVER 4.5 SOT + OVER 6.5 CORNERS + OVER 0.5 GOLES,XI Confirmado,1-0,8,6,SOT:OK | Cor:OK | O0.5:OK,VERDE
2026-12-29,E1,Swansea City vs Queens Park Rangers,UNDER 4.5 GOLES + OVER 6.5 CORNERS + OVER 5.5 SOT,XI Confirmado,1-1,8,7,U4.5:OK | Cor:OK | SOT:OK,VERDE
2026-12-29,E2,Plymouth Argyle vs MK Dons,OVER 1.5 GOLES + OVER 8.5 CORNERS,XI Confirmado,1-2,10,8,O1.5:OK | Cor:OK,VERDE
2026-12-29,E2,Wigan vs Notts County,OVER 7.5 CORNERS + OVER 0.5 GOLES + X2 Notts County,XI Confirmado,1-1,9,7,Cor:OK | O0.5:OK | X2:OK,VERDE
2026-12-29,E2,Wycombe vs Stevenage Borough,OVER 1.5 GOLES,XI Confirmado,4-0,8,9,O1.5:OK,VERDE
2026-12-29,E2,Barnsley FC vs Burton Albion,OVER 1.5 GOLES,XI Confirmado,4-1,9,10,O1.5:OK,VERDE
2026-12-29,E2,Port Vale vs Bristol Rovers,OVER 0.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,1-0,9,6,O0.5:OK | Cor:OK,VERDE
2026-12-29,E2,Walsall FC vs Chesterfield FC,OVER 1.5 GOLES,XI Confirmado,2-1,8,7,O1.5:OK,VERDE
2026-12-29,E2,Colchester United vs Crawley Town,OVER 0.5 GOLES,XI Confirmado,3-0,7,8,O0.5:OK,VERDE
2026-12-29,E2,Gillingham FC vs Barnet FC,OVER 0.5 GOLES,XI Confirmado,3-1,8,9,O0.5:OK,VERDE
2026-12-29,E2,Accrington Stanley vs Rotherham,OVER 1.5 GOLES,XI Confirmado,3-3,10,11,O1.5:OK,VERDE
2026-12-29,EC,Wealdstone FC vs Eastleigh FC,OVER 0.5 GOLES,XI Confirmado,1-1,7,6,O0.5:OK,VERDE
2026-12-29,EC,Boston United vs Harrogate Town,OVER 0.5 GOLES,XI Confirmado,0-3,8,8,O0.5:OK,VERDE
2026-12-29,AUS1,Melbourne Victory vs Wellington Phoenix,OVER 1.5 GOLES + OVER 6.5 CORNERS + OVER 21.5 REMATES + OVER 5.5 SOT,XI Confirmado,1-2,13,10,O1.5:OK | Cor(13):OK | Rem(39):OK | SOT(10):OK,VERDE
2026-12-28,ENG5,AFC Fylde vs Gateshead FC,1X AFC Fylde + OVER 1.5 GOLES,XI Confirmado,2-1,6,8,1X:OK | O1.5:OK | Corners7.5:FALLO(6),VERDE
2026-12-28,ENG5,Carlisle United vs Hartlepool United,1X Carlisle + OVER 1.5 GOLES + OVER 8.5 CORNERS,XI Confirmado,2-1,9,7,1X:OK | O1.5:OK | Corners:OK,VERDE
2026-12-28,ENG5,Sutton United vs Southend United,O0.5 + U4.5 + X2 Southend + OVER 7.5 CORNERS,XI Confirmado,0-3,8,8,O0.5:OK | U4.5:OK | X2:OK | Corners:OK,VERDE
2026-12-28,ENG5,Woking FC vs Yeovil Town,1X Woking + UNDER 4.5 GOLES,XI Confirmado,2-1,7,6,1X:OK | U4.5:OK,VERDE
2026-12-28,ENG6,Tamworth FC vs Kidderminster Harriers,UNDER 7.5 GOLES (Relleno Parejo),XI Confirmado,2-6,9,11,PartidoRoto(8g):FALLO,ROJO
2026-12-28,ENG5,Halifax Town vs Scunthorpe,OVER 1.5 GOLES + UNDER 12.5 CORNERS,XI Confirmado,2-1,13,7,O1.5:OK | U12.5Corners:FALLO(13),ROJO
2026-12-28,EGY1,Al-Ahly Cairo vs Al Ittihad Alexandria,1X Al-Ahly + O0.5 + UNDER 4.5 GOLES,XI Confirmado,2-0,11,7,1X:OK | O0.5:OK | U4.5:OK | U10.5Cor:FALLO(11),VERDE
2026-12-28,P1,Maritimo vs Sp Braga,X2 Sp Braga + O0.5 + U4.5 + OVER 5.5 SOT,XI Confirmado,0-2,6,8,X2:OK | O0.5:OK | U4.5:OK | SOT:OK,VERDE
2026-12-28,EGY1,El Qanah vs Petrojet Suez SC,UNDER 4.5 GOLES,XI Confirmado,1-1,8,5,U4.5:OK,VERDE
2026-12-28,P1,Gil Vicente vs Arouca,OVER 22.5 REMATES + OVER 5.5 SOT + U4.5 + OVER 5.5 CORNERS,XI Confirmado,1-1,7,7,Rem:OK | SOT:OK | U4.5:OK | Cor5.5:OK,VERDE
2026-12-28,P1,Porto vs Nacional,GANA Porto + OVER 1.5 GOLES + OVER 6.5 SOT,XI Confirmado,2-0,8,8,Gana1:OK | O1.5:OK | SOT:OK,VERDE
2026-12-28,ENG6,Witham Town vs Brightlingsea Regent,GANA Witham Town,XI Confirmado,1-2,7,6,Gana1:FALLO,ROJO
2026-12-27,I2,FC Sudtirol vs Carrarese,UNDER 3.5 GOLES,XI Confirmado,0-0,8,5,U3.5:OK,VERDE
2026-12-27,I2,US Cremonese vs Ascoli,1X US Cremonese + OVER 6.5 CORNERS,XI Confirmado,1-0,9,6,1X:OK | Corners:OK | U4.5:OK,VERDE
2026-12-27,ITA3,SS Arezzo vs LR Vicenza,1X SS Arezzo + UNDER 3.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,8,5,1X:OK | U3.5:OK | Corners:OK,VERDE
2026-12-27,POR2,AVS Futebol vs FC Porto II,OVER 1.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,2-3,10,9,O1.5:OK | Corners:OK,VERDE
2026-12-27,ITA3,Virtus Entella vs Benevento,UNDER 3.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,9,4,U3.5:OK | Corners:OK,VERDE
2026-12-27,E0,Coventry vs Chelsea,OVER 1.5 GOLES + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,1-3,6,11,O1.5:OK | SOT:OK | Corners:FALLO(6),ROJO
2026-12-27,I2,Mantova vs Padova,1X Mantova + OVER 1.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,1-0,8,5,1X:OK | Corners:OK | O1.5:FALLO(1-0),ROJO
2026-12-27,I2,Catanzaro vs Empoli,1X Catanzaro + OVER 1.5 GOLES + OVER 6.5 CORNERS,XI Confirmado,0-0,9,4,1X:OK | Corners:OK | O1.5:FALLO(0-0),ROJO
2026-12-27,P1,CD Santa Clara vs CF Estrela,OVER 1.5 GOLES + UNDER 9.5 CORNERS,XI Confirmado,4-0,7,8,O1.5:OK | U9.5Corners:OK,VERDE
2026-12-27,AFC,Al-Nassr FC vs Al Wasl SC,OVER 1.5 GOLES + BTTS — SI,XI Confirmado,1-2,9,10,O1.5:OK | BTTS:OK,VERDE
2026-12-27,I2,Cesena vs AC Pisa 1909,O0.5 + U4.5 + OVER 7.5 CORNERS,XI Confirmado,2-0,9,7,O0.5:OK | U4.5:OK | Corners:OK,VERDE
2026-12-27,E0,Man United vs Nottingham Forest,OVER 1.5 GOLES + 1X + OVER 6.5 CORNERS + OVER 6.5 SOT,XI Confirmado,2-0,8,9,O1.5:OK | 1X:OK | Corners:OK | SOT:OK,VERDE
2026-12-27,EGY1,Pyramids FC vs El Zamalek,O0.5 + U4.5 + 1X Pyramids FC,XI Confirmado,1-0,7,5,O0.5:OK | U4.5:OK | 1X:OK,VERDE
2026-12-27,POR2,FC Felgueiras 1932 vs Academica Coimbra,O0.5 + U4.5 + 1X + OVER 7.5 CORNERS,XI Confirmado,2-1,9,7,O0.5:OK | U4.5:OK | 1X:OK | Corners:OK,VERDE
2026-12-27,B1,KV Mechelen vs SV Zulte Waregem,O0.5 + U5.5 + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,2-1,8,8,O0.5:OK | U5.5:OK | SOT:OK | Corners:OK,VERDE
2026-12-27,E0,Crystal Palace FC vs Arsenal FC,OVER 1.5 GOLES + X2 Arsenal FC + OVER 6.5 CORNERS + OVER 6.5 SOT,XI Confirmado,0-2,9,8,O1.5:OK | X2:OK | Corners:OK | SOT:OK,VERDE
2026-12-27,POR2,SC Farense vs Portimonense SC,UNDER 4.5 GOLES + OVER 7.5 CORNERS,XI Confirmado,1-1,9,6,U4.5:OK | Corners:OK,VERDE
2026-12-27,ALB,KF Egnatia vs FC Dinamo City,GANA FC DINAMO CITY,XI Confirmado,2-3,8,9,Gana2:OK,VERDE
2026-12-27,B1,KAA Gent vs Royal Antwerp FC,OVER 1.5 GOLES + 1X + OVER 6.5 SOT + OVER 6.5 CORNERS,XI Confirmado,3-0,4,9,O1.5:OK | 1X:OK | SOT:OK | Corners:FALLO(4),ROJO
2026-12-27,I2,UC Sampdoria vs Hellas Verona,O0.5 + U4.5 + OVER 6.5 CORNERS,XI Confirmado,1-1,8,6,O0.5:OK | U4.5:OK | Corners:OK,VERDE
"""

def _limpiar_local(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def _gh_api(ruta_archivo, metodo="GET", contenido_csv=None, msg="Sync LEVIATAN AI 2027"):
    tk = "".join(str(st.secrets.get("GITHUB_TOKEN", "")).replace('"', '').replace("'", "").split())
    repo = "".join(str(st.secrets.get("GITHUB_REPO", "")).replace('"', '').replace("'", "").split())
    if not tk or not repo or "tu_usuario" in repo:
        return None
    p = chr(46)
    url = f"https://api{p}github{p}com/repos/{repo}/contents/{ruta_archivo}"
    headers = {"Authorization": f"token {tk}", "Accept": "application/vnd.github.v3+json", "User-Agent": "LEVIATAN-AI"}
    sha_actual = None
    try:
        req_get = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req_get, timeout=6) as r:
            info = json.loads(r.read().decode("utf-8"))
            sha_actual = info.get("sha")
            if metodo == "GET":
                raw = base64.b64decode(info.get("content", "")).decode("utf-8", errors="ignore")
                return pd.read_csv(io.StringIO(raw))
    except Exception:
        if metodo == "GET":
            return None
    if metodo == "PUT" and contenido_csv is not None:
        try:
            body = {"message": msg, "content": base64.b64encode(contenido_csv.encode("utf-8")).decode("ascii")}
            if sha_actual:
                body["sha"] = sha_actual
            req_put = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="PUT")
            urllib.request.urlopen(req_put, timeout=7)
            return True
        except Exception:
            return False
    return None

def enviar_telegram(texto, silencioso=True):
    try:
        tk = "".join(str(st.secrets.get("TELEGRAM_TOKEN", "")).replace('"', '').replace("'", "").split())
        if tk.lower().startswith("bot"):
            tk = tk[3:]
        cid = "".join(str(st.secrets.get("TELEGRAM_CHAT_ID", "")).replace('"', '').replace("'", "").split())
        if not tk or not cid:
            if not silencioso:
                st.warning("⚠️ Faltan TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en Secrets.")
            return False
        p = chr(46)
        q_txt = urllib.parse.quote(texto)
        u = f"https://api{p}telegram{p}org/bot{tk}/sendMessage?chat_id={cid}&text={q_txt}"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            res = json.loads(r.read().decode("utf-8"))
            return bool(res.get("ok"))
    except Exception as e:
        if not silencioso:
            st.error(f"Error Telegram: {e}")
        return False

def cargar_base_local():
    df_gh = _gh_api(ARCHIVO_BP, "GET")
    if df_gh is not None and len(df_gh) >= 1:
        for c in COLS_BP:
            if c not in df_gh.columns:
                df_gh[c] = "-"
        df_gh[COLS_BP].to_csv(ARCHIVO_BP, index=False)
        return df_gh[COLS_BP]
    if os.path.exists(ARCHIVO_BP):
        try:
            df = pd.read_csv(ARCHIVO_BP)
            if len(df) >= 50:
                for c in COLS_BP:
                    if c not in df.columns:
                        df[c] = "-"
                return df[COLS_BP]
        except Exception:
            pass
    df_sem = pd.read_csv(io.StringIO(SEMILLA_HOY))
    df_sem[COLS_BP].to_csv(ARCHIVO_BP, index=False)
    _gh_api(ARCHIVO_BP, "PUT", df_sem[COLS_BP].to_csv(index=False), "Init BASE_PROPIA V10.4")
    return df_sem[COLS_BP]

def guardar_base_local(df):
    try:
        csv_txt = df[COLS_BP].to_csv(index=False)
        with open(ARCHIVO_BP, "w", encoding="utf-8") as f:
            f.write(csv_txt)
        _gh_api(ARCHIVO_BP, "PUT", csv_txt, "Update BASE_PROPIA")
    except Exception:
        pass

def cargar_equipos_manuales():
    df_gh = _gh_api(ARCHIVO_EQ, "GET")
    if df_gh is not None and not df_gh.empty:
        for c in COLS_EQ:
            if c not in df_gh.columns:
                df_gh[c] = 0
        df_gh[COLS_EQ].to_csv(ARCHIVO_EQ, index=False)
        return df_gh[COLS_EQ]
    if os.path.exists(ARCHIVO_EQ):
        try:
            return pd.read_csv(ARCHIVO_EQ)[COLS_EQ]
        except Exception:
            pass
    df_v = pd.DataFrame(columns=COLS_EQ)
    df_v.to_csv(ARCHIVO_EQ, index=False)
    return df_v

def registrar_equipo_manual(fila_dict):
    df_e = st.session_state.equipos_manual
    eq_l = _limpiar_local(fila_dict["Equipo"])
    if not df_e.empty:
        mask = df_e["Equipo"].apply(_limpiar_local) == eq_l
        df_e = df_e[~mask]
    nueva = pd.DataFrame([fila_dict])[COLS_EQ]
    df_e = pd.concat([nueva, df_e], ignore_index=True)
    st.session_state.equipos_manual = df_e
    csv_txt = df_e.to_csv(index=False)
    with open(ARCHIVO_EQ, "w", encoding="utf-8") as f:
        f.write(csv_txt)
    _gh_api(ARCHIVO_EQ, "PUT", csv_txt, f"Save stats {fila_dict['Equipo']}")

def cargar_perfiles_ia():
    df_gh = _gh_api(ARCHIVO_PRF, "GET")
    if df_gh is not None and not df_gh.empty:
        for c in COLS_PRF:
            if c not in df_gh.columns:
                df_gh[c] = "-"
        df_gh[COLS_PRF].to_csv(ARCHIVO_PRF, index=False)
        return df_gh[COLS_PRF]
    if os.path.exists(ARCHIVO_PRF):
        try:
            return pd.read_csv(ARCHIVO_PRF)[COLS_PRF]
        except Exception:
            pass
    df_v = pd.DataFrame(columns=COLS_PRF)
    df_v.to_csv(ARCHIVO_PRF, index=False)
    return df_v

def guardar_perfiles_ia(df_p):
    try:
        csv_txt = df_p[COLS_PRF].to_csv(index=False)
        with open(ARCHIVO_PRF, "w", encoding="utf-8") as f:
            f.write(csv_txt)
        _gh_api(ARCHIVO_PRF, "PUT", csv_txt, "Update PERFILES_IA")
    except Exception:
        pass
st.set_page_config(page_title="LEVIATAN AI 2027", page_icon="🐺", layout="centered")

st.markdown("""
<style>
header[data-testid="stHeader"] { display: none !important; }
.stApp { background-color: #0B111E; color: #F8FAFC; overflow-x: hidden; }
.block-container { padding-left: 0.75rem !important; padding-right: 0.75rem !important; padding-top: 0.85rem !important; max-width: 100% !important; }
label, p, span, div[data-testid="stMarkdownContainer"] { color: #F8FAFC !important; }
div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-testid="stNumberInput"], div[data-testid="stTextInput"] { min-width: 0 !important; width: 100% !important; max-width: 100% !important; }
input, select, textarea { color: #FFFFFF !important; background-color: #131C2E !important; border: 1px solid #2A3954 !important; border-radius: 7px !important; padding: 5px 6px !important; font-size: 13px !important; min-width: 0 !important; width: 100% !important; text-align: center !important; }
div[data-testid="stNumberInput"] button { display: none !important; }
div[data-testid="stVerticalBlock"] { gap: 0.45rem !important; }
div[data-testid="stHorizontalBlock"] { display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important; align-items: center !important; gap: 6px !important; width: 100% !important; }
div[data-testid="stHorizontalBlock"] > div[data-testid="column"], div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0% !important; width: auto !important; }
button[kind="secondary"], button[kind="primary"] { background-color: #131C2E !important; color: #4ADE80 !important; border: 1px solid #4ADE80 !important; font-weight: 800 !important; border-radius: 10px !important; padding: 6px 10px !important; }
div[data-baseweb="tab-list"] { gap: 6px !important; }
div[data-baseweb="tab-list"] button { color: #94A3B8 !important; font-weight: 700 !important; font-size: 12px !important; padding: 6px 3px !important; }
div[data-baseweb="tab-list"] button[aria-selected="true"] { color: #4ADE80 !important; border-bottom-color: #4ADE80 !important; }
.dash-hdr { background: #111A2C; border: 1px solid #166534; border-radius: 14px; padding: 12px 14px; margin-bottom: 10px; display: flex; align-items: center; gap: 14px; }
.kpi-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-bottom: 10px; }
.kpi-box { background: #111A2C; border: 1px solid #1E2D4A; border-radius: 12px; padding: 13px 14px; text-align: left; }
.kpi-lbl { font-size: 10px; color: #94A3B8 !important; font-weight: 800; letter-spacing: 0.5px; text-transform: uppercase; margin-bottom: 6px; }
.kpi-val { font-size: 22px; color: #F8FAFC !important; font-weight: 900; line-height: 1.2; margin-bottom: 5px; }
.kpi-sub { font-size: 10px; color: #64748B !important; }
.stat-mid { text-align: center; font-size: 11px; font-weight: 700; color: #CBD5E1 !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-g { background: #0E231D; border: 1px solid #10B981; border-left: 5px solid #10B981; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.card-y { background: #261D0D; border: 1px solid #F59E0B; border-left: 5px solid #F59E0B; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.card-info { background: #111A2C; border: 1px solid #2A3954; border-radius: 10px; padding: 10px 12px; margin-bottom: 8px; }
.piz-row { background: linear-gradient(90deg, #102442 0%, #15315B 100%); border: 1px solid #3B82F6; border-radius: 10px; padding: 9px 11px; margin-bottom: 7px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; }
.piz-verde { background: #0E231D !important; border: 1px solid #10B981 !important; border-left: 5px solid #10B981 !important; }
.piz-rojo { background: #2A1215 !important; border: 1px solid #EF4444 !important; border-left: 5px solid #EF4444 !important; }
.piz-amb { background: #1E1B13 !important; border: 1px solid #F59E0B !important; border-left: 5px solid #F59E0B !important; }
.piz-top { display: flex; align-items: center; gap: 8px; width: 100%; }
.piz-num { font-size: 13px; font-weight: 900; color: #93C5FD !important; }
.piz-match { font-size: 13px; font-weight: 900; color: #FFFFFF !important; text-transform: uppercase; }
.piz-sub { font-size: 11px; color: #CBD5E1 !important; width: 100%; }
.piz-pick { font-size: 12px; font-weight: 900; color: #4ADE80 !important; width: 100%; }
.bdg-g { background: #10B981; color: #042F2E !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.bdg-y { background: #F59E0B; color: #451A03 !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.bdg-b { background: #4ADE80; color: #052E16 !important; font-weight: 900; padding: 2px 6px; border-radius: 5px; font-size: 10px; }
.tit-pick { font-size: 16px; font-weight: 900; color: #FFFFFF !important; margin: 3px 0; }
.det-txt { font-size: 12px; color: #CBD5E1 !important; line-height: 1.38; }
.sug-amb { background: #3B2809; border: 1px solid #F59E0B; border-radius: 6px; padding: 4px 8px; margin-top: 5px; font-size: 11px; font-weight: 800; color: #FDE047 !important; }
</style>
""", unsafe_allow_html=True)

def _hoy_arg():
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d")

if "base_propia" not in st.session_state or len(st.session_state.base_propia) < 1:
    st.session_state.base_propia = cargar_base_local()
if "equipos_manual" not in st.session_state:
    st.session_state.equipos_manual = cargar_equipos_manuales()
if "perfiles_ia" not in st.session_state:
    st.session_state.perfiles_ia = cargar_perfiles_ia()
if "tg_enviados" not in st.session_state:
    st.session_state.tg_enviados = set()

def buscar_equipo_guardado(nombre):
    df_e = st.session_state.equipos_manual
    if df_e.empty or not nombre:
        return None
    q = _limpiar_local(nombre)
    for _, row in df_e.iterrows():
        el = _limpiar_local(row["Equipo"])
        if q == el or (len(q) >= 4 and (q in el or el in q)):
            return row.to_dict()
    return None

def obtener_perfil_evolutivo(nombre):
    df_p = st.session_state.perfiles_ia
    if df_p.empty or not nombre:
        return None
    q = _limpiar_local(nombre)
    for _, row in df_p.iterrows():
        el = _limpiar_local(row["Equipo"])
        if q == el or (len(q) >= 4 and (q in el or el in q)):
            return row.to_dict()
    return None

def _hex_a_rgba(hex_c, alpha=0.28):
    h = str(hex_c).lstrip("#")
    if len(h) != 6:
        return f"rgba(16,185,129,{alpha})"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"

def _par_colores_equipo(local, visita):
    c_l = obtener_colores_camiseta(local, True)
    c_v = obtener_colores_camiseta(visita, False)
    if c_l[0].upper() == c_v[0].upper():
        c_v = (c_v[1], c_v[0]) if c_v[1].upper() != c_l[0].upper() else ("#38BDF8", "#0F172A")
    if c_l[0].upper() in ["#0F172A", "#111827", "#000000"]:
        c_l = ("#10B981", "#FFFFFF")
    if c_v[0].upper() in ["#0F172A", "#111827", "#000000"]:
        c_v = ("#38BDF8", "#FFFFFF")
    return c_l, c_v

def dibujar_hexagono_svg(local, visita, hex_l, hex_v):
    cx, cy, r_max = 210, 145, 86
    ejes = ["SHOT", "PASS", "DRIB", "DEF", "STA", "INTY"]
    angulos = [-90, -30, 30, 90, 150, 210]
    vl = hex_l["vals"]
    vv = hex_v["vals"]
    c_l, c_v = _par_colores_equipo(local, visita)
    col_stroke_l = c_l[0]
    col_stroke_v = c_v[0]

    def _pts(scale, vals_dict=None):
        pts = []
        for ej, ang in zip(ejes, angulos):
            rad = math.radians(ang)
            v_sc = (vals_dict[ej] / 100.0) if vals_dict else scale
            x = cx + r_max * v_sc * math.cos(rad)
            y = cy + r_max * v_sc * math.sin(rad)
            pts.append((round(x, 1), round(y, 1)))
        return pts

    p100 = _pts(1.0)
    p66 = _pts(0.66)
    p33 = _pts(0.33)
    pl = _pts(1.0, vl)
    pv = _pts(1.0, vv)

    svg = [
        '<svg viewBox="0 0 420 295" style="width:100%; border-radius:10px; border:1px solid #2A3954; background:#0F172A; margin-bottom:8px;">',
        f'<text x="14" y="20" fill="{col_stroke_l}" font-size="11" font-weight="900">● {local[:18].upper()}</text>',
        f'<text x="406" y="20" text-anchor="end" fill="{col_stroke_v}" font-size="11" font-weight="900">● {visita[:18].upper()}</text>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p100])}" fill="#1E293B" stroke="#334155" stroke-width="1.5"/>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p66])}" fill="none" stroke="#334155" stroke-width="1"/>',
        f'<polygon points="{" ".join([f"{x},{y}" for x,y in p33])}" fill="none" stroke="#334155" stroke-width="1"/>'
    ]
    for x, y in p100:
        svg.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="#334155" stroke-width="1"/>')

    svg.append(f'<polygon points="{" ".join([f"{x},{y}" for x,y in pl])}" fill="{_hex_a_rgba(col_stroke_l, 0.28)}" stroke="{col_stroke_l}" stroke-width="2.5"/>')
    svg.append(f'<polygon points="{" ".join([f"{x},{y}" for x,y in pv])}" fill="{_hex_a_rgba(col_stroke_v, 0.26)}" stroke="{col_stroke_v}" stroke-width="2.5"/>')

    for x, y in pl:
        svg.append(f'<circle cx="{x}" cy="{y}" r="3.8" fill="{col_stroke_l}" stroke="#0F172A" stroke-width="1"/>')
    for x, y in pv:
        svg.append(f'<circle cx="{x}" cy="{y}" r="3.8" fill="{col_stroke_v}" stroke="#0F172A" stroke-width="1"/>')

    pos_lbl = [
        (210, 42, "middle"),
        (338, 102, "start"),
        (338, 196, "start"),
        (210, 258, "middle"),
        (82, 196, "end"),
        (82, 102, "end")
    ]
    for ej, (lx, ly, anc) in zip(ejes, pos_lbl):
        svg.append(f'<text x="{lx}" y="{ly}" text-anchor="{anc}" fill="#94A3B8" font-size="11" font-weight="800">{ej}</text>')
        svg.append(f'<text x="{lx}" y="{ly+15}" text-anchor="{anc}" font-size="12" font-weight="900"><tspan fill="{col_stroke_l}">{vl[ej]}</tspan> <tspan fill="#64748B">/</tspan> <tspan fill="{col_stroke_v}">{vv[ej]}</tspan></text>')

    svg.append('</svg>')
    return "".join(svg)

def autocompletar_stats_web(local, visita, perf):
    pw = PERFILES[perf]
    web_r = buscar_respaldo_web_espn(local, visita)
    if web_r.get("ok"):
        gfl, gcl = web_r["gfl"], web_r["gcl"]
        gfv, gcv = web_r["gfv"], web_r["gcv"]
        pj_l, pj_v = max(1, len(gfl)), max(1, len(gfv))
        gf_ml, gc_ml = round(float(np.mean(gfl)), 1), round(float(np.mean(gcl)), 1)
        gf_mv, gc_mv = round(float(np.mean(gfv)), 1), round(float(np.mean(gcv)), 1)
        vi_l = sum(1 for x in gcl if x == 0)
        vi_v = sum(1 for x in gcv if x == 0)
        sot_l = round(max(2.0, gf_ml * 2.6 + 1.1), 1)
        sot_v = round(max(2.0, gf_mv * 2.6 + 1.1), 1)
        return {
            "ok": True, "fuente": f"Web ESPN ({web_r['slug']})",
            "l": {"PJ": pj_l, "GF": gf_ml, "GC": gc_ml, "xG": round(gf_ml * 0.92, 2), "SOT": sot_l, "Desviados": round(pw["r"]*0.22, 1), "Bloqueados": 0.0, "Corners": round(pw["c"]*0.52, 1), "Amarillas": round(pw["t"]*0.48, 1), "Vallas_Inv": vi_l},
            "v": {"PJ": pj_v, "GF": gf_mv, "GC": gc_mv, "xG": round(gf_mv * 0.92, 2), "SOT": sot_v, "Desviados": round(pw["r"]*0.20, 1), "Bloqueados": 0.0, "Corners": round(pw["c"]*0.48, 1), "Amarillas": round(pw["t"]*0.52, 1), "Vallas_Inv": vi_v}
        }
    return {"ok": False}

def _buscar_web_rss(consulta):
    tv_key = "".join(str(st.secrets.get("TAVILY_API_KEY", "")).replace('"', '').replace("'", "").split())
    if tv_key:
        try:
            p = chr(46)
            u_tv = f"https://api{p}tavily{p}com/search"
            payload = json.dumps({
                "api_key": tv_key,
                "query": f"{consulta} futbol estadisticas alineacion resultados",
                "search_depth": "basic",
                "max_results": 5
            }).encode("utf-8")
            req_tv = urllib.request.Request(u_tv, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req_tv, timeout=8) as r_tv:
                dt_tv = json.loads(r_tv.read().decode("utf-8"))
            res_list = [f"[{x.get('title','')}] ({x.get('url','')}): {x.get('content','')[:260]}" for x in dt_tv.get("results", [])]
            if res_list:
                return "\n".join(res_list)
        except Exception:
            pass
    try:
        p = chr(46)
        q_enc = urllib.parse.quote(f"{consulta} futbol partido hoy")
        url = f"https://news{p}google{p}com/rss/search?q={q_enc}&hl=es-419&gl=AR&ceid=AR:es-419"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_txt = resp.read().decode("utf-8", errors="ignore")
        root = ET.fromstring(xml_txt)
        titulos = [it.find("title").text for it in root.findall(".//item")[:5] if it.find("title") is not None]
        return "\n".join(titulos)
    except Exception:
        return ""
MANUAL_USO_LEVIATAN = """
MANUAL OFICIAL DE USO Y FUNCIONES DE LEVIATAN AI 2027 (V10.4):
1. QUE ES EL IDR (Indice de Dominio Real): Mide la superioridad real cruzando Tiros al Arco (SOT) esperados + xG + fuerza de cuotas B365. Si IDR >= +1.80 el local tiene dominio real para 1X; si IDR <= -1.90 el visitante domina para X2. Si esta entre -1.80 y +1.80 es partido parejo o falso favorito (no forzar resultado directo).
2. ESCUDO DE CORNERS (Favorito Central vs Banda Alta): Si un equipo es muy superior (IDR >= +1.80) pero ataca por el centro (< 4.4 corners cada 10 remates), se veta Over Corners y se recomienda UNDER 13.5 CORNERS (86.7% acierto historico). Solo se juega Over Corners cuando ambos superan 4.4 de tasa de banda.
3. ESCUDOS DE GOLES (Over 1.5 Goles): Se bloquea automaticamente si: (a) Ambos equipos tienen defensa solida GC <= 1.10 (Duelo Tactico Cerrado con riesgo 1-0/0-1), (b) Un equipo tiene baja conversion (< 12% SOT a gol) ante defensa <= 0.90, o (c) Es liga cerrada Perfil C con xG <= 2.45.
4. REGLA ULTRA-ESTRICTA DE BTTS (Ambos Marcan): Solo aprueba BTTS SI cuando ambos tienen xG >= 1.15, SOT >= 4.0, conceden >= 1.20 goles/p y llevan >= 75% de BTTS en sus ultimos 4 juegos (>= 85% prob). Solo aprueba BTTS NO cuando xG total <= 2.15, SOT <= 7.0 y hay muralla defensiva <= 0.90 GC o sequia <= 0.75 GF (>= 85% prob). Si no cumple, marca NO OPERAR BTTS.
5. FRENO ANTI-TRAMPA BETANO: Evalua si la linea que pide Betano en Remates, SOT o Corners es segura (>= 78% real) o una trampa inflada. Nunca subir por encima del Techo Seguro de Remates.
6. BAJA EN COLUMNA VERTEBRAL (-12%): Solo marcar manualmente si falta el arquero titular, central lider o delantero #9 estrella antes de que ESPN publique el XI Oficial (una vez publicado el XI Oficial en ESPN, el motor lo calcula solo).
7. FLUJO DE USO OPTIMO: Usar 'Calcular' para las 22 ligas CSV y ligas abiertas en ESPN; usar 'Manual' una sola vez para ligas cerradas (Arabia, Egipto, Argentina) que quedan guardadas en nube; jugar solo tarjetas VERDES APROBADAS (>= 80%, priorizando SOT y Remates) respetando el Stake (1% a 3%).
"""

def responder_chat_leviatan(pregunta, df_bp, df_eq, tot_db):
    q = _limpiar_local(pregunta)
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO"])] if not df_bp.empty else pd.DataFrame()
    v_tot = int((cerr["Estado_Final"] == "VERDE").sum()) if not cerr.empty else 0
    r_tot = int((cerr["Estado_Final"] == "ROJO").sum()) if not cerr.empty else 0
    acc = f"{(v_tot / max(1, v_tot + r_tot))*100:.1f}%"

    scan_ctx = "Ningun partido escaneado en esta sesion aun."
    if "ultimo_scan" in st.session_state:
        sc_u = st.session_state.ultimo_scan
        o_u = sc_u["out"]
        t_lines = [f"- {t[2]} ({t[3]:.0f}% · {t[5]}): {t[4]}" for t in o_u["tarjetas"]]
        scan_ctx = f"PARTIDO ESCANEADO EN MOTOR: {sc_u['local']} vs {sc_u['visita']} ({sc_u['nom_liga']})\n" + "\n".join(t_lines)

    cart_list = [x[0] for x in obtener_cartelera_espn(None)[:30]]
    cart_txt = "\n".join(cart_list) if cart_list else "Sin partidos abiertos en ESPN ahora"
    web_txt = _buscar_web_rss(pregunta)
    ult_part = df_bp.head(15).to_string(index=False) if not df_bp.empty else "Sin registros"
    prf_txt = st.session_state.perfiles_ia.head(20).to_string(index=False) if not st.session_state.perfiles_ia.empty else "Aun construyendo perfiles"
    hora_ar = (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%d/%m/%Y %H:%M hs ARG")

    sys_prompt = (
        f"Sos LEVIATAN AI 2027, el motor analitico autonomo y guia oficial de Pedro. Hora: {hora_ar}. "
        f"REGLA ESTRICTA ANTI-ALUCINACION: Tenes PROHIBIDO inventar APIs externas (como WeatherAPI, Stadium Surface u Odds API), metricas inventadas (como DSI) o partidos que no figuren literalmente en la CARTELERA DE HOY EN ESPN o en BUSQUEDA WEB EN VIVO pegadas abajo. "
        f"Si Pedro pregunta como funciona una herramienta, indicador o como usar LEVIATAN, responde usando el MANUAL OFICIAL DE USO DE LEVIATAN pegado abajo con ejemplos claros. "
        f"Responde en espanol rioplatense directo, corto y sin relleno. Solo recomienda picks >= 80% priorizando SOT y Corners.\n\n"
        f"{MANUAL_USO_LEVIATAN}\n\n"
        f"ULTIMO ESCANEO REAL DEL MOTOR:\n{scan_ctx}\n\n"
        f"PERFILES EVOLUTIVOS APRENDIDOS POR EQUIPO Y JUGADORES CLAVE:\n{prf_txt}\n\n"
        f"CARTELERA DE HOY EN ESPN (hora ARG):\n{cart_txt}\n\n"
        f"BUSQUEDA WEB EN VIVO (TAVILY / RSS):\n{web_txt}\n\n"
        f"HISTORIAL PROPIO AUDITADO ({v_tot}V / {r_tot}R · {acc}):\n{ult_part}"
    )

    groq_key = "".join(str(st.secrets.get("GROQ_API_KEY", "")).replace('"', '').replace("'", "").split())
    err_ia = ""
    if groq_key:
        p = chr(46)
        u_groq = f"https://api{p}groq{p}com/openai/v1/chat/completions"
        for mod_g in ["llama-3.1-8b-instant", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b"]:
            try:
                payload_g = json.dumps({
                    "model": mod_g,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": pregunta}
                    ],
                    "temperature": 0.2
                }).encode("utf-8")
                req_g = urllib.request.Request(u_groq, data=payload_g, headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "LEVIATAN-AI"
                })
                with urllib.request.urlopen(req_g, timeout=10) as resp_g:
                    dt_g = json.loads(resp_g.read().decode("utf-8"))
                    txt_out = dt_g["choices"][0]["message"]["content"]
                    if "<think>" in txt_out and "</think>" in txt_out:
                        txt_out = txt_out.split("</think>")[-1].strip()
                    return txt_out
            except urllib.error.HTTPError as he:
                err_ia = f"Groq({mod_g}) HTTP {he.code}"
                continue
            except Exception as ex:
                err_ia = f"Groq: {str(ex)[:40]}"
                continue

    gem_key = "".join(str(st.secrets.get("GEMINI_API_KEY", "")).replace('"', '').replace("'", "").split())
    if gem_key:
        for mod_nom in ["gemini-2.5-flash", "gemini-2.5-flash-lite"]:
            try:
                p = chr(46)
                u_gem = f"https://generativelanguage{p}googleapis{p}com/v1/models/{mod_nom}:generateContent?key={gem_key}"
                payload = json.dumps({"contents": [{"parts": [{"text": f"{sys_prompt}\n\nConsulta de Pedro: {pregunta}"}]}]}).encode("utf-8")
                req = urllib.request.Request(u_gem, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    dt = json.loads(resp.read().decode("utf-8"))
                    return dt["candidates"][0]["content"]["parts"][0]["text"]
            except Exception:
                continue

    if any(k in q for k in ["juega", "hora", "cartelera", "ahora"]):
        if cart_list:
            return "🐺 **Cartelera Activa Hoy (Hora ARG):**\n" + "\n".join([f"• {x}" for x in cart_list[:12]])
    nota_g = f"\n*(Aviso IA: {err_ia})*" if err_ia else ""
    return f"🐺 **Estado Actual LEVIATÁN AI 2027:**\n• **Efectividad auditada:** {v_tot} VERDES / {r_tot} ROJOS (**{acc}**)\n• **Perfiles evolutivos aprendidos:** {len(st.session_state.perfiles_ia)} equipos\n• **Base CSV histórica:** {tot_db:,} partidos{nota_g}"

def calcular_aprendizaje_ia(df_bp):
    w = {
        "goles": 1.0, "corners": 1.0, "doble": 1.0, "remates": 1.0, "tarjetas": 1.0,
        "mult_rem": 1.0, "mult_xg": 1.0, "alerta_flojos": []
    }
    if df_bp.empty or "Estado_Final" not in df_bp.columns:
        return w
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO", "APRENDIZAJE"])]
    if cerr.empty:
        return w
    for k, pat, nom in [
        ("goles", "OVER 1.5|UNDER 3|UNDER 4|BTTS|1T|O0.5", "Goles/BTTS"),
        ("corners", "CORNER|ESQUINA", "Tiros de Esquina"),
        ("doble", "1X|X2|GANA", "Resultado/Doble"),
        ("remates", "REMATE|SOT", "Remates/SOT"),
        ("tarjetas", "TARJETA", "Tarjetas")
    ]:
        sub_ok = cerr["Detalle_Patas"].str.contains(f"({pat}).*:OK", case=False, na=False, regex=True).sum() if "Detalle_Patas" in cerr.columns else 0
        sub_fa = cerr["Detalle_Patas"].str.contains(f"({pat}).*:FALLO", case=False, na=False, regex=True).sum() if "Detalle_Patas" in cerr.columns else 0
        tot_p = sub_ok + sub_fa
        if tot_p >= 3:
            acc = sub_ok / tot_p
            w[k] = round(max(0.88, min(1.06, 0.90 + acc * 0.16)), 3)
            if acc < 0.78:
                w["alerta_flojos"].append(f"{nom} ({acc*100:.0f}% en {tot_p} patas)")
    if "Detalle_Patas" in cerr.columns:
        fallos_rem = cerr["Detalle_Patas"].str.contains("Rem.*FALLO", case=False, na=False, regex=True).sum()
        if fallos_rem >= 2:
            w["mult_rem"] = round(max(0.84, 1.0 - fallos_rem * 0.03), 3)
            w["alerta_flojos"].append(f"Recalibrado Remates x{w['mult_rem']} ({fallos_rem} desvios reales)")
    return w

def calcular_jugadores_detallados(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v):
    xi_l = xi_data.get("xi_l", [])
    xi_v = xi_data.get("xi_v", [])
    prf_l = obtener_perfil_evolutivo(local)
    prf_v = obtener_perfil_evolutivo(visita)
    jug_real_l = _limpiar_local(prf_l["Jugadores_Clave"]) if prf_l and str(prf_l.get("Jugadores_Clave", "-")) != "-" else ""
    jug_real_v = _limpiar_local(prf_v["Jugadores_Clave"]) if prf_v and str(prf_v.get("Jugadores_Clave", "-")) != "-" else ""

    candidatos = []
    for eq, xi, lam, sf, jreal in [(local, xi_l, lam_l, sf_l, jug_real_l), (visita, xi_v, lam_v, sf_v, jug_real_v)]:
        if xi:
            ofensivos = [x for x in xi if len(x) >= 3 and x[2] in ["F", "FW", "ST", "M", "MF"]]
            if len(ofensivos) < 2:
                ofensivos = xi[7:11] if len(xi) >= 9 else xi[-3:]
            pesos_pos = [0.34, 0.27, 0.23, 0.20]
            for idx_p, item in enumerate(ofensivos[:4]):
                num, nom = item[0], item[1]
                w_p = pesos_pos[idx_p] if idx_p < len(pesos_pos) else 0.20
                tag_ia = ""
                if jreal and len(_limpiar_local(nom)) >= 4 and _limpiar_local(nom).split()[-1] in jreal:
                    w_p = min(0.45, w_p + 0.08)
                    tag_ia = " · 🔥 Clave IA"
                lam_sot_j = max(0.35, sf * w_p * 1.15)
                lam_gol_j = max(0.12, lam * w_p * 1.25)
                p_1sot = min(92.0, round((1.0 - math.exp(-lam_sot_j)) * 100.0, 1))
                p_2sot = min(74.0, round((1.0 - math.exp(-lam_sot_j) * (1.0 + lam_sot_j)) * 100.0, 1))
                p_1gol = min(72.0, round((1.0 - math.exp(-lam_gol_j)) * 100.0, 1))
                p_2gol = min(38.0, round((1.0 - math.exp(-lam_gol_j) * (1.0 + lam_gol_j)) * 100.0, 1))
                candidatos.append((p_1sot, p_2sot, p_1gol, p_2gol, f"#{num} {nom} ({eq}) · Peso {int(w_p*100)}%{tag_ia}"))
    candidatos.sort(reverse=True)
    if candidatos:
        return candidatos[:3]
    for eq, prf, lam, sf in [(local, prf_l, lam_l, sf_l), (visita, prf_v, lam_v, sf_v)]:
        if prf and str(prf.get("Jugadores_Clave", "-")) != "-":
            j0 = str(prf["Jugadores_Clave"]).split("|")[0].strip()
            ls = max(1.1, sf * 0.38)
            lg = max(0.45, lam * 0.40)
            candidatos.append((
                round((1.0 - math.exp(-ls)) * 100.0, 1),
                round((1.0 - math.exp(-ls) * (1.0 + ls)) * 100.0, 1),
                round((1.0 - math.exp(-lg)) * 100.0, 1),
                round((1.0 - math.exp(-lg) * (1.0 + lg)) * 100.0, 1),
                f"{j0} ({eq}) — Memoria Real IA"
            ))
    if candidatos:
        candidatos.sort(reverse=True)
        return candidatos[:3]
    top_eq = local if (lam_l + sf_l*0.2) >= (lam_v + sf_v*0.2) else visita
    ls = max(1.1, max(sf_l, sf_v) * 0.34)
    lg = max(0.45, max(lam_l, lam_v) * 0.36)
    return [(
        round((1.0 - math.exp(-ls)) * 100.0, 1),
        round((1.0 - math.exp(-ls) * (1.0 + ls)) * 100.0, 1),
        round((1.0 - math.exp(-lg)) * 100.0, 1),
        round((1.0 - math.exp(-lg) * (1.0 + lg)) * 100.0, 1),
        f"Delantero Centro / #9 ({top_eq}) — Peso 34%"
    )]

def _deducir_formacion(xi):
    if not xi or len(xi) < 7:
        return "4-3-3"
    defs = sum(1 for x in xi[1:] if len(x) >= 3 and x[2] in ["D", "DF", "CB", "LB", "RB"])
    mids = sum(1 for x in xi[1:] if len(x) >= 3 and x[2] in ["M", "MF", "CM", "DM", "AM"])
    fwds = sum(1 for x in xi[1:] if len(x) >= 3 and x[2] in ["F", "FW", "ST", "LW", "RW"])
    if defs + mids + fwds >= 8 and defs >= 3 and fwds >= 1:
        return f"{defs}-{mids}-{fwds}"
    return "4-3-3"

def dibujar_cancha_svg(local, visita, xi_l, xi_v, arbitro_txt, col_l, col_v):
    form_l = _deducir_formacion(xi_l)
    form_v = _deducir_formacion(xi_v)
    pos_l = [(72,185),(152,62),(152,144),(152,226),(152,308),(236,112),(236,258),(316,72),(316,185),(316,298),(376,185)]
    pos_v = [(728,185),(648,62),(648,144),(648,226),(648,308),(564,112),(564,258),(484,72),(484,185),(484,298),(424,185)]
    svg = [
        '<svg viewBox="0 0 800 375" style="width:100%; border-radius:10px; border:1px solid #10B981; background:#091512; margin-bottom:8px;">',
        f'<text x="20" y="21" fill="{col_l[0]}" font-size="12" font-weight="900">{local[:16].upper()} ({form_l})</text>',
        f'<text x="780" y="21" text-anchor="end" fill="{col_v[0]}" font-size="12" font-weight="900">({form_v}) {visita[:16].upper()}</text>',
        '<rect x="15" y="30" width="770" height="315" rx="6" fill="#0D221B" stroke="#10B981" stroke-width="1.8"/>',
        '<line x1="400" y1="30" x2="400" y2="345" stroke="#10B981" stroke-width="1.5"/>',
        '<circle cx="400" cy="187" r="44" fill="none" stroke="#10B981" stroke-width="1.5"/>',
        '<circle cx="400" cy="187" r="3" fill="#4ADE80"/>',
        '<rect x="15" y="102" width="108" height="170" fill="none" stroke="#10B981" stroke-width="1.5"/>',
        '<rect x="677" y="102" width="108" height="170" fill="none" stroke="#10B981" stroke-width="1.5"/>'
    ]
    for i, (x, y) in enumerate(pos_l):
        num = xi_l[i][0] if i < len(xi_l) else str(i+1)
        nom = xi_l[i][1][:10] if i < len(xi_l) else ""
        svg.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{col_l[0]}" stroke="{col_l[1]}" stroke-width="2.2"/>')
        svg.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="{col_l[1]}" font-size="12" font-weight="900">{num}</text>')
        if nom:
            svg.append(f'<text x="{x}" y="{y+26}" text-anchor="middle" fill="#E2E8F0" font-size="9.5" font-weight="800">{nom}</text>')
    for i, (x, y) in enumerate(pos_v):
        num = xi_v[i][0] if i < len(xi_v) else str(i+1)
        nom = xi_v[i][1][:10] if i < len(xi_v) else ""
        svg.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{col_v[0]}" stroke="{col_v[1]}" stroke-width="2.2"/>')
        svg.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" fill="{col_v[1]}" font-size="12" font-weight="900">{num}</text>')
        if nom:
            svg.append(f'<text x="{x}" y="{y+26}" text-anchor="middle" fill="#E2E8F0" font-size="9.5" font-weight="800">{nom}</text>')
    svg.append(f'<text x="400" y="364" text-anchor="middle" fill="#FDE047" font-size="11" font-weight="800">{arbitro_txt}</text>')
    svg.append('</svg>')
    return "".join(svg)

def extraer_series_equipo(df, equipo, es_local, perf):
    p = PERFILES[perf]
    f_mkt, n_vig = calcular_fuerza_mercado_b365(df, equipo)
    adn_info = calcular_adn_tactico(df, equipo, es_local)
    df_uso = df
    if "Temp_CSV" in df.columns:
        temps_unicas = [t for t in df["Temp_CSV"].dropna().unique()]
        if temps_unicas:
            sub_v = df[(df["Temp_CSV"] == temps_unicas[0]) & ((df["HomeTeam"] == equipo) | (df["AwayTeam"] == equipo))]
            if len(sub_v) >= 6:
                df_uso = df[df["Temp_CSV"] == temps_unicas[0]]
    if es_local:
        sub = df_uso[df_uso["HomeTeam"] == equipo].tail(8)
        gf = sub["FTHG"].dropna().tolist() if "FTHG" in sub else []
        gc = sub["FTAG"].dropna().tolist() if "FTAG" in sub else []
        ht_f = sub["HTHG"].dropna().tolist() if "HTHG" in sub else []
        ht_c = sub["HTAG"].dropna().tolist() if "HTAG" in sub else []
        rf = sub["HS"].dropna().tolist() if "HS" in sub else []
        rc = sub["AS"].dropna().tolist() if "AS" in sub else []
        sf = sub["HST"].dropna().tolist() if "HST" in sub else []
        sc = sub["AST"].dropna().tolist() if "AST" in sub else []
        cf = sub["HC"].dropna().tolist() if "HC" in sub else []
        cc = sub["AC"].dropna().tolist() if "AC" in sub else []
        tf = (sub["HY"].fillna(0) + sub["AY"].fillna(0)).tolist() if {"HY", "AY"}.issubset(sub.columns) else []
    else:
        sub = df_uso[df_uso["AwayTeam"] == equipo].tail(8)
        gf = sub["FTAG"].dropna().tolist() if "FTAG" in sub else []
        gc = sub["FTHG"].dropna().tolist() if "FTHG" in sub else []
        ht_f = sub["HTAG"].dropna().tolist() if "HTAG" in sub else []
        ht_c = sub["HTHG"].dropna().tolist() if "HTHG" in sub else []
        rf = sub["AS"].dropna().tolist() if "AS" in sub else []
        rc = sub["HS"].dropna().tolist() if "HS" in sub else []
        sf = sub["AST"].dropna().tolist() if "AST" in sub else []
        sc = sub["HST"].dropna().tolist() if "HST" in sub else []
        cf = sub["AC"].dropna().tolist() if "AC" in sub else []
        cc = sub["HC"].dropna().tolist() if "HC" in sub else []
        tf = (sub["HY"].fillna(0) + sub["AY"].fillna(0)).tolist() if {"HY", "AY"}.issubset(sub.columns) else []
    goles_tot = [a + b for a, b in zip(gf, gc)]
    goles_1t = [a + b for a, b in zip(ht_f, ht_c)]
    btts_hist = [1 if (a > 0 and b > 0) else 0 for a, b in zip(gf, gc)]
    cor_tot = [a + b for a, b in zip(cf, cc)]
    rem_tot = [a + b for a, b in zip(rf, rc)]
    sot_tot = [a + b for a, b in zip(sf, sc)]
    tar_tot = tf if tf else []
    pts = [3 if a > b else (1 if a == b else 0) for a, b in zip(gf, gc)]
    no_pierde = [1 if a >= b else 0 for a, b in zip(gf, gc)]
    return {
        "gf": gf, "gc": gc, "goles_1t": goles_1t, "rf": rf, "rc": rc, "sf": sf, "sc": sc,
        "cf": cf, "cc": cc, "tf": tf, "goles_tot": goles_tot,
        "btts_hist": btts_hist, "cor_tot": cor_tot, "rem_tot": rem_tot,
        "sot_tot": sot_tot, "tar_tot": tar_tot, "pts": pts, "no_pierde": no_pierde,
        "fuerza_mkt": f_mkt, "n_vig": n_vig, "adn": adn_info
    }
def _signo_freno(proy, umbral, riesgo_baja=False, es_under=False):
    if es_under:
        margen = (umbral - proy) / max(0.5, umbral)
    else:
        margen = (proy - umbral) / max(0.5, umbral)
    if riesgo_baja or margen < 0.16:
        return "(-)", "Freno/Riesgo de recorte: NO subir linea"
    if margen >= 0.30:
        return "(+)", "Expansion con colchon real"
    return "(=)", "Entra justo al limite: respetar umbral"

def _calcular_espejo_tactico(local, visita, cond_l, cond_v, df_bp):
    df_p = st.session_state.perfiles_ia
    if df_bp.empty or df_p.empty:
        return "Espejo IA: Acumulando muestras reales por estilo tactico"
    cerr = df_bp[df_bp["Estado_Final"].isin(["VERDE", "ROJO", "APRENDIZAJE"])]
    if cerr.empty:
        return "Espejo IA: Sin partidos cerrados aun para cruzar estilos"

    tag_v = cond_v.split("(")[0].split("·")[0].strip()
    tag_l = cond_l.split("(")[0].split("·")[0].strip()
    riv_sim_v = set()
    riv_sim_l = set()
    for _, r in df_p.iterrows():
        pc = str(r.get("Perfil_Conducta", ""))
        eq_n = _limpiar_local(r.get("Equipo", ""))
        if tag_v and tag_v != "Equilibrado" and tag_v in pc:
            riv_sim_v.add(eq_n)
        if tag_l and tag_l != "Equilibrado" and tag_l in pc:
            riv_sim_l.add(eq_n)

    loc_q, vis_q = _limpiar_local(local), _limpiar_local(visita)
    hits_o15, tot_esp = 0, 0
    for _, rb in cerr.iterrows():
        part_s = str(rb.get("Partido", ""))
        ps = part_s.split(" vs ")
        if len(ps) != 2:
            continue
        el, ev = _limpiar_local(ps[0]), _limpiar_local(ps[1])
        mc_s = str(rb.get("Marcador_FT", ""))
        if "-" not in mc_s:
            continue
        try:
            g1, g2 = [int(x) for x in mc_s.split("-")]
        except Exception:
            continue
        es_espejo = ((loc_q in el or el in loc_q) and any(r in ev for r in riv_sim_v)) or ((vis_q in ev or ev in vis_q) and any(r in el for r in riv_sim_l))
        if es_espejo:
            tot_esp += 1
            if (g1 + g2) >= 2:
                hits_o15 += 1
    if tot_esp >= 1:
        pct_e = round((hits_o15 / tot_esp) * 100.0)
        return f"Espejo Tactico ({tot_esp}j vs estilo similar): {pct_e}% Over 1.5 Goles"
    return f"Espejo Tactico: Primer cruce directo {tag_l} vs {tag_v}"

def analizar_partido(local, visita, sl, sv, perf, df_bp, xi_data, bt_global, es_interliga=False, h2h_info=(None, 0), pen_man=(1.0, 1.0, 1.0, 1.0), df_ref=None):
    p = PERFILES[perf]
    w = calcular_aprendizaje_ia(df_bp)
    prf_l = obtener_perfil_evolutivo(local)
    prf_v = obtener_perfil_evolutivo(visita)
    hex_l, hex_v = calcular_hexagono_tactico(sl, sv, prf_l, prf_v)

    gf_l, _, nl = winsorizar_y_tendencia(sl["gf"], p["g"]*0.55)
    gc_l, _, _ = winsorizar_y_tendencia(sl["gc"], p["g"]*0.45)
    gf_v, _, nv = winsorizar_y_tendencia(sv["gf"], p["g"]*0.45)
    gc_v, _, _ = winsorizar_y_tendencia(sv["gc"], p["g"]*0.55)

    p_ofl = xi_data.get("penal_of_l", 1.0) * pen_man[0]
    p_defl = xi_data.get("penal_def_l", 1.0) * pen_man[1]
    p_ofv = xi_data.get("penal_of_v", 1.0) * pen_man[2]
    p_defv = xi_data.get("penal_def_v", 1.0) * pen_man[3]

    gc_l_adj = gc_l * p_defl
    gc_v_adj = gc_v * p_defv
    lam_l = calibrar((gf_l * p_ofl * 0.58 + gc_v_adj * 0.42), p["g"]*0.55) * w["mult_xg"]
    lam_v = calibrar((gf_v * p_ofv * 0.58 + gc_l_adj * 0.42), p["g"]*0.45) * w["mult_xg"]
    poi = matriz_poisson_dc(lam_l, lam_v)

    cor_l, std_cl, _ = winsorizar_y_tendencia(sl["cor_tot"], p["c"])
    cor_v, std_cv, _ = winsorizar_y_tendencia(sv["cor_tot"], p["c"])
    cor_tot = calibrar((cor_l + cor_v) * 0.5, p["c"])
    vol_cor = (std_cl + std_cv) * 0.5

    rem_l, std_rl, _ = winsorizar_y_tendencia(sl["rem_tot"], p["r"])
    rem_v, std_rv, _ = winsorizar_y_tendencia(sv["rem_tot"], p["r"])
    rem_tot = calibrar((rem_l + rem_v) * 0.5, p["r"]) * w["mult_rem"]
    vol_rem = max(2.2, (std_rl + std_rv) * 0.5)

    sot_l, _, _ = winsorizar_y_tendencia(sl["sot_tot"], p["sot"])
    sot_v, _, _ = winsorizar_y_tendencia(sv["sot_tot"], p["sot"])
    sot_tot = calibrar((sot_l + sot_v) * 0.5, p["sot"])

    tar_l, _, _ = winsorizar_y_tendencia(sl["tar_tot"], p["t"])
    tar_v, _, _ = winsorizar_y_tendencia(sv["tar_tot"], p["t"])
    tar_eq = calibrar((tar_l + tar_v) * 0.5, p["t"])

    nom_arb = xi_data.get("arbitro", "Pendiente")
    arb_prom, arb_n = calcular_promedio_arbitro(df_ref, nom_arb)
    if arb_prom is not None:
        tar_tot = round(tar_eq * 0.65 + arb_prom * 0.35, 2)
        arb_label = f"Arbitro: {nom_arb} ({arb_prom:.1f} amarillas/p · {arb_n}j)"
    else:
        tar_tot = round(tar_eq, 2)
        arb_label = f"Arbitro: {nom_arb}"

    adn_l = sl.get("adn", {"piso_rem": 21.0, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True})
    adn_v = sv.get("adn", {"piso_rem": 21.0, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True})
    es_aplanadora = (adn_l.get("adn") == "APLANADORA") or (adn_v.get("adn") == "APLANADORA")
    golpean_1t = (adn_l.get("pct_1t", 45.0) >= 54.0) or (adn_v.get("pct_1t", 45.0) >= 54.0)

    sf_l, _, _ = winsorizar_y_tendencia(sl["sf"], p["sot"]*0.55)
    sf_v, _, _ = winsorizar_y_tendencia(sv["sf"], p["sot"]*0.45)
    sc_l, _, _ = winsorizar_y_tendencia(sl["sc"], p["sot"]*0.45)
    sc_v, _, _ = winsorizar_y_tendencia(sv["sc"], p["sot"]*0.55)

    gk_l = max(0.50, min(0.90, 1.0 - (gc_l_adj / max(1.0, sc_l))))
    gk_v = max(0.50, min(0.90, 1.0 - (gc_v_adj / max(1.0, sc_v))))
    conv_l = (gf_l * p_ofl) / max(1.0, sf_l)
    conv_v = (gf_v * p_ofv) / max(1.0, sf_v)
    ipa_l = round(lam_l * 1.4 + sf_l * 0.35, 2)
    ipa_v = round(lam_v * 1.4 + sf_v * 0.35, 2)

    pts_l = np.mean(sl["pts"]) if sl["pts"] else 1.5
    pts_v = np.mean(sv["pts"]) if sv["pts"] else 1.2
    brecha_tactica = (pts_l - pts_v) * 18 + (ipa_l - ipa_v) * 6

    fm_l = sl.get("fuerza_mkt", 0.42)
    fm_v = sv.get("fuerza_mkt", 0.42)
    nvig_l = sl.get("n_vig", 6)
    nvig_v = sv.get("n_vig", 6)
    brecha_mkt = (fm_l - fm_v) * 85.0
    muestra_corta = (nl < 4) or (nv < 4) or (nvig_l < 4) or (nvig_v < 4)
    w_tact = 0.55 if muestra_corta else 0.80
    brecha = round(brecha_tactica * w_tact + brecha_mkt * (1.0 - w_tact), 1)

    sot_lg_h = max(3.0, p["sot"] * 0.55)
    sot_lg_a = max(2.5, p["sot"] * 0.45)
    sot_esp_l = (sf_l / sot_lg_h) * (sc_v / sot_lg_h) * sot_lg_h
    sot_esp_v = (sf_v / sot_lg_a) * (sc_l / sot_lg_a) * sot_lg_a
    idr = round(((sot_esp_l - sot_esp_v) * 0.45) + ((lam_l - lam_v) * 1.80) + ((fm_l - fm_v) * 2.50), 2)

    rotos_l = sum(1 for g in sl["goles_tot"] if g >= 4) / max(1, len(sl["goles_tot"])) * 100.0 if sl["goles_tot"] else 15.0
    rotos_v = sum(1 for g in sv["goles_tot"] if g >= 4) / max(1, len(sv["goles_tot"])) * 100.0 if sv["goles_tot"] else 15.0
    caos_goles = max(rotos_l, rotos_v) >= 25.0

    if caos_goles or (sot_tot >= 8.0 and poi["po15"] >= 74 and (conv_l >= 0.27 or conv_v >= 0.27)):
        regimen = "🔥 ABIERTO / CAOS (Direccion OVER)"
    elif (gc_l_adj <= 1.15 or gc_v_adj <= 1.15) and (lam_l + lam_v) <= 2.35 and not caos_goles and not golpean_1t:
        regimen = "🔒 CERRADO (Direccion UNDER Controlada)"
    elif abs(brecha) >= 16 or abs(idr) >= 1.80:
        regimen = "⚡ DESIGUAL (Superioridad Real)"
    else:
        regimen = "⚖️ MIXTO (Rango Protegido / Volumen)"

    um_c = max(5.5, min(8.5, math.floor(cor_tot * 0.72) + 0.5))
    techo_rem = 22.5 if (es_aplanadora or (abs(brecha) <= 10.0 and rem_tot >= 25.5)) else 19.5
    um_r = max(15.5, min(techo_rem, math.floor(rem_tot * 0.82) + 0.5))
    um_s = max(4.5, min(6.5, math.floor(sot_tot * 0.72) + 0.5))
    um_t = max(2.5, min(4.5, math.floor(tar_tot * 0.72) + 0.5))

    mc = simulacion_montecarlo(lam_l, lam_v, cor_tot, vol_cor, um_c)

    def rep(arr, um):
        return (sum(1 for x in arr if x > um) / len(arr) * 100.0) if arr else 72.0

    rl_o15, rv_o15 = rep(sl["goles_tot"], 1.5), rep(sv["goles_tot"], 1.5)
    rl_u35 = (sum(1 for x in sl["goles_tot"] if x < 3.5) / len(sl["goles_tot"]) * 100.0) if sl["goles_tot"] else 80.0
    rv_u35 = (sum(1 for x in sv["goles_tot"] if x < 3.5) / len(sv["goles_tot"]) * 100.0) if sv["goles_tot"] else 80.0
    rl_1t = rep(sl["goles_1t"], 0.5) if sl["goles_1t"] else 70.0
    rv_1t = rep(sv["goles_1t"], 0.5) if sv["goles_1t"] else 70.0
    rl_btts = (np.mean(sl["btts_hist"]) * 100.0) if sl["btts_hist"] else 55.0
    rv_btts = (np.mean(sv["btts_hist"]) * 100.0) if sv["btts_hist"] else 55.0
    ult4_l = (np.mean(sl["btts_hist"][-4:]) * 100.0) if len(sl["btts_hist"]) >= 2 else rl_btts
    ult4_v = (np.mean(sv["btts_hist"][-4:]) * 100.0) if len(sv["btts_hist"]) >= 2 else rv_btts
    rl_btts_no, rv_btts_no = 100.0 - rl_btts, 100.0 - rv_btts

    rl_c_ov, rv_c_ov = rep(sl["cor_tot"], um_c), rep(sv["cor_tot"], um_c)
    rl_r, rv_r = rep(sl["rem_tot"], um_r), rep(sv["rem_tot"], um_r)
    rl_s, rv_s = rep(sl["sot_tot"], um_s), rep(sv["sot_tot"], um_s)
    rl_t, rv_t = rep(sl["tar_tot"], um_t), rep(sv["tar_tot"], um_t)
    rl_1x = (np.mean(sl["no_pierde"]) * 100.0) if sl["no_pierde"] else 74.0
    rv_x2 = (np.mean(sv["no_pierde"]) * 100.0) if sv["no_pierde"] else 71.0

    bt_o15 = bt_global.get("o15", 76.0)
    bt_u35 = bt_global.get("u35", 77.0)
    bt_cor_o = bt_global.get("cor_o75", 66.0)

    p_o15 = min(92.0, round((poi["po15"] * 0.40 + mc["mc_o15"] * 0.25 + (rl_o15 + rv_o15) * 0.125 + bt_o15 * 0.10) * w["goles"], 1))
    p_u35 = min(91.0, round(((100.0 - max(0, (lam_l + lam_v - 1.8) * 14)) * 0.45 + (rl_u35 + rv_u35) * 0.20 + bt_u35 * 0.15) * w["goles"], 1))
    if caos_goles or golpean_1t:
        p_u35 = min(p_u35, 62.0)

    p_1t = min(91.0, round((poi["po05_1t"] * 0.45 + mc["mc_o05_1t"] * 0.30 + (rl_1t + rv_1t) * 0.125) * w["goles"], 1))
    p_btts_si = min(90.0, round((poi["btts_si"] * 0.45 + mc["mc_btts_si"] * 0.30 + (rl_btts + rv_btts) * 0.125) * w["goles"], 1))
    p_btts_no = min(91.0, round((poi["btts_no"] * 0.45 + mc["mc_btts_no"] * 0.30 + (rl_btts_no + rv_btts_no) * 0.125) * w["goles"], 1))

    p_cor_ov = min(86.0, round((mc["mc_cor_over"] * 0.35 + (rl_c_ov + rv_c_ov) * 0.20 + bt_cor_o * 0.25) * w["corners"], 1))
    p_rem = min(93.0, round(((rl_r + rv_r) * 0.50) * w["remates"], 1))
    p_sot = min(93.0, round(((rl_s + rv_s) * 0.42 + bt_global.get("sot_o65", 72.0) * 0.16) * w["remates"], 1))
    p_tar = min(88.0, round(((rl_t + rv_t) * 0.42 + (min(90.0, (tar_tot / max(1.0, um_t + 0.8)) * 68.0)) * 0.16) * w["tarjetas"], 1))

    adj_mkt_1x = (fm_l - fm_v) * 18.0
    p_1x_raw = (poi["p1x"] * 0.50 + mc["mc_1x"] * 0.30 + rl_1x * 0.20) * w_tact + (poi["p1x"] + adj_mkt_1x) * (1.0 - w_tact)
    p_x2_raw = (poi["px2"] * 0.50 + mc["mc_x2"] * 0.30 + rv_x2 * 0.20) * w_tact + (poi["px2"] - adj_mkt_1x) * (1.0 - w_tact)
    p_1x = min(92.0, max(35.0, round(p_1x_raw * w["doble"], 1)))
    p_x2 = min(91.0, max(35.0, round(p_x2_raw * w["doble"], 1)))

    es_desconocido = (perf == "C") or es_interliga or (nl < 6) or (nv < 6)
    um_aprob = 82.0 if es_desconocido else 80.0
    um_ind = 75.0 if es_desconocido else 72.0

    tarjetas = []
    diablo_alertas = []
    if muestra_corta:
        diablo_alertas.append(f"Muestra corta ({nl}/{nv}j): Peso mercado B365 calibrado")
    if golpean_1t:
        diablo_alertas.append(f"Sensor 1T: Golpean temprano ({adn_l.get('pct_1t',45):.0f}%/{adn_v.get('pct_1t',45):.0f}% goles en 1T — Under vetado)")
    if caos_goles:
        diablo_alertas.append(f"Detector Caos: {max(rotos_l,rotos_v):.0f}% juegos >=4 goles (Under vetado)")
    if not es_aplanadora:
        diablo_alertas.append(f"Freno Betano: No subir de {techo_rem} remates (Preferir SOT)")

    sg_s, txt_s = _signo_freno(sot_tot, um_s, muestra_corta)
    st_s = "APROBADA" if (not muestra_corta and p_sot >= um_aprob and rl_s >= um_ind and rv_s >= um_ind) else "RESPONSABILIDAD"
    tarjetas.append((0 if st_s=="APROBADA" else 1, "TIROS AL ARCO (SOT · PRIORIDAD)", f"OVER {um_s} SOT", p_sot, f"Proy: <b>{sot_tot:.1f} {sg_s}</b> · {txt_s} · Ind:{rl_s:.0f}%/{rv_s:.0f}%", st_s, "Stake 2.5%" if st_s=="APROBADA" else "Stake 1%", f"👉 SUGERENCIA: {txt_s} · Max {um_s+1.0} SOT"))

    tasa_banda = (cor_tot / max(10.0, rem_tot)) * 10.0
    fav_central = (idr >= 1.80) and (tasa_banda < 4.4) and (cor_tot <= 9.6)
    if fav_central:
        diablo_alertas.append(f"Favorito Central (IDR {idr:+.2f} · Banda {tasa_banda:.1f}/10r): Over Corners vetado -> Under 13.5 (86.7% BT)")
        p_u135 = min(87.0, round(82.0 + max(0.0, (10.5 - cor_tot) * 2.0), 1))
        st_c = "APROBADA" if (p_u135 >= 83.0 and cor_tot <= 9.2) else "RESPONSABILIDAD"
        tarjetas.append((0 if st_c=="APROBADA" else 1, "DIRECCION CORNERS [UNDER PROTEGIDO]", "UNDER 13.5 CORNERS", p_u135, f"Proy: <b>{cor_tot:.1f} (+)</b> · Ataque central ({tasa_banda:.1f}/10r) · BT:86.7%", st_c, "Stake 2%" if st_c=="APROBADA" else "Stake 1%", "👉 SUGERENCIA: Favorito central cierra bandas · No bajar de Under 13.5"))
    else:
        sg_c, txt_c = _signo_freno(cor_tot, um_c, tasa_banda < 4.4)
        st_c = "APROBADA" if (p_cor_ov >= 80.0 and rl_c_ov >= 78.0 and rv_c_ov >= 78.0 and tasa_banda >= 4.4) else "RESPONSABILIDAD"
        sug_cor_txt = f"👉 SUGERENCIA: Banda baja ({tasa_banda:.1f}/10r) · Evitar Over o usar UNDER 13.5 CORNERS" if tasa_banda < 4.4 else f"👉 SUGERENCIA: {txt_c} · No pasar de {um_c+1.0} corners"
        tarjetas.append((0 if st_c=="APROBADA" else 1, "DIRECCION CORNERS [OVER]", f"OVER {um_c} CORNERS", p_cor_ov, f"Proy: <b>{cor_tot:.1f} {sg_c}</b> · {txt_c} · Banda:{tasa_banda:.1f}/10r", st_c, "Stake 2%" if st_c=="APROBADA" else "Stake 1%", sug_cor_txt))

    sg_r, txt_r = _signo_freno(rem_tot, um_r, (not es_aplanadora) or muestra_corta)
    adn_tag = "ADN Aplanadora" if es_aplanadora else f"Ritmo Variable (Techo {techo_rem})"
    st_r = "APROBADA" if (not muestra_corta and p_rem >= um_aprob and rl_r >= um_ind and rv_r >= um_ind) else "RESPONSABILIDAD"
    tarjetas.append((0 if st_r=="APROBADA" else 1, "VOLUMEN REMATES", f"OVER {um_r} REMATES", p_rem, f"Proy: <b>{rem_tot:.1f} {sg_r}</b> · {txt_r} · {adn_tag}", st_r, "Stake 2%" if st_r=="APROBADA" else "Stake 1%", f"👉 SUGERENCIA: {txt_r} · Si Betano pide >{techo_rem}, cambiar por SOT"))

    xg_tot = lam_l + lam_v
    tope_individual_ok = (lam_l <= 1.80) and (lam_v <= 1.80)
    if (not caos_goles) and (not golpean_1t) and tope_individual_ok and (xg_tot <= 2.38) and p_u35 >= p_o15:
        sg_g, txt_g = _signo_freno(xg_tot, 3.5, caos_goles or golpean_1t, es_under=True)
        st_g = "APROBADA" if (p_u35 >= um_aprob and rl_u35 >= um_ind and rv_u35 >= um_ind) else "RESPONSABILIDAD"
        tarjetas.append((0 if st_g=="APROBADA" else 1, "DIRECCION GOLES [UNDER]", "UNDER 3.5 GOLES (o O0.5 + U4.5)", p_u35, f"xG: <b>{xg_tot:.2f} {sg_g}</b> · {txt_g} · Ind:{rl_u35:.0f}%/{rv_u35:.0f}%", st_g, "Stake 3%" if st_g=="APROBADA" else "Stake 1.5%", f"👉 SUGERENCIA: {txt_g} · Usar solo Single (no combinar)"))
    else:
        veto_perfc = (perf == "C") and (xg_tot <= 2.45)
        baja_conv = (conv_l < 0.12 and gc_v_adj <= 0.90) or (conv_v < 0.12 and gc_l_adj <= 0.90)
        duelo_cerrado = (gc_l_adj <= 1.10) and (gc_v_adj <= 1.10)
        if duelo_cerrado:
            diablo_alertas.append(f"Duelo Tactico Cerrado (GC {gc_l_adj:.2f} vs {gc_v_adj:.2f}): Over 1.5 vetado (Riesgo 1-0/0-1)")
        sg_g, txt_g = _signo_freno(xg_tot, 1.5, (xg_tot < 1.95) or veto_perfc or baja_conv or duelo_cerrado)
        st_g = "APROBADA" if ((not veto_perfc) and (not baja_conv) and (not duelo_cerrado) and p_o15 >= um_aprob and rl_o15 >= um_ind and rv_o15 >= um_ind) else "RESPONSABILIDAD"
        sug_g_txt = "👉 SUGERENCIA: Duelo cerrado (GC <= 1.1 ambos · Riesgo 1-0/0-1) · Usar O0.5 o SOT/X2" if duelo_cerrado else ("👉 SUGERENCIA: Baja conversion ante defensa solida · Evitar Over 1.5 y jugar SOT/Corners" if baja_conv else ("👉 SUGERENCIA: Liga cerrada (Perfil C) con xG <= 2.45 · Evitar Over 1.5 y priorizar 1X/Corners" if veto_perfc else f"👉 SUGERENCIA: {txt_g} · Esperar gol temprano o cubrir O0.5"))
        tarjetas.append((0 if st_g=="APROBADA" else 1, "DIRECCION GOLES [OVER]", "OVER 1.5 GOLES", p_o15, f"xG: <b>{xg_tot:.2f} {sg_g}</b> · {txt_g} · Ind:{rl_o15:.0f}%/{rv_o15:.0f}%", st_g, "Stake 3%" if st_g=="APROBADA" else "Stake 1.5%", sug_g_txt))

    if brecha >= 0:
        sg_d = "(+)" if idr >= 1.80 else ("(=)" if idr >= 1.20 else "(-)")
        ok_1x = (not es_interliga) and (p_1x >= um_aprob) and (brecha >= 15.0) and (idr >= 1.80) and (rl_1x >= um_ind)
        cj_1x = round(100.0 / max(1.0, p_1x), 2)
        sug_1x = "👉 SUGERENCIA: Falso favorito (IDR < +1.80) · No forzar 1X, jugar SOT/Corners" if idr < 1.80 else "👉 SUGERENCIA: Partido parejo · No forzar ganador directo"
        tarjetas.append((0 if ok_1x else 1, "RESULTADO / DOBLE OPORTUNIDAD", f"1X {local} (Justa >= {round(cj_1x*1.04,2)})", p_1x, f"IDR: <b>{idr:+.2f} {sg_d}</b> · Brecha:{brecha:+.0f} · 1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}%", "APROBADA" if ok_1x else "RESPONSABILIDAD", "Stake 3%" if ok_1x else "Stake 1.5%", sug_1x))
    else:
        sg_d = "(+)" if idr <= -1.90 else ("(=)" if idr <= -1.30 else "(-)")
        ok_x2 = (not es_interliga) and (p_x2 >= um_aprob) and (brecha <= -15.0) and (idr <= -1.90) and (rv_x2 >= um_ind)
        cj_x2 = round(100.0 / max(1.0, p_x2), 2)
        sug_x2 = "👉 SUGERENCIA: Visitante sin dominio real (IDR > -1.90) · No forzar X2" if idr > -1.90 else "👉 SUGERENCIA: Visitante sin ventaja clara · No forzar X2"
        tarjetas.append((0 if ok_x2 else 1, "RESULTADO / DOBLE OPORTUNIDAD", f"X2 {visita} (Justa >= {round(cj_x2*1.04,2)})", p_x2, f"IDR: <b>{idr:+.2f} {sg_d}</b> · Brecha:{brecha:+.0f} · 1:{poi['p1']:.0f}% X:{poi['px']:.0f}% 2:{poi['p2']:.0f}%", "APROBADA" if ok_x2 else "RESPONSABILIDAD", "Stake 3%" if ok_x2 else "Stake 1.5%", sug_x2))

    sg_t, txt_t = _signo_freno(tar_tot, um_t, arb_prom is None)
    st_tar = "APROBADA" if (p_tar >= 80.0 and rl_t >= 72.0 and rv_t >= 72.0) else "RESPONSABILIDAD"
    tarjetas.append((0 if st_tar=="APROBADA" else 1, "TARJETAS / AMARILLAS", f"OVER {um_t} TARJETAS", p_tar, f"Proy: <b>{tar_tot:.1f} {sg_t}</b> · {txt_t} · {arb_label}", st_tar, "Stake 2%" if st_tar=="APROBADA" else "Stake 1%", f"👉 SUGERENCIA: {txt_t} · Confirmar arbitro antes de entrar"))

    h2h_pct, h2h_n = h2h_info
    h2h_tag = f"H2H:{h2h_pct:.0f}%({h2h_n}j)" if h2h_pct is not None else "H2H:Sin previos"
    btts_si_ok = (
        (lam_l >= 1.15) and (lam_v >= 1.15) and (sf_l >= 4.0) and (sf_v >= 4.0)
        and (gc_l_adj >= 1.20) and (gc_v_adj >= 1.20) and (gk_l <= 0.70) and (gk_v <= 0.70)
        and (ult4_l >= 75.0) and (ult4_v >= 75.0) and (rl_btts >= 70.0) and (rv_btts >= 70.0)
        and (p_btts_si >= 85.0)
    )
    btts_no_ok = (
        (xg_tot <= 2.15) and (sot_tot <= 7.0)
        and ((gc_l_adj <= 0.90 and gk_l >= 0.74) or (gc_v_adj <= 0.90 and gk_v >= 0.74) or (gf_l <= 0.75) or (gf_v <= 0.75))
        and (rl_btts_no >= 75.0) and (rv_btts_no >= 75.0)
        and (p_btts_no >= 85.0)
    )
    if btts_si_ok:
        tarjetas.append((0, "AMBOS MARCAN [SI · BLINDADO]", "BTTS — SI", p_btts_si, f"Tendencia: <b>(+)</b> · {h2h_tag} · Ult4:{ult4_l:.0f}%/{ult4_v:.0f}% · GK:{gk_l*100:.0f}%/{gk_v*100:.0f}%", "APROBADA", "Stake 2.5%", ""))
    elif btts_no_ok:
        tarjetas.append((0, "AMBOS MARCAN [NO · BLINDADO]", "BTTS — NO", p_btts_no, f"Tendencia: <b>(+)</b> · {h2h_tag} · xG:{xg_tot:.2f} · SOT:{sot_tot:.1f}", "APROBADA", "Stake 2.5%", ""))
    else:
        p_b_show = max(p_btts_si, p_btts_no)
        tarjetas.append((1, "AMBOS MARCAN [FILTRO ESTRICTO]", "NO OPERAR BTTS (Inseguro)", p_b_show, f"SI:{p_btts_si:.0f}% / NO:{p_btts_no:.0f}% · {h2h_tag} · Ult4:{ult4_l:.0f}%/{ult4_v:.0f}%", "RESPONSABILIDAD", "No jugar", "👉 SUGERENCIA: No cumple los 4 filtros BTTS · Preferir Over 1.5 Goles o SOT"))

    sg_1t, txt_1t = _signo_freno(xg_tot * 0.45, 0.5, not golpean_1t)
    st_1t = "APROBADA" if (p_1t >= um_aprob and rl_1t >= um_ind and rv_1t >= um_ind) else "RESPONSABILIDAD"
    tarjetas.append((0 if st_1t=="APROBADA" else 1, "PRIMER TIEMPO (1T)", "OVER 0.5 GOLES 1T", p_1t, f"xG 1T: <b>{xg_tot*0.45:.2f} {sg_1t}</b> · {txt_1t} · Hist 1T:{rl_1t:.0f}%/{rv_1t:.0f}%", st_1t, "Stake 2%" if st_1t=="APROBADA" else "Stake 1%", f"👉 SUGERENCIA: {txt_1t} · Mejor en vivo al min 15"))

    tarjetas.sort(key=lambda x: (x[0], -x[3]))
    top_jug = calcular_jugadores_detallados(local, visita, xi_data, lam_l, lam_v, sf_l, sf_v)
    verdes_top = [t for t in tarjetas if t[5] == "APROBADA"][:2]
    flojos_str = " | ".join(w["alerta_flojos"]) if w["alerta_flojos"] else "Sin desviaciones criticas"
    diablo_str = " · ".join(diablo_alertas) if diablo_alertas else "Sin trampas de mercado detectadas"

    cond_l = f"{prf_l['Perfil_Conducta']} ({prf_l['Muestras']}j)" if prf_l else hex_l["tactica"]
    cond_v = f"{prf_v['Perfil_Conducta']} ({prf_v['Muestras']}j)" if prf_v else hex_v["tactica"]
    espejo_txt = _calcular_espejo_tactico(local, visita, cond_l, cond_v, df_bp)

    narrativa = [
        f"1. TACTICA HEXAGONO + IDR: {local}: {cond_l} · {visita}: {cond_v} · IDR Real: {idr:+.2f}.",
        f"2. ESPEJO DE RIVALES: {espejo_txt}.",
        f"3. FORTALEZAS Y DEBILIDADES: {local} ({hex_l['forts']} / Deb: {hex_l['debs']}) · {visita} ({hex_v['forts']} / Deb: {hex_v['debs']}).",
        f"4. ARBITRO Y DISCIPLINA: {arb_label} · Proy tarjetas: {tar_tot:.1f} {sg_t} · Muestra {nl}/{nv}j.",
        f"5. ABOGADO DEL DIABLO: {diablo_str} · Memoria IA ({len(df_bp)}j): {flojos_str}.",
        f"6. LECTURA TOP ({len(verdes_top)} APROBADAS): {'🟢 ' + ' + '.join([f'{x[2]} ({x[3]:.0f}%)' for x in verdes_top]) if verdes_top else '🟡 Estudio/Aprendizaje (No va a Telegram ni cuenta en KPI)'}"
    ]
    return {
        "regimen": regimen, "gc_l": gc_l_adj, "gc_v": gc_v_adj, "gk_l": gk_l, "gk_v": gk_v,
        "ipa_l": ipa_l, "ipa_v": ipa_v, "muestra": f"{nl}/{nv}j",
        "tarjetas": tarjetas, "top_jug": top_jug, "narrativa": narrativa,
        "arb_label": arb_label, "rem_tot": rem_tot, "vol_rem": vol_rem,
        "sot_tot": sot_tot, "cor_tot": cor_tot, "vol_cor": vol_cor, "techo_rem": techo_rem,
        "hex_l": hex_l, "hex_v": hex_v
    }
def _actualizar_perfil_evolutivo(equipo, gf_r, gc_r, sot_r, rem_r, cor_r, jugadores_nuevos):
    if not equipo or len(str(equipo).strip()) < 3:
        return
    df_p = st.session_state.perfiles_ia
    eq_clean = str(equipo).strip()
    eq_l = _limpiar_local(eq_clean)
    hoy_s = _hoy_arg()
    idx_ex = None
    if not df_p.empty:
        for i, r in df_p.iterrows():
            el = _limpiar_local(r["Equipo"])
            if eq_l == el or (len(eq_l) >= 4 and (eq_l in el or el in eq_l)):
                idx_ex = i
                break

    if idx_ex is not None:
        r_old = df_p.loc[idx_ex]
        m_old = int(r_old.get("Muestras", 1) or 1)
        m_new = m_old + 1
        gf_m = round((float(r_old.get("GF_Real", gf_r)) * m_old + gf_r) / m_new, 2)
        gc_m = round((float(r_old.get("GC_Real", gc_r)) * m_old + gc_r) / m_new, 2)
        sot_m = round((float(r_old.get("SOT_Real", sot_r)) * m_old + sot_r) / m_new, 1) if sot_r > 0 else float(r_old.get("SOT_Real", 0))
        rem_m = round((float(r_old.get("Rem_Real", rem_r)) * m_old + rem_r) / m_new, 1) if rem_r > 0 else float(r_old.get("Rem_Real", 0))
        cor_m = round((float(r_old.get("Cor_Real", cor_r)) * m_old + cor_r) / m_new, 1) if cor_r > 0 else float(r_old.get("Cor_Real", 0))
        jug_prev = str(r_old.get("Jugadores_Clave", "-"))
        lista_j = [x.strip() for x in jug_prev.split("|") if x.strip() and x.strip() != "-"]
        for jn in jugadores_nuevos:
            if jn and jn not in lista_j:
                lista_j.insert(0, jn)
        jug_final = " | ".join(lista_j[:4]) if lista_j else "-"
    else:
        m_new = 1
        gf_m, gc_m = round(float(gf_r), 2), round(float(gc_r), 2)
        sot_m = round(float(sot_r), 1)
        rem_m = round(float(rem_r), 1)
        cor_m = round(float(cor_r), 1)
        jug_final = " | ".join(jugadores_nuevos[:4]) if jugadores_nuevos else "-"

    banda_m = round((cor_m / max(1.0, rem_m)) * 10.0, 1) if rem_m > 0 else 0.0
    tags_c = []
    if rem_m >= 14.0 or sot_m >= 5.0:
        tags_c.append("Aplanadora")
    elif rem_m > 0 and rem_m <= 9.5:
        tags_c.append("Bajo Volumen")
    if gf_m >= 1.7:
        tags_c.append("Goleador")
    elif gc_m <= 0.9:
        tags_c.append("Solido Defensivo")
    if banda_m >= 4.6:
        tags_c.append("Banda Alta")
    elif banda_m > 0 and banda_m <= 3.8:
        tags_c.append("Ataque Central")
    conducta_str = " · ".join(tags_c) if tags_c else "Equilibrado"

    fila_n = {
        "Equipo": eq_clean, "Muestras": m_new, "GF_Real": gf_m, "GC_Real": gc_m,
        "SOT_Real": sot_m, "Rem_Real": rem_m, "Cor_Real": cor_m, "Banda_Real": banda_m,
        "Perfil_Conducta": conducta_str, "Jugadores_Clave": jug_final, "Ultima_Act": hoy_s
    }
    if idx_ex is not None:
        for k, v in fila_n.items():
            df_p.at[idx_ex, k] = v
    else:
        df_p = pd.concat([pd.DataFrame([fila_n])[COLS_PRF], df_p], ignore_index=True)
    st.session_state.perfiles_ia = df_p
    guardar_perfiles_ia(df_p)

def _evaluar_tarjetas_contra_real(tarjetas_str, gh, ga, cor_tot, sot_tot, rem_tot, tar_tot):
    if not tarjetas_str or str(tarjetas_str) in ["-", "nan", "None"]:
        return []
    tot_g = gh + ga
    res_list = []
    for raw_t in str(tarjetas_str).split(";"):
        raw_t = raw_t.strip()
        if not raw_t:
            continue
        col_tag = "G" if raw_t.startswith("[G]") else "Y"
        txt = raw_t[3:].strip()
        u = txt.upper()
        if "NO OPERAR BTTS" in u:
            continue
        ok = None
        if "OVER 1.5 GOLES" in u:
            ok = tot_g >= 2
        elif "UNDER 3.5 GOLES" in u:
            ok = tot_g <= 3
        elif "OVER 0.5 GOLES 1T" in u:
            ok = tot_g >= 1
        elif "BTTS — SI" in u:
            ok = (gh >= 1 and ga >= 1)
        elif "BTTS — NO" in u:
            ok = not (gh >= 1 and ga >= 1)
        elif u.startswith("1X "):
            ok = gh >= ga
        elif u.startswith("X2 "):
            ok = ga >= gh
        elif "CORNERS" in u and cor_tot > 0:
            try:
                num_c = float([x for x in u.split() if "." in x][0])
                ok = (cor_tot > num_c) if "OVER" in u else (cor_tot < num_c)
            except Exception:
                pass
        elif "SOT" in u and sot_tot > 0:
            try:
                num_s = float([x for x in u.split() if "." in x][0])
                ok = sot_tot > num_s
            except Exception:
                pass
        elif "REMATES" in u and rem_tot > 0:
            try:
                num_r = float([x for x in u.split() if "." in x][0])
                ok = rem_tot > num_r
            except Exception:
                pass
        elif "TARJETAS" in u and tar_tot > 0:
            try:
                num_t = float([x for x in u.split() if "." in x][0])
                ok = tar_tot > num_t
            except Exception:
                pass
        if ok is not None:
            res_list.append(f"[{col_tag}]{txt.split('(')[0].strip()}:{'OK' if ok else 'FALLO'}")
    return res_list

def _buscar_resultado_api_football(fecha_str, loc_q, vis_q):
    api_k = "".join(str(st.secrets.get("API_FOOTBALL_KEY", "")).replace('"', '').replace("'", "").split())
    if not api_k:
        return None
    p = chr(46)
    base_u = f"https://v3{p}football{p}api-sports{p}io"
    hdrs = {"x-apisports-key": api_k, "User-Agent": "LEVIATAN-AI"}
    try:
        req = urllib.request.Request(f"{base_u}/fixtures?date={fecha_str}", headers=hdrs)
        with urllib.request.urlopen(req, timeout=7) as resp:
            dt = json.loads(resp.read().decode("utf-8"))
        for fx in dt.get("response", []):
            st_s = fx.get("fixture", {}).get("status", {}).get("short", "")
            if st_s not in ["FT", "AET", "PEN"]:
                continue
            eh = _limpiar_local(fx.get("teams", {}).get("home", {}).get("name", ""))
            ea = _limpiar_local(fx.get("teams", {}).get("away", {}).get("name", ""))
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                gh = int(fx.get("goals", {}).get("home") or 0)
                ga = int(fx.get("goals", {}).get("away") or 0)
                fix_id = fx.get("fixture", {}).get("id")
                cor_h, cor_a, sot_h, sot_a, rem_h, rem_a, tar_tot, pos_txt = 0, 0, 0, 0, 0, 0, 0, "-"
                jug_h, jug_a = [], []
                try:
                    rq2 = urllib.request.Request(f"{base_u}/fixtures/statistics?fixture={fix_id}", headers=hdrs)
                    with urllib.request.urlopen(rq2, timeout=6) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    pos_l = []
                    for idx_t, tm in enumerate(sd.get("response", [])):
                        es_h = (idx_t == 0)
                        for st_i in tm.get("statistics", []):
                            tp = st_i.get("type", "")
                            vl = st_i.get("value")
                            if vl is None:
                                continue
                            if tp == "Corner Kicks":
                                if es_h: cor_h = int(float(vl))
                                else: cor_a = int(float(vl))
                            elif tp == "Shots on Goal":
                                if es_h: sot_h = int(float(vl))
                                else: sot_a = int(float(vl))
                            elif tp == "Total Shots":
                                if es_h: rem_h = int(float(vl))
                                else: rem_a = int(float(vl))
                            elif tp in ["Yellow Cards", "Red Cards"]:
                                tar_tot += int(float(vl))
                            elif tp == "Ball Possession":
                                pos_l.append(str(vl))
                    if len(pos_l) == 2:
                        pos_txt = f"{pos_l[0]} vs {pos_l[1]}"
                except Exception:
                    pass
                try:
                    rq3 = urllib.request.Request(f"{base_u}/fixtures/events?fixture={fix_id}&type=Goal", headers=hdrs)
                    with urllib.request.urlopen(rq3, timeout=5) as r3:
                        evd = json.loads(r3.read().decode("utf-8"))
                    for evg in evd.get("response", []):
                        p_nom = evg.get("player", {}).get("name", "")
                        t_nom = _limpiar_local(evg.get("team", {}).get("name", ""))
                        if p_nom:
                            if loc_q in t_nom or t_nom in loc_q:
                                jug_h.append(p_nom)
                            else:
                                jug_a.append(p_nom)
                except Exception:
                    pass
                return (gh, ga, cor_h+cor_a, sot_h+sot_a, rem_h+rem_a, tar_tot, pos_txt, (sot_h, rem_h, cor_h, jug_h), (sot_a, rem_a, cor_a, jug_a))
    except Exception:
        pass
    return None

def _notificar_telegram_scan(local, visita, out, liga_cod):
    part_id = f"{local} vs {visita}"
    verdes_top = [t for t in out["tarjetas"] if t[5] == "APROBADA" and t[3] >= 80.0][:2]
    if verdes_top and part_id not in st.session_state.tg_enviados:
        st.session_state.tg_enviados.add(part_id)
        picks_tg = "\n".join([f"✅ {x[2].split('(')[0].strip()} ({x[3]:.0f}% · {x[7]})" for x in verdes_top])
        msg_tg = (
            f"🐺 LEVIATAN AI 2027 · RECOMENDACION OFICIAL\n"
            f"⚽ {part_id} [{liga_cod}]\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"{picks_tg}\n"
            f"📊 Proy: {out['sot_tot']:.1f} SOT · {out['cor_tot']:.1f} Cor · {out['rem_tot']:.1f} Rem\n"
            f"⚖️ {out['arb_label']}"
        )
        enviar_telegram(msg_tg, silencioso=True)

def auto_auditar_pendientes():
    df_a = st.session_state.base_propia
    if df_a.empty or "Estado_Final" not in df_a.columns:
        return
    pend = df_a[df_a["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"])]
    if pend.empty:
        return
    p = chr(46)
    host = f"https://site{p}api{p}espn{p}com"
    slugs_rev = ["eng.1", "eng.2", "eng.3", "esp.1", "ita.1", "ita.2", "ita.3", "ger.1", "fra.1", "bel.1", "por.1", "por.2", "ned.1", "aus.1", "sco.1", "isr.1", "uefa.champions", "afc.champions", "sau.1", "egy.1", "arg.1", "bra.1"]
    eventos_fin = []
    for slug in slugs_rev:
        u = f"{host}/apis/site/v2/sports/soccer/{slug}/scoreboard"
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                dt = json.loads(resp.read().decode("utf-8"))
            for ev in dt.get("events", []):
                cp = ev.get("competitions", [{}])[0]
                if cp.get("status", {}).get("type", {}).get("state") == "post":
                    eh, ea, gh, ga = "", "", 0, 0
                    for c in cp.get("competitors", []):
                        tn = _limpiar_local(c.get("team", {}).get("displayName", ""))
                        sc_v = int(float(c.get("score", 0)))
                        if c.get("homeAway") == "home":
                            eh, gh = tn, sc_v
                        else:
                            ea, ga = tn, sc_v
                    eventos_fin.append((slug, ev.get("id"), eh, ea, gh, ga))
        except Exception:
            continue
    hubo_cambios = False
    for idx, row in pend.iterrows():
        part_orig = str(row["Partido"])
        partes_orig = part_orig.split(" vs ")
        if len(partes_orig) != 2:
            continue
        loc_orig, vis_orig = partes_orig[0].strip(), partes_orig[1].strip()
        loc_q, vis_q = _limpiar_local(loc_orig), _limpiar_local(vis_orig)
        datos_reales = None
        for slug, ev_id, eh, ea, gh, ga in eventos_fin:
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                cor_h, cor_a, sot_h, sot_a, rem_h, rem_a, tar_tot, pos_txt = 0, 0, 0, 0, 0, 0, 0, "-"
                jug_h, jug_a = [], []
                try:
                    us = f"{host}/apis/site/v2/sports/soccer/{slug}/summary?event={ev_id}"
                    rs = urllib.request.Request(us, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(rs, timeout=3) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    pos_list = []
                    for idx_t, tm in enumerate(sd.get("boxscore", {}).get("teams", [])):
                        es_h = (idx_t == 0)
                        for st_i in tm.get("statistics", []):
                            nm_s = st_i.get("name", "")
                            vl_s = str(st_i.get("displayValue", "0"))
                            if nm_s == "wonCorners":
                                if es_h: cor_h = int(float(vl_s))
                                else: cor_a = int(float(vl_s))
                            elif nm_s == "shotsOnTarget":
                                if es_h: sot_h = int(float(vl_s))
                                else: sot_a = int(float(vl_s))
                            elif nm_s == "totalShots":
                                if es_h: rem_h = int(float(vl_s))
                                else: rem_a = int(float(vl_s))
                            elif nm_s in ["yellowCards", "redCards"]:
                                tar_tot += int(float(vl_s))
                            elif nm_s == "possessionPct":
                                pos_list.append(vl_s + "%")
                    if len(pos_list) == 2:
                        pos_txt = f"{pos_list[0]} vs {pos_list[1]}"
                    for idx_r, r_tm in enumerate(sd.get("rosters", [])):
                        es_h = (idx_r == 0)
                        for ath in r_tm.get("roster", []):
                            st_ath = ath.get("stats", [])
                            if any(s.get("name") == "totalGoals" and float(s.get("value", 0)) > 0 for s in st_ath):
                                p_nm = ath.get("athlete", {}).get("displayName", "")
                                if p_nm:
                                    if es_h: jug_h.append(p_nm)
                                    else: jug_a.append(p_nm)
                except Exception:
                    pass
                datos_reales = (gh, ga, cor_h+cor_a, sot_h+sot_a, rem_h+rem_a, tar_tot, pos_txt, (sot_h, rem_h, cor_h, jug_h), (sot_a, rem_a, cor_a, jug_a))
                break

        if datos_reales is None:
            datos_reales = _buscar_resultado_api_football(str(row["Fecha"]), loc_q, vis_q)

        if datos_reales is not None:
            gh, ga, cor_tot, sot_tot, rem_tot, tar_tot, pos_txt, perf_h, perf_a = datos_reales
            _actualizar_perfil_evolutivo(loc_orig, gh, ga, perf_h[0], perf_h[1], perf_h[2], perf_h[3])
            _actualizar_perfil_evolutivo(vis_orig, ga, gh, perf_a[0], perf_a[1], perf_a[2], perf_a[3])

            st.session_state.base_propia.at[idx, "Marcador_FT"] = f"{gh}-{ga}"
            st.session_state.base_propia.at[idx, "Corners_Real"] = str(cor_tot) if cor_tot > 0 else "-"
            st.session_state.base_propia.at[idx, "SOT_Real"] = str(sot_tot) if sot_tot > 0 else "-"

            es_estudio = (str(row["Estado_Final"]) == "ESTUDIO") or str(row["Seleccion"]).startswith("ESTUDIO:")
            ctx_tarjetas = str(row["Contexto_XI"])
            eval_todas = _evaluar_tarjetas_contra_real(ctx_tarjetas, gh, ga, cor_tot, sot_tot, rem_tot, tar_tot)

            sel = str(row["Seleccion"]).upper()
            tot_g = gh + ga
            ok = True
            det_p = []
            if "OVER 1.5" in sel:
                c_ok = tot_g >= 2
                ok = ok and c_ok
                det_p.append(f"O1.5:{'OK' if c_ok else 'FALLO'}")
            if "UNDER 3.5" in sel:
                c_ok = tot_g <= 3
                ok = ok and c_ok
                det_p.append(f"U3.5:{'OK' if c_ok else 'FALLO'}")
            if "UNDER 4.5" in sel:
                c_ok = tot_g <= 4
                ok = ok and c_ok
                det_p.append(f"U4.5:{'OK' if c_ok else 'FALLO'}")
            if "BTTS — SI" in sel:
                c_ok = (gh >= 1 and ga >= 1)
                ok = ok and c_ok
                det_p.append(f"BTTS:{'OK' if c_ok else 'FALLO'}")
            if "BTTS — NO" in sel:
                c_ok = not (gh >= 1 and ga >= 1)
                ok = ok and c_ok
                det_p.append(f"BTTS_NO:{'OK' if c_ok else 'FALLO'}")
            if sel.startswith("1X"):
                c_ok = gh >= ga
                ok = ok and c_ok
                det_p.append(f"1X:{'OK' if c_ok else 'FALLO'}")
            if sel.startswith("X2"):
                c_ok = ga >= gh
                ok = ok and c_ok
                det_p.append(f"X2:{'OK' if c_ok else 'FALLO'}")

            det_final = " | ".join(eval_todas if eval_todas else det_p) if (eval_todas or det_p) else f"Rem:{rem_tot} Tar:{tar_tot}"
            st.session_state.base_propia.at[idx, "Detalle_Patas"] = det_final
            if es_estudio:
                st.session_state.base_propia.at[idx, "Estado_Final"] = "APRENDIZAJE"
            else:
                est_f = "VERDE" if ok else "ROJO"
                st.session_state.base_propia.at[idx, "Estado_Final"] = est_f
                rec_lines, obs_lines = [], []
                for item_p in det_final.split(" | "):
                    item_s = item_p.strip()
                    if not item_s:
                        continue
                    icono = "✅" if item_s.endswith(":OK") else ("❌" if item_s.endswith(":FALLO") else "•")
                    limpio = item_s.replace(":OK", "").replace(":FALLO", "")
                    if limpio.startswith("[G]"):
                        rec_lines.append(f"{icono} {limpio[3:].strip()}")
                    elif limpio.startswith("[Y]"):
                        obs_lines.append(f"{icono} {limpio[3:].strip()}")
                    else:
                        rec_lines.append(f"{icono} {limpio}")
                bloque_rec = "🟢 RECOMENDADAS:\n" + ("\n".join(rec_lines) if rec_lines else "• Sin patas")
                bloque_obs = ("\n\n🟡 EN OBSERVACION (NO JUGADAS):\n" + "\n".join(obs_lines)) if obs_lines else ""
                ficha_tg = (
                    f"🐺 LEVIATAN AI 2027 · AUDITORIA OFICIAL\n"
                    f"⚽ {row['Partido']} ({gh}-{ga})\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"📊 Posesion: {pos_txt}\n"
                    f"🎯 Remates: {rem_tot} | Al Arco: {sot_tot} | Corners: {cor_tot}\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"📌 Pronostico: {row['Seleccion']}\n"
                    f"🏆 BOLETA OFICIAL: {est_f}\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"{bloque_rec}{bloque_obs}"
                )
                enviar_telegram(ficha_tg, silencioso=True)
            hubo_cambios = True
    if hubo_cambios:
        guardar_base_local(st.session_state.base_propia)
db_ligas = cargar_todas_las_ligas()
tot_partidos_db = sum(len(v["df"]) for v in db_ligas.values())
bt_global = ejecutar_backtesting_global(db_ligas)
df_bp = st.session_state.base_propia
n_analizados = len(df_bp)
n_verdes = int((df_bp["Estado_Final"] == "VERDE").sum()) if not df_bp.empty else 0
n_rojos = int((df_bp["Estado_Final"] == "ROJO").sum()) if not df_bp.empty else 0
n_aprend = int((df_bp["Estado_Final"] == "APRENDIZAJE").sum()) if not df_bp.empty else 0
n_auditados = n_verdes + n_rojos
acc_txt = f"{(n_verdes / n_auditados)*100:.0f}%" if n_auditados > 0 else "—"
gh_ok = bool(str(st.secrets.get("GITHUB_TOKEN", "")).strip())
tv_ok = bool(str(st.secrets.get("TAVILY_API_KEY", "")).strip())

st.markdown(f'<div class="dash-hdr">{LOGO_TRILOBO_SVG}<div style="flex:1;"><div style="font-size:10px;color:#4ADE80;font-weight:800;letter-spacing:0.8px;">CENTRO DE OPERACIONES · V10.4 {"☁️ CLOUD" if gh_ok else ""} {"🌐 WEB" if tv_ok else ""}</div><div style="font-size:19px;font-weight:900;color:#F8FAFC;line-height:1.1;">LEVIATAN AI 2027</div><div style="font-size:11px;color:#94A3B8;margin-top:2px;">IDR + BTTS Blindado + Espejo IA · {tot_partidos_db:,} DB</div></div></div>', unsafe_allow_html=True)

st.markdown(f"""
<div class="kpi-grid">
  <div class="kpi-box"><div class="kpi-lbl">ANALIZADOS</div><div class="kpi-val">{n_analizados}</div><div class="kpi-sub">+{n_aprend} de estudio IA</div></div>
  <div class="kpi-box"><div class="kpi-lbl">ACIERTOS ({acc_txt})</div><div class="kpi-val" style="color:#10B981 !important;">{n_verdes} <span style="font-size:13px;color:#94A3B8;">/ {n_auditados}</span></div><div class="kpi-sub">Solo picks oficiales</div></div>
  <div class="kpi-box"><div class="kpi-lbl">ERRORES</div><div class="kpi-val" style="color:#EF4444 !important;">{n_rojos}</div><div class="kpi-sub">Desviaciones oficiales</div></div>
  <div class="kpi-box"><div class="kpi-lbl">PERFILES IA</div><div class="kpi-val" style="color:#4ADE80 !important;">{len(st.session_state.perfiles_ia)}</div><div class="kpi-sub">{len(st.session_state.equipos_manual)} Manuales + {tot_partidos_db:,} CSV</div></div>
</div>
""", unsafe_allow_html=True)

tabs = st.tabs(["📊 Calcular", "🛠️ Manual", "🐺 Chat IA", "🗂️ Base"])

with tabs[0]:
    opciones_liga = ["Todas / Auto + Ligas Web ESPN"] + [f"{nom} [{cod}]" for nom, (cod, _) in LIGAS_COD.items()]
    sel_liga = st.selectbox("Competicion", opciones_liga, label_visibility="collapsed")
    cod_filtro = None if sel_liga.startswith("Todas") else sel_liga.split("[")[-1].replace("]", "")

    cartelera_hoy = obtener_cartelera_espn(cod_filtro)
    def_l, def_v = "Arsenal", "Aston Villa"
    if cartelera_hoy:
        opciones_part = ["✍️ Escribir equipos manualmente..."] + [p[0] for p in cartelera_hoy]
        sel_part = st.selectbox("Cartelera del dia", opciones_part, index=1, label_visibility="collapsed")
        if sel_part != "✍️ Escribir equipos manualmente...":
            idx_p = opciones_part.index(sel_part) - 1
            def_l, def_v = cartelera_hoy[idx_p][1], cartelera_hoy[idx_p][2]
    else:
        st.caption("ℹ️ Sin cartelera abierta en ESPN para esta liga; escribi los equipos abajo o usa 🛠️ Manual.")

    c1, c2 = st.columns(2)
    txt_l = c1.text_input("Local", value=def_l)
    txt_v = c2.text_input("Visita", value=def_v)

    with st.expander("🩺 Bajas columna vertebral (opcional)"):
        cb1, cb2 = st.columns(2)
        b_of_l = cb1.checkbox("Baja Ataque L (-12%)")
        b_df_l = cb1.checkbox("Baja Defensa L (+12%)")
        b_of_v = cb2.checkbox("Baja Ataque V (-12%)")
        b_df_v = cb2.checkbox("Baja Defensa V (+12%)")

    res_l = buscar_equipo_global(db_ligas, txt_l, cod_filtro)
    res_v = buscar_equipo_global(db_ligas, txt_v, cod_filtro)

    if isinstance(res_l, dict) and res_l.get("ambiguo"):
        cands_l = res_l["candidatos"]
        idx_l = st.selectbox("Local exacto:", range(len(cands_l)), format_func=lambda i: f"{cands_l[i][0]} ({cands_l[i][2]})")
        res_l = cands_l[idx_l]

    if isinstance(res_v, dict) and res_v.get("ambiguo"):
        cands_v = res_v["candidatos"]
        idx_v = st.selectbox("Visita exacta:", range(len(cands_v)), format_func=lambda i: f"{cands_v[i][0]} ({cands_v[i][2]})")
        res_v = cands_v[idx_v]

    if st.button("🚀 ESCANEAR PARTIDO", use_container_width=True):
        pen_m = (0.88 if b_of_l else 1.0, 1.12 if b_df_l else 1.0, 0.88 if b_of_v else 1.0, 1.12 if b_df_v else 1.0)
        if res_l and res_v and not isinstance(res_l, dict) and not isinstance(res_v, dict):
            eq_l, cod_l, nom_l, perf_l, df_l = res_l
            eq_v, cod_v, nom_v, perf_v, df_v = res_v
            interliga = (cod_l != cod_v)
            xi_info = buscar_contexto_espn(cod_l, eq_l, eq_v)
            sl = extraer_series_equipo(df_l, eq_l, True, perf_l)
            sv = extraer_series_equipo(df_v, eq_v, False, perf_v)
            h2h_d = calcular_h2h_btts(df_l, eq_l, eq_v) if not interliga else (None, 0)
            out = analizar_partido(eq_l, eq_v, sl, sv, perf_l, st.session_state.base_propia, xi_info, bt_global, interliga, h2h_d, pen_m, df_l)
            st.session_state.ultimo_scan = {"local": eq_l, "visita": eq_v, "liga": f"{cod_l}/{cod_v}" if interliga else cod_l, "nom_liga": f"{nom_l} vs {nom_v}" if interliga else nom_l, "out": out, "xi": xi_info}
        else:
            web_res = buscar_respaldo_web_espn(txt_l, txt_v)
            if web_res.get("ok"):
                eq_l, eq_v = web_res["local"], web_res["visita"]
                perf_w = web_res.get("perf", "B")
                pw = PERFILES[perf_w]
                xi_info = buscar_contexto_espn(web_res["slug"], eq_l, eq_v)
                gfl, gcl, gfv, gcv = web_res["gfl"], web_res["gcl"], web_res["gfv"], web_res["gcv"]
                ptsl = web_res.get("ptsl", [3 if a>b else(1 if a==b else 0) for a,b in zip(gfl,gcl)])
                ptsv = web_res.get("ptsv", [3 if a>b else(1 if a==b else 0) for a,b in zip(gfv,gcv)])
                reml = web_res.get("reml") or [pw["r"]]*len(gfl)
                remv = web_res.get("remv") or [pw["r"]]*len(gfv)
                sotl = web_res.get("sotl") or [pw["sot"]]*len(gfl)
                sotv = web_res.get("sotv") or [pw["sot"]]*len(gfv)
                corl = web_res.get("corl") or [pw["c"]]*len(gfl)
                corv = web_res.get("corv") or [pw["c"]]*len(gfv)
                sl_w = {"gf": gfl, "gc": gcl, "goles_1t": [], "rf": [x*0.5 for x in reml], "rc": [x*0.5 for x in reml], "sf": [x*0.5 for x in sotl], "sc": [x*0.5 for x in sotl], "cf": [x*0.5 for x in corl], "cc": [x*0.5 for x in corl], "tf": [pw["t"]*0.5]*len(gfl), "goles_tot": [a+b for a,b in zip(gfl,gcl)], "btts_hist": [1 if(a>0 and b>0) else 0 for a,b in zip(gfl,gcl)], "cor_tot": corl, "rem_tot": reml, "sot_tot": sotl, "tar_tot": [pw["t"]]*len(gfl), "pts": ptsl, "no_pierde": [1 if a>=b else 0 for a,b in zip(gfl,gcl)], "fuerza_mkt": 0.42, "n_vig": len(gfl), "adn": {"piso_rem": 20.5, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True}}
                sv_w = {"gf": gfv, "gc": gcv, "goles_1t": [], "rf": [x*0.5 for x in remv], "rc": [x*0.5 for x in remv], "sf": [x*0.5 for x in sotv], "sc": [x*0.5 for x in sotv], "cf": [x*0.5 for x in corv], "cc": [x*0.5 for x in corv], "tf": [pw["t"]*0.5]*len(gfv), "goles_tot": [a+b for a,b in zip(gfv,gcv)], "btts_hist": [1 if(a>0 and b>0) else 0 for a,b in zip(gfv,gcv)], "cor_tot": corv, "rem_tot": remv, "sot_tot": sotv, "tar_tot": [pw["t"]]*len(gfv), "pts": ptsv, "no_pierde": [1 if a>=b else 0 for a,b in zip(gfv,gcv)], "fuerza_mkt": 0.42, "n_vig": len(gfv), "adn": {"piso_rem": 20.5, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True}}
                out = analizar_partido(eq_l, eq_v, sl_w, sv_w, perf_w, st.session_state.base_propia, xi_info, bt_global, False, (None, 0), pen_m)
                st.session_state.ultimo_scan = {"local": eq_l, "visita": eq_v, "liga": f"WEB:{web_res['slug']}", "nom_liga": f"Web ESPN ({web_res['slug']} · Perfil {perf_w})", "out": out, "xi": xi_info}
            else:
                st.session_state.pop("ultimo_scan", None)
                st.markdown('<div class="card-y"><b>⚠️ Liga sin CSV ni datos abiertos en ESPN. Cargalo en 🛠️ Manual (y queda guardado en tu nube para siempre).</b></div>', unsafe_allow_html=True)

        if "ultimo_scan" in st.session_state:
            sc_a = st.session_state.ultimo_scan
            _notificar_telegram_scan(sc_a["local"], sc_a["visita"], sc_a["out"], sc_a["liga"])
            verdes_auto = [t[2] for t in sc_a["out"]["tarjetas"] if t[5] == "APROBADA"]
            todas_str = " ; ".join([f"[{'G' if t[5]=='APROBADA' else 'Y'}]{t[2]}" for t in sc_a["out"]["tarjetas"]])
            sel_auto = " + ".join(verdes_auto[:2]) if verdes_auto else f"ESTUDIO: {sc_a['out']['tarjetas'][0][2]}"
            est_ini = "PENDIENTE" if verdes_auto else "ESTUDIO"
            part_str = f"{sc_a['local']} vs {sc_a['visita']}"
            fecha_str = _hoy_arg()
            ya_existe = False
            if not st.session_state.base_propia.empty:
                ya_existe = ((st.session_state.base_propia["Partido"] == part_str) & (st.session_state.base_propia["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"]))).any()
            if not ya_existe:
                nueva_f = pd.DataFrame([{"Fecha": fecha_str, "Liga": sc_a["liga"], "Partido": part_str, "Seleccion": sel_auto, "Contexto_XI": todas_str[:240], "Marcador_FT": "-", "Corners_Real": "-", "SOT_Real": "-", "Detalle_Patas": "Pendiente", "Estado_Final": est_ini}])
                st.session_state.base_propia = pd.concat([nueva_f, st.session_state.base_propia], ignore_index=True)
                guardar_base_local(st.session_state.base_propia)

    if "ultimo_scan" in st.session_state:
        sc = st.session_state.ultimo_scan
        out = sc["out"]
        xi = sc["xi"]
        col_l, col_v = _par_colores_equipo(sc["local"], sc["visita"])
        st.markdown(dibujar_cancha_svg(sc["local"], sc["visita"], xi["xi_l"], xi["xi_v"], out["arb_label"], col_l, col_v), unsafe_allow_html=True)
        st.markdown(dibujar_hexagono_svg(sc["local"], sc["visita"], out["hex_l"], out["hex_v"]), unsafe_allow_html=True)

        est_xi = "✅ XI Oficial" if xi.get("xi_confirmado") else "⏳ XI Probable"
        st.markdown(f'<div class="card-info"><b>{sc["nom_liga"]}</b> · <span class="bdg-b">{est_xi}</span><br><div class="det-txt" style="margin-top:4px;"><b>Regimen:</b> {out["regimen"]} · <b>Muestra:</b> {out["muestra"]}<br><b>GC:</b> {out["gc_l"]:.2f} vs {out["gc_v"]:.2f} · <b>GK:</b> {out["gk_l"]*100:.0f}% vs {out["gk_v"]*100:.0f}% · <b>IPA:</b> {out["ipa_l"]} vs {out["ipa_v"]}</div></div>', unsafe_allow_html=True)

        narr_html = "<br>".join([f"• {linea}" for linea in out["narrativa"]])
        st.markdown(f'<div class="card-info"><div style="font-weight:900;color:#4ADE80;margin-bottom:4px;">🧠 VEREDICTO TACTICO</div><div class="det-txt">{narr_html}</div></div>', unsafe_allow_html=True)

        jug_html = "<br>".join([f"• <b>{nom}</b> — 1+SOT: <b>{p1s:.0f}%</b> · 1+Gol: <b>{p1g:.0f}%</b>" for p1s, p2s, p1g, p2g, nom in out["top_jug"]])
        st.markdown(f'<div class="card-info" style="border-left:5px solid #4ADE80;"><b>🎯 JUGADORES DESTACADOS</b><div class="det-txt" style="margin-top:4px;">{jug_html}</div></div>', unsafe_allow_html=True)

        for _, tit, sel, prob, det, est, stk, sug in out["tarjetas"]:
            cls = "card-g" if est=="APROBADA" else "card-y"
            bdg = f'<span class="bdg-g">🟢 {est} · {stk}</span>' if est=="APROBADA" else f'<span class="bdg-y">🟡 RESP · {stk}</span>'
            cj = round(100.0 / max(1.0, prob), 2)
            cv = round(cj * 1.04, 2)
            sug_html = f'<div class="sug-amb">{sug}</div>' if est != "APROBADA" else ""
            st.markdown(f'<div class="{cls}"><div style="display:flex;justify-content:space-between;align-items:center;"><b>{tit}</b>{bdg}</div><div class="tit-pick">{sel} ({prob:.0f}%)</div><div class="det-txt">Justa: <b>{cj}</b> (Valor &gt;= <b>{cv}</b>) · {det}</div>{sug_html}</div>', unsafe_allow_html=True)

        with st.expander("🛑 FRENO ANTI-TRAMPA BETANO (Chequea si la linea que te piden es segura)"):
            fa1, fa2 = st.columns([1.4, 1.0])
            merc_chk = fa1.selectbox("Mercado Betano", ["Remates Totales", "Tiros al Arco (SOT)", "Corners Totales"], label_visibility="collapsed")
            val_bet = fa2.number_input("Linea Betano", min_value=1.5, max_value=45.0, value=21.5, step=1.0, label_visibility="collapsed")
            if merc_chk == "Remates Totales":
                z = (val_bet - out["rem_tot"]) / max(2.2, out["vol_rem"])
                p_real = max(5.0, min(95.0, 0.5 * (1.0 - math.erf(z / math.sqrt(2.0))) * 100.0))
                if val_bet > out["techo_rem"] or p_real < 78.0:
                    st.markdown(f'<div class="card-y"><b>🔴 FRENO DE MANO ({p_real:.0f}% real) — TRAMPA BETANO.</b> El techo seguro es <b>{out["techo_rem"]}</b>. No subas a <b>{val_bet}</b>; usa <b>SOT</b>.</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="card-g"><b>🟢 LINEA SEGURA ({p_real:.0f}% real) — ADELANTE.</b></div>', unsafe_allow_html=True)
            elif merc_chk == "Tiros al Arco (SOT)":
                z = (val_bet - out["sot_tot"]) / 1.8
                p_real = max(5.0, min(95.0, 0.5 * (1.0 - math.erf(z / math.sqrt(2.0))) * 100.0))
                cls_f = "card-g" if p_real >= 78.0 else "card-y"
                msg_f = "🟢 LINEA SEGURA — ADELANTE" if p_real >= 78.0 else "🔴 FRENO DE MANO — DEMASIADO ALTA"
                st.markdown(f'<div class="{cls_f}"><b>{msg_f} ({p_real:.0f}% real · Proy: {out["sot_tot"]:.1f}).</b></div>', unsafe_allow_html=True)
            else:
                z = (val_bet - out["cor_tot"]) / max(1.8, out["vol_cor"])
                p_real = max(5.0, min(95.0, 0.5 * (1.0 - math.erf(z / math.sqrt(2.0))) * 100.0))
                cls_f = "card-g" if p_real >= 78.0 else "card-y"
                msg_f = "🟢 LINEA SEGURA — ADELANTE" if p_real >= 78.0 else "🔴 FRENO DE MANO — DEMASIADO ALTA"
                st.markdown(f'<div class="{cls_f}"><b>{msg_f} ({p_real:.0f}% real · Proy: {out["cor_tot"]:.1f}).</b></div>', unsafe_allow_html=True)

    hoy_piz = _hoy_arg()
    if not st.session_state.base_propia.empty:
        mask_piz = (st.session_state.base_propia["Fecha"] >= hoy_piz) | (st.session_state.base_propia["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"]))
        piz_hoy = st.session_state.base_propia[mask_piz]
    else:
        piz_hoy = pd.DataFrame()
    if not piz_hoy.empty:
        st.markdown(f'<div style="font-size:12px;font-weight:900;color:#4ADE80;margin:8px 0 4px 0;letter-spacing:0.6px;">🎯 PIZARRA ACTIVA EN NUBE ({len(piz_hoy)} PARTIDOS · INMUNE A CAMBIO DE HORA)</div>', unsafe_allow_html=True)
        for i_pz, (_, r_pz) in enumerate(piz_hoy.iterrows(), start=1):
            num_s = f"{i_pz:02d}"
            est_r = str(r_pz.get("Estado_Final", "PENDIENTE"))
            sel_s = str(r_pz.get("Seleccion", ""))
            es_rec_pz = not sel_s.startswith("ESTUDIO:")
            marc_s = f" ({r_pz['Marcador_FT']})" if str(r_pz.get("Marcador_FT", "-")) not in ["-", ""] else ""
            cls_pz = "piz-row piz-verde" if est_r == "VERDE" else ("piz-row piz-rojo" if est_r == "ROJO" else ("piz-row" if es_rec_pz else "piz-row piz-amb"))
            tag_fin = " · ✅ ACERTADO" if est_r == "VERDE" else (" · ❌ FALLADO" if est_r == "ROJO" else (" · 📚 AUDITADO IA" if est_r == "APRENDIZAJE" else ""))
            sub_s = f"Fecha: {r_pz.get('Fecha','-')} · Liga: {r_pz.get('Liga','-')} · Detalle: {r_pz.get('Detalle_Patas','Pendiente')}"
            pick_s = f"🟡 {sel_s}" if not es_rec_pz else f"🟢 APOSTAR: {sel_s}"
            st.markdown(f"""
            <div class="{cls_pz}">
              <div class="piz-top"><span class="piz-num">{num_s}</span><span class="piz-match">{r_pz['Partido']}{marc_s}{tag_fin}</span></div>
              <div class="piz-sub">{sub_s}</div>
              <div class="piz-pick">{pick_s}</div>
            </div>
            """, unsafe_allow_html=True)

with tabs[1]:
    opciones_perf = [
        "A — Alta (Australia, Ale, Hol, Ing)",
        "B — Media (Esp, Ita, Por, Ascenso)",
        "C — Cerrada (Egipto, Arg, Serie B)"
    ]
    sel_perf = st.selectbox("Ritmo Liga", opciones_perf, index=0, label_visibility="collapsed")
    m_p = sel_perf[0]

    h1, h2, h3 = st.columns([1.1, 1.3, 1.1])
    m_l = h1.text_input("L", "Melbourne Victory", label_visibility="collapsed")
    h2.markdown('<div class="stat-mid" style="color:#4ADE80 !important;">ESTADISTICAS</div>', unsafe_allow_html=True)
    m_v = h3.text_input("V", "Wellington Phoenix", label_visibility="collapsed")

    if st.button("🔍 AUTO-COMPLETAR DATOS DESDE WEB", use_container_width=True):
        auto_d = autocompletar_stats_web(m_l, m_v, m_p)
        if auto_d.get("ok"):
            st.session_state.auto_man = auto_d
            st.markdown(f'<div class="card-g"><b>✅ Datos reales cargados desde {auto_d["fuente"]}.</b></div>', unsafe_allow_html=True)
        else:
            st.session_state.pop("auto_man", None)
            st.markdown('<div class="card-y"><b>⚠️ Sin datos abiertos en ESPN para estos equipos; cargalos abajo (deja Bloqueados en 0.0 y LEVIATAN los calcula solo).</b></div>', unsafe_allow_html=True)

    mem_l = st.session_state.auto_man["l"] if "auto_man" in st.session_state else buscar_equipo_guardado(m_l)
    mem_v = st.session_state.auto_man["v"] if "auto_man" in st.session_state else buscar_equipo_guardado(m_v)
    if mem_l or mem_v:
        tags_m = []
        if mem_l:
            tags_m.append(f"{m_l}: OK")
        if mem_v:
            tags_m.append(f"{m_v}: OK")
        st.markdown(f'<div class="card-info" style="padding:6px 10px;"><span class="bdg-b">📚 DATOS DETECTADOS</span> <span class="det-txt">{" · ".join(tags_m)}</span></div>', unsafe_allow_html=True)

    def fila_betano(etiqueta, val_l, val_v, min_v, max_v, stp, key_p):
        r1, r2, r3 = st.columns([1.0, 1.4, 1.0])
        kl = f"{key_p}_l_{_limpiar_local(m_l)}"
        kv = f"{key_p}_v_{_limpiar_local(m_v)}"
        vl = r1.number_input(etiqueta + " L", min_value=min_v, max_value=max_v, value=val_l, step=stp, key=kl, label_visibility="collapsed")
        r2.markdown(f'<div class="stat-mid">{etiqueta}</div>', unsafe_allow_html=True)
        vv = r3.number_input(etiqueta + " V", min_value=min_v, max_value=max_v, value=val_v, step=stp, key=kv, label_visibility="collapsed")
        return vl, vv

    pj_l, pj_v = fila_betano("Partidos Jug.", int(mem_l["PJ"]) if mem_l else 8, int(mem_v["PJ"]) if mem_v else 8, 1, 50, 1, "pj")
    gfl, gfv = fila_betano("Goles Anot.", float(mem_l["GF"]) if mem_l else 1.2, float(mem_v["GF"]) if mem_v else 2.1, 0.0, 5.0, 0.1, "gf")
    gcl, gcv = fila_betano("Goles Conc.", float(mem_l["GC"]) if mem_l else 1.2, float(mem_v["GC"]) if mem_v else 1.0, 0.0, 5.0, 0.1, "gc")
    xgl, xgv = fila_betano("xGoles", float(mem_l["xG"]) if mem_l else 0.85, float(mem_v["xG"]) if mem_v else 1.72, 0.0, 5.0, 0.05, "xg")
    sotl, sotv = fila_betano("Tiros al Arco", float(mem_l["SOT"]) if mem_l else 3.0, float(mem_v["SOT"]) if mem_v else 4.2, 0.0, 15.0, 0.1, "sot")
    desvl, desvv = fila_betano("Desviados", float(mem_l["Desviados"]) if mem_l else 3.9, float(mem_v["Desviados"]) if mem_v else 5.0, 0.0, 15.0, 0.1, "desv")
    bloql, bloqv = fila_betano("Bloqueados (0=Auto)", float(mem_l["Bloqueados"]) if mem_l else 0.0, float(mem_v["Bloqueados"]) if mem_v else 0.0, 0.0, 15.0, 0.1, "bloq")
    corl, corv = fila_betano("Corners", float(mem_l["Corners"]) if mem_l else 3.5, float(mem_v["Corners"]) if mem_v else 4.1, 0.0, 15.0, 0.1, "cor")
    tarl, tarv = fila_betano("Amarillas", float(mem_l["Amarillas"]) if mem_l else 2.2, float(mem_v["Amarillas"]) if mem_v else 1.0, 0.0, 10.0, 0.1, "tar")
    vil, viv = fila_betano("Vallas Inv.", int(mem_l["Vallas_Inv"]) if mem_l else 1, int(mem_v["Vallas_Inv"]) if mem_v else 3, 0, 30, 1, "vi")

    pk1, pk2 = st.columns(2)
    pico_l = pk1.checkbox("Pico L (-15%)")
    pico_v = pk2.checkbox("Pico V (-15%)")

    if st.button("⚡ CALCULAR Y GUARDAR EN NUBE", use_container_width=True):
        st.session_state.pop("auto_man", None)
        hoy_s = _hoy_arg()
        bloq_l_ef = bloql if bloql > 0 else round((sotl + desvl) * 0.28, 1)
        bloq_v_ef = bloqv if bloqv > 0 else round((sotv + desvv) * 0.28, 1)
        registrar_equipo_manual({"Equipo": m_l, "Liga_Perfil": m_p, "PJ": pj_l, "GF": gfl, "GC": gcl, "xG": xgl, "SOT": sotl, "Desviados": desvl, "Bloqueados": bloq_l_ef, "Corners": corl, "Amarillas": tarl, "Vallas_Inv": vil, "Ultima_Act": hoy_s})
        registrar_equipo_manual({"Equipo": m_v, "Liga_Perfil": m_p, "PJ": pj_v, "GF": gfv, "GC": gcv, "xG": xgv, "SOT": sotv, "Desviados": desvv, "Bloqueados": bloq_v_ef, "Corners": corv, "Amarillas": tarv, "Vallas_Inv": viv, "Ultima_Act": hoy_s})

        f_l = 0.85 if pico_l else 1.0
        f_v = 0.85 if pico_v else 1.0
        gf_ef_l = ((gfl * 0.6 + xgl * 0.4) * f_l) * max(0.82, 1.0 - (viv / max(1, pj_v)) * 0.25)
        gf_ef_v = ((gfv * 0.6 + xgv * 0.4) * f_v) * max(0.82, 1.0 - (vil / max(1, pj_l)) * 0.25)
        gc_ef_l = gcl * max(0.80, 1.0 - (vil / max(1, pj_l)) * 0.25)
        gc_ef_v = gcv * max(0.80, 1.0 - (viv / max(1, pj_v)) * 0.25)
        corv_ef = (corv * 0.65) if ((xgl - xgv) >= 0.70) else corv
        cor_part = (corl * f_l) + (corv_ef * f_v)
        rem_l_tot = (sotl + desvl + bloq_l_ef) * f_l
        rem_v_tot = (sotv + desvv + bloq_v_ef) * f_v
        rem_part = rem_l_tot + rem_v_tot
        sot_part = (sotl * f_l) + (sotv * f_v)
        tar_part = tarl + tarv
        n_m = min(8, max(3, min(pj_l, pj_v)))
        sl_m = {"gf": [gf_ef_l]*n_m, "gc": [gc_ef_l]*n_m, "goles_1t": [], "rf": [rem_l_tot]*n_m, "rc": [rem_v_tot]*n_m, "sf": [sotl]*n_m, "sc": [sotv]*n_m, "cf": [corl]*n_m, "cc": [corv_ef]*n_m, "tf": [tarl]*n_m, "goles_tot": [gf_ef_l+gc_ef_l]*n_m, "btts_hist": [1 if (gf_ef_l>=1.05 and gf_ef_v>=1.05) else 0]*n_m, "cor_tot": [cor_part]*n_m, "rem_tot": [rem_part]*n_m, "sot_tot": [sot_part]*n_m, "tar_tot": [tar_part]*n_m, "pts": [2 if gf_ef_l>gc_ef_l else 1]*n_m, "no_pierde": [1 if gf_ef_l>=gc_ef_l else 0]*n_m, "fuerza_mkt": 0.42, "n_vig": n_m, "adn": {"piso_rem": rem_part, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True}}
        sv_m = {"gf": [gf_ef_v]*n_m, "gc": [gc_ef_v]*n_m, "goles_1t": [], "rf": [rem_v_tot]*n_m, "rc": [rem_l_tot]*n_m, "sf": [sotv]*n_m, "sc": [sotl]*n_m, "cf": [corv_ef]*n_m, "cc": [corl]*n_m, "tf": [tarv]*n_m, "goles_tot": [gf_ef_v+gc_ef_v]*n_m, "btts_hist": [1 if (gf_ef_l>=1.05 and gf_ef_v>=1.05) else 0]*n_m, "cor_tot": [cor_part]*n_m, "rem_tot": [rem_part]*n_m, "sot_tot": [sot_part]*n_m, "tar_tot": [tar_part]*n_m, "pts": [2 if gf_ef_v>gc_ef_v else 1]*n_m, "no_pierde": [1 if gf_ef_v>=gc_ef_l else 0]*n_m, "fuerza_mkt": 0.42, "n_vig": n_m, "adn": {"piso_rem": rem_part, "adn": "ESTANDAR", "pct_1t": 45.0, "baja_ganando": True}}
        xi_m = {"arbitro": "Estadisticas Manuales Guardadas", "xi_confirmado": False, "xi_l": [], "xi_v": [], "fecha_partido": hoy_s, "estado_partido": "pre"}
        out_m = analizar_partido(m_l, m_v, sl_m, sv_m, m_p, st.session_state.base_propia, xi_m, bt_global, False)
        _notificar_telegram_scan(m_l, m_v, out_m, f"MAN:{m_p}")

        verdes_m = [t[2] for t in out_m["tarjetas"] if t[5] == "APROBADA"]
        todas_m = " ; ".join([f"[{'G' if t[5]=='APROBADA' else 'Y'}]{t[2]}" for t in out_m["tarjetas"]])
        sel_m = " + ".join(verdes_m[:2]) if verdes_m else f"ESTUDIO: {out_m['tarjetas'][0][2]}"
        est_m = "PENDIENTE" if verdes_m else "ESTUDIO"
        part_m = f"{m_l} vs {m_v}"
        if st.session_state.base_propia.empty or not ((st.session_state.base_propia["Partido"] == part_m) & (st.session_state.base_propia["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"]))).any():
            nueva_m = pd.DataFrame([{"Fecha": hoy_s, "Liga": f"MAN:{m_p}", "Partido": part_m, "Seleccion": sel_m, "Contexto_XI": todas_m[:240], "Marcador_FT": "-", "Corners_Real": "-", "SOT_Real": "-", "Detalle_Patas": "Pendiente", "Estado_Final": est_m}])
            st.session_state.base_propia = pd.concat([nueva_m, st.session_state.base_propia], ignore_index=True)
            guardar_base_local(st.session_state.base_propia)

        st.markdown(f'<div class="card-g"><b>☁️ Equipos guardados en GitHub (Bloqueados: {bloq_l_ef} / {bloq_v_ef} · Cor proy: {cor_part:.1f}).</b></div>', unsafe_allow_html=True)
        st.markdown(dibujar_hexagono_svg(m_l, m_v, out_m["hex_l"], out_m["hex_v"]), unsafe_allow_html=True)
        narr_m = "<br>".join([f"• {linea}" for linea in out_m["narrativa"]])
        st.markdown(f'<div class="card-info"><div style="font-weight:900;color:#4ADE80;margin-bottom:4px;">🧠 VEREDICTO MANUAL · {m_l} vs {m_v}</div><div class="det-txt">{narr_m}</div></div>', unsafe_allow_html=True)
        for _, tit, sel, prob, det, est, stk, sug in out_m["tarjetas"]:
            cls = "card-g" if est=="APROBADA" else "card-y"
            bdg = f'<span class="bdg-g">🟢 {est} · {stk}</span>' if est=="APROBADA" else f'<span class="bdg-y">🟡 RESP · {stk}</span>'
            cj = round(100.0 / max(1.0, prob), 2)
            cv = round(cj * 1.04, 2)
            sug_html = f'<div class="sug-amb">{sug}</div>' if est != "APROBADA" else ""
            st.markdown(f'<div class="{cls}"><div style="display:flex;justify-content:space-between;align-items:center;"><b>{tit}</b>{bdg}</div><div class="tit-pick">{sel} ({prob:.0f}%)</div><div class="det-txt">Justa: <b>{cj}</b> (Valor &gt;= <b>{cv}</b>) · {det}</div>{sug_html}</div>', unsafe_allow_html=True)

with tabs[2]:
    st.markdown('<div class="card-info"><b>🐺 ASISTENTE AUTONOMO LEVIATAN AI</b><div class="det-txt">Conectado a Internet (Tavily), ESPN, API-Football, Hexagono, Base Permanente y Manual Completo de Funciones.</div></div>', unsafe_allow_html=True)
    if "chat_hist" not in st.session_state:
        st.session_state.chat_hist = [{"rol": "ia", "txt": "🐺 Hola Pedro. Ya tengo el Manual Oficial de LEVIATAN V10.4, conexion web en tiempo real (Tavily) y tus 41,708 partidos CSV. Preguntame sobre cualquier funcion o partido."}]
    for m_chat in st.session_state.chat_hist[-8:]:
        cls_c = "card-g" if m_chat["rol"] == "ia" else "card-info"
        st.markdown(f'<div class="{cls_c}"><div class="det-txt">{m_chat["txt"].replace(chr(10), "<br>")}</div></div>', unsafe_allow_html=True)
    preg_u = st.text_input("Escribi tu consulta para LEVIATAN...", key="input_chat_lev", label_visibility="collapsed")
    if st.button("💬 PREGUNTAR A LEVIATAN", use_container_width=True) and preg_u.strip():
        st.session_state.chat_hist.append({"rol": "user", "txt": f"👤 {preg_u}"})
        resp_ia = responder_chat_leviatan(preg_u, st.session_state.base_propia, st.session_state.equipos_manual, tot_partidos_db)
        st.session_state.chat_hist.append({"rol": "ia", "txt": resp_ia})
        st.rerun()

with tabs[3]:
    auto_auditar_pendientes()
    c_t1, c_t2 = st.columns(2)
    with c_t1:
        if st.button("⚡ Auditar + Sync Nube", use_container_width=True):
            auto_auditar_pendientes()
            guardar_base_local(st.session_state.base_propia)
            st.cache_data.clear()
            st.rerun()
    with c_t2:
        if st.button("📲 Probar Telegram", use_container_width=True):
            if enviar_telegram("🐺 LEVIATAN AI 2027 · V10.4 BTTS Blindado + Espejo IA Activo ✅", silencioso=False):
                st.markdown('<div class="card-g"><b>✅ Mensaje enviado a Telegram.</b></div>', unsafe_allow_html=True)

    with st.expander(f"🧬 PERFILES EVOLUTIVOS IA ({len(st.session_state.perfiles_ia)} equipos)", expanded=False):
        if not st.session_state.perfiles_ia.empty:
            st.dataframe(st.session_state.perfiles_ia, use_container_width=True, hide_index=True)
        else:
            st.caption("ℹ️ Se llena automaticamente cada vez que termina y se audita un partido.")

    with st.expander(f"📋 HISTORIAL DE PRONOSTICOS ({len(st.session_state.base_propia)} registros)", expanded=False):
        if not st.session_state.base_propia.empty:
            ed = st.data_editor(st.session_state.base_propia, use_container_width=True, num_rows="dynamic", key="ed_bp_v104")
            if not ed.equals(st.session_state.base_propia):
                st.session_state.base_propia = ed
                guardar_base_local(ed)

    with st.expander(f"📚 EQUIPOS MANUALES GUARDADOS ({len(st.session_state.equipos_manual)} equipos)", expanded=False):
        if not st.session_state.equipos_manual.empty:
            ed_eq = st.data_editor(st.session_state.equipos_manual, use_container_width=True, num_rows="dynamic", key="ed_eq_v104")
            if not ed_eq.equals(st.session_state.equipos_manual):
                st.session_state.equipos_manual = ed_eq
                csv_eq = ed_eq.to_csv(index=False)
                with open(ARCHIVO_EQ, "w", encoding="utf-8") as f:
                    f.write(csv_eq)
                _gh_api(ARCHIVO_EQ, "PUT", csv_eq, "Edit EQUIPOS_MANUAL")
