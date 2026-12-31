import os
import urllib.request
import urllib.parse
import pandas as pd

URLS = [
    ("Premier24", "https://football-data.co.uk"),
    ("Champ24", "https://football-data.co.uk"),
    ("LaLiga24", "https://football-data.co.uk"),
    ("SerieA24", "https://football-data.co.uk"),
    ("Bundes24", "https://football-data.co.uk"),
    ("Ligue124", "https://football-data.co.uk"),
    ("Premier25", "https://football-data.co.uk"),
    ("Champ25", "https://football-data.co.uk"),
    ("LaLiga25", "https://football-data.co.uk"),
    ("SerieA25", "https://football-data.co.uk"),
]

def enviar_tg(texto):
    tk = os.environ.get("TELEGRAM_TOKEN", "").strip()
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tk or not cid:
        return
    try:
        p = chr(46)
        q = urllib.parse.quote(texto)
        u = f"https://api{p}telegram{p}org/bot{tk}/sendMessage?chat_id={cid}&text={q}"
        urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=10)
    except Exception:
        pass

def main():
    ss_n, ss_1x, ss_1 = 0, 0, 0
    idr_n, idr_1x, idr_1 = 0, 0, 0
    cb_n, cb_o75, cb_u105 = 0, 0, 0
    ca_n, ca_o75 = 0, 0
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

            net_l = hl["HST"].mean() - hl["AST"].mean()
            net_v = av["AST"].mean() - av["HST"].mean()
            resta_sot = net_l - net_v
            ok_1x = 1 if row["FTR"] in ["H", "D"] else 0
            ok_1 = 1 if row["FTR"] == "H" else 0

            if resta_sot >= 2.0:
                ss_n += 1
                ss_1x += ok_1x
                ss_1 += ok_1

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
            if idr >= 1.80:
                idr_n += 1
                idr_1x += ok_1x
                idr_1 += ok_1

            rem_tot = (hl["HS"] + hl["AS"]).mean() * 0.5 + (av["HS"] + av["AS"]).mean() * 0.5
            cor_tot = (hl["HC"] + hl["AC"]).mean() * 0.5 + (av["HC"] + av["AC"]).mean() * 0.5
            tasa_banda = (cor_tot / max(10.0, rem_tot)) * 10.0
            cor_real = row["HC"] + row["AC"]
            if cor_tot >= 9.5:
                if tasa_banda < 4.4:
                    cb_n += 1
                    if cor_real > 7.5: cb_o75 += 1
                    if cor_real < 10.5: cb_u105 += 1
                else:
                    ca_n += 1
                    if cor_real > 7.5: ca_o75 += 1

    res = (
        f"🔬 BACKTESTING REAL LEVIATAN ({tot_eval} partidos)\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"1️⃣ RESTA SOT SIMPLE >= +2.0 ({ss_n}j):\n"
        f"   • 1X (No pierde): {(ss_1x/max(1,ss_n))*100:.1f}%\n"
        f"   • Gana Local (1): {(ss_1/max(1,ss_n))*100:.1f}%\n"
        f"2️⃣ IDR CORREGIDO >= +1.80 ({idr_n}j):\n"
        f"   • 1X (No pierde): {(idr_1x/max(1,idr_n))*100:.1f}%\n"
        f"   • Gana Local (1): {(idr_1/max(1,idr_n))*100:.1f}%\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"3️⃣ CORNERS CON PROY >= 9.5:\n"
        f"   • Banda Alta (>=4.4, {ca_n}j): O7.5 = {(ca_o75/max(1,ca_n))*100:.1f}%\n"
        f"   • Banda Baja (<4.4, {cb_n}j): O7.5 = {(cb_o75/max(1,cb_n))*100:.1f}% | U10.5 = {(cb_u105/max(1,cb_n))*100:.1f}%"
    )
    print(res)
    enviar_tg(res)

if __name__ == "__main__":
    main()
