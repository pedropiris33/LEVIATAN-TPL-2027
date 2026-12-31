import os
import json
import datetime
import urllib.request
import urllib.parse
import unicodedata
import pandas as pd

ARCHIVO_BP = "BASE_PROPIA.csv"
ARCHIVO_PRF = "PERFILES_IA.csv"
COLS_PRF = ["Equipo", "Muestras", "GF_Real", "GC_Real", "SOT_Real", "Rem_Real", "Cor_Real", "Banda_Real", "Perfil_Conducta", "Jugadores_Clave", "Ultima_Act"]

def _limpiar(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def _hoy_arg():
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).strftime("%Y-%m-%d")

def enviar_tg(texto):
    tk = os.environ.get("TELEGRAM_TOKEN", "").strip()
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tk or not cid:
        return
    try:
        p = chr(46)
        q = urllib.parse.quote(texto)
        u = f"https://api{p}telegram{p}org/bot{tk}/sendMessage?chat_id={cid}&text={q}"
        urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=8)
    except Exception:
        pass

def actualizar_perfil(df_p, equipo, gf_r, gc_r, sot_r, rem_r, cor_r, jugadores):
    eq_clean = str(equipo).strip()
    eq_l = _limpiar(eq_clean)
    hoy_s = _hoy_arg()
    idx_ex = None
    if not df_p.empty:
        for i, r in df_p.iterrows():
            el = _limpiar(r["Equipo"])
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
        lista_j = [x.strip() for x in str(r_old.get("Jugadores_Clave", "-")).split("|") if x.strip() and x.strip() != "-"]
        for jn in jugadores:
            if jn and jn not in lista_j:
                lista_j.insert(0, jn)
        jug_final = " | ".join(lista_j[:4]) if lista_j else "-"
    else:
        m_new = 1
        gf_m, gc_m = round(float(gf_r), 2), round(float(gc_r), 2)
        sot_m, rem_m, cor_m = round(float(sot_r), 1), round(float(rem_r), 1), round(float(cor_r), 1)
        jug_final = " | ".join(jugadores[:4]) if jugadores else "-"

    banda_m = round((cor_m / max(1.0, rem_m)) * 10.0, 1) if rem_m > 0 else 0.0
    tags = []
    if rem_m >= 14.0 or sot_m >= 5.0: tags.append("Aplanadora")
    elif 0 < rem_m <= 9.5: tags.append("Bajo Volumen")
    if gf_m >= 1.7: tags.append("Goleador")
    elif gc_m <= 0.9: tags.append("Solido Defensivo")
    if banda_m >= 4.6: tags.append("Banda Alta")
    elif 0 < banda_m <= 3.8: tags.append("Ataque Central")

    fila = {
        "Equipo": eq_clean, "Muestras": m_new, "GF_Real": gf_m, "GC_Real": gc_m,
        "SOT_Real": sot_m, "Rem_Real": rem_m, "Cor_Real": cor_m, "Banda_Real": banda_m,
        "Perfil_Conducta": " · ".join(tags) if tags else "Equilibrado",
        "Jugadores_Clave": jug_final, "Ultima_Act": hoy_s
    }
    if idx_ex is not None:
        for k, v in fila.items():
            df_p.at[idx_ex, k] = v
    else:
        df_p = pd.concat([pd.DataFrame([fila])[COLS_PRF], df_p], ignore_index=True)
    return df_p

def buscar_api_football(fecha_str, loc_q, vis_q):
    api_k = os.environ.get("API_FOOTBALL_KEY", "").strip()
    if not api_k:
        return None
    p = chr(46)
    base_u = f"https://v3{p}football{p}api-sports{p}io"
    hdrs = {"x-apisports-key": api_k, "User-Agent": "LEVIATAN-Worker"}
    try:
        rq = urllib.request.Request(f"{base_u}/fixtures?date={fecha_str}", headers=hdrs)
        with urllib.request.urlopen(rq, timeout=8) as r:
            dt = json.loads(r.read().decode("utf-8"))
        for fx in dt.get("response", []):
            if fx.get("fixture", {}).get("status", {}).get("short", "") not in ["FT", "AET", "PEN"]:
                continue
            eh = _limpiar(fx.get("teams", {}).get("home", {}).get("name", ""))
            ea = _limpiar(fx.get("teams", {}).get("away", {}).get("name", ""))
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                gh = int(fx.get("goals", {}).get("home") or 0)
                ga = int(fx.get("goals", {}).get("away") or 0)
                fix_id = fx.get("fixture", {}).get("id")
                ch, ca, sh, sa, rh, ra, tar = 0, 0, 0, 0, 0, 0, 0
                try:
                    rq2 = urllib.request.Request(f"{base_u}/fixtures/statistics?fixture={fix_id}", headers=hdrs)
                    with urllib.request.urlopen(rq2, timeout=7) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    for idx_t, tm in enumerate(sd.get("response", [])):
                        es_h = (idx_t == 0)
                        for st_i in tm.get("statistics", []):
                            tp, vl = st_i.get("type", ""), st_i.get("value")
                            if vl is None: continue
                            if tp == "Corner Kicks":
                                if es_h: ch = int(float(vl))
                                else: ca = int(float(vl))
                            elif tp == "Shots on Goal":
                                if es_h: sh = int(float(vl))
                                else: sa = int(float(vl))
                            elif tp == "Total Shots":
                                if es_h: rh = int(float(vl))
                                else: ra = int(float(vl))
                            elif tp in ["Yellow Cards", "Red Cards"]:
                                tar += int(float(vl))
                except Exception:
                    pass
                return (gh, ga, ch+ca, sh+sa, rh+ra, tar, (sh, rh, ch, []), (sa, ra, ca, []))
    except Exception:
        pass
    return None

def main():
    if not os.path.exists(ARCHIVO_BP):
        return
    df_bp = pd.read_csv(ARCHIVO_BP)
    df_prf = pd.read_csv(ARCHIVO_PRF) if os.path.exists(ARCHIVO_PRF) else pd.DataFrame(columns=COLS_PRF)
    pend = df_bp[df_bp["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"])]
    if pend.empty:
        return
    p = chr(46)
    host = f"https://site{p}api{p}espn{p}com"
    slugs = ["eng.1", "eng.2", "eng.3", "esp.1", "ita.1", "ita.2", "ger.1", "fra.1", "bel.1", "por.1", "por.2", "ned.1", "aus.1", "sco.1", "isr.1", "sau.1", "egy.1", "arg.1", "bra.1"]
    evs = []
    for sl in slugs:
        try:
            rq = urllib.request.Request(f"{host}/apis/site/v2/sports/soccer/{sl}/scoreboard", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(rq, timeout=4) as r:
                dt = json.loads(r.read().decode("utf-8"))
            for ev in dt.get("events", []):
                cp = ev.get("competitions", [{}])[0]
                if cp.get("status", {}).get("type", {}).get("state") == "post":
                    eh, ea, gh, ga = "", "", 0, 0
                    for c in cp.get("competitors", []):
                        tn = _limpiar(c.get("team", {}).get("displayName", ""))
                        sc = int(float(c.get("score", 0)))
                        if c.get("homeAway") == "home": eh, gh = tn, sc
                        else: ea, ga = tn, sc
                    evs.append((sl, ev.get("id"), eh, ea, gh, ga))
        except Exception:
            continue

    cambios = 0
    for idx, row in pend.iterrows():
        partes = str(row["Partido"]).split(" vs ")
        if len(partes) != 2:
            continue
        loc_o, vis_o = partes[0].strip(), partes[1].strip()
        loc_q, vis_q = _limpiar(loc_o), _limpiar(vis_o)
        datos = None
        for sl, ev_id, eh, ea, gh, ga in evs:
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                ch, ca, sh, sa, rh, ra, tar = 0, 0, 0, 0, 0, 0, 0
                try:
                    rs = urllib.request.Request(f"{host}/apis/site/v2/sports/soccer/{sl}/summary?event={ev_id}", headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(rs, timeout=4) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    for idx_t, tm in enumerate(sd.get("boxscore", {}).get("teams", [])):
                        es_h = (idx_t == 0)
                        for st_i in tm.get("statistics", []):
                            nm, vl = st_i.get("name", ""), str(st_i.get("displayValue", "0"))
                            if nm == "wonCorners":
                                if es_h: ch = int(float(vl))
                                else: ca = int(float(vl))
                            elif nm == "shotsOnTarget":
                                if es_h: sh = int(float(vl))
                                else: sa = int(float(vl))
                            elif nm == "totalShots":
                                if es_h: rh = int(float(vl))
                                else: ra = int(float(vl))
                            elif nm in ["yellowCards", "redCards"]:
                                tar += int(float(vl))
                except Exception:
                    pass
                datos = (gh, ga, ch+ca, sh+sa, rh+ra, tar, (sh, rh, ch, []), (sa, ra, ca, []))
                break

        if datos is None:
            datos = buscar_api_football(str(row["Fecha"]), loc_q, vis_q)

        if datos is not None:
            gh, ga, cor_t, sot_t, rem_t, tar_t, ph, pa = datos
            df_prf = actualizar_perfil(df_prf, loc_o, gh, ga, ph[0], ph[1], ph[2], ph[3])
            df_prf = actualizar_perfil(df_prf, vis_o, ga, gh, pa[0], pa[1], pa[2], pa[3])
            df_bp.at[idx, "Marcador_FT"] = f"{gh}-{ga}"
            df_bp.at[idx, "Corners_Real"] = str(cor_t) if cor_t > 0 else "-"
            df_bp.at[idx, "SOT_Real"] = str(sot_t) if sot_t > 0 else "-"
            es_est = (str(row["Estado_Final"]) == "ESTUDIO") or str(row["Seleccion"]).startswith("ESTUDIO:")
            df_bp.at[idx, "Detalle_Patas"] = f"Auto24/7 Rem:{rem_t} SOT:{sot_t} Cor:{cor_t}"
            if es_est:
                df_bp.at[idx, "Estado_Final"] = "APRENDIZAJE"
            else:
                sel = str(row["Seleccion"]).upper()
                ok = True
                if "OVER 1.5" in sel: ok = ok and ((gh + ga) >= 2)
                if "UNDER 3.5" in sel: ok = ok and ((gh + ga) <= 3)
                if "UNDER 4.5" in sel: ok = ok and ((gh + ga) <= 4)
                if "BTTS — SI" in sel: ok = ok and (gh >= 1 and ga >= 1)
                if "BTTS — NO" in sel: ok = ok and not (gh >= 1 and ga >= 1)
                if sel.startswith("1X"): ok = ok and (gh >= ga)
                if sel.startswith("X2"): ok = ok and (ga >= gh)
                est_f = "VERDE" if ok else "ROJO"
                df_bp.at[idx, "Estado_Final"] = est_f
                enviar_tg(f"🤖 LEVIATAN AUTO-24/7 · {row['Partido']} ({gh}-{ga})\n📌 {row['Seleccion']} -> {est_f}\n🎯 Rem:{rem_t} | SOT:{sot_t} | Cor:{cor_t}")
            cambios += 1

    if cambios > 0:
        df_bp.to_csv(ARCHIVO_BP, index=False)
        df_prf.to_csv(ARCHIVO_PRF, index=False)

if __name__ == "__main__":
    main()
