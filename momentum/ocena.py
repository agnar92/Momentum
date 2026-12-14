"""Ocena fundamentalna spółki: Quality, Growth i Valuation; percentyle względem całego uniwersum.
Momentum jest liczone osobno jako pomocnicze potwierdzenie. Funkcje czyste, bez sieci."""
import datetime as dt
import math
from . import fundamenty as F
from . import wiarygodnosc as W
from . import business_quality as BQ

SEKTORY_WYKL = {"Financial", "Basic Materials", "Energy", "Utilities", "Real Estate"}   # trudne do przewidzenia — poza listą (spolki.wybierz)
DCF = dict(r=0.10, tg=0.03, lata=5, wygaszanie=5)


def _f(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _r(x, n=4):
    return None if x is None else round(x, n)


def ebit_zastepczy(op, przed, odsetki, przychody, finans, ile=6):
    """EBIT, gdy spółka nie raportuje linii „zysk operacyjny” (użytkownik, grudzień 2026: „sami z SEC + AI”): banki i ubezpieczyciele
    (sektor Financial) — zysk przed opodatkowaniem (u nich odsetki to koszt działalności); pozostałe — zysk przed opodatkowaniem + koszty odsetek.
    Słowniki {data: wartość}. Gdy w ostatnich `ile` okresach z przychodami brakuje EBIT, a zastępczy jest dla wszystkich tych okresów,
    cała seria przechodzi na zastępczą (jedno źródło = porównywalny wzrost). Zwraca (seria, źródło) — źródło None = bez zmian."""
    daty = sorted(e for e in przychody if przychody.get(e) is not None)[-ile:]
    if not daty or all((op or {}).get(e) is not None for e in daty):
        return op or {}, None
    def zast(e):
        p_ = (przed or {}).get(e)
        if p_ is None:
            return None
        return p_ if finans else p_ + abs((odsetki or {}).get(e) or 0.0)
    if any(zast(e) is None for e in daty):
        return op or {}, None
    nowa = {e: zast(e) for e in przed if zast(e) is not None}
    return nowa, "przed_pod" if finans else "przed_pod_odsetki"


def metryki(ex, fv, dzis=None, splity=()):
    """ex = fundamenty.wyciag(...) (może być {}), fv = wiersz Finviz -> (wskaźniki, historia do wykresów)."""
    if ex.get("rev"):   # nieaktualne raporty SEC (ostatnie przychody > 550 dni temu, np. TM / HMC przestały składać XBRL) -> jak brak danych SEC
        ost = max(r[1] for rows in ex["rev"].values() for r in rows)
        if (dzis or dt.date.today()) - F.D(ost) > dt.timedelta(days=550):
            ex = {}
    p = _f(fv.get("price"))
    pe = _f(fv.get("PE"))
    mc = _f(fv.get("marketCap"))
    m = dict(price=p, mcap=mc * 1e6 if mc else None, pe=pe, fpe=_f(fv.get("forwardPE")), ps=_f(fv.get("PS")), pb=_f(fv.get("PB")),
             pc=_f(fv.get("PC")), pfcf=_f(fv.get("PFCF")), div=_pct(fv.get("dividendYield")), eps_next5=_pct(fv.get("estLTGrowth")),
             eps_ny=_pct(fv.get("epsYoY1")), gm=_pct(fv.get("grossMargin")), om=_pct(fv.get("operMargin")), nm=_pct(fv.get("netMargin")),
             roe=_pct(fv.get("roe")), roa=_pct(fv.get("roa")), roic=_pct(fv.get("roi")), cr=_f(fv.get("curRatio")), qr=_f(fv.get("quickRatio")),
             de=_f(fv.get("debtEq")), eps=p / pe if p and pe and pe > 0 else None, fpe_data=fv.get("fpe_data"))
    m["peg"] = pe / (100 * m["eps_next5"]) if pe and pe > 0 and m["eps_next5"] and m["eps_next5"] > 0 else None
    hist = dict(q=[], y=[])
    q = {k: F.polacz(ex[k], F.kwartalne, k == "rev" and not ex.get("rev_bank")) for k in ("rev", "ni", "op", "da", "ocf", "capex", "sbc", "skup", "emisja", "dyw", "nonop", "odsetki", "przed_pod", "podatek")
         if ex.get(k)}
    finans = fv.get("sector") == "Financial"
    if ex.get("rev_bank"):
        m["przych_zr"] = "bank" if ex["rev_bank"] == "ifrs" else "bank_usa"
    # EBIT do historii (hist.y[5] / hist.q[6]): bez linii „zysk operacyjny” — z zysku przed opodatkowaniem (ebit_zastepczy); op_ttm i reszta wskaźników bez zmian
    q_ebit, q_zr = ebit_zastepczy(q.get("op"), q.get("przed_pod"), q.get("odsetki"), q.get("rev", {}), finans, ile=24)
    rt = F.ttm(q["rev"]) if "rev" in q else []
    nt = F.ttm(q["ni"]) if "ni" in q else []
    # emitenci zagraniczni (20-F) raportują tylko rocznie: punkty roczne zamiast TTM, jeśli są świeże (<= 15 mies.)
    ra = list(F.polacz(ex["rev"], F.roczne, not ex.get("rev_bank")).items()) if ex.get("rev") else []
    if (not rt or (ra and F.D(ra[-1][0]) > F.D(rt[-1][0]) + dt.timedelta(days=200))) and len(ra) >= 2:
        rt = ra
        na = list(F.polacz(ex["ni"], F.roczne).items()) if ex.get("ni") else []
        nt = na if len(na) >= 2 else nt
    ot = F.ttm(q["op"]) if "op" in q else []
    # capex brakujący w okresie, w którym spółka go raportuje (RL, URI: brak tagu rocznego / IV kw. — audyt, grudzień 2026) -> FCF nieznany, nie FCF = OCF
    cq = q.get("capex") or {}
    fq = {e: q["ocf"][e] - cq.get(e, 0.0) for e in q.get("ocf", {}) if e in cq or not cq or e < min(cq)}
    ft = F.ttm(fq) if fq else []
    if rt and ra and rt[-1][0] == ra[-1][0] and rt is ra:     # tryb roczny (MSSF / 20-F): zysk operacyjny i FCF też z lat obrotowych
        e = ra[-1][0]
        oa = F.polacz(ex["op"], F.roczne) if ex.get("op") else {}
        if oa.get(e) is not None and (not ot or ot[-1][0] < e):
            ot = list(oa.items())
        ca, xa = (F.polacz(ex[k], F.roczne) if ex.get(k) else {} for k in ("ocf", "capex"))
        if ca.get(e) is not None and (not ft or ft[-1][0] < e):
            ft = [(d, v - xa.get(d, 0.0)) for d, v in ca.items() if d in xa or not xa or d < min(xa)]
    if rt:
        e, r0 = rt[-1]
        m["rev_ttm"] = r0
        for lat, k in ((1, "rev_1y"), (3, "rev_3y"), (5, "rev_5y")):
            a = F.wartosc_lata_temu(rt, e, lat)
            m[k] = r0 / a - 1 if a and a > 0 else None
        m["rev_cagr3"] = F.cagr(F.wartosc_lata_temu(rt, e, 3), r0, 3)
        m["rev_cagr5"] = F.cagr(F.wartosc_lata_temu(rt, e, 5), r0, 5)
        lq = list(q["rev"].items())
        if len(lq) >= 5:
            ea, va = lq[-1]
            ya = [v for ee, v in lq if abs((F.D(ea) - F.D(ee)).days - 365) <= 45]
            m["rev_q_yoy"] = va / ya[-1] - 1 if ya and ya[-1] > 0 else None
            qy = []                                          # Lynch: wzrost sprzedaży r/r w ostatnich 3 kwartałach (hamowanie 2 kwartały z rzędu)
            for ea_, va_ in lq[-3:]:
                y_ = [v for ee, v in lq if abs((F.D(ea_) - F.D(ee)).days - 365) <= 45]
                qy.append(va_ / y_[-1] - 1 if y_ and y_[-1] > 0 else None)
            m["rev_q_yoy3"] = [_r(x) for x in qy]
        lata = []
        for k in range(5):
            a, b = F.wartosc_lata_temu(rt, e, k + 1), F.wartosc_lata_temu(rt, e, k) if k else r0
            if a and b and a > 0:
                lata.append(b / a - 1)
        m["rev_lata_10"] = sum(x > 0.10 for x in lata) if len(lata) == 5 else None
        m["rev_lata"] = [_r(x) for x in lata]
        if len(lata) == 5:      # etap 87: tempo przychodów — nachylenie 5 rocznych wzrostów (od najstarszego), > 0 = przyspiesza
            g_ = lata[::-1]
            xs = range(5)
            mx, my = 2.0, sum(g_) / 5
            m["przysp"] = sum((x - mx) * (y - my) for x, y in zip(xs, g_)) / sum((x - mx) ** 2 for x in xs)
    if nt:
        e, n0 = nt[-1]
        m["ni_ttm"] = n0
        for lat, k in ((1, "ni_1y"), (3, "ni_3y"), (5, "ni_5y")):
            a = F.wartosc_lata_temu(nt, e, lat)
            m[k] = n0 / a - 1 if a and a > 0 and n0 > 0 else None
    # reguła użytkownika: fundamenty słabną 2 lata z rzędu (przychody lub zysk TTM r/r < 0 teraz i rok wcześniej) — etap 77: −4 pp w 5 lat
    def _rr(seria, lat):
        if not seria:
            return None
        e, v = seria[-1]
        a = F.wartosc_lata_temu(seria, e, lat) if lat else v
        b = F.wartosc_lata_temu(seria, e, lat + 1)
        return a / b - 1 if a is not None and b and b > 0 else None
    spadki = []
    for nazwa, s in (("przychody", rt), ("zysk netto", nt)):
        r0, r1 = _rr(s, 0), _rr(s, 1)
        if r0 is not None and r1 is not None and r0 < 0 and r1 < 0:
            spadki.append(nazwa)
    m["spadek_2l"] = spadki or None
    # etap 76: lata ze wzrostem zysku netto (z 5) — zysk TTM wyższy niż rok wcześniej
    if nt:
        e, n0 = nt[-1]
        zl = [F.wartosc_lata_temu(nt, e, k) if k else n0 for k in range(6)]
        if all(x is not None for x in zl):
            m["zysk_lata"] = sum(zl[k] > zl[k + 1] for k in range(5))
    if ft:
        m["fcf_ttm"] = ft[-1][1]
        m["fcf_margin"] = ft[-1][1] / m["rev_ttm"] if m.get("rev_ttm") else None
    # wynagrodzenia w akcjach (SBC) — koszt dla akcjonariuszy pominięty w FCF; do ostrożnego DCF (FCF − SBC)
    st = F.ttm(q["sbc"]) if "sbc" in q else []
    if st and m.get("rev_ttm") and rt and abs((F.D(st[-1][0]) - F.D(rt[-1][0])).days) <= 100:
        m["sbc_ttm"] = st[-1][1]
    elif ex.get("sbc") and m.get("rev_ttm") and rt:
        sa = F.polacz(ex["sbc"], F.roczne)
        if sa and abs((F.D(list(sa)[-1]) - F.D(rt[-1][0])).days) <= 200:
            m["sbc_ttm"] = list(sa.values())[-1]
    m["sbc_przych"] = m["sbc_ttm"] / m["rev_ttm"] if m.get("sbc_ttm") is not None and m.get("rev_ttm") else None
    # etap 79: capex / przychody (12 mies.; mniej = lżejszy kapitałowo model) — zapas: ostatni rok obrotowy
    ct = F.ttm(q["capex"]) if "capex" in q else []
    if ct and m.get("rev_ttm") and abs((F.D(ct[-1][0]) - F.D(rt[-1][0])).days) <= 100:
        m["capex_przych"] = ct[-1][1] / m["rev_ttm"]
    elif ex.get("capex") and m.get("rev_ttm"):
        ca_ = F.polacz(ex["capex"], F.roczne)
        if ca_ and rt and abs((F.D(list(ca_)[-1]) - F.D(rt[-1][0])).days) <= 200:
            m["capex_przych"] = list(ca_.values())[-1] / m["rev_ttm"]
    # bilans: ostatni znany i sprzed 5 lat
    ch = {k: F.polacz(ex[k], F.chwilowe) for k in ("cash", "sti", "eq", "assets", "lc", "aobr", "nal", "zapasy", "zob", "pasywa", "skarb", "dlug_dl", "emerytury", "emer_zob", "goodwill") if ex.get(k)}
    if ch.get("eq"):
        e = list(ch["eq"])[-1]
        m["cash"] = (ch.get("cash", {}).get(e) or 0) + (ch.get("sti", {}).get(e) or 0)
        m["debt"] = F.dlug(ex.get("debt", {}), e)
        # leasing operacyjny (zobowiązanie) — do długu w DCF
        ls = {k: F.polacz(ex[k], F.chwilowe) for k in ("lease", "lease_nc", "lease_c") if ex.get(k)}

        def bliskie(k):
            return next((v for dd_, v in sorted(ls.get(k, {}).items(), reverse=True) if abs((F.D(dd_) - F.D(e)).days) <= 100), None)
        lt = bliskie("lease")
        if lt is None and bliskie("lease_nc") is not None:
            lt = bliskie("lease_nc") + (bliskie("lease_c") or 0)
        m["leasing"] = lt
        if not m["cash"]:
            m["cash"] = None
        m["equity"] = ch["eq"][e]
        e3 = F.wartosc_lata_temu(list(ch["eq"].items()), e, 3)       # etap 79: szybki wzrost kapitału (emisje, przejęcia) = gorzej
        m["kapital_3l"] = (m["equity"] / e3) ** (1 / 3) - 1 if e3 and e3 > 0 and m["equity"] > 0 else None
        m["net_cash"] = m["cash"] - m["debt"] if m["cash"] is not None else None
        if m["debt"] and m["debt"] > 0:
            m["dlug_krotki"] = F.dlug_krotki(ex.get("debt", {}), e) / m["debt"]     # Lynch: udział długu wymagalnego szybko
        a, lc = ch.get("assets", {}).get(e), ch.get("lc", {}).get(e)
        m["aktywa"] = a
        if ot and a and lc is not None and a - lc > 0:
            m["roce"] = ot[-1][1] / (a - lc)
        if nt and m["equity"] and m["equity"] > 0:
            m["roe_sec"] = nt[-1][1] / m["equity"]
            # ROE sprzed 3 lat; młodsza spółka: z najstarszego punktu (min. 1 rok wstecz), dla którego są zysk i kapitał
            eqs = list(ch["eq"].items())
            for lat in (3, 2.5, 2, 1.5, 1):
                eqw, nw = F.wartosc_lata_temu(eqs, e, lat), F.wartosc_lata_temu(nt, nt[-1][0], lat)
                if eqw and eqw > 0 and nw is not None:
                    m["roe_wcz"], m["roe_wcz_lat"] = nw / eqw, lat
                    break
    # zapas z Finviz (spółki bez raportów us-gaap, np. emitenci zagraniczni 20-F)
    s5, e5 = _pct(fv.get("sales5Years")), _pct(fv.get("eps5Years"))
    if m.get("rev_cagr5") is None and s5 is not None:
        m["rev_cagr5"] = s5
        m["rev_5y"] = (1 + s5) ** 5 - 1 if s5 > -1 else None
        m["zrodlo_wzrostu"] = "Finviz"
    if m.get("ni_5y") is None and e5 is not None and e5 > -1:
        m["ni_5y"] = (1 + e5) ** 5 - 1
    if m.get("ni_1y") is None:
        m["ni_1y"] = _pct(fv.get("epsYoY"))
    if m.get("fcf_ttm") is None and m.get("mcap") and m.get("pfcf"):
        m["fcf_ttm"] = m["mcap"] / m["pfcf"]
    if m.get("mcap") and m.get("pc"):                       # gotówka + inwestycje krótkoterminowe wg Finviz; gdy SEC ma niepełne tagi (np. zmiana nazwy)
        c_fv = m["mcap"] / m["pc"]
        if m.get("cash") is None or c_fv > 1.2 * m["cash"]:
            m["cash"] = c_fv
            if m.get("debt") is not None:
                m["net_cash"] = m["cash"] - m["debt"]
    if m.get("mcap") and m.get("pb") and m.get("pb") > 0 and m.get("de") is not None:   # dług wg Finviz, gdy SEC go nie ma / zaniża (np. Ford: dług w spółce finansowej)
        d_fv = m["de"] * m["mcap"] / m["pb"]
        if m.get("debt") is None or m["debt"] < 0.5 * d_fv:
            m["debt"] = d_fv
            if m.get("cash") is not None:
                m["net_cash"] = m["cash"] - m["debt"]
    if m.get("net_cash") is None and m.get("cash") is not None and m.get("debt") is not None:
        m["net_cash"] = m["cash"] - m["debt"] if m["cash"] is not None else None
    if m.get("rev_ttm") is None and m.get("mcap") and m.get("ps"):
        m["rev_ttm"] = m["mcap"] / m["ps"]
    if m.get("fcf_margin") is None and m.get("fcf_ttm") and m.get("rev_ttm"):
        m["fcf_margin"] = m["fcf_ttm"] / m["rev_ttm"]
    sh = F.chwilowe(ex.get("shares", [])) if ex.get("shares") else {}
    m["akcje_3l"] = zmiana_akcji(sh, splity)
    if m["akcje_3l"] is None and ex.get("sh_dil"):    # spółki bez dei (kilka klas akcji): średnia rozwodniona liczba akcji, kwartały / lata
        dil = {}
        for s_, e_, v_, f_ in sorted(ex["sh_dil"], key=lambda r: r[3]):
            if (80 <= (F.D(e_) - F.D(s_)).days <= 100 or 350 <= (F.D(e_) - F.D(s_)).days <= 380) and e_ not in dil:
                dil[e_] = v_
        m["akcje_3l"] = zmiana_akcji(dict(sorted(dil.items())), splity)
    s_fv = m["mcap"] / p if m.get("mcap") and p else None
    # liczba akcji do DCF = kapitalizacja ÷ cena (spójna z ceną: wartość na akcję porównujemy z kursem; dei bywa jedną klasą akcji, ADR ma inny przelicznik —
    # np. BABA, QSR, UPS); zapas: dei z SEC
    m["shares"] = s_fv if s_fv else (list(sh.values())[-1] if sh else None)
    # wskaźniki przepływów (filmy autora HelloStocks: 4 filtry przepływów pieniężnych) — 12 mies. zgodne z przychodami, zapas: ostatni rok obrotowy
    def ost12(k):
        tt = F.ttm(q[k]) if k in q else []
        if tt and rt and abs((F.D(tt[-1][0]) - F.D(rt[-1][0])).days) <= 100:
            return tt[-1][1]
        if ex.get(k) and rt:
            ya = F.polacz(ex[k], F.roczne)
            if ya and abs((F.D(list(ya)[-1]) - F.D(rt[-1][0])).days) <= 200:
                return list(ya.values())[-1]
        return None
    ocf, cpx, skup, emis = ost12("ocf"), ost12("capex"), ost12("skup"), ost12("emisja")
    m["ocf_ttm"] = ocf
    if ocf is not None and m.get("debt") is not None:
        m["ocf_dlug"] = ocf / m["debt"] if m["debt"] > 0 else (9.99 if ocf > 0 else None)      # brak długu = spełnione
    m["capex_ocf"] = cpx / ocf if cpx is not None and ocf and ocf > 0 else None
    if m.get("mcap") and (skup is not None or emis is not None) and ex.get("skup"):
        m["skup_netto_mc"] = ((skup or 0) - (emis or 0)) / m["mcap"]
    m["fcf_aktywa"] = m["fcf_ttm"] / m["aktywa"] if m.get("fcf_ttm") is not None and m.get("aktywa") else None
    # ROIC (jak w badaniu, etap 87): zysk operacyjny 12 mies. × 0,79 (po podatku) ÷ (kapitał + dług − gotówka); zapas: Finviz (ROI)
    if ot and m.get("equity") is not None:
        ic = m["equity"] + (m.get("debt") or 0) - (m.get("cash") or 0)
        if ic > 0:
            m["roic_fv"], m["roic"] = m.get("roic"), ot[-1][1] * 0.79 / ic
    # stabilność zysku (etap 87: wysoki ROIC = zysk w każdym roku i mniejsze wahania): lata z dodatnim zyskiem z 5 i zmienność zysku
    if nt:
        e_, n0_ = nt[-1]
        zl5 = [F.wartosc_lata_temu(nt, e_, k) if k else n0_ for k in range(5)]
        if all(x is not None for x in zl5):
            m["zysk_dodatni_lata"] = sum(x > 0 for x in zl5)
            sr_ = sum(zl5) / 5
            m["zmiennosc_zysku"] = (sum((x - sr_) ** 2 for x in zl5) / 5) ** 0.5 / abs(sr_) if sr_ else None
    # zysk znormalizowany (jak „partially normalized EPS”): zysk operacyjny − odsetki, po podatku (efektywna stopa 10–30 %, zapas 21 %);
    # pomija zyski / straty z inwestycji, sprzedaży aktywów i inne pozycje nieoperacyjne, które zawyżają lub zaniżają zysk z raportu (GAAP)
    op12, ods12, pp12, pod12, no12 = ost12("op"), ost12("odsetki"), ost12("przed_pod"), ost12("podatek"), ost12("nonop")
    if pp12 is not None and m.get("rev_ttm"):
        m["marza_przed"] = pp12 / m["rev_ttm"]                      # Lynch: marża przed opodatkowaniem (na tle branży — `buduj`)
    if op12 is not None and m.get("ni_ttm") is not None:
        st_ = pod12 / pp12 if pod12 is not None and pp12 and pp12 > 0 else 0.21
        # stopa < 10 % to zwykle jednorazowa korzyść podatkowa (np. ALNY: rozwiązanie odpisu na aktywa podatkowe, −1,9 mld) — wtedy ostrożnie 21 %
        st_ = 0.21 if st_ < 0.10 else min(0.30, st_)
        ni_n = (op12 - (ods12 or 0)) * (1 - st_)
        m["ni_norm"], m["stopa_pod"], m["op_ttm"], m["odsetki_ttm"] = ni_n, st_, op12, ods12
        m["roznica_norm"] = m["ni_ttm"] - ni_n                       # o ile zysk z raportu różni się od znormalizowanego
        if no12 is not None:
            m["nonop_ttm"] = no12
        if m.get("eps") and m["ni_ttm"] > 0 and ni_n > 0:
            m["eps_norm"] = m["eps"] * ni_n / m["ni_ttm"]            # ta sama liczba akcji co w EPS z Finviz
            if m.get("price"):
                m["pe_norm"] = m["price"] / m["eps_norm"]
                if m.get("eps_next5") and m["eps_next5"] > 0:
                    m["peg_norm"] = m["pe_norm"] / (100 * m["eps_next5"])
        # PEG z zysku znormalizowanego, gdy zysk z raportu różni się o > 15 % (np. AMZN: zysk z wyceny udziałów) — etykieta, 7/7 i ocena wyceny
        # nie pokazują wtedy fałszywie taniej spółki; PEG z zysku z raportu zostaje jako peg_gaap
        if m.get("eps") and m["eps"] > 0 and m.get("peg") is not None:
            if m.get("eps_norm") and abs(m["eps"] / m["eps_norm"] - 1) > 0.15 and m.get("peg_norm"):
                m["peg_gaap"], m["peg"], m["peg_norm_uzyte"] = m["peg"], m["peg_norm"], True
            elif ni_n <= 0:
                m["peg_gaap"], m["peg"], m["peg_norm_uzyte"] = m["peg"], None, True
    # „Duży zwycięzca (10+ lat)” (użytkownik: duże spółki o dobrych fundamentach rosnące od 10+ lat, np. MSFT, META — PEG 1–2 to cena godziwa)
    yrev = F.polacz(ex["rev"], F.roczne, not ex.get("rev_bank")) if ex.get("rev") else {}
    yv = list(yrev.values())[-11:]
    if len(yv) == 11 and all(v and v > 0 for v in yv):
        m["przych_lata_wzrostu_10"] = sum(yv[k + 1] > yv[k] for k in range(10))
        m["przych_10l"] = yv[-1] / yv[0]
    # dywidenda: wypłacana w każdym z 5 ostatnich lat obrotowych i bez cięcia o > 20 % (sumy wypłat; skup akcji zmniejsza sumę przy rosnącej dywidendzie na akcję)
    if ex.get("dyw"):
        dv = list(F.polacz(ex["dyw"], F.roczne).items())
        if dv and rt and abs((F.D(dv[-1][0]) - F.D(rt[-1][0])).days) <= 400:
            d5 = [abs(v) for _, v in dv[-5:]]
            m["dywidenda_lata"] = sum(v > 0 for v in d5) if len(d5) == 5 else None
            # lata z dywidendą specjalną (> 1,5 × mediana, np. Costco) pomijamy przy sprawdzaniu cięć
            med_ = sorted(d5)[2] if len(d5) == 5 else None
            reg = [v for v in d5 if med_ and v <= 1.5 * med_]
            m["dywidenda_stabilna"] = bool(len(d5) == 5 and all(v > 0 for v in d5) and all(reg[k + 1] >= 0.8 * reg[k] for k in range(len(reg) - 1)))
            d6 = [abs(v) for _, v in dv[-6:]]                 # etap 93 (Lynch): dywidenda rośnie 5 lat z rzędu — u wolno rosnących +11 pp w 3 lata
            m["dyw_rosnie_5"] = bool(len(d6) == 6 and d6[0] > 0 and all(d6[k + 1] > d6[k] for k in range(5))) if len(d6) == 6 else None
    m["dividend_years"] = m.get("dywidenda_lata")
    # rampa capex (etap 86): capex ≥ 2 × capex sprzed 2 lat i ≥ 5 % przychodów; „bogata” = przepływy operacyjne sprzed 2 lat ≥ 3 × ówczesny capex
    ya = {k: F.polacz(ex[k], F.roczne) for k in ("ocf", "capex") if ex.get(k)}
    if ya.get("capex") and ya.get("ocf") and m.get("rev_ttm"):
        ce = list(ya["capex"].items())
        e0, c0 = ce[-1]
        c2 = next((v for d_, v in ce if abs((F.D(d_) - (F.D(e0) - dt.timedelta(days=730))).days) <= 60), None)
        o2 = next((v for d_, v in ya["ocf"].items() if abs((F.D(d_) - (F.D(e0) - dt.timedelta(days=730))).days) <= 60), None)
        if c2 and c2 > 0 and c0 >= 2 * c2 and c0 >= 0.05 * m["rev_ttm"]:
            m["rampa_capex"] = dict(x=c0 / c2, przych=c0 / m["rev_ttm"], bogata=bool(o2 is not None and o2 >= 3 * c2), ocf_przed=o2 / c2 if o2 is not None else None)
    # historia do wykresów: ostatnie 40 kwartałów i lata obrotowe
    ends = sorted(set(q.get("rev", {})) | set(q.get("ni", {})))[-40:]
    for e in ends:
        hist["q"].append([e, _r(q.get("rev", {}).get(e), 0), _r(q.get("ni", {}).get(e), 0), _r(fq.get(e), 0),
                          _r((ch.get("cash", {}).get(e) or 0) + (ch.get("sti", {}).get(e) or 0) if ch.get("cash", {}).get(e) is not None else None, 0),
                          _r(F.dlug(ex.get("debt", {}), e) if ch.get("eq", {}).get(e) is not None else None, 0),
                          _r(q_ebit.get(e), 0)])          # [6] zysk operacyjny (EBIT) — sygnał sprzedaży i skaner z 4 kwartałów
    # Lynch: zapasy r/r względem sprzedaży r/r; dług rosnący kwartał po kwartale
    if ch.get("zapasy") and m.get("rev_ttm"):
        zs = list(ch["zapasy"].items())
        e_, z0 = zs[-1]
        z1 = next((v for d_, v in reversed(zs) if abs((F.D(e_) - F.D(d_)).days - 365) <= 45), None)
        m["zapasy_przych"] = z0 / m["rev_ttm"]
        if z1 and z1 > 0:
            m["zapasy_1y"] = z0 / z1 - 1
    dq = [x[5] for x in hist["q"] if x[5] is not None]
    if len(dq) >= 2:
        n_ = 0
        for a_, b_ in zip(dq[::-1][1:], dq[::-1]):
            if b_ > a_ * 1.001:
                n_ += 1
            else:
                break
        m["dlug_rosnie_kw"] = n_
    yr = {k: F.polacz(ex[k], F.roczne, k == "rev" and not ex.get("rev_bank")) for k in ("rev", "ni", "ocf", "capex", "sbc", "op", "da", "skup", "dyw", "gp", "sga", "sm", "ga", "koszt", "odsetki", "przejecia", "przed_pod", "podatek") if ex.get(k)}

    shd = F.roczne(ex["sh_dil"]) if not sh and ex.get("sh_dil") else {}
    # zapas także wtedy, gdy dei ma tylko stare odczyty (V, MA: kilka klas akcji, jedna wartość dei z 2010 r.) — bez tego brak historii liczby akcji
    shd_zapas = shd or (F.roczne(ex["sh_dil"]) if ex.get("sh_dil") else {})
    # lata i kwartały decydują osobno: każda seria ma jedno źródło (wzrost z 4 kwartałów i regularność z lat są porównywalne wewnątrz siebie)
    y_ebit, y_zr = ebit_zastepczy(yr.get("op"), yr.get("przed_pod"), yr.get("odsetki"), yr.get("rev", {}), finans)
    if y_zr or q_zr:
        m["ebit_zr"] = y_zr or q_zr

    # kilka klas akcji (RRR: dei = sama klasa A 59–70 mln, rozwodniona z rachunku = klasy A + B 103–117 mln; audyt, grudzień 2026): gdy dei
    # systematycznie różni się od średniej rozwodnionej > 1,5×, wszystkie lata i ostatnie 12 mies. biorą średnią rozwodnioną — jedno źródło,
    # inaczej wzrost na akcję porównywałby klasę A dziś z klasami A + B sprzed 5 lat
    ilorazy_kl = sorted(v / shd_zapas[min(shd_zapas, key=lambda x: abs((F.D(x) - F.D(d)).days))] for d, v in (sh or {}).items()
                        if shd_zapas and min(abs((F.D(x) - F.D(d)).days) for x in shd_zapas) <= 120)
    sh_y = {} if ilorazy_kl and not 1 / 1.5 <= ilorazy_kl[len(ilorazy_kl) // 2] <= 1.5 else sh
    if not sh_y and sh:
        m["akcje_zr"] = "rozwodnione"

    def akcje_na(e):
        """Liczba akcji na koniec roku obrotowego, w dzisiejszych akcjach (po splitach)."""
        z = [(d, v) for d, v in sh_y.items() if abs((F.D(d) - F.D(e)).days) <= 120] if sh_y else []
        if not z and shd_zapas:
            z = [(d, v) for d, v in shd_zapas.items() if abs((F.D(d) - F.D(e)).days) <= 45]
        if not z:
            return None
        d0, v0 = min(z, key=lambda x: abs((F.D(x[0]) - F.D(e)).days))
        for d, ratio in splity or ():
            if F.D(d) > F.D(d0) and ratio > 0:
                v0 *= ratio
        return v0

    def akcje_rozwodnione(e):
        """Średnia rozwodniona liczba akcji za rok obrotowy; zapas: liczba akcji na koniec roku."""
        z = [(d, v) for d, v in shd.items() if abs((F.D(d) - F.D(e)).days) <= 120] if shd else []
        if not z:
            return akcje_na(e)
        d0, v0 = min(z, key=lambda x: abs((F.D(x[0]) - F.D(e)).days))
        for d, ratio in splity or ():
            if F.D(d) > F.D(d0) and ratio > 0:
                v0 *= ratio
        return v0
    # Lata obrotowe: przychody, zysk, FCF, SBC, zysk operacyjny, skup, dywidendy,
    # akcje, rozwodnione akcje, wydatki na przejęcia i marża brutto (indeksy 0–11).
    cx_q = F.polacz(ex["capex"], F.kwartalne) if ex.get("capex") else {}

    def capex_roku(e):
        """Capex roku obrotowego; brak tagu rocznego -> suma 4 kwartałów kończących się w jego końcu; spółka bez capex w ogóle -> 0; inaczej None."""
        ya = yr.get("capex") or {}
        if e in ya:
            return ya[e]
        if not ya and not cx_q:
            return 0.0
        z = [d for d in cx_q if -20 <= (F.D(e) - F.D(d)).days <= 300]
        if len(z) == 4 and 330 <= (F.D(max(z)) - F.D(min(z))).days + 91 <= 400:
            return sum(cx_q[d] for d in z)
        return 0.0 if ya and F.D(e) < F.D(min(ya)) else None
    for e in list(yr.get("rev", {}))[-12:]:
        ocf, cx = yr.get("ocf", {}).get(e), capex_roku(e)
        sk, dv = yr.get("skup", {}).get(e), yr.get("dyw", {}).get(e)
        hist["y"].append([e, _r(yr["rev"][e], 0), _r(yr.get("ni", {}).get(e), 0), _r(ocf - cx if ocf is not None and cx is not None else None, 0), _r(yr.get("sbc", {}).get(e), 0),
                          _r(y_ebit.get(e), 0), _r(abs(sk) if sk is not None else (0 if yr.get("skup") else None), 0),
                          _r(abs(dv) if dv is not None else (0 if yr.get("dyw") else None), 0), _r(akcje_na(e), 0), _r(akcje_rozwodnione(e), 0),
                          _r(abs(yr.get("przejecia", {}).get(e)) if yr.get("przejecia", {}).get(e) is not None else (0 if yr.get("przejecia") else None), 0),
                          _r(yr.get("gp", {}).get(e) / yr["rev"][e] if yr.get("gp", {}).get(e) is not None and yr.get("rev", {}).get(e) else None, 6)])
    # sprawozdania roczne (krok „Sprawozdania finansowe” — rozdział „Jak czytać raporty finansowe”)
    from . import metoda as MT
    cx_lata = {**(yr.get("capex") or {}), **{r[0]: c for r in hist["y"] if (yr.get("capex") or cx_q) and r[0] not in (yr.get("capex") or {})
                                             and (c := capex_roku(r[0])) is not None}}
    hist["fin"] = MT.wiersze_fin([r[0] for r in hist["y"]], {"ocf": yr.get("ocf") or {}, "capex": cx_lata,
                                                            **{k: ch.get(k) or {} for k in ("assets", "eq", "aobr", "lc", "nal", "cash", "zob")}})
    # splity spoza 5 lat notowań (np. NVDA 4:1 w 2021): skok liczby akcji ≈ całkowita wielokrotność rok do roku → przelicz wcześniejsze lata
    ak = [r[8] for r in hist["y"]]
    for k in range(len(ak) - 1, 0, -1):
        a0, a1 = ak[k - 1], ak[k]
        if a0 and a1 and a0 > 0:
            r_ = a1 / a0
            for mn in ((round(r_),) if r_ >= 1.8 else (1 / round(1 / r_),) if r_ <= 0.55 else ()):
                if abs(r_ - mn) <= 0.12 * mn:
                    for j in range(k):
                        if hist["y"][j][8]:
                            hist["y"][j][8] = _r(hist["y"][j][8] * mn, 0)
                    ak = [r[8] for r in hist["y"]]
    m.update(lynch_dane(yr, ch, hist["y"], m))

    # Model fundamentalny Quality + Growth: wszystkie wskaźniki historyczne liczymy z danych rocznych.
    def bliska_mapa(mapka, e, dni=120):
        if not mapka:
            return None
        z = [(d, v) for d, v in mapka.items() if abs((F.D(d) - F.D(e)).days) <= dni]
        return min(z, key=lambda x: abs((F.D(x[0]) - F.D(e)).days))[1] if z else None

    raw_eps, normalized_eps, sales_per_share = [], [], []
    fcf_margins, fcf_roics, op_margins, gross_profit_assets = [], [], [], []
    gross_margins, debt_asset_ratios = [], []
    for row in hist["y"]:
        e, revenue, net_income, fcf, _, operating = row[:6]
        diluted_shares = row[9] if len(row) > 9 and row[9] and row[9] > 0 else row[8]
        if diluted_shares and diluted_shares > 0:
            raw_eps.append((e, net_income / diluted_shares if net_income is not None else None))
            sales_per_share.append((e, revenue / diluted_shares if revenue is not None and revenue > 0 else None))
            interest = abs(yr.get("odsetki", {}).get(e) or 0.0)
            pretax = yr.get("przed_pod", {}).get(e)
            tax = yr.get("podatek", {}).get(e)
            tax_rate = tax / pretax if tax is not None and pretax and pretax > 0 else 0.21
            tax_rate = 0.21 if tax_rate < 0.10 else min(0.30, tax_rate)
            eps_adjusted = ((operating - interest) * (1 - tax_rate) / diluted_shares) if operating is not None else None
            normalized_eps.append((e, eps_adjusted))
        else:
            raw_eps.append((e, None))
            normalized_eps.append((e, None))

        gross_profit = yr.get("gp", {}).get(e)
        if revenue is not None and revenue > 0:
            if fcf is not None:
                fcf_margins.append((e, fcf / revenue))
            if operating is not None:
                op_margins.append((e, operating / revenue))
            if gross_profit is not None:
                gross_margins.append((e, gross_profit / revenue))

        equity_y = bliska_mapa(ch.get("eq"), e)
        previous_point = min([(d, v) for d, v in ch.get("eq", {}).items() if 300 <= (F.D(e) - F.D(d)).days <= 430], key=lambda x: abs((F.D(e) - F.D(x[0])).days - 365), default=None)
        previous_year = previous_point[1] if previous_point else None
        cash_y = bliska_mapa(ch.get("cash"), e) or 0.0
        short_investments = bliska_mapa(ch.get("sti"), e) or 0.0
        debt_y = F.dlug(ex.get("debt", {}), e) if ex.get("debt") else None
        assets_y = bliska_mapa(ch.get("assets"), e)
        if debt_y is not None and assets_y is not None and assets_y > 0:
            debt_asset_ratios.append((e, debt_y / assets_y))
        invested_y = equity_y + (debt_y or 0.0) - cash_y - short_investments if equity_y is not None else None
        invested_prev = None
        if previous_year is not None:
            previous_date = previous_point[0] if previous_point else None
            if previous_date:
                debt_prev = F.dlug(ex.get("debt", {}), previous_date) if ex.get("debt") else 0.0
                cash_prev = bliska_mapa(ch.get("cash"), previous_date) or 0.0
                sti_prev = bliska_mapa(ch.get("sti"), previous_date) or 0.0
                invested_prev = previous_year + debt_prev - cash_prev - sti_prev
        invested_capital = (invested_y + invested_prev) / 2 if invested_y is not None and invested_prev is not None and invested_y > 0 and invested_prev > 0 else invested_y
        if fcf is not None and invested_capital is not None and invested_capital > 0:
            fcf_roics.append((e, fcf / invested_capital))

        if gross_profit is not None and assets_y is not None and assets_y > 0:
            gross_profit_assets.append((e, gross_profit / assets_y))

    def cagr_serie(series, years=3):
        if len(series) < years + 1:
            return None
        start_date, start_value = series[-years - 1]
        end_date, end_value = series[-1]
        if start_value is None or end_value is None or start_value <= 0 or end_value <= 0:
            return None
        days = (F.D(end_date) - F.D(start_date)).days
        if not 330 * years <= days <= 430 * years:
            return None
        return (end_value / start_value) ** (1 / years) - 1

    def slope(values):
        if len(values) < 3:
            return None
        xs = list(range(len(values)))
        x_mean, y_mean = sum(xs) / len(xs), sum(values) / len(values)
        den = sum((x - x_mean) ** 2 for x in xs)
        return sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, values)) / den if den else None

    # Spójna podstawa EPS: znormalizowany EPS używamy tylko, jeśli mamy min. 4 obserwacje;
    # inaczej cały szereg PEG-H opiera się na rozwodnionym EPS raportowanym (bez mieszania metod).
    normalized_count = sum(v is not None for _, v in normalized_eps)
    eps_series = normalized_eps if normalized_count >= 4 else raw_eps
    m["eps_norm_source"] = "operacyjny" if eps_series is normalized_eps else "raportowany (brak historii danych operacyjnych)"
    eps_by_date, sales_ps_by_date = dict(eps_series), dict(sales_per_share)
    for row in hist["y"]:
        row.extend([_r(eps_by_date.get(row[0]), 6), _r(sales_ps_by_date.get(row[0]), 6)])
    m["rev_ps_cagr3"] = cagr_serie(sales_per_share, 3)
    m["eps_norm_cagr3"] = cagr_serie(eps_series, 3)

    eps_consistency_growth, eps_consistency, eps_observations = history_eps_growth(eps_series)
    peg_growth, peg_windows = history_eps_cagr3(eps_series)
    m["eps_growth_observations"] = eps_observations
    m["peg_h_windows"] = peg_windows
    m["eps_growth_consistency"] = eps_consistency
    m["eps_growth_median5"] = eps_consistency_growth
    m["eps_growth_cagr3_median"] = peg_growth

    sales_growth = [b[1] / a[1] - 1 for a, b in zip(sales_per_share[-6:-1], sales_per_share[-5:])
                    if a[1] is not None and a[1] > 0 and b[1] is not None]
    m["sales_ps_accel"] = slope(sales_growth)
    def average_recent(series, years=5, minimum=3):
        values = [v for _, v in series[-years:] if v is not None and math.isfinite(v)]
        return sum(values) / len(values) if len(values) >= minimum else None
    m["fcf_margin_5y"] = average_recent(fcf_margins)
    m["fcf_roic_5y"] = average_recent(fcf_roics)
    m["oper_margin_5y"] = average_recent(op_margins)
    m["gross_margin_5y"] = average_recent(gross_margins)
    m["oper_margin_trend5"] = slope([v for _, v in op_margins[-5:]])

    m["oper_margin_trend5"] = slope([v for _, v in op_margins[-5:]])
    m["gross_margin_trend5"] = slope([v for _, v in gross_margins[-5:]])
    ebitda_ps = []
    for row in hist["y"]:
        e, revenue, net_income, fcf, _, operating = row[:6]
        diluted_shares = row[9] if len(row) > 9 and row[9] and row[9] > 0 else row[8]
        depreciation = yr.get("da", {}).get(e)
        ebitda_ps.append((e, (operating + abs(depreciation)) / diluted_shares
                          if operating is not None and depreciation is not None and diluted_shares and diluted_shares > 0 else None))
    m["ebitda_ps_cagr5"] = cagr_serie(ebitda_ps, 5)
    m["eps_cagr5"] = cagr_serie(eps_series, 5)
    ocf_ni = [(yr["ocf"][e] / yr["ni"][e]) for e in list(yr.get("ocf", {}))[-5:]
              if e in yr.get("ni", {}) and yr["ni"][e] and yr["ni"][e] > 0]
    m["ocf_net_income"] = sorted(ocf_ni)[len(ocf_ni) // 2] if len(ocf_ni) >= 3 else None
    fcf_ni = [(row[3] / row[2]) for row in hist["y"][-5:] if row[2] and row[2] > 0 and row[3] is not None]
    m["fcf_net_income"] = sorted(fcf_ni)[len(fcf_ni) // 2] if len(fcf_ni) >= 3 else None
    fcf_sum = sum(row[3] for row in hist["y"][-5:] if row[3] is not None and row[3] > 0)
    div_sum = sum(row[7] for row in hist["y"][-5:] if len(row) > 7 and row[7] is not None)
    m["fcf_dividend_payout"] = div_sum / fcf_sum if fcf_sum > 0 and div_sum > 0 else (0.0 if fcf_sum > 0 else None)
    da_q = F.ttm(q["da"]) if "da" in q else []
    da_ttm = da_q[-1][1] if da_q else None
    if da_ttm is None and yr.get("da"):
        da_ttm = list(yr["da"].values())[-1]
    if m.get("op_ttm") is not None and da_ttm is not None:
        m["ebitda_ttm"] = m["op_ttm"] + abs(da_ttm)
    if m.get("ebitda_ttm") and m["ebitda_ttm"] > 0:
        net_debt = (m.get("debt") or 0) - (m.get("cash") or 0)
        m["net_debt_ebitda"] = net_debt / m["ebitda_ttm"]
        if m.get("mcap") and m.get("debt") is not None and m.get("cash") is not None:
            m["ev_ebitda"] = (m["mcap"] + net_debt) / m["ebitda_ttm"]
    avg_volume = _f(fv.get("averageVolume") or fv.get("avgVolume"))
    m["avg_dollar_volume"] = avg_volume * p if avg_volume and p else None
    m["debt_assets"] = debt_asset_ratios[-1][1] if debt_asset_ratios else None
    m["fcf_conversion_5y"] = history_fcf_conversion([(row[3], row[2]) for row in hist["y"][-5:]])
    m["gross_profit_assets"] = average_recent(gross_profit_assets)
    fcf_recent = [v for _, v in [(row[0], row[3]) for row in hist["y"][-5:]] if v is not None]
    m["fcf_positive_years5"] = sum(v > 0 for v in fcf_recent) if len(fcf_recent) >= 3 else None
    m["fcf_positive_rate5"] = sum(v > 0 for v in fcf_recent) / len(fcf_recent) if len(fcf_recent) >= 3 else None

    latest_eps = m.get("eps_norm") if m.get("eps_norm") is not None else (eps_series[-1][1] if eps_series else None)
    m["eps_positive"] = 1.0 if latest_eps is not None and latest_eps > 0 else (0.0 if latest_eps is not None else None)
    if m.get("op_ttm") is not None:
        interest_ttm = abs(m.get("odsetki_ttm") or 0.0)
        m["interest_coverage"] = min(50.0, max(0.0, m["op_ttm"]) / interest_ttm) if interest_ttm > 0 else (50.0 if m["op_ttm"] > 0 else 0.0)
    pe_basis = m.get("pe_norm") if m.get("pe_norm") is not None and m["pe_norm"] > 0 else m.get("pe")
    m["pe_norm_score"] = pe_basis if pe_basis is not None and pe_basis > 0 else None
    m["peg_h"] = pe_basis / (100 * peg_growth) if pe_basis and pe_basis > 0 and peg_growth and peg_growth > 0 else None
    # ostatnie 12 mies. (punkt „12 m” na wykresach): przychody, zysk operacyjny, skup, dywidendy, liczba akcji
    sk12, dv12 = ost12("skup"), ost12("dyw") if "dyw" in q else None
    if dv12 is None and yr.get("dyw") and rt and abs((F.D(list(yr["dyw"])[-1]) - F.D(rt[-1][0])).days) <= 200:
        dv12 = list(yr["dyw"].values())[-1]
    def akcje_ltm():
        """Liczba akcji na koniec ostatnich 12 mies.: dei, gdy świeży; inaczej (V, MA: jeden odczyt dei z 2010 r.) ostatnia średnia rozwodniona z rachunku."""
        e = rt[-1][0] if rt else None
        if sh_y and (not e or abs((F.D(list(sh_y)[-1]) - F.D(e)).days) <= 200):
            return akcje_na(list(sh_y)[-1])
        z = [r for r in ex.get("sh_dil") or [] if e and abs((F.D(r[1]) - F.D(e)).days) <= 120]
        if not z:
            return None     # dei sprzed lat (V: 2010, akcje tylko w podziale na klasy) — lepiej brak niż liczba sprzed lat
        r0 = max(z, key=lambda r: (r[1], -(F.D(r[1]) - F.D(r[0])).days, r[3]))     # najnowszy koniec, potem najkrótszy okres (kwartał, nie 9 / 12 mies.)
        v0 = r0[2]
        for d, ratio in splity or ():
            if F.D(d) > F.D(r0[1]) and ratio > 0:
                v0 *= ratio
        # RRR: średnia rozwodniona kwartału raz z klasą B, raz bez (59 vs 103 mln) — różnica > 1,5× wobec ostatniego roku obrotowego = wartość z roku
        # odniesienie = mediana 3 ostatnich lat (sam ostatni rok bywa tym „złym”: w latach strat rozwodniona średnia pomija klasę B)
        ost = [r[8] for r in hist.get("y") or [] if len(r) > 8 and r[8] and e and 0 <= (F.D(e) - F.D(r[0])).days <= 1200][-3:]
        if ost:
            ref = sorted(ost)[len(ost) // 2]
            if not 1 / 1.5 <= v0 / ref <= 1.5:
                return ref
        return v0
    hist["ltm"] = [rt[-1][0] if rt else None, _r(m.get("rev_ttm"), 0), _r(m.get("op_ttm"), 0), _r(abs(sk12) if sk12 is not None else None, 0),
                   _r(abs(dv12) if dv12 is not None else None, 0), _r(akcje_ltm(), 0)]
    m["wiarygodnosc"] = W.ocena(m)
    m["business_quality"] = BQ.ocena(m, hist)
    return m, hist


def lynch_dane(yr, ch, lata_y, m):
    """Liczby z „One Up on Wall Street” (rozdz. 9, 13, 15), których nie ma gdzie indziej: deficyt emerytalny, przejęcia i wartość firmy (dyworsyfikacja),
    gotówka netto na akcję, zachowanie zysku w recesji (2009, 2020), dołek zysku w 3 ostatnich latach (spółka wychodząca z kłopotów)."""
    out = {}
    rev = yr.get("rev", {})
    fy = [e for i, e in enumerate(list(rev)) if i == len(rev) - 1 or (F.D(list(rev)[i + 1]) - F.D(e)).days > 300]
    em = ch.get("emerytury") or {e_: -v for e_, v in (ch.get("emer_zob") or {}).items()}   # stan planu (ujemny = deficyt) albo zobowiązanie w bilansie
    if em and m.get("mcap"):
        e_, v = list(em.items())[-1]
        if fy and abs((F.D(e_) - F.D(fy[-1])).days) <= 400:
            out["emerytury_mc"] = min(0.0, v) / m["mcap"]               # deficyt (ujemny) jako % kapitalizacji; nadwyżka = 0
    if len(fy) >= 4 and rev.get(fy[-1]):
        pj = [yr.get("przejecia", {}).get(e) for e in fy[-3:]]
        if yr.get("przejecia"):
            out["przejecia_3l"] = sum(abs(x or 0) for x in pj) / rev[fy[-1]]
        gw = ch.get("goodwill") or {}
        g0, g3 = gw.get(fy[-1]), gw.get(fy[-4])
        r3 = rev[fy[-1]] / rev[fy[-4]] - 1 if rev.get(fy[-4]) else None
        if g0 and g3 and g3 > 0:
            out["goodwill_3l"] = g0 / g3 - 1
        if out.get("przejecia_3l") is not None and r3 is not None:
            # dyworsyfikacja (nasze progi): przejęcia z 3 lat ≥ 25 % rocznych przychodów i wartość firmy rośnie szybciej niż sprzedaż
            out["dyworsyfikacja"] = out["przejecia_3l"] >= 0.25 and (out.get("goodwill_3l") or 0) > r3
    if m.get("net_cash") is not None and m.get("shares"):
        out["gotowka_na_akcje"] = m["net_cash"] / m["shares"]
    # recesje: zmiana zysku netto w roku obrotowym 2009 i 2020 względem poprzedniego
    ni = yr.get("ni", {})
    rec = []
    for rok in (2009, 2020):
        e1 = next((e for e in fy if e[:4] == str(rok) or (e[:4] == str(rok + 1) and e[5:7] <= "03")), None)
        if e1 and fy.index(e1) > 0:
            e0 = fy[fy.index(e1) - 1]
            if ni.get(e0) and ni.get(e1) is not None and ni[e0] > 0:
                rec.append((rok, ni[e1] / ni[e0] - 1))
    if rec:
        out["rec_zysk"] = min(rec, key=lambda x: x[1])                  # najgorsza recesja: (rok, zmiana zysku)
    zl = [r[2] for r in lata_y[-4:] if r[2] is not None]
    if len(zl) == 4:
        dolek = min(zl[:3])
        out["zysk_dolek_3l"] = bool(dolek <= 0 or dolek < 0.5 * max(zl[:3]))      # strata albo spadek zysku o połowę w 3 latach
        out["zysk_poprawa"] = bool(m.get("ni_ttm") is not None and m["ni_ttm"] > dolek and (m.get("ni_ttm") or 0) > 0)
    return out


def zmiana_akcji(sh, splity=()):
    """Etap 76: zmiana liczby akcji w 3 lata (ujemna = skup, dodatnia = rozwodnienie), skorygowana o splity [(data, mnożnik)]."""
    if not sh:
        return None
    pkt = sorted(sh.items())
    e0, s0 = pkt[-1]
    cel = F.D(e0) - dt.timedelta(days=round(3 * 365.25))
    z = [(e, v) for e, v in pkt if abs((F.D(e) - cel).days) <= 120]
    if not z or not s0:
        return None
    e3, s3 = min(z, key=lambda x: abs((F.D(x[0]) - cel).days))
    mn = 1.0
    for d, r in splity or ():
        if F.D(e3) < F.D(d) <= F.D(e0) and r > 0:
            mn *= r
    zm = s0 / (s3 * mn) - 1 if s3 and s3 > 0 else None
    return zm if zm is not None and -0.6 < zm < 3 else None


def rozklady(rows):
    """{"wszystkie": {pole: posortowane wartości}} — do przeliczenia oceny w przeglądarce, gdy użytkownik wpisze brakujące dane."""
    out = {}
    surowe = list(GRUPY["wzrost"]) + SILA_SUROWE
    for p, _ in surowe:
        for r in rows:
            v = r["m"].get(p)
            if v is not None and not (p in ("pe", "peg", "peg_h", "pe_norm_score", "pfcf", "ps") and v <= 0) and not (p == "de" and v < 0):
                out.setdefault("wszystkie", {}).setdefault(p, []).append(round(v, 4))
    return {s: {p: sorted(v) for p, v in d.items() if len(v) >= 5} for s, d in out.items()}


def _pct(x):
    x = _f(x)
    return None if x is None else x / 100

def history_eps_growth(series, max_years=5, min_observations=3):
    """Mediana rocznych zmian EPS z maks. 5 lat; bez prognoz, z ograniczeniem skrajnych zmian."""
    changes = []
    tail = series[-(max_years + 1):]
    for (date0, eps0), (date1, eps1) in zip(tail[:-1], tail[1:]):
        days = (F.D(date1) - F.D(date0)).days
        if 330 <= days <= 430 and eps0 is not None and eps0 > 0 and eps1 is not None:
            changes.append(max(-0.75, min(1.0, eps1 / eps0 - 1)))
    if len(changes) < min_observations:
        return None, None, len(changes)
    ordered = sorted(changes)
    n = len(ordered)
    median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2
    return median, sum(value > 0 for value in changes) / len(changes), len(changes)


def history_eps_cagr3(series, min_windows=2):
    """Mediana nakładających się 3-letnich CAGR EPS; pomija straty i wartości bliskie zeru.

    Próg blisko zera to 5% mediany dodatniego EPS z szeregu. Zmiana znaku i odbicie
    ze straty nie jest CAGR i nie może sztucznie zaniżać PEG-H.
    """
    positive = [value for _, value in series if value is not None and math.isfinite(value) and value > 0]
    if not positive:
        return None, 0
    typical = sorted(positive)[len(positive) // 2]
    floor = max(1e-8, typical * 0.05)
    growth = []
    for i in range(len(series) - 3):
        window = series[i:i + 4]
        (date0, eps0), (date3, eps3) = window[0], window[-1]
        days = (F.D(date3) - F.D(date0)).days
        if not 990 <= days <= 1290:
            continue
        if any(value is None or not math.isfinite(value) or value <= floor for _, value in window):
            continue
        growth.append((eps3 / eps0) ** (365.25 / days) - 1)
    if len(growth) < min_windows:
        return None, len(growth)
    growth.sort()
    n = len(growth)
    median = growth[n // 2] if n % 2 else (growth[n // 2 - 1] + growth[n // 2]) / 2
    return median, len(growth)


def history_fcf_conversion(series, minimum=3):
    """Mediana FCF / zysk netto z maks. 5 ostatnich lat; pomija brakujące i bliskie zeru zyski."""
    valid = [(fcf, ni) for fcf, ni in (series or [])[-5:]
             if fcf is not None and ni is not None and math.isfinite(fcf) and math.isfinite(ni) and ni > 0]
    if len(valid) < minimum:
        return None
    incomes = sorted(ni for _, ni in valid)
    n = len(incomes)
    median_income = incomes[n // 2] if n % 2 else (incomes[n // 2 - 1] + incomes[n // 2]) / 2
    values = sorted(fcf / ni for fcf, ni in valid if ni >= 0.05 * median_income)
    if len(values) < minimum:
        return None
    n = len(values)
    return values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2


# --- oceny względem sektora --------------------------------------------------------------------------------------
# Model fundamentalny: Quality 40 % + Growth 30 %; wycena nie wpływa na wynik.
# Wszystkie percentyle liczymy względem całego uniwersum. Braki danych nie są imputowane.
GROWTH_WAGI = {
    "rev_ps_cagr3": 0.35,
    "eps_norm_cagr3": 0.35,
    "eps_growth_consistency": 0.20,
    "sales_ps_accel": 0.10,
}
QUALITY_GRUPY = {
    "rentownosc": (("gross_profit_assets", "fcf_roic_5y", "gross_margin_5y", "gross_margin_trend5", "eps_positive"), 0.35, 2),
    "gotowka": (("fcf_margin_5y", "fcf_positive_rate5", "fcf_conversion_5y"), 0.25, 1),
    "bezpieczenstwo": (("de", "debt_assets", "qr", "net_cash_mc", "ocf_dlug", "interest_coverage"), 0.20, 2),
    "akcjonariusze": (("oper_margin_5y", "akcje_3l"), 0.20, 1),
}
SILA_SUROWE = [
    ("gross_profit_assets", 1), ("fcf_roic_5y", 1), ("gross_margin_5y", 1), ("gross_margin_trend5", 1), ("eps_positive", 1),
    ("fcf_margin_5y", 1), ("fcf_positive_rate5", 1), ("fcf_conversion_5y", 1),
    ("de", -1), ("debt_assets", -1), ("qr", 1), ("net_cash_mc", 1), ("ocf_dlug", 1), ("interest_coverage", 1),
    ("oper_margin_5y", 1), ("akcje_3l", -1),
]
GRUPY = {
    "wzrost": [(p, 1) for p in GROWTH_WAGI],
    "sila": [(p, 1) for p in SILA_SUROWE],}
POLA_MEDIAN = list(GROWTH_WAGI) + [p for p, _ in SILA_SUROWE] + ["pe", "peg", "peg_h", "pe_norm", "pfcf", "ps", "div", "roic"]

def _mediana_wartosci(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    n = len(values)
    return values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2

def _wynik_wazony(pct, weights, minimum=1, wymagane=()):
    available = [(p, w) for p, w in weights.items() if pct.get(p) is not None]
    if len(available) < minimum or (wymagane and not all(p in dict(available) for p in wymagane)):
        return None
    total_weight = sum(w for _, w in available)
    return 10 * sum(pct[p] * w for p, w in available) / total_weight if total_weight else None


def percentyle(rows, pole, kier, grupa=None):
    """Dla każdego wiersza: percentyl wartości `pole` wśród wszystkich spółek (grupa=None; etap 77, decyzja użytkownika: odniesienie do całego uniwersum)
    albo w jego grupie (np. grupa="sector"); 0..1, 1 = najlepiej wg kierunku, None gdy brak."""
    klucz = (lambda r: r[grupa]) if grupa else (lambda r: "wszystkie")
    od_sek = {}
    for r in rows:
        v = r["m"].get(pole)
        if v is not None and not (pole in ("pe", "peg", "peg_h", "pe_norm_score", "pfcf", "ps") and v <= 0) and not (pole == "de" and v < 0):
            od_sek.setdefault(klucz(r), []).append(v)
    out = []
    for r in rows:
        v = r["m"].get(pole)
        lst = od_sek.get(klucz(r), [])
        if v is None or len(lst) < 5 or (pole in ("pe", "peg", "peg_h", "pe_norm_score", "pfcf", "ps") and v <= 0) or (pole == "de" and v < 0):
            out.append(None)
            continue
        mn = sum(x < v for x in lst)
        rw = sum(x == v for x in lst)
        pr = (mn + 0.5 * rw) / len(lst)
        out.append(pr if kier > 0 else 1 - pr)
    return out


POLA_MEDIAN = list(GROWTH_WAGI) + [p for p, _ in SILA_SUROWE] + ["pe", "fpe", "peg", "peg_h", "pe_norm", "ps", "pfcf", "pb", "div", "roic"]


def mediany(rows):
    """{pole: mediana wszystkich spółek} — punkt odniesienia przy każdym wskaźniku na karcie (użytkownik: odniesienie do innych akcji, nie do sektorów)."""
    out = {}
    for p in POLA_MEDIAN:
        v = sorted(r["m"][p] for r in rows if r["m"].get(p) is not None and not (p in ("pe", "fpe", "peg", "peg_h", "pe_norm", "pe_norm_score", "pfcf", "ps", "pb") and r["m"][p] <= 0) and not (p == "de" and r["m"][p] < 0))
        out[p] = (v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2) if len(v) >= 5 else None
    return out


def cykl_spadki(y, lat=10):
    """Liczba lat obrotowych (z ostatnich `lat` przejść), w których przychody spadły o ≥ 5 % i zysk netto o ≥ 30 % (albo była strata) — powtarzalny cykl."""
    y = [r for r in (y or []) if r[1]][-(lat + 1):]
    n = 0
    for a, b in zip(y, y[1:]):
        if a[1] > 0 and b[1] / a[1] - 1 <= -0.05:
            ni_a, ni_b = a[2], b[2]
            if ni_a is None or ni_b is None or ni_a <= 0 or ni_b <= 0 or ni_b / ni_a - 1 <= -0.3:
                n += 1
    return n


def typy_cykl(ty, m):
    """Lynch: cykliczna „przebrana” za szybko rosnącą to dalej cykliczna — gdy spółka spełnia `cykliczna(m)`, typ „Cykliczna” idzie na pierwsze miejsce."""
    if not cykliczna(m):
        return ty
    return [x for x in ty if x[0] == "Cykliczna"] + [x for x in ty if x[0] != "Cykliczna"]


def cykliczna(m):
    """Lynch: spółka cykliczna — przychody wahają się mocno (dopasowanie „Cykliczna” ≥ 60) i co najmniej 2 razy w 10 latach spadły przychody
    razem z zyskiem (`cykl_spadki`); samo przyspieszenie wzrostu (np. NVDA) to nie cykl. Dla nich PEG i niskie P/E nie działają."""
    return (m.get("cykliczna") or 0) >= 60 and (m.get("cykl_spadki") or 0) >= 2


def oceny(rows):
    """Ranking fundamentalny: Quality 40% + Growth 30%, znormalizowane do skali 0–10.
    Wycena (PEG/DCF/P/E) i momentum są diagnostyką poza rankingiem."""
    all_fields = list(GROWTH_WAGI) + [p for p, _ in SILA_SUROWE]
    for r in rows:
        m = r["m"]
        m["net_cash_mc"] = m["net_cash"] / m["mcap"] if m.get("net_cash") is not None and m.get("mcap") else None
        m["fcf_yield"] = m["fcf_ttm"] / m["mcap"] if m.get("fcf_ttm") is not None and m.get("mcap") else None
        r["pct"] = {}

    directions = {p: 1 for p in GROWTH_WAGI}
    directions.update({p: direction for p, direction in SILA_SUROWE})
    for field in dict.fromkeys(all_fields):
        for r, value in zip(rows, percentyle(rows, field, directions.get(field, 1))):
            r["pct"][field] = value

    for r in rows:
        pct = r["pct"]
        quality_parts = {}
        quality_weights = {}
        for name, (fields, weight, minimum) in QUALITY_GRUPY.items():
            values = [pct.get(field) for field in fields if pct.get(field) is not None]
            quality_parts[name] = _mediana_wartosci(values) if len(values) >= minimum else None
            quality_weights[name] = weight
        quality = _wynik_wazony(quality_parts, quality_weights, minimum=3)
        growth = _wynik_wazony(
            pct, GROWTH_WAGI, minimum=2,
            wymagane=("rev_ps_cagr3", "eps_norm_cagr3"),
        )

        # Quality 40% + Growth 30%; normalizacja do pełnej skali 0–10.
        fundamental = ((0.40 * quality + 0.30 * growth) / 0.70
                       if quality is not None and growth is not None else None)
        scores = {
            "wzrost": round(growth, 4) if growth is not None else None,
            "sila": round(quality, 4) if quality is not None else None,
            "quality": round(quality, 4) if quality is not None else None,
            # Pole zgodności ze starszymi kartami; wycena nie jest punktowana.
            "wycena": None,
            "fundamental": round(fundamental, 6) if fundamental is not None else None,
            "ogolna": round(fundamental, 1) if fundamental is not None else None,
        }
        r["oceny"] = scores
        pct["ogolna"] = fundamental / 10 if fundamental is not None else None

        scored_count = sum(pct.get(field) is not None for field in dict.fromkeys(all_fields))
        missing_groups = [name for name, value in (("wzrost", growth), ("sila", quality)) if value is None]
        r["kompletnosc"] = {
            "liczone": scored_count,
            "wszystkie": len(set(all_fields)),
            "niepelne": scored_count < 0.75 * len(set(all_fields)) or bool(missing_groups),
            "kategorie": missing_groups,
            "ogolna_liczone": sum(value is not None for value in (growth, quality)),
            "ogolna_wszystkie": 2,
            "filary": quality_parts,
            "wycena": None,
            "cykliczna": cykliczna(r["m"]),
        }

    med = mediany(rows)
    for r in rows:
        r["med500"] = med
    hist5 = sorted((1 + r["m"]["ni_5y"]) ** 0.2 - 1 for r in rows if r["m"].get("ni_5y") is not None and r["m"]["ni_5y"] > -1)
    for r in rows:
        g = r["m"].get("eps_next5")
        r["m"]["baza_wzrostu"] = sum(x >= g for x in hist5) / len(hist5) if g is not None and len(hist5) >= 50 else None


# --- typ spółki (kategorie Petera Lyncha, reguły własne) -------------------------------------------------------------
def typy(m, sektor, duza=20e9, g_off=0.0):
    """[(typ, dopasowanie 0-100, uzasadnienie)] posortowane malejąco. GPW: `duza` w zł, `g_off` > 0 obniża progi wzrostu (wolniejszy rynek)."""
    g5 = m.get("rev_cagr5")
    n5 = m.get("eps_next5")
    g5 = g5 + g_off if g5 is not None else None
    n5 = n5 + g_off if n5 is not None else None
    mc = m.get("mcap") or 0
    div = m.get("div") or 0
    lata = [x for x in (m.get("rev_lata") or []) if x is not None]
    zm = (max(lata) - min(lata)) if len(lata) >= 3 else None
    out = []
    szyb = max([x for x in (g5, n5) if x is not None], default=None)
    if szyb is not None:
        out.append(("Szybko rosnąca", _clip(100 * (szyb - 0.10) / 0.15), "przychody / prognoza EPS rosną ≥ 20 % rocznie"))
    if g5 is not None:
        stab = 100 - 100 * abs(g5 - 0.12) / 0.08
        if mc < duza:
            stab -= 30
        if zm is not None and zm > 0.25:
            stab -= 30
        out.append(("Stabilnie rosnąca", _clip(stab), "duża spółka, przychody +8–18 % rocznie, równo"))
        out.append(("Wolno rosnąca", _clip(100 * (0.08 - g5) / 0.06 + (20 if div > 0.02 else 0)), "przychody < 8 % rocznie, często dywidenda"))
    if zm is not None:
        cyk = 100 * (zm - 0.15) / 0.35 + (20 if sektor in ("Basic Materials", "Energy", "Industrials", "Consumer Cyclical") else 0)
        out.append(("Cykliczna", _clip(cyk), "przychody wahają się mocno z roku na rok"))
    # Lynch, rozdz. 7: wychodząca z kłopotów = strata albo zysk o połowę niższy w ostatnich 3 latach, a teraz zysk wraca
    if m.get("zysk_dolek_3l") is not None:
        if m["zysk_dolek_3l"]:
            out.append(("Wychodząca z kłopotów", 85.0 if m.get("zysk_poprawa") else 55.0,
                        "strata lub zysk −50 % w ostatnich 3 latach" + (", zysk wraca" if m.get("zysk_poprawa") else ", poprawy jeszcze nie widać")))
    elif m.get("ni_ttm") is not None and m.get("ni_1y") is None and m["ni_ttm"] > 0:
        out.append(("Wychodząca z kłopotów", 70.0, "zysk wrócił po stratach"))
    # ukryte aktywa: gotówka netto ≥ 30 % kapitalizacji albo cena poniżej wartości księgowej
    if m.get("net_cash_mc") is not None or m.get("pb"):
        nc, pb = m.get("net_cash_mc") or 0, m.get("pb")
        out.append(("Ukryte aktywa", _clip(100 * (nc - 0.1) / 0.3 + (40 if pb and 0 < pb < 1 else 20 if pb and pb < 1.5 else 0)),
                    "dużo gotówki netto / cena poniżej wartości księgowej"))
    return sorted(out, key=lambda x: -x[1])


def _clip(x):
    return round(max(0.0, min(100.0, x)), 0)


def _ile_lat(x):
    """3 -> „3 lata”, 1 -> „1 rok”, 1.5 -> „1,5 roku”."""
    if x != int(x):
        return f"{x:.1f}".replace(".", ",") + " roku"
    x = int(x)
    return f"{x} {'rok' if x == 1 else 'lata' if x in (2, 3, 4) else 'lat'}"


def W_LAT(m):
    return f"{m['hist_lat']:.1f}".replace(".", ",")


def _pl(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def ostrzezenia(m, typ=None, rank=None):
    """Realność prognozy wzrostu (film autora o przewidywaniu zysków): lista ostrzeżeń dla karty spółki."""
    out = []
    pe, pm, n1 = m.get("pe"), m.get("pe_med5"), m.get("ni_1y")
    if cykliczna(m) and pe and pe > 0 and n1 is not None and n1 >= 0.5 and (pm is None or pe < pm):
        m["cykl_szczyt"] = True
        out.append(f"Spółka cykliczna z rekordowym skokiem zysku ({_pl(100 * n1)} % r/r) i niskim P/E ({_pl(pe)}" + (f" vs zwykle {_pl(pm)}" if pm else "") + ") — "
                   "wg Lyncha niskie P/E u cyklicznych przy szczytowych zyskach to często znak szczytu cyklu, a nie okazja; PEG tu nie działa.")
    g, r5, lata = m.get("eps_next5"), m.get("rev_cagr5"), [x for x in (m.get("rev_lata") or []) if x is not None]
    if g is not None and g >= 0.15 and r5 is not None and r5 < 0.05:
        out.append(f"Prognoza wzrostu EPS {100 * g:.0f} % rocznie przy przychodach rosnących {_pl(100 * r5)} % rocznie przez 5 lat — "
                   "historycznie mało realne (wzrost przychodów najlepiej przewiduje przyszły wzrost zysku).")
    if g is not None and g > 0.25 and len(lata) >= 3 and min(lata) < -0.10:
        out.append(f"Spółka cykliczna (przychody spadały nawet o {100 * -min(lata):.0f} % w roku) z prognozą {100 * g:.0f} % rocznie — u cyklicznych przeszły "
                   "wzrost prawie nie przewiduje przyszłego (etap 86: korelacja 0,11 vs 0,50 u pozostałych); prognoza może łapać szczyt cyklu.")
    if rank is not None and rank <= 30 and g is not None and g > 0.30:
        out.append(f"Jedna z 30 największych spółek z prognozą {100 * g:.0f} % rocznie — im większa firma, tym trudniej utrzymać takie tempo; "
                   "przyjmij ostrożniejszy wzrost w wycenie.")
    if m.get("eps_norm") and m.get("eps") and abs(m["eps"] / m["eps_norm"] - 1) > 0.25:
        k_ = "zawyżony" if m["eps"] > m["eps_norm"] else "zaniżony"
        out.append(f"Zysk z raportu (EPS {_pl(m['eps'], 2)}) jest {k_} względem zysku z podstawowej działalności (EPS znormalizowany {_pl(m['eps_norm'], 2)}) — "
                   f"pozycje nieoperacyjne (np. zyski z inwestycji, sprzedaż aktywów, jednorazowy podatek). P/E po normalizacji {_pl(m['pe_norm'])} zamiast "
                   f"{_pl(m['pe']) if m.get('pe') else '–'}" + (f", PEG {_pl(m['peg_norm'], 2)} zamiast {_pl(m['peg_gaap'], 2)} (na stronie liczymy PEG ze znormalizowanego)." if m.get("peg_norm") and m.get("peg_gaap") else "."))
    elif m.get("eps") and m["eps"] > 0 and m.get("ni_norm") is not None and m["ni_norm"] <= 0:
        out.append("Zysk z raportu jest dodatni tylko dzięki pozycjom nieoperacyjnym (np. zyski z inwestycji) — zysk z podstawowej działalności po odsetkach "
                   "i podatku jest ujemny, więc P/E i PEG nie mają sensu.")
    if m.get("ni_1y") is not None and m["ni_1y"] > 1.0 and (m.get("rev_1y") or 0) < 0.30:
        out.append(f"Zysk netto +{100 * m['ni_1y']:.0f} % r/r przy przychodach +{100 * (m.get('rev_1y') or 0):.0f} % — możliwe jednorazowe zyski "
                   "(np. przeszacowanie udziałów); P/E i PEG mogą być zaniżone.")
    rc = m.get("rampa_capex")
    if rc and not rc.get("bogata"):
        przed = f"przepływy operacyjne przed rampą {_pl(rc['ocf_przed'])}× capex, próg 3×" if rc.get("ocf_przed") is not None else "brak danych o przepływach przed rampą"
        out.append(f"Capex wzrósł {_pl(rc['x'])}× w 2 lata (do {100 * rc['przych']:.0f} % przychodów) przy niewystarczających przepływach wcześniej ({przed}) — "
                   "takie spółki dały w 5 lat medianę ok. 0 % (etap 86; bogate w gotówkę +77 %, a te z wysokim zwrotem z nowych aktywów +108 %).")
    if m.get("od_maks_12m") is not None and m["od_maks_12m"] <= -0.40 and m.get("pe_gorna_tercyla"):
        out.append(f"Kurs {100 * m['od_maks_12m']:.0f} % od szczytu z 12 mies., a P/E ({_pl(m['pe'])}) nadal w górnej 1/3 listy — spadek nie oznacza, że jest tanio "
                   "(etap 87: po takim spadku drogie spółki dalej traciły, mediana −40 % w 3 lata vs +19 % tanie; mało przypadków).")
    if m.get("baza_wzrostu") is not None and g is not None and g > 0.15 and m["baza_wzrostu"] < 0.15:
        out.append(f"Wzrost zysku ≥ {100 * g:.0f} % rocznie przez ostatnie 5 lat osiągnęło tylko {100 * m['baza_wzrostu']:.0f} % spółek z listy — sprawdź, "
                   "czy prognoza nie jest zbyt optymistyczna (scenariusz pesymistyczny w PEG).")
    return out


# dobra cena wg typu spółki (Peter Lynch w ujęciu autora filmu o 6 typach)
CENA_TYPU = {"Duży zwycięzca (10+ lat)": (2.0, "PEG-H 1–2 to cena godziwa, poniżej 1 okazja, powyżej 2 drogo (zasada użytkownika; nie testowana — brak historii prognoz)"),
             "Stabilnie rosnąca": (1.5, "PEG-H ≤ 1,5 jako orientacyjny próg; w tym modelu używamy mediany historycznej, nie prognozy analityków"),
             "Szybko rosnąca": (1.6, "PEG-H ≤ 1,6 jako orientacyjny próg; kluczowe jest, czy historyczne tempo wzrostu EPS jest trwałe"),
             "Wolno rosnąca": (None, "autor: P/E w okolicach kilkunastu; u nas wolno rosnące z P/E ≤ 18 wypadały gorzej (43 % vs 65 % w 5 lat)"),
             "Cykliczna": (None, "autor: niskie P/E to pułapka; u nas nie było gorzej (79 % = 79 %), ale prognozy wzrostu są mało wiarygodne"),
             "Wychodząca z kłopotów": (None, "ważne: czy przetrwa (gotówka, dług) i czy plan naprawy działa"),
             "Ukryte aktywa": (None, "wartość w aktywach, nie w zyskach — wymaga cierpliwości")}


# --- Peter Lynch („One Up on Wall Street”, 1989): fazy wzrostu, na co patrzeć i kiedy sprzedać, wg typu spółki -------------
def pe_mediana(hist, ceny, akcje):
    """Mediana P/E z ostatnich 5 lat na końcach kwartałów: cena (tygodniowa, skorygowana o splity) × dzisiejsza liczba akcji ÷ zysk TTM
    (przybliżenie — skup akcji lekko zaniża dawne P/E)."""
    if not ceny or not akcje or len(hist.get("q") or []) < 8:
        return None
    d, c = ceny[0], ceny[1]
    q, pes = hist["q"], []
    for i in range(3, len(q)):
        ni = [x[2] for x in q[i - 3:i + 1]]
        if any(v is None for v in ni) or sum(ni) <= 0:
            continue
        e = q[i][0]
        j = max((k for k, x in enumerate(d) if x <= e), default=None)
        if j is None or e < d[0]:
            continue
        pes.append(c[j] * akcje / sum(ni))
    pes.sort()
    return pes[len(pes) // 2] if len(pes) >= 8 else None


FAZY = ("Start", "Szybka ekspansja", "Dojrzewanie")


def faza(m):
    """Lynch: szybko rosnące przechodzą fazy start → szybka ekspansja → dojrzewanie (nasycenie rynku); najwięcej zarabia się w ekspansji."""
    g1, g3, g5, p = m.get("rev_1y"), m.get("rev_cagr3"), m.get("rev_cagr5"), m.get("przysp")
    if g1 is None or g3 is None:
        return None
    if g1 >= 0.15 and g3 >= 0.15 and (p is None or p >= -0.02 or g1 >= g3):
        return ("Szybka ekspansja", "przychody rosną ≥ 15 % rocznie i wzrost nie hamuje")
    if g5 is not None and g5 >= 0.15 and g1 < 0.6 * g5:
        return ("Dojrzewanie", "wzrost wyraźnie wolniejszy niż średnio przez 5 lat — rynek się nasyca")
    if g1 >= 0.15:
        return ("Szybka ekspansja", "przychody rosną ≥ 15 % rocznie, ale tempo spada")
    return None


def lynch(m, typ, zd=None):
    """Lista kontrolna wg Lyncha dla głównego typu: [(co sprawdzamy, wartość / opis, stan)], stan: True = w porządku, False = sygnał ostrzegawczy
    (wg Lyncha: rozważ sprzedaż / nie dokupuj), None = brak danych. Plus wskaźnik Lyncha z dywidendą i faza."""
    def pct(x):
        return f"{100 * x:+.0f} %".replace("+-", "−") if x is not None else "–"
    lista = []
    g1, g5 = m.get("rev_1y"), m.get("rev_cagr5")
    q3 = [x for x in (m.get("rev_q_yoy3") or []) if x is not None]
    hamuje = len(q3) == 3 and q3[2] < q3[1] < q3[0]
    zap, zap_p = m.get("zapasy_1y"), m.get("zapasy_przych")
    zap_ok = None if zap is None or g1 is None or (zap_p or 0) < 0.03 else not (zap > g1 + 0.10)
    zap_txt = f"zapasy {pct(zap)} r/r, sprzedaż {pct(g1)}" if zap is not None else "brak danych o zapasach"
    dl = m.get("dlug_rosnie_kw")
    pe, pm = m.get("pe"), m.get("pe_med5")
    if typ == "Szybko rosnąca":
        lista += [("Faza szybkiej ekspansji trwa", (faza(m) or ("–", ""))[0], (faza(m) or (None,))[0] == "Szybka ekspansja" if faza(m) else None),
                  ("Sprzedaż nie hamuje 2 kwartały z rzędu", " → ".join(pct(x) for x in q3) if q3 else "–", None if len(q3) < 3 else not hamuje),
                  ("P/E nie jest absurdalnie wysokie względem historycznego wzrostu (PEG-H < 2)", f"PEG-H {m['peg_h']:.2f}".replace(".", ",") if m.get("peg_h") else "–",
                   None if m.get("peg_h") is None else m["peg_h"] < 2),
                  ("Zapasy nie rosną szybciej niż sprzedaż", zap_txt, zap_ok)]
    elif typ == "Stabilnie rosnąca":
        lista += [("P/E nie odbiegło wysoko od normalnego (≤ 1,3 × mediana z 5 lat)", f"P/E {pe:.1f} vs mediana {pm:.1f}".replace(".", ",") if pe and pm else "–",
                   None if not (pe and pm) else pe <= 1.3 * pm),
                  ("Wzrost przychodów nie hamuje (ostatni rok ≥ średnia 5 lat − 5 pp)", f"{pct(g1)} vs {pct(g5)} rocznie", None if g1 is None or g5 is None else g1 >= g5 - 0.05),
                  ("Fundamenty nie słabną 2 lata z rzędu", "przychody i zysk", not m.get("spadek_2l")),
                  ("Wysoka marża netto (górna 1/3 stabilnie rosnących)", f"{100 * m['nm']:.0f} %" if m.get("nm") is not None else "–", m.get("nm_gorna_tercyla_stab"))]
    elif typ == "Wolno rosnąca":
        dyw_ok = None if not m.get("div") else bool(m.get("dywidenda_stabilna"))
        wypl = m["div"] * m["mcap"] / m["ni_ttm"] if m.get("div") and m.get("mcap") and m.get("ni_ttm") and m["ni_ttm"] > 0 else None
        lista += [("Dywidenda rośnie 5 lat z rzędu", "tak" if m.get("dyw_rosnie_5") else ("brak dywidendy" if not m.get("div") else "nie"),
                   None if not m.get("div") or m.get("dyw_rosnie_5") is None else bool(m["dyw_rosnie_5"]))]
        lista += [("Dywidenda bez cięć przez 5 lat", "tak" if m.get("dywidenda_stabilna") else ("brak dywidendy" if not m.get("div") else "było cięcie / przerwa"), dyw_ok),
                  ("Zysk pokrywa dywidendę (wypłata < 100 % zysku)", f"{100 * wypl:.0f} % zysku" if wypl else "–", None if wypl is None else wypl < 1),
                  ("Sprzedaż nie spada 2 lata z rzędu (utrata rynku)", "przychody i zysk", not m.get("spadek_2l"))]
    elif typ == "Cykliczna":
        lista += [("Zapasy nie rosną szybciej niż sprzedaż (koniec cyklu)", zap_txt, zap_ok),
                  ("Brak gwałtownej rozbudowy mocy (capex ≥ 2× w 2 lata)", "rampa capex" if m.get("rampa_capex") else "nie", not m.get("rampa_capex")),
                  ("Sprzedaż w ostatnim kwartale rośnie r/r", pct(m.get("rev_q_yoy")), None if m.get("rev_q_yoy") is None else m["rev_q_yoy"] >= 0),
                  ("Niskie P/E nie przy zysku na szczycie (zysk +50 % r/r i P/E w dolnej połowie)", f"zysk {pct(m.get('ni_1y'))}, P/E {pe:.1f}".replace(".", ",") if pe else "–",
                   None if m.get("ni_1y") is None or not pe else not (m["ni_1y"] > 0.5 and pm and pe < pm))]
    elif typ == "Wychodząca z kłopotów":
        lista += [("Dług nie rośnie 5 kwartałów z rzędu", f"rośnie {dl} kw. z rzędu" if dl is not None else "–", None if dl is None else dl < 5),
                  ("Zapasy nie rosną szybciej niż sprzedaż", zap_txt, zap_ok),
                  ("Naprawa już się dokonała? (zysk dodatni i rośnie — wtedy to już nie okazja, przeklasyfikuj)", pct(m.get("ni_1y")), None)]
    elif typ == "Ukryte aktywa":
        lista += [("Zarząd nie rozwadnia akcji (liczba akcji 3 lata ≤ +5 %)", pct(m.get("akcje_3l")), None if m.get("akcje_3l") is None else m["akcje_3l"] <= 0.05),
                  ("Gotówka netto dodatnia", f"{100 * m['net_cash_mc']:.0f} % kapitalizacji" if m.get("net_cash_mc") is not None else "–",
                   None if m.get("net_cash_mc") is None else m["net_cash_mc"] > 0)]
    if typ != "Wychodząca z kłopotów" and dl is not None:
        lista.append(("Dług nie rośnie 5 kwartałów z rzędu", f"rośnie {dl} kw. z rzędu", dl < 5))
    zmiany = sum(1 for z in zd or [] for p in z["p"] if p[0] == "5.02")
    if typ == "Szybko rosnąca" and zd is not None:
        lista.append(("Zmiany w zarządzie w 12 mies. (8-K 5.02) — sprawdź, czy nie odchodzą kluczowi ludzie", f"{zmiany} raport(y)", None))
    inst = m.get("inst_proc")
    if typ == "Szybko rosnąca":
        # rozdz. 17: sprzedaj szybko rosnącą, gdy fundusze już ją masowo posiadają, a P/E jest absurdalne
        lista.append(("Fundusze nie posiadają jej już masowo przy P/E ≥ 50", f"fundusze {100 * inst:.0f} %, P/E {pe:.0f}" if inst is not None and pe else "–",
                      None if inst is None or not pe else not (inst >= 0.8 and pe >= 50)))
    g = m.get("eps_next5")
    wsk = (100 * g + 100 * (m.get("div") or 0)) / pe if g and pe and pe > 0 else None
    # wynik etapu 92 (research/wyniki/r117_etap92.md): ⚠ tylko dla sygnałów potwierdzonych w teście; reszta = „niepotwierdzony” / „nietestowany”
    lista = [(co, w, s, TEST_LYNCH.get((typ, co), "nietestowany")) for co, w, s in lista]
    return dict(faza=faza(m) if typ == "Szybko rosnąca" else None, lista=lista, wskaznik=wsk,
                zakup=lynch_zakup(m, typ), cechy=lynch_cechy(m), unikaj=lynch_unikaj(m), liczby=lynch_liczby(m))


def _p(x, z=0):
    return "–" if x is None else f"{100 * x:+.{z}f} %".replace("+-", "−").replace(".", ",")


def _usd(x):
    if x is None:
        return "–"
    a = abs(x)
    t = f"{a / 1e9:.1f} mld" if a >= 1e9 else f"{a / 1e6:.1f} mln" if a >= 1e6 else f"{a / 1e3:.0f} tys."
    return ("−" if x < 0 else "") + t.replace(".", ",") + " USD"


def lynch_zakup(m, typ):
    """Rozdz. 15 („The Final Checklist”): co sprawdzić przed zakupem — wspólne dla wszystkich spółek i osobno dla typu.
    [(co, wartość, True / False / None)]; None = brak danych albo ocena własna (opis w nawiasie). Progi liczbowe, których Lynch nie podał, są nasze."""
    pe, pm, peg = m.get("pe"), m.get("pe_med5"), m.get("peg_h")
    inst, ins = m.get("inst_proc"), m.get("ins_kupujacy")
    de, nc = m.get("de"), m.get("net_cash")
    out = [("P/E nie wyższe niż historyczne tempo wzrostu zysku (PEG-H ≤ 1; do 2 jeszcze rozsądnie)", f"PEG-H {peg:.2f}".replace(".", ",") if peg else "–", None if peg is None else peg <= 1),
           ("P/E nie wyżej niż zwykle dla tej spółki (mediana 5 lat)", f"P/E {pe:.1f} vs {pm:.1f}".replace(".", ",") if pe and pm else "–", None if not (pe and pm) else pe <= pm),
           ("Mało funduszy w akcjonariacie (< 50 %)", f"{100 * inst:.0f} %" if inst is not None else "–", None if inst is None else inst < 0.5),
           ("Zarząd lub rada kupują akcje (12 mies.)", f"{ins} os., {_usd(m.get('ins_kupno_12m'))}" if ins else ("nikt" if ins == 0 else "–"), None if ins is None else ins > 0),
           ("Spółka skupuje własne akcje (liczba akcji spada w 3 lata)", _p(m.get("akcje_3l"), 1), None if m.get("akcje_3l") is None else m["akcje_3l"] < 0),
           ("Zysk rósł regularnie (≥ 4 z 5 lat)", f"{m['zysk_lata']} z 5" if m.get("zysk_lata") is not None else "–", None if m.get("zysk_lata") is None else m["zysk_lata"] >= 4),
           ("Mocny bilans (gotówka > dług albo dług / kapitał < 0,5)", f"D/E {de:.2f}".replace(".", ",") if de is not None else "–",
            None if de is None and nc is None else ((nc or -1) > 0 or (de is not None and 0 <= de < 0.5)))]
    if typ == "Wolno rosnąca":
        wypl = m["div"] * m["mcap"] / m["ni_ttm"] if m.get("div") and m.get("mcap") and m.get("ni_ttm") and m["ni_ttm"] > 0 else None
        out += [("Dywidenda wypłacana regularnie i podnoszona (5 lat)", "tak" if m.get("dyw_rosnie_5") else "nie", None if m.get("dyw_rosnie_5") is None else bool(m["dyw_rosnie_5"])),
                ("Wypłata to rozsądna część zysku (< 70 %)", f"{100 * wypl:.0f} % zysku" if wypl else "–", None if wypl is None else wypl < 0.7)]
    elif typ == "Stabilnie rosnąca":
        rz, rk, rs = m.get("rec_zysk"), m.get("rec_kurs_2020"), m.get("rec_spy_2020")
        out += [("Brak dyworsyfikacji (przejęć spoza branży)", "dużo przejęć" if m.get("dyworsyfikacja") else "nie", None if m.get("dyworsyfikacja") is None else not m["dyworsyfikacja"]),
                ("Długoterminowy wzrost przychodów 8–18 % rocznie", _p(m.get("rev_cagr5")), None if m.get("rev_cagr5") is None else 0.08 <= m["rev_cagr5"] <= 0.18),
                ("Zysk przetrwał recesję (2009 / 2020: spadek ≤ 25 %)", f"{rz[0]}: {_p(rz[1])}" if rz else "–", None if not rz else rz[1] >= -0.25),
                ("Kurs w krachu 2020 spadł nie bardziej niż S&P 500", f"{_p(rk)} vs {_p(rs)}" if rk is not None and rs is not None else "–", None if rk is None or rs is None else rk >= rs)]
    elif typ == "Szybko rosnąca":
        g3 = m.get("rev_cagr3")
        out += [("Wzrost 20–25 %, a nie podejrzanie szybki (przychody 3 lata 15–35 % rocznie)", _p(g3), None if g3 is None else 0.15 <= g3 <= 0.35),
                ("Ekspansja trwa (faza szybkiej ekspansji)", (faza(m) or ("–",))[0], None if not faza(m) else faza(m)[0] == "Szybka ekspansja"),
                ("Mało analityków śledzi spółkę (≤ 10)", str(m["analitycy"]) if m.get("analitycy") is not None else "–", None if m.get("analitycy") is None else m["analitycy"] <= 10),
                ("Główny produkt to duża część firmy, jest gdzie rosnąć (ocena własna)", "oceń sam", None)]
    elif typ == "Cykliczna":
        out += [("Zapasy nie rosną szybciej niż sprzedaż", f"zapasy {_p(m.get('zapasy_1y'))}, sprzedaż {_p(m.get('rev_1y'))}" if m.get("zapasy_1y") is not None else "–",
                 None if m.get("zapasy_1y") is None or m.get("rev_1y") is None or (m.get("zapasy_przych") or 0) < 0.03 else m["zapasy_1y"] <= m["rev_1y"] + 0.10),
                ("Kupuj w dołku cyklu: zysk spada albo P/E powyżej normy (nie przy szczycie)", f"zysk {_p(m.get('ni_1y'))}", None if m.get("ni_1y") is None else (m["ni_1y"] < 0 or bool(pe and pm and pe > pm))),
                ("Brak gwałtownej rozbudowy mocy (capex ≥ 2× w 2 lata)", "rampa capex" if m.get("rampa_capex") else "nie", not m.get("rampa_capex")),
                ("Nowi konkurenci, ceny surowców, popyt (ocena własna)", "oceń sam", None)]
    elif typ == "Wychodząca z kłopotów":
        dk = m.get("dlug_krotki")
        out += [("Gotówka względem długu (przetrwa bez nowego finansowania)", _usd(nc) + " netto" if nc is not None else "–", None if nc is None else nc > 0 or (m.get("cash") or 0) >= 0.5 * (m.get("debt") or 0)),
                ("Mało długu wymagalnego szybko (≤ 30 % długu)", f"{100 * dk:.0f} % długu" if dk is not None else "brak długu", None if dk is None else dk <= 0.3),
                ("Biznes wraca: sprzedaż w ostatnim kwartale rośnie r/r", _p(m.get("rev_q_yoy")), None if m.get("rev_q_yoy") is None else m["rev_q_yoy"] > 0),
                ("Jak spółka chce się naprawić — cięcie kosztów, sprzedaż części (ocena własna)", "oceń sam", None)]
    elif typ == "Ukryte aktywa":
        out += [("Wartość aktywów względem ceny (gotówka netto ≥ 30 % kapitalizacji lub P/B < 1)", f"gotówka {_p(m.get('net_cash_mc'))}, P/B {m['pb']:.2f}".replace(".", ",") if m.get("pb") else "–",
                 None if m.get("net_cash_mc") is None and not m.get("pb") else ((m.get("net_cash_mc") or 0) >= 0.3 or 0 < (m.get("pb") or 9) < 1)),
                ("Dług nie zjada aktywów (nie rośnie 5 kwartałów z rzędu)", f"rośnie {m['dlug_rosnie_kw']} kw." if m.get("dlug_rosnie_kw") is not None else "–",
                 None if m.get("dlug_rosnie_kw") is None else m["dlug_rosnie_kw"] < 5),
                ("Brak nowych emisji akcji (3 lata ≤ +5 %)", _p(m.get("akcje_3l")), None if m.get("akcje_3l") is None else m["akcje_3l"] <= 0.05)]
    out.append(("Znasz produkt / jesteś klientem i umiesz opowiedzieć historię spółki w 2 minuty (ocena własna)", "oceń sam", None))
    return out


def lynch_cechy(m):
    """Rozdz. 8: 13 cech idealnej spółki (wg Lyncha). Te, których nie da się policzyć, zostają do oceny własnej (None)."""
    inst, an = m.get("inst_proc"), m.get("analitycy")
    return [("Nudna nazwa", "oceń sam", None),
            ("Nudna działalność", "oceń sam", None),
            ("Działalność, która odstrasza (nieprzyjemna, „brudna”)", "oceń sam", None),
            ("Wydzielona ze spółki matki", f"tak ({m['wydzielona'][:4]})" if m.get("wydzielona") else "nie", bool(m.get("wydzielona"))),
            ("Fundusze jej nie mają, analitycy nie śledzą", f"fundusze {100 * inst:.0f} %, analityków {an}" if inst is not None and an is not None else "–",
             None if inst is None or an is None else inst < 0.5 and an <= 10),
            ("Krążą o niej złe plotki (np. o odpadach toksycznych)", "oceń sam", None),
            ("Kojarzy się z czymś przygnębiającym", "oceń sam", None),
            ("Branża bez wzrostu (mniej konkurencji)", "oceń sam", None),
            ("Ma niszę, do której trudno wejść", "oceń sam", None),
            ("Ludzie wciąż kupują jej produkt (zużywalny)", "oceń sam", None),
            ("Korzysta z technologii, zamiast ją sprzedawać", "oceń sam", None),
            ("Zarząd i rada kupują akcje", f"{m['ins_kupujacy']} os. w 12 mies." if m.get("ins_kupujacy") is not None else "–",
             None if m.get("ins_kupujacy") is None else m["ins_kupujacy"] > 0),
            ("Spółka skupuje własne akcje", _p(m.get("akcje_3l"), 1) + " akcji w 3 lata", None if m.get("akcje_3l") is None else m["akcje_3l"] < 0)]


def lynch_unikaj(m):
    """Rozdz. 9: czego unikać. True = w porządku (brak problemu), False = ostrzeżenie."""
    nm = m.get("ni_ttm")
    szept = nm is not None and nm <= 0 and (m.get("ps") or 0) >= 20
    return [("Najgorętsza spółka w gorącej branży (kurs ≥ 2× w rok przy P/E ≥ 50 lub stracie)", "tak" if m.get("goraca") else "nie", not m.get("goraca")),
            ("„Dyworsyfikacja”: przejęcia ≥ 25 % przychodów w 3 lata i wartość firmy rośnie szybciej niż sprzedaż",
             f"przejęcia {_p(m.get('przejecia_3l'), 0).lstrip('+')} przychodów" if m.get("przejecia_3l") is not None else "–", None if m.get("dyworsyfikacja") is None else not m["dyworsyfikacja"]),
            ("„Spółka-szept”: bez zysku, za to z wielką historią (strata i P/S ≥ 20)", f"P/S {m['ps']:.0f}" if m.get("ps") else "–", None if nm is None else not szept),
            ("„Następny Microsoft / następny Walmart”", "oceń sam", None),
            ("Pośrednik zależny od jednego dużego klienta", "oceń sam (raport roczny)", None),
            ("Ekscytująca, modna nazwa", "oceń sam", None)]


def lynch_liczby(m):
    """Rozdz. 13 („Some Famous Numbers”): [(liczba, wartość, ocena True / False / None, komentarz)]."""
    mp, mm = m.get("marza_przed"), m.get("marza_przed_med")
    em, dk = m.get("emerytury_mc"), m.get("dlug_krotki")
    nc_a = m.get("gotowka_na_akcje")
    return [("Udział głównego produktu w sprzedaży", "brak danych o segmentach", None, "sprawdź w raporcie rocznym"),
            ("P/E na tle własnej historii", f"{m['pe']:.1f} vs mediana 5 lat {m['pe_med5']:.1f}".replace(".", ",") if m.get("pe") and m.get("pe_med5") else "–",
             None if not (m.get("pe") and m.get("pe_med5")) else m["pe"] <= m["pe_med5"], "niżej niż zwykle = taniej"),
            ("Gotówka netto na akcję", f"{nc_a:.2f} USD = {100 * m['net_cash_mc']:.0f} % ceny".replace(".", ",", 1) if nc_a is not None and m.get("net_cash_mc") is not None else "–",
             None if m.get("net_cash_mc") is None else m["net_cash_mc"] > 0, "część ceny pokryta gotówką"),
            ("Dług / kapitał i dług krótkoterminowy", (f"D/E {m['de']:.2f}".replace(".", ",") if m.get("de") is not None else "D/E –") + (f", krótkoterminowy {100 * dk:.0f} % długu" if dk is not None else ""),
             None if m.get("de") is None else 0 <= m["de"] < 0.5 and (dk is None or dk <= 0.3), "dług bankowy (wymagalny szybko) groźniejszy niż obligacje"),
            ("Dywidenda", (f"{100 * m['div']:.1f} %".replace(".", ",") if m.get("div") else "brak") + (", bez cięć 5 lat" if m.get("dywidenda_stabilna") else ""),
             None if not m.get("div") else bool(m.get("dywidenda_stabilna")), "u wolno rosnących i stabilnych: czy przetrwa recesję"),
            ("Wartość księgowa (P/B)", f"{m['pb']:.2f}".replace(".", ",") if m.get("pb") else "–", None, "liczy się, co naprawdę jest w aktywach"),
            ("Przepływy pieniężne (P/FCF)", f"{m['pfcf']:.1f}".replace(".", ",") if m.get("pfcf") else "–", None if not m.get("pfcf") else m["pfcf"] <= 20, "wolny przepływ, nie zysk księgowy"),
            ("Zapasy względem sprzedaży", f"zapasy {_p(m.get('zapasy_1y'))}, sprzedaż {_p(m.get('rev_1y'))}" if m.get("zapasy_1y") is not None else "–",
             None if m.get("zapasy_1y") is None or m.get("rev_1y") is None or (m.get("zapasy_przych") or 0) < 0.03 else m["zapasy_1y"] <= m["rev_1y"] + 0.10,
             "zapasy rosnące szybciej = ostrzeżenie (pomijamy, gdy zapasy < 3 % sprzedaży)"),
            ("Zobowiązania emerytalne (niedofinansowanie)", f"deficyt {100 * -em:.1f} % kapitalizacji".replace(".", ",") if em and em < 0 else ("brak deficytu" if em is not None else "brak planu / danych"),
             None if em is None else em > -0.05, "deficyt to dług wobec pracowników"),
            ("Stopa wzrostu i wskaźnik Lyncha z dywidendą", f"prognoza EPS {_p(m.get('eps_next5'))} rocznie" if m.get("eps_next5") is not None else "–", None, "patrz wskaźnik obok"),
            ("Marża przed opodatkowaniem na tle branży", f"{100 * mp:.1f} % vs mediana {100 * mm:.1f} %".replace(".", ",") if mp is not None and mm is not None else (_p(mp) if mp is not None else "–"),
             None if mp is None or mm is None else mp >= mm, "w złych czasach przetrwa ta z wyższą marżą")]


_NP = "niepotwierdzony"
TEST_LYNCH = {
    ("Szybko rosnąca", "Faza szybkiej ekspansji trwa"): _NP,
    ("Szybko rosnąca", "Sprzedaż nie hamuje 2 kwartały z rzędu"): _NP,
    ("Szybko rosnąca", "P/E nie jest absurdalnie wysokie względem historycznego wzrostu (PEG-H < 2)"): _NP,
    ("Szybko rosnąca", "Zapasy nie rosną szybciej niż sprzedaż"): _NP,
    ("Stabilnie rosnąca", "P/E nie odbiegło wysoko od normalnego (≤ 1,3 × mediana z 5 lat)"): _NP,
    ("Stabilnie rosnąca", "Wzrost przychodów nie hamuje (ostatni rok ≥ średnia 5 lat − 5 pp)"): _NP,
    ("Stabilnie rosnąca", "Fundamenty nie słabną 2 lata z rzędu"): _NP,
    ("Wolno rosnąca", "Sprzedaż nie spada 2 lata z rzędu (utrata rynku)"): "potwierdzony",
    ("Wolno rosnąca", "Dywidenda rośnie 5 lat z rzędu"): "potwierdzony",                       # etap 93: +10,8 pp w 3 lata
    ("Stabilnie rosnąca", "Wysoka marża netto (górna 1/3 stabilnie rosnących)"): "potwierdzony",  # etap 93: +28 pp w 3 lata
    ("Cykliczna", "Zapasy nie rosną szybciej niż sprzedaż (koniec cyklu)"): _NP,
    ("Cykliczna", "Brak gwałtownej rozbudowy mocy (capex ≥ 2× w 2 lata)"): _NP,
    ("Cykliczna", "Sprzedaż w ostatnim kwartale rośnie r/r"): _NP,
    ("Cykliczna", "Niskie P/E nie przy zysku na szczycie (zysk +50 % r/r i P/E w dolnej połowie)"): _NP,
}


# --- strategie z badania -----------------------------------------------------------------------------------------
def strategie(m, sektor):
    """{nazwa: [(kryterium, wartość, spełnione)]}."""
    wykl = sektor in SEKTORY_WYKL
    zl = f" (z {W_LAT(m)} lat)" if m.get("hist_lat") else ""     # młoda spółka: z dostępnych lat
    lr = [("Przychody 5 lat > +50 %" + zl, m.get("rev_5y"), _gt(m.get("rev_5y"), 0.5)),
          ("Przychody 1 rok > 5 %", m.get("rev_1y"), _gt(m.get("rev_1y"), 0.05)),
          ("Zysk 1 rok > 5 %", m.get("ni_1y"), _gt(m.get("ni_1y"), 0.05)),
          ("ROE > 15 %", m.get("roe"), _gt(m.get("roe"), 0.15)),
          ("Dług / kapitał 0–1", m.get("de"), m.get("de") is not None and 0 <= m["de"] < 1),
          ("FCF > 0", m.get("fcf_ttm"), _gt(m.get("fcf_ttm"), 0)),
          ("PEG-H 0–2" + (" (nie dotyczy cyklicznych)" if cykliczna(m) else ""), m.get("peg_h"),
           m.get("peg_h") is not None and 0 < m["peg_h"] < 2 and not cykliczna(m))]   # historyczne tempo EPS; PEG nie jest punktowany u spółek cyklicznych
    jak = [("Przychody 5 lat > 8 %/rok" + zl, m.get("rev_cagr5"), _gt(m.get("rev_cagr5"), 0.08)),
           ("Dług / kapitał 0–1", m.get("de"), m.get("de") is not None and 0 <= m["de"] < 1),
           ("FCF > 0", m.get("fcf_ttm"), _gt(m.get("fcf_ttm"), 0)),
           ("ROE > 15 %", m.get("roe"), _gt(m.get("roe"), 0.15)),
           ("ROA > 10 %", m.get("roa"), _gt(m.get("roa"), 0.10)),
           (f"ROE wyższe niż {_ile_lat(m.get('roe_wcz_lat') or 3)} temu",
            m.get("roe_wcz"), m.get("roe_sec") is not None and m.get("roe_wcz") is not None and m["roe_sec"] > m["roe_wcz"]),
           ("ROCE > 15 %", m.get("roce"), _gt(m.get("roce"), 0.15))]
    kon = [("Przychody > 10 % w ≥ 3 z 5 lat" + (f" (przeliczone z {m['rev_lata_n']} lat)" if m.get("rev_lata_n") else ""), m.get("rev_lata_10"), m.get("rev_lata_10") is not None and m["rev_lata_10"] >= 3),
           ("Dług / kapitał 0–1", m.get("de"), m.get("de") is not None and 0 <= m["de"] < 1),
           ("FCF > 0", m.get("fcf_ttm"), _gt(m.get("fcf_ttm"), 0))]
    zys = [("ROE > 15 %", m.get("roe"), _gt(m.get("roe"), 0.15)),
           ("ROA > 10 %", m.get("roa"), _gt(m.get("roa"), 0.10)),
           (f"ROE wyższe niż {_ile_lat(m.get('roe_wcz_lat') or 3)} temu", m.get("roe_wcz"),
            m.get("roe_sec") is not None and m.get("roe_wcz") is not None and m["roe_sec"] > m["roe_wcz"]),
           ("ROCE ≥ 30 %", m.get("roce"), m.get("roce") is not None and m["roce"] >= 0.30)]
    prz = [("Przepływy operacyjne ≥ 30 % długu", m.get("ocf_dlug"), m.get("ocf_dlug") is not None and m["ocf_dlug"] >= 0.30),
           ("Capex < 35 % przepływów operacyjnych", m.get("capex_ocf"), m.get("capex_ocf") is not None and m["capex_ocf"] < 0.35),
           ("Skup akcji netto > 2 % kapitalizacji (12 mies.)", m.get("skup_netto_mc"), _gt(m.get("skup_netto_mc"), 0.02)),
           ("Wolne przepływy > 12 % aktywów", m.get("fcf_aktywa"), _gt(m.get("fcf_aktywa"), 0.12))]
    duz = [("Kapitalizacja ≥ 100 mld USD", m.get("mcap"), _gt(m.get("mcap"), 100e9 - 1)),
           ("Przychody rosły w ≥ 8 z 10 lat", m.get("przych_lata_wzrostu_10"), (m.get("przych_lata_wzrostu_10") or 0) >= 8),
           ("Przychody ≥ 2 × w 10 lat", m.get("przych_10l"), _gt(m.get("przych_10l"), 2 - 1e-9)),
           ("ROE > 15 %", m.get("roe"), _gt(m.get("roe"), 0.15)),
           ("FCF > 0", m.get("fcf_ttm"), _gt(m.get("fcf_ttm"), 0)),
           ("Dług / kapitał 0–1", m.get("de"), m.get("de") is not None and 0 <= m["de"] < 1)]
    out = {"Jakość (7 kryteriów)": jak, "Konsekwentny wzrost": kon, "Duży zwycięzca (10+ lat)": duz,
           "Zyskowność (4 kryteria)": zys, "Przepływy pieniężne (4 kryteria)": prz}
    if not wykl:
        out = {"7/7 (niskie ryzyko)": lr, **out}
    return out


def _gt(x, prog):
    return x is not None and x > prog


# --- wycena: PEG i DCF ---------------------------------------------------------------------------------------------
def peg_scenariusze(pe, g):
    """Bear / base / bull: wzrost EPS ×0,67 / ×1 / ×1,26 -> PEG."""
    if not pe or pe <= 0 or not g or g <= 0:
        return None
    return {k: dict(g=g * f, peg=pe / (100 * g * f)) for k, f in (("bear", 0.67), ("base", 1.0), ("bull", 1.26))}


def dcf(przychody, marza, g, akcje, gotowka=0.0, dlug=0.0, r=DCF["r"], tg=DCF["tg"], lata=DCF["lata"], wygaszanie=DCF["wygaszanie"]):
    """Wartość na akcję: przychody rosną `g` przez `lata`, potem wzrost liniowo spada do `tg` przez `wygaszanie` lat;
    FCF = przychody × marża; wartość końcowa FCF × (1 + tg) / (r − tg); (suma PV + gotówka − dług) / akcje."""
    if not przychody or przychody <= 0 or marza is None or marza <= 0 or not akcje or akcje <= 0 or r <= tg:
        return None
    pv, rev = 0.0, przychody
    n = lata + wygaszanie
    for t in range(1, n + 1):
        gt = g if t <= lata else g + (tg - g) * (t - lata) / wygaszanie
        rev *= 1 + gt
        pv += rev * marza / (1 + r) ** t
    pv += rev * marza * (1 + tg) / (r - tg) / (1 + r) ** n
    return (pv + (gotowka or 0) - (dlug or 0)) / akcje


def odsetki_przych(m):
    """Odsetki po podatku jako udział w przychodach (12 mies.): odsetki × (1 − stopa podatku 10–30 %, brak → 21 %) ÷ przychody; zapisuje m["odsetki_przych"]."""
    o, rv = m.get("odsetki_ttm"), m.get("rev_ttm")
    if not o or not rv or rv <= 0:
        m["odsetki_przych"] = 0.0
        return 0.0
    t = m.get("stopa_pod")
    t = 0.21 if t is None else max(0.10, min(0.30, t))
    m["odsetki_przych"] = abs(o) * (1 - t) / rv
    return m["odsetki_przych"]


def dcf_domyslne(m, hist=None):
    """Założenia domyślne (ostrożne): wzrost przychodów = mniejszy z (CAGR przychodów 3 lat, prognoza EPS 5 lat), w [0, 25 %];
    marża FCFF = mediana z marży (FCF − SBC + odsetki po podatku) z ostatnich 12 mies. i rocznych z ostatnich 5 lat, w [0, 60 %]."""
    gs = [x for x in (m.get("rev_cagr3") if m.get("rev_cagr3") is not None else m.get("rev_cagr5"), m.get("eps_next5")) if x is not None]
    g = max(0.0, min(0.25, min(gs))) if gs else None
    # marże FCF po odjęciu wynagrodzeń w akcjach (SBC): FCF − SBC (ostrożniej; SBC to realny koszt dla akcjonariuszy)
    sbc_m = m.get("sbc_przych") or 0.0
    # FCFF (przepływy dla wszystkich finansujących, jak w podręczniku): przepływy operacyjne są już po zapłaconych odsetkach, a dług odejmujemy
    # od wartości — więc dodajemy odsetki po podatku (inaczej koszt długu liczony dwa razy); udział w przychodach z ostatnich 12 mies.
    ods_m = odsetki_przych(m)
    mz = [m["fcf_margin"] - sbc_m + ods_m] if m.get("fcf_margin") is not None else []
    rt = m.get("rev_ttm")
    for row in (hist or {}).get("y", [])[-5:]:
        rev, fcf = row[1], row[3]
        sbc = row[4] if len(row) > 4 and row[4] is not None else (sbc_m * rev if rev else 0)
        if rev and fcf is not None and rev > 0 and (not rt or 0.3 < rev / rt < 2):   # pomijamy lata z nieporównywalnymi przychodami
            mz.append((fcf - sbc) / rev + ods_m)
    mz = sorted(mz)
    mz = max(0.0, min(0.60, mz[len(mz) // 2])) if mz else None
    return g, mz


def dcf_wejscie(m, hist=None):
    """Przychody i marża FCF do DCF z kontrolą zgodności z Finviz: gdy przychody SEC (12 mies.) różnią się od Finviz (kapitalizacja ÷ P/S) o > 25 %
    (np. raport roczny spółki zagranicznej sprzed roku, przychody z akcyzą, zły znacznik) — przychody z Finviz; gdy FCF z SEC różni się od Finviz
    (kapitalizacja ÷ P/FCF) ponad 2 × (np. brak znacznika nakładów na flotę URI, ramię finansowe GM / DE) — marża FCF z Finviz, bez historii.
    Zwraca (przychody, g, marża, uwagi)."""
    g, mz = dcf_domyslne(m, hist)
    rev, uw = m.get("rev_ttm"), []
    rev_fv = m["mcap"] / m["ps"] if m.get("mcap") and m.get("ps") and m["ps"] > 0 else None
    if rev_fv and (not rev or not 0.8 <= rev / rev_fv <= 1.25):
        uw.append(f"przychody z Finviz ({rev_fv / 1e9:.1f} mld USD; SEC: {rev / 1e9:.1f} mld)" if rev else "przychody z Finviz (brak w SEC)")
        rev = rev_fv
    fcf_fv = m["mcap"] / m["pfcf"] if m.get("mcap") and m.get("pfcf") and m["pfcf"] > 0 else None
    f_sec = m.get("fcf_ttm")
    if fcf_fv and rev and (f_sec is None or f_sec <= 0 or not 0.5 <= f_sec / fcf_fv <= 2):
        nowa = max(0.0, min(0.60, fcf_fv / rev - (m.get("sbc_przych") or 0.0) + (m.get("odsetki_przych") or 0.0)))
        if f_sec is not None and f_sec > 0:
            uw.append(f"marża FCF z Finviz {100 * nowa:.1f} % (SEC: FCF {f_sec / 1e9:.1f} mld vs Finviz {fcf_fv / 1e9:.1f} mld)")
            mz = nowa
        elif mz is None or mz <= 0:
            mz = nowa
    return rev, g, mz, uw


def dcf_scenariusze(m, hist=None, sektor=None):
    if sektor == "Financial":            # banki / ubezpieczyciele: wolne przepływy nie mierzą wartości (depozyty, rezerwy) — bez DCF
        return None
    rev, g, mz, uw = dcf_wejscie(m, hist)
    m["dcf_rev"], m["dcf_uwagi"], m["dcf_g"], m["dcf_marza"] = rev, uw or None, g, mz     # założenia także dla karty, gdy DCF pominięty
    if g is None or not mz:
        if g is not None and mz is not None:
            m["dcf_brak"] = "marża wolnych przepływów po odjęciu wynagrodzeń w akcjach ≤ 0 (duże inwestycje lub SBC) — DCF pominięty"
        return None
    m["dcf_dlug"] = (m.get("debt") or 0) + (m.get("leasing") or 0)        # dług + leasing operacyjny
    a = (rev, m.get("shares"), m.get("cash") or 0, m["dcf_dlug"])
    out = {}
    for k, fg, fm in (("bear", 0.6, 0.85), ("base", 1.0, 1.0), ("bull", 1.2, 1.1)):
        v = dcf(a[0], mz * fm, g * fg, a[1], a[2], a[3])
        out[k] = dict(g=g * fg, marza=mz * fm, wartosc=v)
    if out["base"]["wartosc"] is not None and out["base"]["wartosc"] <= 0:   # np. GM: dług banku w grupie > wartość przepływów — DCF bez sensu
        m["dcf_brak"] = "wartość DCF ujemna (dług z leasingiem większy niż wartość przepływów, np. bank w grupie) — DCF pominięty"
        return None
    return out if out["base"]["wartosc"] else None


ETYKIETY = [(0.40, "Bardzo tania"), (0.15, "Niedowartościowana"), (-0.15, "Wyceniona uczciwie"), (-0.40, "Droga"), (-9, "Bardzo droga")]


PEG_PROGI = [(0.5, "Bardzo tania"), (1, "Niedowartościowana"), (2, "Wyceniona uczciwie"), (3, "Droga")]


def etykieta(pot, peg=None):
    """Etykieta wyceny: najpierw PEG (użytkownik: „na pierwszym planie PEG”; < 0,5 / < 1 / < 2 / < 3 / ≥ 3), zapas: potencjał DCF."""
    if peg is not None and peg > 0:
        return next((t for p, t in PEG_PROGI if peg < p), "Bardzo droga")
    if pot is not None:
        return next(t for p, t in ETYKIETY if pot >= p)
    return None

