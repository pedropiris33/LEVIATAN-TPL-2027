import streamlit as st
import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt

st.set_page_config(page_title="LEVIATAN TLP 2027", page_icon="⚡", layout="centered")

st.markdown("""
<style>
.card {
    background-color: #ffffff;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 12px;
    border: 1px solid #e2e8f0;
    box-shadow: 0 2px 6px rgba(0,0,0,0.05);
    color: #0f172a;
}
.card-title { font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
.card-row { display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }
.card-pick { font-size: 22px; font-weight: 800; color: #0f172a; }
.card-pct-ok { font-size: 22px; font-weight: 800; color: #16a34a; }
.card-pct-no { font-size: 22px; font-weight: 800; color: #dc2626; }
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
LIGAS_URL = {nom: ("https://www." + "football-data.co.uk/mmz4281/2627/" + cod + ".csv", perf) for nom, cod, perf in CODIGOS}

PERFILES = {
    "A": {"g": 1.50, "r": 13.5, "sot": 4.8, "c": 5.2, "t": 2.1, "f": 11.5},
    "B": {"g": 1.35, "r": 12.0, "sot": 4.2, "c": 4.9, "t": 2.2, "f": 12.5},
    "C": {"g": 1.10, "r": 10.2, "sot": 3.5, "c": 4.5, "t": 2.5, "f": 13.5},
}

@st.cache_data(ttl=3600)
def cargar_csv(url):
    return pd.read_csv(url, encoding="latin1")

def anti_inflacion(serie, default_val=0.0, podar_max=None):
    s = pd.to_numeric(pd.Series(serie), errors="coerce").dropna()
    if len(s) == 0:
        return float(default_val), False
    if podar_max is not None:
        s = s.clip(upper=podar_max)
    media = float(s.mean())
    mediana = float(s.median())
    if mediana > 0 and (media - mediana) / mediana > 0.25:
        return mediana, True
    return media, False

def calibrar(val, media_liga):
    return (val * 0.80) + (media_liga * 0.20)

def render_card(titulo, pick, pct, aprobado, detalle, stake=""):
    badge = f'<span class="badge-ok">APROBADA - {stake}</span>' if aprobado else '<span class="badge-no">NO APROBADA</span>'
    pct_class = "card-pct-ok" if aprobado else "card-pct-no"
    st.markdown(f"""
    <div class="card">
        <div class="card-row">
            <span class="card-title">{titulo}</span>
            {badge}
        </div>
        <div class="card-row">
            <span class="card-pick">{pick}</span>
            <span class="{pct_class}">{pct:.0f}%</span>
        </div>
        <div class="card-sub">{detalle}</div>
    </div>
    """, unsafe_allow_html=True)

st.title("⚡ LEVIATAN TLP 2027")
st.caption("Motor Cuantitativo - Anti-Inflacion - Fuerza Real IFR - Peligro Real IPA")

tab1, tab2 = st.tabs(["📊 Analisis por Liga (Auto-CSV)", "🌐 Ficha Web Manual (Egipto / Copas)"])

with tab1:
    col_l, col_b = st.columns([3, 1])
    with col_l:
        liga_sel = st.selectbox("Selecciona la competicion (2026-27):", list(LIGAS_URL.keys()))
    with col_b:
        st.write("")
        st.write("")
        if st.button("🔄 Actualizar"):
            st.cache_data.clear()

    url_csv, perfil_def = LIGAS_URL[liga_sel]
    try:
        df = cargar_csv(url_csv)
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

        contexto = st.selectbox("Contexto del partido:", ["Liga Normal", "Final / Eliminatoria (-20% vol.)", "Asedio Local Top-5 vs Zona Baja"])

        if st.button("🚀 EJECUTAR LEVIATAN TLP 2027", type="primary", use_container_width=True):
            p = PERFILES[perfil_def]
            ult_l = df[(df["HomeTeam"] == local) | (df["AwayTeam"] == local)].tail(10)
            ult_v = df[(df["HomeTeam"] == visita) | (df["AwayTeam"] == visita)].tail(10)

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

            dl = extraer_ult10(ult_l, local)
            dv = extraer_ult10(ult_v, visita)

            gf_l, inf_gl = anti_inflacion(dl["gf"], p["g"], podar_max=3)
            gc_l, _ = anti_inflacion(dl["gc"], p["g"], podar_max=3)
            gf_v, inf_gv = anti_inflacion(dv["gf"], p["g"], podar_max=3)
            gc_v, _ = anti_inflacion(dv["gc"], p["g"], podar_max=3)

            lam_l = (calibrar(gf_l, p["g"]) * calibrar(gc_v, p["g"])) / p["g"]
            lam_v = (calibrar(gf_v, p["g"]) * calibrar(gc_l, p["g"])) / p["g"]
            if "Final" in contexto:
                lam_l *= 0.80; lam_v *= 0.80
            goles_tot = lam_l + lam_v

            rf_l, _ = anti_inflacion(dl["rf"], p["r"]); rc_l, _ = anti_inflacion(dl["rc"], p["r"])
            rf_v, _ = anti_inflacion(dv["rf"], p["r"]); rc_v, _ = anti_inflacion(dv["rc"], p["r"])
            rem_tot = ((calibrar(rf_l, p["r"]) * calibrar(rc_v, p["r"])) / p["r"]) + ((calibrar(rf_v, p["r"]) * calibrar(rc_l, p["r"])) / p["r"])

            sf_l, _ = anti_inflacion(dl["sf"], p["sot"]); sc_l, _ = anti_inflacion(dl["sc"], p["sot"])
            sf_v, _ = anti_inflacion(dv["sf"], p["sot"]); sc_v, _ = anti_inflacion(dv["sc"], p["sot"])
            sot_l = (calibrar(sf_l, p["sot"]) * calibrar(sc_v, p["sot"])) / p["sot"]
            sot_v = (calibrar(sf_v, p["sot"]) * calibrar(sc_l, p["sot"])) / p["sot"]
            sot_tot = sot_l + sot_v

            cf_l, _ = anti_inflacion(dl["cf"], p["c"]); cc_l, _ = anti_inflacion(dl["cc"], p["c"])
            cf_v, _ = anti_inflacion(dv["cf"], p["c"]); cc_v, _ = anti_inflacion(dv["cc"], p["c"])
            if "Asedio" in contexto:
                cor_tot = (cf_l + cc_v + cf_v + cc_l) / 2.0
            else:
                cor_tot = ((calibrar(cf_l, p["c"]) * calibrar(cc_v, p["c"])) / p["c"]) + ((calibrar(cf_v, p["c"]) * calibrar(cc_l, p["c"])) / p["c"])

            ff_l, _ = anti_inflacion(dl["ff"], p["f"]); ff_v, _ = anti_inflacion(dv["ff"], p["f"])
            fal_tot = calibrar(ff_l, p["f"]) + calibrar(ff_v, p["f"])

            ipo_l = sot_l + (cf_l * 0.25) + ((sot_l / max(rf_l, 1.0)) * 2.0)
            ipo_v = sot_v + (cf_v * 0.25) + ((sot_v / max(rf_v, 1.0)) * 2.0)
            ipa_l = (ipo_l + sc_v) / 2.0
            ipa_v = (ipo_v + sc_l) / 2.0

            ica_l = ((sot_l / max(rf_l, 1.0)) * 50.0) + ((lam_l / max(sot_l, 0.5)) * 50.0)
            ica_v = ((sot_v / max(rf_v, 1.0)) * 50.0) + ((lam_v / max(sot_v, 0.5)) * 50.0)

            h2h = df[((df["HomeTeam"] == local) & (df["AwayTeam"] == visita)) | ((df["HomeTeam"] == visita) & (df["AwayTeam"] == local))].tail(5)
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

            st.subheader("1. Proyecciones y Diagnostico de Fuerza Real")
            m1, m2, m3 = st.columns(3)
            m1.metric("Goles Proyectados", f"{goles_tot:.2f}", f"{lam_l:.2f} - {lam_v:.2f}")
            m2.metric("Remates / SoT", f"{rem_tot:.1f}", f"{sot_tot:.1f} al arco")
            m3.metric("Corners / Faltas", f"{cor_tot:.1f} Cor", f"{fal_tot:.1f} faltas")

            st.info(f"**Fuerza Real (IFR):** {local} **{ifr_l:.0f}/100** vs {visita} **{ifr_v:.0f}/100** | **Peligro Real (IPA):** {ipa_l:.1f} vs {ipa_v:.1f} | **Calidad Ataque (ICA):** {ica_l:.0f} vs {ica_v:.0f}")

            st.subheader("2. Selecciones Prioritarias por Mercado")

            g_tot_l = [a + b for a, b in zip(dl["gf"], dl["gc"])]
            g_tot_v = [a + b for a, b in zip(dv["gf"], dv["gc"])]
            um_g = 2.5 if (goles_tot / 1.15) >= 2.5 and not (inf_gl or inf_gv) else 1.5
            rep_g = (float(np.mean([1 if x > um_g else 0 for x in g_tot_l])) + float(np.mean([1 if x > um_g else 0 for x in g_tot_v]))) * 50.0
            ok_g = (goles_tot >= um_g * 1.12) and (rep_g >= 60.0)
            stake_g = "Stake 3-4%" if rep_g >= 85 else ("Stake 2%" if rep_g >= 70 else "Stake 1%")
            render_card("GOLES TOTALES", f"OVER {um_g}", rep_g, ok_g, f"Proyeccion: {goles_tot:.2f} goles - Repeticion ult. 10: {rep_g:.0f}%", stake_g)

            p_btts = (1.0 - math.exp(-lam_l)) * (1.0 - math.exp(-lam_v)) * 100.0
            btts_hist = (float(np.mean([1 if (a > 0 and b > 0) else 0 for a, b in zip(dl["gf"], dl["gc"])])) + float(np.mean([1 if (a > 0 and b > 0) else 0 for a, b in zip(dv["gf"], dv["gc"])]))) * 50.0
            ok_btts = (p_btts >= 60.0) and (btts_hist >= 65.0) and (ica_l >= 35.0 and ica_v >= 35.0)
            render_card("AMBOS MARCAN (BTTS)", "SI" if p_btts >= 55 else "NO", max(p_btts, btts_hist) if p_btts >= 55 else (100.0 - p_btts), ok_btts, f"Prob. Poisson: {p_btts:.0f}% - Repeticion ult. 10: {btts_hist:.0f}%", "Stake 2%")

            if len(dl["ht"]) > 0 and len(dv["ht"]) > 0:
                rep_ht = (float(np.mean(dl["ht"])) + float(np.mean(dv["ht"]))) * 50.0
                ok_ht = rep_ht >= (85.0 if "Final" in contexto else 75.0)
                render_card("GOLES 1ER TIEMPO", "OVER 0.5 1T", rep_ht, ok_ht, f"Gol antes del descanso en {rep_ht:.0f}% de ultimos 10 juegos", "Stake 2%")

            r_tot_l = [a + b for a, b in zip(dl["rf"], dl["rc"])]
            r_tot_v = [a + b for a, b in zip(dv["rf"], dv["rc"])]
            if len(r_tot_l) > 0 and len(r_tot_v) > 0:
                um_r = min(25.5, math.floor((rem_tot / 1.15) * 2.0) / 2.0)
                rep_r = (float(np.mean([1 if x > um_r else 0 for x in r_tot_l])) + float(np.mean([1 if x > um_r else 0 for x in r_tot_v]))) * 50.0
                ok_r = (rem_tot >= um_r * 1.12) and (rep_r >= 60.0)
                stake_r = "Stake 3-4%" if rep_r >= 85 else ("Stake 2%" if rep_r >= 70 else "Stake 1%")
                render_card("REMATES TOTALES", f"OVER {um_r}", rep_r, ok_r, f"Proyeccion: {rem_tot:.1f} remates - Repeticion ult. 10: {rep_r:.0f}%", stake_r)

            s_tot_l = [a + b for a, b in zip(dl["sf"], dl["sc"])]
            s_tot_v = [a + b for a, b in zip(dv["sf"], dv["sc"])]
            if len(s_tot_l) > 0 and len(s_tot_v) > 0:
                um_s = min(8.5, math.floor((sot_tot / 1.15) * 2.0) / 2.0)
                rep_s = (float(np.mean([1 if x > um_s else 0 for x in s_tot_l])) + float(np.mean([1 if x > um_s else 0 for x in s_tot_v]))) * 50.0
                ok_s = (sot_tot >= um_s * 1.12) and (rep_s >= 60.0)
                stake_s = "Stake 3-4%" if rep_s >= 85 else ("Stake 2%" if rep_s >= 70 else "Stake 1%")
                render_card("TIROS AL ARCO (SoT)", f"OVER {um_s}", rep_s, ok_s, f"Proyeccion: {sot_tot:.1f} SoT - Repeticion ult. 10: {rep_s:.0f}%", stake_s)

            c_tot_l = [a + b for a, b in zip(dl["cf"], dl["cc"])]
            c_tot_v = [a + b for a, b in zip(dv["cf"], dv["cc"])]
            if len(c_tot_l) > 0 and len(c_tot_v) > 0:
                um_c = min(9.5, math.floor((cor_tot / 1.15) * 2.0) / 2.0)
                rep_c = (float(np.mean([1 if x > um_c else 0 for x in c_tot_l])) + float(np.mean([1 if x > um_c else 0 for x in c_tot_v]))) * 50.0
                if rep_c < 70.0 and rem_tot >= 20.0 and um_c > 6.5:
                    um_c = 6.5
                    rep_c = (float(np.mean([1 if x > 6.5 else 0 for x in c_tot_l])) + float(np.mean([1 if x > 6.5 else 0 for x in c_tot_v]))) * 50.0
                ok_c = (rep_c >= 70.0)
                stake_c = "Stake 3-4%" if rep_c >= 85 else "Stake 2%"
                render_card("CORNERS TOTALES", f"OVER {um_c}", rep_c, ok_c, f"Proyeccion: {cor_tot:.1f} corners - Repeticion ult. 10: {rep_c:.0f}%", stake_c)

            brecha_ifr = ifr_l - ifr_v
            if abs(brecha_ifr) >= 8.0:
                fav_nombre = local if brecha_ifr > 0 else visita
                pick_1x2 = (f"GANA {local.upper()}" if brecha_ifr >= 18.0 else f"DOBLE OPORTUNIDAD 1X ({local})") if brecha_ifr > 0 else (f"GANA {visita.upper()}" if brecha_ifr <= -18.0 else f"DOBLE OPORTUNIDAD X2 ({visita})")
                prob_ifr = min(90.0, 55.0 + abs(brecha_ifr))
                render_card("FUERZA REAL (TENDENCIA + H2H)", pick_1x2, prob_ifr, True, f"Ventaja Fuerza Real: {abs(brecha_ifr):.0f} pts a favor de {fav_nombre}", "Stake 2%")

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 3.2))
            ax1.bar([local[:10], visita[:10]], [rf_l, rf_v], color=["#1e293b", "#3b82f6"])
            ax1.set_title("Remates Promedio")
            ax2.bar([local[:10], visita[:10]], [cf_l, cf_v], color=["#16a34a", "#f59e0b"])
            ax2.set_title("Corners Promedio")
            st.pyplot(fig)

with tab2:
    st.subheader("Calculadora Rapida para Fichas Web (Egipto / Arabia / Copas)")
    eq_l_w = st.text_input("Local:", "Al Masry")
    eq_v_w = st.text_input("Visita:", "El Gouna")
    perfil_w = st.selectbox("Perfil de Liga:", ["C", "B", "A"])
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        gfl_w = st.number_input("GF Local:", 0.0, 5.0, 1.20)
        gcl_w = st.number_input("GC Local:", 0.0, 5.0, 0.90)
        rl_w = st.number_input("Remates Local:", 0.0, 30.0, 11.5)
        cl_w = st.number_input("Corners Local:", 0.0, 15.0, 4.5)
    with c_w2:
        gfv_w = st.number_input("GF Visita:", 0.0, 5.0, 0.70)
        gcv_w = st.number_input("GC Visita:", 0.0, 5.0, 1.40)
        rv_w = st.number_input("Remates Visita:", 0.0, 30.0, 8.5)
        cv_w = st.number_input("Corners Visita:", 0.0, 15.0, 3.2)

    if st.button("⚡ Calcular Ficha Manual"):
        pw = PERFILES[perfil_w]
        gl_p = (calibrar(gfl_w, pw["g"]) * calibrar(gcv_w, pw["g"])) / pw["g"]
        gv_p = (calibrar(gfv_w, pw["g"]) * calibrar(gcl_w, pw["g"])) / pw["g"]
        gt_p = gl_p + gv_p
        rt_p = calibrar(rl_w, pw["r"]) + calibrar(rv_w, pw["r"])
        ct_p = calibrar(cl_w, pw["c"]) + calibrar(cv_w, pw["c"])
        st.success(f"**Proyeccion {eq_l_w} vs {eq_v_w}:** Goles **{gt_p:.2f}** ({gl_p:.2f} - {gv_p:.2f}) | Remates **{rt_p:.1f}** | Corners **{ct_p:.1f}**")
