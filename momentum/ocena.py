"""Ocena fundamentalna spółki: Quality, Growth i Valuation; percentyle względem całego uniwersum.
Momentum jest liczone osobno jako pomocnicze potwierdzenie. Funkcje czyste, bez sieci."""
import datetime as dt
import math
from . import fundamenty as F


# pola `m`, których nic nie czyta (metoda.py, JS, HTML) — nie trafiają do kart
M_NIEUZYWANE = frozenset(("akcje_zr", "business_quality", "capex_ocf", "capex_przych", "dcf", "dcf_brak", "dcf_dlug", "dcf_g", "dcf_marza", "dcf_pot", "dcf_rev", "dcf_uwagi", "dlug_rosnie_kw", "dyworsyfikacja", "emerytury_mc", "eps_growth_cagr3_median", "eps_growth_consistency", "eps_norm_cagr3", "eps_norm_source", "eps_ny", "eps_positive", "equity", "fcf_aktywa", "fcf_conversion_5y", "fcf_margin_5y", "fcf_positive_rate5", "fcf_roic_5y", "goodwill_3l", "gotowka_na_akcje", "gross_margin_5y", "gross_profit_assets", "kapital_3l", "marza_przed", "ni_norm", "nonop_ttm", "ocf_ttm", "odsetki_przych", "odsetki_ttm", "oper_margin_5y", "pb", "pc", "pe_med5", "pe_norm_score", "peg_h", "peg_h_windows", "przych_10l", "przych_lata_wzrostu_10", "przysp", "qr", "rampa_capex", "rec_zysk", "rev_ps_cagr3", "rev_q_yoy", "rev_q_yoy3", "roe_wcz_lat", "roic_fv", "roznica_norm", "sales_ps_accel", "sbc_przych", "sbc_ttm", "stopa_pod", "wiarygodnosc", "zapasy_1y", "zapasy_przych", "zmiennosc_zysku", "zysk_dodatni_lata", "zysk_dolek_3l", "zysk_poprawa"))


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
    ch = {k: F.polacz(ex[k], F.chwilowe) for k in ("cash", "sti", "eq", "assets", "lc", "aobr", "nal", "zapasy", "zob", "pasywa", "skarb", "dlug_dl", "emerytury", "emer_zob", "goodwill", "ppe", "wnip", "re", "odr", "rpo") if ex.get(k)}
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
        m["net_cash"] = m["cash"] - m["debt"] if m["cash"] is not None and m["debt"] is not None else None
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
    if ot and m.get("equity") is not None and m.get("debt") is not None:
        ic = m["equity"] + m["debt"] - (m.get("cash") or 0)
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
    yr = {k: F.polacz(ex[k], F.roczne, k == "rev" and not ex.get("rev_bank")) for k in ("rev", "ni", "ocf", "capex", "sbc", "op", "da", "skup", "dyw", "gp", "sga", "sm", "ga", "koszt", "odsetki", "przejecia", "przed_pod", "podatek", "rd") if ex.get(k)}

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
    for e, r in (yr.get("rev") or {}).items():       # zysk brutto = przychody − koszt, gdy brak GrossProfit (GOOGL, V, COST)
        k_ = (yr.get("koszt") or {}).get(e)
        if e not in (yr.get("gp") or {}) and k_ and k_ > 0 and r:
            yr.setdefault("gp", {})[e] = r - k_
    # Lata obrotowe: przychody, zysk, FCF, SBC, zysk operacyjny, skup, dywidendy,
    # akcje, rozwodnione akcje, wydatki na przejęcia i marża brutto (indeksy 0–11).
    cx_q = F.polacz(ex["capex"], F.kwartalne) if ex.get("capex") else {}

    def capex_roku(e):
        """Capex roku obrotowego; brak tagu rocznego -> suma 4 kwartałów kończących się w jego końcu; inaczej None (brak danych to nie capex 0)."""
        ya = yr.get("capex") or {}
        if e in ya:
            return ya[e]
        z = [d for d in cx_q if -20 <= (F.D(e) - F.D(d)).days <= 300]
        if len(z) == 4 and 330 <= (F.D(max(z)) - F.D(min(z))).days + 91 <= 400:
            return sum(cx_q[d] for d in z)
        return None
    def sga_roku(e):
        """SG&A roku: jedna linia albo suma sprzedaży i ogólnego zarządu (Beneish)."""
        if yr.get("sga", {}).get(e) is not None:
            return yr["sga"][e]
        sm_, ga_ = yr.get("sm", {}).get(e), yr.get("ga", {}).get(e)
        return sm_ + ga_ if sm_ is not None and ga_ is not None else None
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
                                                            **{k: ch.get(k) or {} for k in ("assets", "eq", "aobr", "lc", "nal", "cash", "zob", "ppe", "wnip", "re", "odr", "rpo", "zapasy")},
                                                            "goodwill": ch.get("goodwill") or {}})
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
        invested_y = equity_y + debt_y - cash_y - short_investments if equity_y is not None and debt_y is not None else None
        invested_prev = None
        if previous_year is not None and invested_y is not None:
            previous_date = previous_point[0] if previous_point else None
            if previous_date:
                debt_prev = (F.dlug(ex.get("debt", {}), previous_date) or 0.0) if ex.get("debt") else 0.0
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
        # kolumny 14–16 (grudzień 2026, ocena jakości USA): R&D, SG&A, amortyzacja (D&A)
        row.extend([_r(yr.get("rd", {}).get(row[0]), 0), _r(sga_roku(row[0]), 0), _r(yr.get("da", {}).get(row[0]), 0)])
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
    if m.get("ebitda_ttm") and m["ebitda_ttm"] > 0 and m.get("debt") is not None:
        net_debt = m["debt"] - (m.get("cash") or 0)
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
        if not interest_ttm and ex.get("odsetki") and rt:    # tylko raport roczny (CAT, WM): ostatni rok sprzed ≤ 400 dni
            ya = F.polacz(ex["odsetki"], F.roczne)
            if ya and (F.D(rt[-1][0]) - F.D(list(ya)[-1])).days <= 400:
                interest_ttm = abs(list(ya.values())[-1])
        # 50 („nie ma czym się martwić”) tylko dla spółki bez długu; dług bez znanych odsetek = brak danych
        m["interest_coverage"] = (min(50.0, max(0.0, m["op_ttm"]) / interest_ttm) if interest_ttm > 0 else 0.0 if m["op_ttm"] <= 0
                                  else 50.0 if m.get("debt") == 0 else None)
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







































