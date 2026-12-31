import os
import urllib.request
import urllib.parse
import pandas as pd

p = chr(46)
B = f"https://www{p}football-data{p}co{p}uk/mmz4281"
URLS = [
    ("Premier24", f"{B}/2425/E0.csv"),
    ("Champ24", f"{B}/2425/E1.csv"),
    ("LaLiga24", f"{B}/2425/SP1.csv"),
    ("SerieA24", f"{B}/2425/I1.csv"),
    ("Bundes24", f"{B}/2425/D1.csv"),
    ("Ligue124", f"{B}/2425/F1.csv"),
    ("Premier25", f"{B}/2526/E0.csv"),
    ("Champ25", f"{B}/2526/E1.csv"),
    ("LaLiga25", f"{B}/2526/SP1.csv"),
    ("SerieA25", f"{B}/2526/I1.csv"),
]

def enviar_tg(texto):
    tk = os.environ.get("TELEGRAM_TOKEN", "").strip()
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tk or not cid:
        return
    try:
        pt = chr(46)
        q = urllib.parse.quote(texto)
        u = f"https://api{pt}telegram{pt}org/bot{tk}/sendMessage?chat_id={cid}&text={q}"
        urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=10)
    except Exception:
        pass

def main():
    n_fav_cent, u115, u125, u135, o75 = 0, 0, 0, 0, 0
    tot_eval = 0

    for _, u in URLS:
        try:
            df = pd.read_csv(u, encoding="latin1")
        except Exception:
            continue
        req = {"HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HST", "AST", "HS", "AS", "HC", "AC"}
        if not req.issubset(df.columns):
            continue
        df = df.dropna(subset=list(req)).reset_index(drop=True)
        sot_lg_h = max(3.0, df["HST"].mean())
        sot_lg_a = max(2.5, df["AST"].mean())

        for i in range(60, len(df)):
            row = df.iloc[i]
            prev = df.iloc[:i]
            hl = prev[prev["HomeTeam"] == row["HomeTeam"]].tail(8)
            av = prev[prev["AwayTeam"] == row["AwayTeam"]].tail(8)
            if len(hl) < 5 or len(av) < 5:
                continue
            tot_eval += 1

            ia_l = hl["HST"].mean() / sot_lg_h
            id_v = av["HST"].mean() / sot_lg_h
            ia_v = av["AST"].mean() / sot_lg_a
            id_l = hl["AST"].mean() / sot_lg_a
            sot_esp_l = ia_l * id_v * sot_lg_h
            sot_esp_v = ia_v * id_l * sot_lg_a

            xg_l = hl["FTHG"].mean() * 0.65 + (hl["HST"].mean() * 0.30) * 0.35
            xg_v = av["FTAG"].mean() * 0.65 + (av["AST"].mean() * 0.30) * 0.35

            f_riv_l, f_riv_v = 0.0, 0.0
            if {"B365H", "B365A"}.issubset(df.columns):
                bh = hl["B365H"].dropna()
                ba = av["B365A"].dropna()
                if len(bh) >= 3 and len(ba) >= 3:
                    f_riv_l = (1.0 / bh).mean()
                    f_riv_v = (1.0 / ba).mean()

            idr = ((sot_esp_l - sot_esp_v) * 0.45) + ((xg_l - xg_v) * 1.80) + ((f_riv_l - f_riv_v) * 2.50)

            rem_l = (hl["HS"] + hl["AS"]).mean()
            cor_l = (hl["HC"] + hl["AC"]).mean()
            banda_l = (cor_l / max(10.0, rem_l)) * 10.0
            cor_real = row["HC"] + row["AC"]

            if idr >= 1.80 and banda_l < 4.4:
                n_fav_cent += 1
                if cor_real < 11.5: u115 += 1
                if cor_real < 12.5: u125 += 1
                if cor_real < 13.5: u135 += 1
                if cor_real > 7.5: o75 += 1

    res = (
        f"🔬 TEST FAVORITO CENTRAL (IDR>=1.80 + Banda<4.4)\n"
        f"Partidos detectados: {n_fav_cent} de {tot_eval}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"• OVER 7.5 Corners: {(o75/max(1,n_fav_cent))*100:.1f}%\n"
        f"• UNDER 11.5 Corners: {(u115/max(1,n_fav_cent))*100:.1f}%\n"
        f"• UNDER 12.5 Corners: {(u125/max(1,n_fav_cent))*100:.1f}%\n"
        f"• UNDER 13.5 Corners: {(u135/max(1,n_fav_cent))*100:.1f}%"
    )
    print(res)
    enviar_tg(res)

if __name__ == "__main__":
    main()
