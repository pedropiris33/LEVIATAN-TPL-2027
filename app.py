import streamlit as st
import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt

st.set_page_config(page_title="LEVIATAN TLP 2027 v3.0", page_icon="⚡", layout="centered")

st.markdown("""
<style>
.card { background-color: #ffffff; border-radius: 12px; padding: 16px 20px; margin-bottom: 12px; border: 1px solid #e2e8f0; box-shadow: 0 2px 6px rgba(0,0,0,0.05); color: #0f172a; }
.card-title { font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
.card-row { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }
.card-pick { font-size: 21px; font-weight: 800; color: #0f172a; }
.card-pct-ok { font-size: 21px; font-weight: 800; color: #16a34a; }
.card-pct-no { font-size: 21px; font-weight: 800; color: #dc2626; }
.card-sub { font-size: 13px; color: #475569; margin-top: 6px; }
.badge-ok { background-color: #dcfce7; color: #15803d; padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
.badge-no { background-color: #fee2e2; color: #b91c1c; padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

CODIGOS = [
    ("Inglaterra - Premier League (E0)", "E0", "A"), ("Inglaterra - Championship (E1)", "E1", "B"),
    ("Inglaterra - League One (E2)", "E2", "B"), ("Espana - LaLiga (SP1)", "SP1", "B"),
    ("Espana - Segunda (SP2)", "SP2", "C"), ("Italia - Serie A (I1)", "I1", "B"),
    ("Italia - Serie B (I2)", "I2", "C"), ("Alemania - Bundesliga (D1)", "D1", "A"),
    ("Francia - Ligue 1 (F1)", "F1", "B"), ("Portugal - Primeira Liga (P1)", "P1", "B"),
    ("Paises Bajos - Eredivisie (N1)", "N1", "A"), ("Belgica - Jupiler League (B1)", "B1", "A"),
    ("Grecia - Superliga (G1)", "G1", "C"), ("Turquia - Super Lig (T1)", "T1", "A"),
]
BASE_FD = "https://www." + "football-data.co.uk/mmz4281/"
LIGAS_COD = {nom: (cod, perf) for nom, cod, perf in CODIGOS}

PERFILES = {
    "A": {"g": 1.50, "r": 13.5, "sot": 4.8, "c": 5.2, "t": 2.1, "f": 11.5},
    "B": {"g": 1.35, "r": 12.0, "sot": 4.2, "c": 4.9, "t": 2.2, "f": 12.5},
    "C": {"g": 1.10, "r": 10.2, "sot": 3.5, "c": 4.5, "t": 2.5, "f": 13.5},
}

@st.cache_data(ttl=3600)
def cargar_csv_actual(cod):
    return pd.read_csv(BASE_FD + "2627/" + cod + ".csv", encoding="latin1")

@st.cache_data(ttl=3600)
def cargar_csv_historico(cod):
    frames = []
    for temp in ["2425", "2526", "2627"]:
        try:
            d = pd.read_csv(BASE_FD + temp + "/" + cod + ".csv", encoding="latin1")
            frames.append(d)
        except Exception:
            pass
    if len(frames) == 0:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)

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
            prob = ((lam_l ** i) * math.exp(-lam_l) / math.factorial(i)) * ((lam_v ** j) * math.exp(-lam_v) / math.factorial(j))
            if i == 0 and j == 0:
                prob *= max(0.0, 1.0 - lam_l * lam_v * rho)
            elif i == 1 and j == 0:
                prob *= max(0.0, 1.0 + lam_v * rho)
            elif i == 0 and j == 1:
                prob *= max(0.0, 1.0 + lam_l * rho)
            elif i == 1 and j == 1:
                prob *= max(0.0, 1.0 - rho)
            if i > j: p_1 += prob
            elif i == j: p_x += prob
            else: p_2 += prob
            if (i + j) >= 2: p_o15 += prob
            if (i + j) >= 3: p_o25 += prob
            if i >= 1 and j >= 1: p_btts += prob
    tot = p_1 + p_x + p_2
    if tot > 0:
        p_1 /= tot; p_x /= tot; p_2 /= tot
    return {
        "p1": p_1 * 100.0, "px": p_x * 100.0, "p2": p_2 * 100.0,
        "p1x": (p_1 + p_x) * 100.0, "px2": (p_2 + p_x) * 100.0,
        "po15": p_o15 * 100.0, "po25": p_o25 * 100.0, "pbtts": p_btts * 100.0
    }

def extraer_ult10(sub, eq):
    gf, gc, rf, rc, sf, sc, cf, cc, tf, ff, ht_gol, pts = [], [], [], [], [], [], [], [], [], [], [], []
    for _, r in sub.iterrows():
        es_loc = r["HomeTeam"] == eq
        g_f = float(r["FTHG"] if es_loc else r["FTAG"])
        g_c = float(r["FTAG"] if es_loc else r["FTHG"])
        gf.append(g_f); gc.append(g_c)
        pts.append(3.0 if g_f > g_c else (1.0 if g_f == g_c else 0.0))
        if "HS" in r and pd.notna(r["HS"]) and pd.notna(r["AS"]):
            rf.append(float(r["HS"] if es_loc else r["AS"]))
            rc.append(float(r["AS"] if es_loc else r["HS"]))
        if "HST" in r and pd.notna(r["HST"]) and pd.notna(r["AST"]):
            sf.append(float(r["HST"] if es_loc else r["AST"]))
            sc.append(float(r["AST"] if es_loc else r["HST"]))
        if "HC" in r and pd.notna(r["HC"]) and pd.notna(r["AC"]):
            cf.append(float(r["HC"] if es_loc else r["AC"]))
            cc.append(float(r["AC"] if es_loc else r["HC"]))
        if "HY" in r and pd.notna(r["HY"]) and pd.notna(r["AY"]):
            tf.append(float(r["HY"] if es_loc else r["AY"]))
        if "HF" in r and pd.notna(r["HF"]) and pd.notna(r["AF"]):
            ff.append(float(r["HF"] if es_loc else r["AF"]))
        if "HTHG" in r and pd.notna(r["HTHG"]) and pd.notna(r["HTAG"]):
            ht_gol.append(1.0 if (float(r["HTHG"]) + float(r["HTAG"])) >= 1 else 0.0)
    return {"gf": gf, "gc": gc, "rf": rf, "rc": rc, "sf": sf, "sc": sc, "cf": cf, "cc": cc, "tf": tf, "ff": ff, "ht": ht_gol, "pts": pts}

def analizar_cruce(df_hist, local, visita, perfil_def, contexto="Liga Normal", bajas_fav=0):
    p = PERFILES[perfil_def]
    ult_l = df_hist[(df_hist["HomeTeam"] == local) | (df_hist["AwayTeam"] == local)].tail(10)
    ult_v = df_hist[(df_hist["HomeTeam"] == visita) | (df_hist["AwayTeam"] == visita)].tail(10)
    dl = extraer_ult10(ult_l, local)
    dv = extraer_ult10(ult_v, visita)

    gf_l, _, inf_gl = time_decay_anti_inflacion(dl["gf"], p["g"], podar_max=3)
    gc_l, _, _ = time_decay_anti_inflacion(dl["gc"], p["g"], podar_max=3)
    gf_v, _, inf_gv = time_decay_anti_inflacion(dv["gf"], p["g"], podar_max=3)
    gc_v, _, _ = time_decay_anti_inflacion(dv["gc"], p["g"], podar_max=3)

    lam_l = (calibrar(gf_l, p["g"]) * calibrar(gc_v, p["g"])) / p["g"]
    lam_v = (calibrar(gf_v, p["g"]) * calibrar(gc_l, p["g"])) / p["g"]
    if "Final" in contexto:
        lam_l *= 0.80; lam_v *= 0.80
    goles_tot = lam_l + lam_v

    mp = matriz_poisson_dc(lam_l, lam_v, rho=-0.10)

    ff_l, _, _ = time_decay_anti_inflacion(dl["ff"], p["f"])
    ff_v, _, _ = time_decay_anti_inflacion(dv["ff"], p["f"])
    fal_tot = calibrar(ff_l, p["f"]) + calibrar(ff_v, p["f"])
    factor_pace = 0.90 if fal_tot > 27.0 else (1.06 if fal_tot < 21.0 else 1.0)

    rf_l, _, _ = time_decay_anti_inflacion(dl["rf"], p["r"])
    rc_l, _, _ = time_decay_anti_inflacion(dl["rc"], p["r"])
    rf_v, _, _ = time_decay_anti_inflacion(dv["rf"], p["r"])
    rc_v, _, _ = time_decay_anti_inflacion(dv["rc"], p["r"])
    rem_tot = (((calibrar(rf_l, p["r"]) * calibrar(rc_v, p["r"])) / p["r"]) + ((calibrar(rf_v, p["r"]) * calibrar(rc_l, p["r"])) / p["r"])) * factor_pace

    sf_l, _, _ = time_decay_anti_inflacion(dl["sf"], p["sot"])
    sc_l, _, _ = time_decay_anti_inflacion(dl["sc"], p["sot"])
    sf_v, _, _ = time_decay_anti_inflacion(dv["sf"], p["sot"])
    sc_v, _, _ = time_decay_anti_inflacion(dv["sc"], p["sot"])
    sot_l = (calibrar(sf_l, p["sot"]) * calibrar(sc_v, p["sot"])) / p["sot"]
    sot_v = (calibrar(sf_v, p["sot"]) * calibrar(sc_l, p["sot"])) / p["sot"]
    sot_tot = (sot_l + sot_v) * factor_pace

    cf_l, std_cl, _ = time_decay_anti_inflacion(dl["cf"], p["c"])
    cc_l, _, _ = time_decay_anti_inflacion(dl["cc"], p["c"])
    cf_v, std_cv, _ = time_decay_anti_inflacion(dv["cf"], p["c"])
    cc_v, _, _ = time_decay_anti_inflacion(dv["cc"], p["c"])
    volatilidad_cor = (std_cl + std_cv) / 2.0
    if "Asedio" in contexto:
        cor_tot = ((cf_l + cc_v + cf_v + cc_l) / 2.0) * factor_pace
    else:
        cor_tot = (((calibrar(cf_l, p["c"]) * calibrar(cc_v, p["c"])) / p["c"]) + ((calibrar(cf_v, p["c"]) * calibrar(cc_l, p["c"])) / p["c"])) * factor_pace

    ipo_l = sot_l + (cf_l * 0.25) + ((sot_l / max(rf_l, 1.0)) * 2.0)
    ipo_v = sot_v + (cf_v * 0.25) + ((sot_v / max(rf_v, 1.0)) * 2.0)
    ipa_l = (ipo_l + sc_v) / 2.0
    ipa_v = (ipo_v + sc_l) / 2.0
    ica_l = ((sot_l / max(rf_l, 1.0)) * 50.0) + ((lam_l / max(sot_l, 0.5)) * 50.0)
    ica_v = ((sot_v / max(rf_v, 1.0)) * 50.0) + ((lam_v / max(sot_v, 0.5)) * 50.0)

    h2h = df_hist[((df_hist["HomeTeam"] == local) & (df_hist["AwayTeam"] == visita)) | ((df_hist["HomeTeam"] == visita) & (df_hist["AwayTeam"] == local))].tail(5)
    h2h_pts_l, h2h_pts_v = 1.5, 1.5
    if len(h2h) > 0:
        pl_h, pv_h = [], []
        for _, r in h2h.iterrows():
            gl_h = float(r["FTHG"] if r["HomeTeam"] == local else r["FTAG"])
            gv_h = float(r["FTAG"] if r["HomeTeam"] == local else r["FTHG"])
            pl_h.append(3.0 if gl_h > gv_h else (1.0 if gl_h == gv_h else 0.0))
            pv_h.append(3.0 if gv_h > gl_h else (1.0 if gv_h == gl_h else 0.0))
        h2h_pts_l, h2h_pts_v = float(np.mean(pl_h)), float(np.mean(pv_h))

    pts_l_avg = float(np.mean(dl["pts"])) if len(dl["pts"]) > 0 else 1.5
    pts_v_avg = float(np.mean(dv["pts"])) if len(dv["pts"]) > 0 else 1.5
    tend_l = (float(np.mean(dl["pts"][-3:])) * 2.0 + pts_l_avg) / 3.0 if len(dl["pts"]) >= 3 else pts_l_avg
    tend_v = (float(np.mean(dv["pts"][-3:])) * 2.0 + pts_v_avg) / 3.0 if len(dv["pts"]) >= 3 else pts_v_avg

    ifr_l = min(100.0, max(0.0, (pts_l_avg / 3.0 * 35.0) + (tend_l / 3.0 * 30.0) + (h2h_pts_l / 3.0 * 20.0) + (min(ipa_l, 10.0) / 10.0 * 15.0)))
    ifr_v = min(100.0, max(0.0, (pts_v_avg / 3.0 * 35.0) + (tend_v / 3.0 * 30.0) + (h2h_pts_v / 3.0 * 20.0) + (min(ipa_v, 10.0) / 10.0 * 15.0)))
    if bajas_fav >= 5:
        if ifr_l >= ifr_v: ifr_l = max(0.0, ifr_l - 15.0)
        else: ifr_v = max(0.0, ifr_v - 15.0)

    g_tot_l = [a + b for a, b in zip(dl["gf"], dl["gc"])]
    g_tot_v = [a + b for a, b in zip(dv["gf"], dv["gc"])]
    um_g = 2.5 if (goles_tot / 1.15) >= 2.5 and not (inf_gl or inf_gv) else 1.5
    rep_gl = float(np.mean([1 if x > um_g else 0 for x in g_tot_l])) * 100.0 if len(g_tot_l) > 0 else 0.0
    rep_gv = float(np.mean([1 if x > um_g else 0 for x in g_tot_v])) * 100.0 if len(g_tot_v) > 0 else 0.0
    rep_g = (rep_gl + rep_gv) / 2.0
    prob_g_poisson = mp["po25"] if um_g == 2.5 else mp["po15"]
    ok_g = (prob_g_poisson >= 78.0) and (rep_gl >= 70.0 and rep_gv >= 70.0) and (rep_g >= 80.0)

    btts_hist = (float(np.mean([1 if (a > 0 and b > 0) else 0 for a, b in zip(dl["gf"], dl["gc"])])) + float(np.mean([1 if (a > 0 and b > 0) else 0 for a, b in zip(dv["gf"], dv["gc"])]))) * 50.0 if (len(dl["gf"]) > 0 and len(dv["gf"]) > 0) else 0.0
    ok_btts = (mp["pbtts"] >= 62.0) and (btts_hist >= 65.0) and (ica_l >= 35.0 and ica_v >= 35.0)

    c_tot_l = [a + b for a, b in zip(dl["cf"], dl["cc"])]
    c_tot_v = [a + b for a, b in zip(dv["cf"], dv["cc"])]
    ok_c, um_c, rep_c, rep_cl, rep_cv = False, 6.5, 0.0, 0.0, 0.0
    if len(c_tot_l) > 0 and len(c_tot_v) > 0:
        margen_bn = 1.22 if volatilidad_cor > 3.2 else 1.15
        um_c = min(7.5, math.floor((cor_tot / margen_bn) * 2.0) / 2.0)
        rep_cl = float(np.mean([1 if x > um_c else 0 for x in c_tot_l])) * 100.0
        rep_cv = float(np.mean([1 if x > um_c else 0 for x in c_tot_v])) * 100.0
        rep_c = (rep_cl + rep_cv) / 2.0
        if rep_c < 75.0 and rem_tot >= 20.0 and um_c > 6.5:
            um_c = 6.5
            rep_cl = float(np.mean([1 if x > 6.5 else 0 for x in c_tot_l])) * 100.0
            rep_cv = float(np.mean([1 if x > 6.5 else 0 for x in c_tot_v])) * 100.0
            rep_c = (rep_cl + rep_cv) / 2.0
        ok_c = (rep_cl >= 70.0 and rep_cv >= 70.0) and (rep_c >= 75.0)

    # Doble Candado Anti-Trampa (Poisson-DC + Fuerza Real IFR)
    brecha_ifr = ifr_l - ifr_v
    ok_1x = (brecha_ifr >= 8.0) and (mp["p1x"] >= 74.0) and ("Final" not in contexto)
    ok_x2 = (brecha_ifr <= -18.0) and (mp["px2"] >= 76.0) and ("Final" not in contexto)
    ok_1x2 = ok_1x or ok_x2

    return {
        "dl": dl, "dv": dv, "lam_l": lam_l, "lam_v": lam_v, "goles_tot": goles_tot, "mp": mp,
        "rem_tot": rem_tot, "sot_tot": sot_tot, "cor_tot": cor_tot, "vol_cor": volatilidad_cor,
        "rf_l": rf_l, "rf_v": rf_v, "cf_l": cf_l, "cf_v": cf_v,
        "ifr_l": ifr_l, "ifr_v": ifr_v, "ipa_l": ipa_l, "ipa_v": ipa_v, "ica_l": ica_l, "ica_v": ica_v,
        "um_g": um_g, "rep_g": rep_g, "rep_gl": rep_gl, "rep_gv": rep_gv, "prob_g_poisson": prob_g_poisson, "ok_g": ok_g,
        "btts_hist": btts_hist, "ok_btts": ok_btts,
        "um_c": um_c, "rep_c": rep_c, "rep_cl": rep_cl, "rep_cv": rep_cv, "ok_c": ok_c,
        "brecha_ifr": brecha_ifr, "ok_1x": ok_1x, "ok_x2": ok_x2, "ok_1x2": ok_1x2
    }

def render_card(titulo, pick, pct, aprobado, detalle, stake=""):
    badge = f'<span class="badge-ok">APROBADA - {stake}</span>' if aprobado else '<span class="badge-no">NO APROBADA</span>'
    pct_class = "card-pct-ok" if aprobado else "card-pct-no"
    st.markdown(f"""
    <div class="card">
        <div class="card-row"><span class="card-title">{titulo}</span>{badge}</div>
        <div class="card-row"><span class="card-pick">{pick}</span><span class="{pct_class}">{pct:.0f}%</span></div>
        <div class="card-sub">{detalle}</div>
    </div>
    """, unsafe_allow_html=True)

st.title("⚡ LEVIATAN TLP 2027 · v3.0")
st.caption("Matriz Poisson-Dixon-Coles · Fuerza Real IFR · Backtest Masivo 1.000 Juegos")

tab1, tab2, tab3, tab4 = st.tabs(["📊 Ligas (Auto)", "🌐 Ficha Manual", "🗂️ Base Propia", "🧪 Backtest Masivo"])

with tab1:
    col_l, col_b = st.columns([3, 1])
    with col_l:
        liga_sel = st.selectbox("Competicion (2026-27):", list(LIGAS_COD.keys()), key="sel_t1")
    with col_b:
        st.write(""); st.write("")
        if st.button("🔄 Actualizar"):
            st.cache_data.clear()

    cod_sel, perfil_def = LIGAS_COD[liga_sel]
    try:
        df = cargar_csv_actual(cod_sel)
    except Exception as e:
        st.error(f"Error descargando CSV: {e}")
        df = pd.DataFrame()

    if len(df) > 0 and "HomeTeam" in df.columns:
        equipos = sorted(df["HomeTeam"].dropna().unique())
        c1, c2 = st.columns(2)
        with c1:
            local = st.selectbox("Equipo Local:", equipos, index=0)
        with c2:
            visita = st.selectbox("Equipo Visita:", equipos, index=min(1, len(equipos)-1))

        c_ctx1, c_ctx2 = st.columns(2)
        with c_ctx1:
            contexto = st.selectbox("Contexto:", ["Liga Normal", "Final / Eliminatoria (-20% vol.)", "Asedio Local Top-5 vs Zona Baja"])
        with c_ctx2:
            bajas_fav = st.number_input("Bajas en favorito:", 0, 15, 0)

        if st.button("🚀 EJECUTAR LEVIATAN v3.0", type="primary", use_container_width=True):
            res = analizar_cruce(df, local, visita, perfil_def, contexto, bajas_fav)
            mp = res["mp"]
            st.subheader("1. Matriz Poisson-Dixon-Coles y Proyecciones")
            m1, m2, m3 = st.columns(3)
            m1.metric("Goles Proyectados", f"{res['goles_tot']:.2f}", f"{res['lam_l']:.2f} - {res['lam_v']:.2f}")
            m2.metric("Poisson 1 / X / 2", f"{mp['p1']:.0f}% / {mp['px']:.0f}% / {mp['p2']:.0f}%", f"1X: {mp['p1x']:.0f}% · X2: {mp['px2']:.0f}%")
            m3.metric("Corners / Remates", f"{res['cor_tot']:.1f} Cor", f"{res['rem_tot']:.1f} rem")
            st.info(f"**IFR:** {local} **{res['ifr_l']:.0f}/100** vs {visita} **{res['ifr_v']:.0f}/100** | **IPA:** {res['ipa_l']:.1f} vs {res['ipa_v']:.1f} | **ICA:** {res['ica_l']:.0f} vs {res['ica_v']:.0f}")

            st.subheader("2. Tarjetas de Decision (Doble Candado v3.0)")
            stake_g = "Stake 3-4%" if res["rep_g"] >= 85 else "Stake 2%"
            render_card("GOLES TOTALES (POISSON + HIST)", f"OVER {res['um_g']}", min(res["rep_g"], res["prob_g_poisson"]), res["ok_g"], f"Poisson: {res['prob_g_poisson']:.0f}% · Cumplimiento ind.: {res['rep_gl']:.0f}% / {res['rep_gv']:.0f}%", stake_g)
            render_card("AMBOS MARCAN (DIXON-COLES)", "SI" if mp["pbtts"] >= 55 else "NO", mp["pbtts"] if mp["pbtts"] >= 55 else (100.0 - mp["pbtts"]), res["ok_btts"], f"Dixon-Coles: {mp['pbtts']:.0f}% · Hist ult. 10: {res['btts_hist']:.0f}%", "Stake 2%")

            dl, dv = res["dl"], res["dv"]
            if len(dl["ht"]) > 0 and len(dv["ht"]) > 0:
                rep_ht = (float(np.mean(dl["ht"])) + float(np.mean(dv["ht"]))) * 50.0
                ok_ht = rep_ht >= (85.0 if "Final" in contexto else 75.0)
                render_card("GOLES 1ER TIEMPO", "OVER 0.5 1T", rep_ht, ok_ht, f"Gol antes del descanso en {rep_ht:.0f}% de ultimos 10 juegos", "Stake 2%")

            r_tot_l = [a + b for a, b in zip(dl["rf"], dl["rc"])]
            r_tot_v = [a + b for a, b in zip(dv["rf"], dv["rc"])]
            if len(r_tot_l) > 0 and len(r_tot_v) > 0:
                um_r = min(25.5, math.floor((res["rem_tot"] / 1.15) * 2.0) / 2.0)
                rep_rl = float(np.mean([1 if x > um_r else 0 for x in r_tot_l])) * 100.0
                rep_rv = float(np.mean([1 if x > um_r else 0 for x in r_tot_v])) * 100.0
                rep_r = (rep_rl + rep_rv) / 2.0
                ok_r = (res["rem_tot"] >= um_r * 1.12) and (rep_rl >= 70.0 and rep_rv >= 70.0) and (rep_r >= 80.0)
                render_card("REMATES TOTALES", f"OVER {um_r}", rep_r, ok_r, f"Proy: {res['rem_tot']:.1f} · Cumplimiento ind.: {rep_rl:.0f}% / {rep_rv:.0f}%", "Stake 2%")

            render_card("CORNERS TOTALES (TECHO 7.5)", f"OVER {res['um_c']}", res["rep_c"], res["ok_c"], f"Proy: {res['cor_tot']:.1f} · Cumplimiento ind.: {res['rep_cl']:.0f}% / {res['rep_cv']:.0f}%", "Stake 2%")

            if res["ok_1x2"]:
                pick_1x2 = f"DOBLE OPORTUNIDAD 1X ({local})" if res["ok_1x"] else f"DOBLE OPORTUNIDAD X2 ({visita})"
                prob_1x2 = mp["p1x"] if res["ok_1x"] else mp["px2"]
                render_card("RESULTADO BLINDADO (POISSON + IFR)", pick_1x2, prob_1x2, True, f"Poisson-DC: {prob_1x2:.0f}% · Brecha IFR: {res['brecha_ifr']:+.0f} pts", "Stake 2%")

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 3.2))
            ax1.bar([local[:10], visita[:10]], [res["rf_l"], res["rf_v"]], color=["#1e293b", "#3b82f6"])
            ax1.set_title("Remates (Time-Decay)")
            ax2.bar([local[:10], visita[:10]], [res["cf_l"], res["cf_v"]], color=["#16a34a", "#f59e0b"])
            ax2.set_title("Corners (Time-Decay)")
            st.pyplot(fig)

with tab2:
    st.subheader("Calculadora Ficha Web (Egipto / Arabia / Copas)")
    eq_l_w = st.text_input("Local:", "Al-Masry")
    eq_v_w = st.text_input("Visita:", "El Gouna")
    perfil_w = st.selectbox("Perfil de Liga:", ["C", "B", "A"])
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        gfl_w = st.number_input("GF Local:", 0.0, 5.0, 1.18)
        gcl_w = st.number_input("GC Local:", 0.0, 5.0, 1.18)
        rl_w = st.number_input("Remates Local:", 0.0, 30.0, 10.8)
        cl_w = st.number_input("Corners Local:", 0.0, 15.0, 4.6)
    with c_w2:
        gfv_w = st.number_input("GF Visita:", 0.0, 5.0, 0.60)
        gcv_w = st.number_input("GC Visita:", 0.0, 5.0, 1.60)
        rv_w = st.number_input("Remates Visita:", 0.0, 30.0, 8.9)
        cv_w = st.number_input("Corners Visita:", 0.0, 15.0, 3.5)

    if st.button("⚡ Calcular Ficha Manual"):
        pw = PERFILES[perfil_w]
        gl_p = (calibrar(gfl_w, pw["g"]) * calibrar(gcv_w, pw["g"])) / pw["g"]
        gv_p = (calibrar(gfv_w, pw["g"]) * calibrar(gcl_w, pw["g"])) / pw["g"]
        mp_w = matriz_poisson_dc(gl_p, gv_p)
        rt_p = calibrar(rl_w, pw["r"]) + calibrar(rv_w, pw["r"])
        ct_p = calibrar(cl_w, pw["c"]) + calibrar(cv_w, pw["c"])
        st.success(f"**{eq_l_w} vs {eq_v_w}:** Goles **{gl_p+gv_p:.2f}** | Poisson **1X: {mp_w['p1x']:.0f}% · X2: {mp_w['px2']:.0f}% · O1.5: {mp_w['po15']:.0f}%** | Corners: **{ct_p:.1f}**")

with tab3:
    st.subheader("🗂️ Base Propia Auditada (Ligas sin CSV)")
    if "base_propia" not in st.session_state:
        st.session_state.base_propia = pd.DataFrame([
            {"Fecha": "2026-12-23", "Liga": "Egipto_Premier", "Local": "Al-Masry", "Visita": "El_Gouna", "Goles": "5-2", "Corners": "NA", "Estado": "VERDE (1X)"},
            {"Fecha": "2026-12-23", "Liga": "Grecia_Copa", "Local": "AE_Kifisia", "Visita": "Kalamata", "Goles": "0-1", "Corners": "NA", "Estado": "ROJO (Eliminatoria)"},
            {"Fecha": "2026-12-23", "Liga": "Grecia_Copa", "Local": "OFI_Crete", "Visita": "Asteras_Tripolis", "Goles": "0-3", "Corners": "NA", "Estado": "ROJO (Roja 1T)"},
            {"Fecha": "2026-12-23", "Liga": "Escocia_Champ", "Local": "Ayr_United", "Visita": "Greenock_Morton", "Goles": "1-0", "Corners": "12", "Estado": "VERDE 1X / ROJO U11.5"},
            {"Fecha": "2026-12-23", "Liga": "Escocia_Champ", "Local": "Arbroath", "Visita": "Inverness_CT", "Goles": "0-1", "Corners": "8+", "Estado": "VERDE O7.5 Cor"},
            {"Fecha": "2026-12-23", "Liga": "Escocia_L2", "Local": "Stranraer", "Visita": "Annan_Athletic", "Goles": "2-4", "Corners": "13", "Estado": "VERDE O1.5 / ROJO 1X"},
        ])
    st.dataframe(st.session_state.base_propia, use_container_width=True)
    with st.form("nuevo_reg"):
        r1, r2, r3 = st.columns(3)
        f_liga = r1.text_input("Liga:", "Egipto_Premier")
        f_loc = r2.text_input("Local:", "Zamalek")
        f_vis = r3.text_input("Visita:", "El_Gaish")
        r4, r5, r6 = st.columns(3)
        f_gol = r4.text_input("Marcador:", "2-0")
        f_cor = r5.text_input("Corners:", "9")
        f_est = r6.text_input("Resultado:", "VERDE")
        if st.form_submit_button("💾 Agregar Partido"):
            nueva = pd.DataFrame([{"Fecha": "2026-12-23", "Liga": f_liga, "Local": f_loc, "Visita": f_vis, "Goles": f_gol, "Corners": f_cor, "Estado": f_est}])
            st.session_state.base_propia = pd.concat([st.session_state.base_propia, nueva], ignore_index=True)
            st.rerun()
    st.download_button("⬇️ Descargar CSV Base Propia", st.session_state.base_propia.to_csv(index=False).encode("utf-8"), "BASE_PROPIA_LEVIATAN.csv", "text/csv")

with tab4:
    st.subheader("🧪 Laboratorio de Backtest Masivo (Hasta 1.000 Partidos)")
    st.caption("Une las ultimas 3 temporadas reales (2024-25, 2025-26 y 2026-27) y audita en frio sin hacer trampa.")
    liga_bt = st.selectbox("Liga a auditar en frio:", list(LIGAS_COD.keys()), key="sel_bt")
    n_test = st.slider("Cantidad de partidos reales a evaluar:", 50, 1000, 500, step=50)

    if st.button("🔬 CORRER BACKTEST MASIVO (HASTA 1.000 JUEGOS)", type="primary", use_container_width=True):
        cod_bt, perf_bt = LIGAS_COD[liga_bt]
        with st.spinner("Descargando 3 temporadas reales y auditando partido por partido..."):
            df_bt = cargar_csv_historico(cod_bt).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]).reset_index(drop=True)
            if len(df_bt) <= 40:
                st.warning("No hay suficientes partidos descargados para esta liga.")
            else:
                eval_n = min(n_test, len(df_bt) - 30)
                inicio = len(df_bt) - eval_n
                registros = []
                for idx in range(inicio, len(df_bt)):
                    df_pasado = df_bt.iloc[max(0, idx - 120):idx]
                    fila = df_bt.iloc[idx]
                    loc, vis = fila["HomeTeam"], fila["AwayTeam"]
                    g_real = float(fila["FTHG"]) + float(fila["FTAG"])
                    btts_real = (float(fila["FTHG"]) > 0 and float(fila["FTAG"]) > 0)
                    cor_real = (float(fila["HC"]) + float(fila["AC"])) if ("HC" in fila and pd.notna(fila["HC"])) else np.nan
                    res_1x2 = "1" if fila["FTHG"] > fila["FTAG"] else ("X" if fila["FTHG"] == fila["FTAG"] else "2")

                    r = analizar_cruce(df_pasado, loc, vis, perf_bt)
                    if r["ok_g"]:
                        registros.append({"Partido": f"{loc} vs {vis}", "Mercado": f"Goles Over {r['um_g']}", "Real": f"{int(fila['FTHG'])}-{int(fila['FTAG'])}", "Acierto": g_real > r["um_g"]})
                    if r["ok_btts"]:
                        registros.append({"Partido": f"{loc} vs {vis}", "Mercado": "BTTS SI", "Real": f"{int(fila['FTHG'])}-{int(fila['FTAG'])}", "Acierto": btts_real})
                    if r["ok_c"] and pd.notna(cor_real):
                        registros.append({"Partido": f"{loc} vs {vis}", "Mercado": f"Corners Over {r['um_c']}", "Real": f"{int(cor_real)} cor", "Acierto": cor_real > r["um_c"]})
                    if r["ok_1x"]:
                        registros.append({"Partido": f"{loc} vs {vis}", "Mercado": f"1X ({loc})", "Real": f"{int(fila['FTHG'])}-{int(fila['FTAG'])}", "Acierto": res_1x2 in ["1", "X"]})
                    elif r["ok_x2"]:
                        registros.append({"Partido": f"{loc} vs {vis}", "Mercado": f"X2 ({vis})", "Real": f"{int(fila['FTHG'])}-{int(fila['FTAG'])}", "Acierto": res_1x2 in ["2", "X"]})

                if len(registros) == 0:
                    st.info("Los filtros blindados bloquearon todos los partidos de ese tramo.")
                else:
                    df_res = pd.DataFrame(registros)
                    tasa = df_res["Acierto"].mean() * 100.0
                    c_m1, c_m2, c_m3 = st.columns(3)
                    c_m1.metric("Partidos Evaluados", eval_n)
                    c_m2.metric("Selecciones Aprobadas", len(df_res))
                    c_m3.metric("Efectividad Real", f"{tasa:.1f}%")

                    resumen_m = df_res.groupby("Mercado")["Acierto"].agg(["count", "sum", "mean"]).reset_index()
                    resumen_m["Efectividad %"] = (resumen_m["mean"] * 100).round(1)
                    resumen_m.columns = ["Mercado", "Jugadas", "Aciertos", "Media", "Efectividad %"]
                    st.dataframe(resumen_m[["Mercado", "Jugadas", "Aciertos", "Efectividad %"]], use_container_width=True)

                    df_res["Estado"] = df_res["Acierto"].apply(lambda x: "✅ VERDE" if x else "❌ ROJO")
                    st.dataframe(df_res[["Partido", "Mercado", "Real", "Estado"]].tail(100), use_container_width=True)
