import os
import json
import base64
import urllib.request
import urllib.parse
import io
import unicodedata
import pandas as pd

COLS_BP = ["Fecha", "Liga", "Partido", "Seleccion", "Contexto_XI", "Marcador_FT", "Corners_Real", "SOT_Real", "Detalle_Patas", "Estado_Final"]
COLS_PRF = ["Equipo", "Muestras", "GF_Real", "GC_Real", "SOT_Real", "Rem_Real", "Cor_Real", "Banda_Real", "Perfil_Conducta", "Jugadores_Clave", "Ultima_Act"]
ARCHIVO_BP = "BASE_PROPIA.csv"
ARCHIVO_PRF = "PERFILES_IA.csv"

def _limpiar(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return " ".join(s.lower().strip().split())

def enviar_tg(texto):
    tk = "".join(str(os.environ.get("TELEGRAM_TOKEN", "")).replace('"', '').replace("'", "").split())
    if tk.lower().startswith("bot"):
        tk = tk[3:]
    cid = "".join(str(os.environ.get("TELEGRAM_CHAT_ID", "")).replace('"', '').replace("'", "").split())
    if not tk or not cid:
        return
    try:
        p = chr(46)
        q = urllib.parse.quote(texto)
        u = f"https://api{p}telegram{p}org/bot{tk}/sendMessage?chat_id={cid}&text={q}"
        urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=10)
    except Exception:
        pass

def gh_sync(ruta, metodo="GET", contenido=None, msg="Worker 24/7 LEVIATAN"):
    tk = "".join(str(os.environ.get("GITHUB_TOKEN", "")).replace('"', '').replace("'", "").split())
    repo = "".join(str(os.environ.get("GITHUB_REPO", "")).replace('"', '').replace("'", "").split())
    if not tk or not repo:
        return None
    p = chr(46)
    url = f"https://api{p}github{p}com/repos/{repo}/contents/{ruta}"
    headers = {"Authorization": f"token {tk}", "Accept": "application/vnd.github.v3+json", "User-Agent": "LEVIATAN-WORKER"}
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=8) as r:
            info = json.loads(r.read().decode("utf-8"))
            sha = info.get("sha")
            if metodo == "GET":
                raw = base64.b64decode(info.get("content", "")).decode("utf-8", errors="ignore")
                return pd.read_csv(io.StringIO(raw))
    except Exception:
        if metodo == "GET":
            return None
    if metodo == "PUT" and contenido is not None:
        try:
            body = {"message": msg, "content": base64.b64encode(contenido.encode("utf-8")).decode("ascii")}
            if sha:
                body["sha"] = sha
            urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="PUT"), timeout=8)
            return True
        except Exception:
            return False
    return None

def evaluar_tarjetas(tarjetas_str, gh, ga, cor_tot, sot_tot, rem_tot, tar_tot):
    if not tarjetas_str or str(tarjetas_str) in ["-", "nan", "None"]:
        return []
    tot_g = gh + ga
    res = []
    for raw_t in str(tarjetas_str).split(";"):
        raw_t = raw_t.strip()
        if not raw_t:
            continue
        col_tag = "G" if raw_t.startswith("[G]") else "Y"
        txt = raw_t[3:].strip()
        u = txt.upper()
        ok = None
        if "OVER 1.5 GOLES" in u: ok = tot_g >= 2
        elif "UNDER 3.5 GOLES" in u: ok = tot_g <= 3
        elif "OVER 0.5 GOLES 1T" in u: ok = tot_g >= 1
        elif "BTTS — SI" in u: ok = (gh >= 1 and ga >= 1)
        elif "BTTS — NO" in u: ok = not (gh >= 1 and ga >= 1)
        elif u.startswith("1X "): ok = gh >= ga
        elif u.startswith("X2 "): ok = ga >= gh
        elif "CORNERS" in u and cor_tot > 0:
            try:
                num_c = float([x for x in u.split() if "." in x][0])
                ok = (cor_tot > num_c) if "OVER" in u else (cor_tot < num_c)
            except Exception: pass
        elif "SOT" in u and sot_tot > 0:
            try:
                num_s = float([x for x in u.split() if "." in x][0])
                ok = sot_tot > num_s
            except Exception: pass
        elif "REMATES" in u and rem_tot > 0:
            try:
                num_r = float([x for x in u.split() if "." in x][0])
                ok = rem_tot > num_r
            except Exception: pass
        elif "TARJETAS" in u and tar_tot > 0:
            try:
                num_t = float([x for x in u.split() if "." in x][0])
                ok = tar_tot > num_t
            except Exception: pass
        if ok is not None:
            res.append(f"[{col_tag}]{txt.split('(')[0].strip()}:{'OK' if ok else 'FALLO'}")
    return res

def buscar_espn_fin():
    p = chr(46)
    host = f"https://site{p}api{p}espn{p}com"
    slugs = ["eng.1", "eng.2", "eng.3", "esp.1", "ita.1", "ita.2", "ita.3", "ger.1", "fra.1", "bel.1", "por.1", "por.2", "ned.1", "aus.1", "sco.1", "isr.1", "uefa.champions", "afc.champions", "sau.1", "egy.1", "arg.1", "bra.1"]
    evs = []
    for slug in slugs:
        u = f"{host}/apis/site/v2/sports/soccer/{slug}/scoreboard"
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=4) as r:
                dt = json.loads(r.read().decode("utf-8"))
            for ev in dt.get("events", []):
                cp = ev.get("competitions", [{}])[0]
                if cp.get("status", {}).get("type", {}).get("state") == "post":
                    eh, ea, gh, ga = "", "", 0, 0
                    for c in cp.get("competitors", []):
                        tn = _limpiar(c.get("team", {}).get("displayName", ""))
                        sc_v = int(float(c.get("score", 0)))
                        if c.get("homeAway") == "home": eh, gh = tn, sc_v
                        else: ea, ga = tn, sc_v
                    evs.append((host, slug, ev.get("id"), eh, ea, gh, ga))
        except Exception:
            continue
    return evs

def main():
    df_bp = gh_sync(ARCHIVO_BP, "GET")
    if df_bp is None or df_bp.empty:
        return
    pend = df_bp[df_bp["Estado_Final"].isin(["PENDIENTE", "ESTUDIO"])]
    if pend.empty:
        return
    eventos_fin = buscar_espn_fin()
    hubo_cambios = False
    for idx, row in pend.iterrows():
        part_orig = str(row["Partido"])
        partes = part_orig.split(" vs ")
        if len(partes) != 2:
            continue
        loc_q, vis_q = _limpiar(partes[0]), _limpiar(partes[1])
        for host, slug, ev_id, eh, ea, gh, ga in eventos_fin:
            if (loc_q in eh or eh in loc_q) and (vis_q in ea or ea in vis_q):
                cor_tot, sot_tot, rem_tot, tar_tot, pos_txt = 0, 0, 0, 0, "-"
                try:
                    us = f"{host}/apis/site/v2/sports/soccer/{slug}/summary?event={ev_id}"
                    with urllib.request.urlopen(urllib.request.Request(us, headers={"User-Agent": "Mozilla/5.0"}), timeout=4) as r2:
                        sd = json.loads(r2.read().decode("utf-8"))
                    pos_l = []
                    for tm in sd.get("boxscore", {}).get("teams", []):
                        for st_i in tm.get("statistics", []):
                            nm_s = st_i.get("name", "")
                            vl_s = str(st_i.get("displayValue", "0"))
                            if nm_s == "wonCorners": cor_tot += int(float(vl_s))
                            elif nm_s == "shotsOnTarget": sot_tot += int(float(vl_s))
                            elif nm_s == "totalShots": rem_tot += int(float(vl_s))
                            elif nm_s in ["yellowCards", "redCards"]: tar_tot += int(float(vl_s))
                            elif nm_s == "possessionPct": pos_l.append(vl_s + "%")
                    if len(pos_l) == 2:
                        pos_txt = f"{pos_l[0]} vs {pos_l[1]}"
                except Exception:
                    pass

                df_bp.at[idx, "Marcador_FT"] = f"{gh}-{ga}"
                df_bp.at[idx, "Corners_Real"] = str(cor_tot) if cor_tot > 0 else "-"
                df_bp.at[idx, "SOT_Real"] = str(sot_tot) if sot_tot > 0 else "-"

                es_est = (str(row["Estado_Final"]) == "ESTUDIO") or str(row["Seleccion"]).startswith("ESTUDIO:")
                eval_t = evaluar_tarjetas(str(row["Contexto_XI"]), gh, ga, cor_tot, sot_tot, rem_tot, tar_tot)
                sel = str(row["Seleccion"]).upper()
                tot_g = gh + ga
                ok = True
                if "OVER 1.5" in sel: ok = ok and (tot_g >= 2)
                if "UNDER 3.5" in sel: ok = ok and (tot_g <= 3)
                if "UNDER 4.5" in sel: ok = ok and (tot_g <= 4)
                if "BTTS — SI" in sel: ok = ok and (gh >= 1 and ga >= 1)
                if "BTTS — NO" in sel: ok = ok and not (gh >= 1 and ga >= 1)
                if sel.startswith("1X"): ok = ok and (gh >= ga)
                if sel.startswith("X2"): ok = ok and (ga >= gh)

                det_final = " | ".join(eval_t) if eval_t else f"Rem:{rem_tot} Tar:{tar_tot}"
                df_bp.at[idx, "Detalle_Patas"] = det_final
                if es_est:
                    df_bp.at[idx, "Estado_Final"] = "APRENDIZAJE"
                else:
                    est_f = "VERDE" if ok else "ROJO"
                    df_bp.at[idx, "Estado_Final"] = est_f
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
                    enviar_tg(
                        f"🐺 LEVIATAN AI 2027 · AUDITORIA 24/7\n"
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
                hubo_cambios = True
                break
    if hubo_cambios:
        gh_sync(ARCHIVO_BP, "PUT", df_bp[COLS_BP].to_csv(index=False), "Auto-Auditoria 24/7")

if __name__ == "__main__":
    main()
