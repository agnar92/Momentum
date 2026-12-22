"""Fundamenty spółki z SEC companyfacts i wskaźniki strony „Fundamenta — jakość vs wycena” (czyste funkcje, bez sieci).

Wyciąg z companyfacts (`wyciag`) -> serie kwartalne (przychody, zysk netto, zysk operacyjny, przepływy operacyjne, nakłady inwestycyjne)
i bilansowe (gotówka, dług, kapitał własny, aktywa, zobowiązania bieżące, liczba akcji). Kwartały: wartości 3-miesięczne, a brakujące
(zwykle 4. kwartał i kwartalne przepływy pieniężne) z różnic narastających wartości tego samego roku obrotowego (6 / 9 / 12 mies. minus
poprzednia). Wartość z pierwszego złożenia (bez późniejszych korekt) — tak jak w badaniu (research/)."""
import datetime as dt

def D(s):
    return dt.date.fromisoformat(s)

TAGI = {
    "rev": ("USD", ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                    "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
                    "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue", "OperatingLeaseLeaseIncome"]),
    "ni": ("USD", ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]),
    "op": ("USD", ["OperatingIncomeLoss"]),
    "da": ("USD", ["DepreciationDepletionAndAmortization", "DepreciationDepletionAndAmortizationPropertyPlantAndEquipment", "DepreciationAmortizationAndAccretionNet",
                 "DepreciationAndAmortization", "DepreciationAmortizationAndOther", "Depreciation"]),
    "gp": ("USD", ["GrossProfit"]),
    "ocf": ("USD", ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]),
    "capex": ("USD", ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
                       "SegmentExpenditureAdditionToLongLivedAssets"]),   # ostatni zapas: URI od 2025 tylko w nocie o segmentach
    "sbc": ("USD", ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"]),
    "skup": ("USD", ["PaymentsForRepurchaseOfCommonStock"]),
    "emisja": ("USD", ["ProceedsFromIssuanceOfCommonStock"]),
    "dyw": ("USD", ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"]),
    # do zysku znormalizowanego (bez zysków z inwestycji i innych pozycji nieoperacyjnych)
    "nonop": ("USD", ["NonoperatingIncomeExpense"]),
    "odsetki": ("USD", ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestAndDebtExpense",
                        "InterestExpenseOperating", "InterestPaidNet", "InterestPaid"]),   # ostatnie dwa: odsetki zapłacone (CAT, WM, MELI)
    "przed_pod": ("USD", ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                          "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"]),
    "podatek": ("USD", ["IncomeTaxExpenseBenefit"]),
    "eps": ("USD/shares", ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"]),
    # Buffett (etap 111): koszty sprzedaży i ogólnego zarządu (SG&A) — razem albo w dwóch częściach
    "sga": ("USD", ["SellingGeneralAndAdministrativeExpense"]),
    "sm": ("USD", ["SellingAndMarketingExpense"]),
    "ga": ("USD", ["GeneralAndAdministrativeExpense"]),
    "koszt": ("USD", ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"]),
    "przejecia": ("USD", ["PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesGross"]),   # Lynch: „dyworsyfikacja”   # zysk brutto = przychody − koszt, gdy brak GrossProfit (NFLX, GOOGL)
    # ocena jakości USA (grudzień 2026): intensywność R&D (Mohanram 2005)
    "rd": ("USD", ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
                 "ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost"]),
}
CHWILE = {
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "Cash"],
    "sti": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "DebtSecuritiesCurrent"],
    "eq": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "assets": ["Assets"],
    "lc": ["LiabilitiesCurrent"],
    "lease": ["OperatingLeaseLiability"],
    "lease_nc": ["OperatingLeaseLiabilityNoncurrent"],
    "lease_c": ["OperatingLeaseLiabilityCurrent"],
    "aobr": ["AssetsCurrent"],                         # krok „Sprawozdania”: wskaźnik płynności bieżącej
    "nal": ["AccountsReceivableNetCurrent"],
    "zapasy": ["InventoryNet"],                        # Lynch: zapasy rosnące szybciej niż sprzedaż = ostrzeżenie
    # Buffett (etap 111): zobowiązania ogółem, akcje własne, dług długoterminowy
    "zob": ["Liabilities"],
    "pasywa": ["LiabilitiesAndStockholdersEquity"],
    "skarb": ["TreasuryStockValue", "TreasuryStockCommonValue"],
    "dlug_dl": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebt", "SeniorNotes"],   # VRSN: SeniorNotes
    # Lynch, „liczby, które się liczą”: niedofinansowane zobowiązania emerytalne (ujemny stan = deficyt), wartość firmy z przejęć
    "emerytury": ["DefinedBenefitPlanFundedStatusOfPlan"],
    "emer_zob": ["DefinedBenefitPensionPlanLiabilitiesNoncurrent", "PensionAndOtherPostretirementDefinedBenefitPlansLiabilitiesNoncurrent"],   # zobowiązanie (dodatnie)
    "goodwill": ["Goodwill"],
    # ocena jakości USA (grudzień 2026): Beneish (PP&E), Altman (zyski zatrzymane), wartości niematerialne, przychody przyszłe
    "ppe": ["PropertyPlantAndEquipmentNet", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization"],
    "wnip": ["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"],
    "re": ["RetainedEarningsAccumulatedDeficit"],
    "odr": ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"],
    "rpo": ["RevenueRemainingPerformanceObligation"],
}
# emitenci zagraniczni (20-F) raportujący w MSSF: te same klucze, tagi ifrs-full (tylko lata obrotowe; kwartałów 6-K nie ma w XBRL)
TAGI_IFRS = {
    "rev": ["Revenue", "RevenueFromContractsWithCustomers", "RevenueFromSaleOfGoods"],
    "ni": ["ProfitLossAttributableToOwnersOfParent", "ProfitLoss"],
    "op": ["ProfitLossFromOperatingActivities"],
    "da": ["DepreciationAndAmortisationExpense", "DepreciationDepletionAndAmortisationExpense", "DepreciationAmortisationAndImpairmentExpense"],
    "gp": ["GrossProfit"],
    "ocf": ["CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities", "PurchaseOfPropertyPlantAndEquipment",
              "PurchaseOfPropertyPlantAndEquipmentIntangibleAssetsOtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets"],
    "sbc": ["AdjustmentsForSharebasedPayments"],
    "skup": ["PaymentsToAcquireOrRedeemEntitysShares"],
    "emisja": ["ProceedsFromIssuingShares"],
    "dyw": ["DividendsPaidClassifiedAsFinancingActivities", "DividendsPaid"],
    "odsetki": ["FinanceCosts"],
    "przed_pod": ["ProfitLossBeforeTax"],
    "podatek": ["IncomeTaxExpenseContinuingOperations"],
    "eps": ["DilutedEarningsLossPerShare", "BasicAndDilutedEarningsLossPerShare", "BasicEarningsLossPerShare"],
    "sm": ["DistributionCosts", "SellingExpense"],
    "ga": ["AdministrativeExpense"],
    "koszt": ["CostOfSales"],
    "przejecia": ["CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities"],
    "rd": ["ResearchAndDevelopmentExpense"],
}
CHWILE_IFRS = {
    "cash": ["CashAndCashEquivalents"],
    "eq": ["EquityAttributableToOwnersOfParent", "Equity"],
    "assets": ["Assets"],
    "lc": ["CurrentLiabilities"],
    "aobr": ["CurrentAssets"],
    "nal": ["CurrentTradeReceivables", "TradeAndOtherCurrentReceivables"],
    "lease": ["LeaseLiabilities"],
    "zapasy": ["Inventories"],
    "zob": ["Liabilities"],
    "skarb": ["TreasuryShares"],
    "dlug_dl": ["NoncurrentPortionOfNoncurrentBorrowings", "LongtermBorrowings"],
    "goodwill": ["Goodwill"],
    "ppe": ["PropertyPlantAndEquipment"],
    "wnip": ["IntangibleAssetsOtherThanGoodwill"],
    "re": ["RetainedEarnings"],
    "odr": ["CurrentContractLiabilities"],
}
DLUG = ["LongTermDebtNoncurrent", "LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings", "CommercialPaper",
        "LongTermDebtAndCapitalLeaseObligations", "LongTermDebtAndCapitalLeaseObligationsCurrent", "LongTermDebt",
        "DebtLongtermAndShorttermCombinedAmount"]
# dług raportowany tylko w podziale na instrumenty (REIT-y, ubezpieczyciele): sumy wewnątrz grupy, bierzemy największą grupę (grupy się pokrywają)
DLUG_GRUPY = [("NotesPayable", "LoansPayable", "LineOfCredit"),
              ("SecuredDebt", "UnsecuredDebt", "OtherLongTermDebt", "LineOfCredit"),
              ("SecuredDebt", "SeniorNotes", "SeniorLongTermNotes", "OtherBorrowings", "ConvertibleDebt", "LineOfCredit"),
              ("ConvertibleDebtNoncurrent",), ("ConvertibleLongTermNotesPayable",)]
DLUG += sorted({t for g in DLUG_GRUPY for t in g})
# capex spółek nieruchomościowych, gdy brak zwykłego tagu: zakupy (te same kwoty pod różnymi nazwami -> największa) + budowa + ulepszenia
NIERUCHOMOSCI = [("PaymentsToAcquireRealEstate", "PaymentsToAcquireCommercialRealEstate", "PaymentsToAcquireRealEstateHeldForInvestment",
                  "PaymentsToAcquireAndDevelopRealEstate", "PaymentsToAcquireRealEstateAndRealEstateJointVentures"),
                 ("PaymentsToDevelopRealEstateAssets",), ("PaymentsForCapitalImprovements",), ("PaymentsForTenantImprovements",),
                 # ropa i gaz (FANG, SM): tak samo jak nieruchomości — własne nazwy zamiast zwykłego capexu
                 ("PaymentsToAcquireOilAndGasPropertyAndEquipment", "PaymentsToExploreAndDevelopOilAndGasProperties"), ("PaymentsToAcquireOilAndGasProperty",)]


CAPEX_OGOLNE = ("PaymentsToAcquireOtherProductiveAssets", "PaymentsToAcquireOtherPropertyPlantAndEquipment", "PaymentsToAcquireMachineryAndEquipment",
                "PaymentsForConstructionInProcess", "PaymentsToAcquireWaterAndWasteWaterSystems")


def capex_nieruchomosci(g, cur):
    okresy = {}
    for nr, grupa in enumerate(NIERUCHOMOSCI):
        for t in grupa:
            for x in sorted((g.get(t) or {}).get("units", {}).get(cur, []), key=lambda x: x["filed"]):
                if "start" in x:
                    okresy.setdefault((x["start"], x["end"]), {}).setdefault(nr, {}).setdefault(t, (x["val"], x["filed"]))
    return [[s, e, sum(max(v for v, _ in c.values()) for c in o.values()), min(f for c in o.values() for _, f in c.values())]
            for (s, e), o in okresy.items()]




def kwartalne(rows):
    """[[start, end, val, filed], ...] -> {end: val} kwartały (80-120 dni: także 16-tygodniowe kwartały COST / PEP / KR) z wartości kwartalnych
    i różnic narastających w roku obrotowym."""
    pierwsze = {}
    for s, e, v, f in rows:
        k = (s, e)
        if k not in pierwsze or f < pierwsze[k][1]:
            pierwsze[k] = (v, f)
    q = {}
    # błąd w XBRL spółki (AZZ, 2024-02-29: wartość 3-mies. = cały rok obrotowy) — taki „kwartał” pomijamy, policzy się z różnicy rok − 9 mies.
    rok = {e: v for (s, e), (v, _) in pierwsze.items() if 350 <= (D(e) - D(s)).days <= 380}
    for (s, e), (v, _) in pierwsze.items():
        if 80 <= (D(e) - D(s)).days <= 120 and not (e in rok and v and abs(v - rok[e]) <= 1e-3 * abs(v)):
            q.setdefault(e, v)
    grupy = {}
    for (s, e), (v, _) in pierwsze.items():
        n = (D(e) - D(s)).days
        if 80 <= n <= 380:
            grupy.setdefault(s, []).append((e, n, v))
    for s, lst in grupy.items():
        lst.sort()
        for (e0, n0, v0), (e1, n1, v1) in zip(lst, lst[1:]):
            if 80 <= n1 - n0 <= 120 and e1 not in q:
                q[e1] = v1 - v0
    # brakujący PIERWSZY kwartał roku: narastająco (np. 6 mies.) minus kwartał kończący się tego samego dnia (np. ALNY: raport za I kw. 2026 bez tagu
    # 3-miesięcznego, a w raporcie półrocznym są 6 mies. i II kw.) — reszta to I kwartał, kończy się dzień przed początkiem znanego kwartału
    kw = {(s, e): v for (s, e), (v, _) in pierwsze.items() if 80 <= (D(e) - D(s)).days <= 120}
    for (s, e), (v, _) in pierwsze.items():
        if (D(e) - D(s)).days <= 120:
            continue
        for (s2, e2), v2 in kw.items():
            if e2 == e and s2 > s:
                e_ = (D(s2) - dt.timedelta(days=1)).isoformat()
                if 80 <= (D(e_) - D(s)).days <= 120 and e_ not in q:
                    q[e_] = v - v2
    # brakujący ŚRODKOWY kwartał: narastająco za 9 mies. minus I kw. (ten sam początek) minus III kw. (kończy się z 9 mies.) — URI, EIX, DOW 2026
    # (w raporcie za III kw. są tylko 9 mies. i 3 mies., raportu za II kw. brak w companyfacts; audyt drugiego modelu, grudzień 2026)
    for (s, e), (v, _) in pierwsze.items():
        if not 250 <= (D(e) - D(s)).days <= 290:
            continue
        q1 = [(e1, v1) for (s1, e1), v1 in kw.items() if s1 == s]
        q3 = [(s3, v3) for (s3, e3), v3 in kw.items() if e3 == e and s3 > s]
        if len(q1) == 1 and len(q3) == 1:
            e2 = (D(q3[0][0]) - dt.timedelta(days=1)).isoformat()
            if 80 <= (D(e2) - D(q1[0][0])).days <= 120 and e2 not in q:
                q[e2] = v - q1[0][1] - q3[0][1]
    return dict(sorted(q.items()))


def ttm(q):
    """{end: val} kwartały -> [(end, suma 4 kolejnych)] (odstępy 75-125 dni, razem 350-380 dni)."""
    e = sorted(q)
    out = []
    for i in range(3, len(e)):
        z = e[i - 3:i + 1]
        if all(75 <= (D(z[k + 1]) - D(z[k])).days <= 125 for k in range(3)) and 250 <= (D(z[-1]) - D(z[0])).days <= 300:
            out.append((z[-1], sum(q[x] for x in z)))
    return out


def roczne(rows):
    """Wartości roczne (350-380 dni) z pierwszego złożenia: {end: val}."""
    out = {}
    for s, e, v, f in sorted(rows, key=lambda r: r[3]):
        if 350 <= (D(e) - D(s)).days <= 380:
            out.setdefault(e, v)
    return dict(sorted(out.items()))


def chwilowe(rows):
    """[[end, val, filed]] -> {end: val} (pierwsze złożenie)."""
    out = {}
    for e, v, f in sorted(rows, key=lambda r: r[2]):
        out.setdefault(e, v)
    return dict(sorted(out.items()))


def _waluta(g, tags):
    """Waluta sprawozdań: jednostka (kod ISO) z największą liczbą wierszy przychodów (np. ASML: EUR w us-gaap, TSM: TWD w ifrs-full)."""
    licz = {}
    for t in tags:
        for u, rows in (g.get(t) or {}).get("units", {}).items():
            if len(u) == 3 and u.isalpha() and u.isupper():
                licz[u] = licz.get(u, 0) + len(rows)
    return max(licz, key=licz.get) if licz else None


BANK_ZNAKI = ("NoninterestIncome", "InterestAndDividendIncomeOperating", "InterestIncomeOperating")


def przychody_banku(g, cur="USD"):
    """Banki i pośrednicy (audyt, grudzień 2026: dla ~25 banków jako przychód szły same prowizje — RevenueFromContract…, który z definicji
    pomija odsetki; WFC / GS / MS / TFC / FITB / RF / SYF nie miały przychodów wcale). Przychód = przychody netto po kosztach odsetek
    (RevenuesNetOfInterestExpense), a bez tego tagu — wynik odsetkowy netto + przychody nieodsetkowe (jak dla banków GPW). Kolejność, nie maksimum:
    przychody odsetkowe brutto i same prowizje nie są przychodem banku. None = nie bank."""
    if not ("InterestIncomeExpenseNet" in g and any(t in g for t in BANK_ZNAKI)) and "RevenuesNetOfInterestExpense" not in g:
        return None
    def wiersze(t):
        return [[x["start"], x["end"], x["val"], x["filed"]] for x in (g.get(t) or {}).get("units", {}).get(cur, []) if "start" in x]
    out = {}
    if wiersze("RevenuesNetOfInterestExpense"):
        out["RevenuesNetOfInterestExpense"] = wiersze("RevenuesNetOfInterestExpense")
    nii, non = wiersze("InterestIncomeExpenseNet"), wiersze("NoninterestIncome")
    if nii:
        def pierwsze(rows):
            d = {}
            for s_, e, v, f in sorted(rows, key=lambda r: r[3]):
                d.setdefault((s_, e), (v, f))
            return d
        a, b = pierwsze(nii), pierwsze(non)
        out["_wynik_odsetkowy_i_nieodsetkowy"] = [[s_, e, v + (b[(s_, e)][0] if b else 0), max(f, b[(s_, e)][1]) if b else f]
                                                  for (s_, e), (v, f) in a.items() if not b or (s_, e) in b]
    if "InterestIncomeExpenseNet" not in g or not any(t in g for t in BANK_ZNAKI):
        out.pop("_wynik_odsetkowy_i_nieodsetkowy", None)       # sam RevenuesNetOfInterestExpense (np. AXP, IBKR) — bez sztucznej sumy
    # bez tagu „Revenues”: u banków to przychody brutto (z odsetkami brutto) — inna definicja w tym samym szeregu dawałaby fałszywe skoki
    return out or None


def wyglada_na_bank(bank, rev):
    """Kontrola rozpoznania banku: spółki niefinansowe też raportują wynik odsetkowy (YUMC, CLH, KNTK, SSD — odsetki od gotówki i długu, audyt
    grudzień 2026). Bank, gdy jego przychód (wynik odsetkowy + nieodsetkowy / przychody netto po odsetkach) w ostatnim roku jest ≥ 30 % największego
    zwykłego tagu przychodów z tego samego roku (u YUMC 0,09 wobec 11,8 mld). Porównujemy z tagami sprzedaży, a bez nich z „Revenues” (u kas oszczędnościowych
    to przychody odsetkowe brutto; TFSL i tak > 30 %), daty ±10 dni (lata 52/53-tygodniowe). Wcześniejszy wyjątek dla spółek z przychodami
    nieodsetkowymi zostawiał je bez żadnej kontroli (review drugiego modelu, grudzień 2026) — usunięty, w próbce bez zmian."""
    b = polacz({t: r for t, r in bank.items() if t != "Revenues"}, roczne)
    if not b:
        return False
    e = max(b)
    # Seria banku z dawnych lat (ECPG 2015, RITM 2019, NHI 2023) przy bieżących zwykłych przychodach = nie bank (regresja z audytu).
    najnowsze = [max(r) for r in (roczne(v) for v in rev.values()) if r]
    if najnowsze and (D(max(najnowsze)) - D(e)).days > 100:
        return False
    def wartosci(tagi):
        # ±10 dni: rok 52/53-tygodniowy kończy się w różne dni w różnych tagach
        return [v for t in tagi for d, v in roczne(rev[t]).items() if v and abs((D(d) - D(e)).days) <= 10]
    zwykle = wartosci([t for t in rev if t not in ("Revenues", "RevenuesNetOfInterestExpense")])
    if not zwykle:
        zwykle = wartosci([t for t in rev if t == "Revenues"])
    return b[e] > 0 and (not zwykle or b[e] >= 0.3 * max(zwykle))


AKCJE_ZAKRES = (1e6, 1e12)     # wiarygodna liczba akcji (LTM ~6·10¹¹ akcji zwykłych; Seaboard ~1 mln pasuje przy skalowaniu z k = 1)


def _wiarygodna(v):
    return v and AKCJE_ZAKRES[0] <= v <= AKCJE_ZAKRES[1]


def _skaluj_do(v, ref):
    """v przeskalowane o 1000 / 1 000 000, żeby zgadzało się z ref (0,5–2×); None, gdy się nie da."""
    for k in (1, 1e3, 1e-3, 1e6, 1e-6):
        if 0.5 <= v * k / ref <= 2:
            return v * k
    return None


def akcje_bez_bledow(sh, dil=None):
    """Liczba akcji ze strony tytułowej raportów (dei) bywa wpisana w tysiącach albo × 1000 (PKG: 93 834 w jednych latach, 89 213 394 000 w innych —
    audyt, grudzień 2026). Odczyt różniący się > 20× od odniesienia skalujemy o 1000 / 1 000 000, jeśli to go zgadza (0,5–2×); inaczej odrzucamy.
    Odniesienie = średnia rozwodniona z rachunku najbliższa w czasie, ale tylko wiarygodna (1 mln – 1 bln): MCD, CAMT, NVMI, CYTK, NTNX, LOAR podają ją
    w tysiącach / milionach, NMR × 1 000 000 — wtedy mediana wiarygodnych odczytów dei (bez nich: wiarygodnej średniej rozwodnionej, na końcu wszystkich)."""
    if not sh:
        return sh
    ref_dil = sorted((r[1], r[2]) for r in dil or [] if _wiarygodna(r[2]))
    wiar = sorted(r[1] for r in sh if _wiarygodna(r[1]))
    wsz = wiar or [x[1] for x in ref_dil] or sorted(r[1] for r in sh)     # WMG: dei ~1055 we wszystkich latach -> odniesienie z rozwodnionej
    med = sorted(wsz)[len(wsz) // 2]
    out = []
    for r in sh:
        v = r[1]
        # kilka odczytów rozwodnionych na tę samą datę (pierwotny, przekształcony po scaleniu akcji, błędny — FITB 6 mln, MAAS 1 mln): odczyt dei
        # przyjmujemy, jeśli pasuje do któregokolwiek z nich, a odniesieniem jest ich mediana, nie najmniejszy (review drugiego modelu)
        bliskie = sorted(x[1] for x in ref_dil if abs((D(x[0]) - D(r[0])).days) <= 200)
        ref = bliskie[len(bliskie) // 2] if bliskie else med
        if any(1 / 20 <= v / x <= 20 for x in bliskie) or 1 / 20 <= v / ref <= 20:
            out.append(r)
            continue
        w = _skaluj_do(v, ref)
        if w is not None:
            out.append([r[0], w] + r[2:])
    return out


def rozwodnione_bez_bledow(dil, sh):
    """Średnia rozwodniona poza zakresem 1 mln – 1 bln (MCD 714 zamiast 714 mln, NMR × 1 000 000) -> przeskalowana do najbliższego wiarygodnego
    odczytu dei (≤ 400 dni); bez odniesienia albo gdy skala nie pasuje — bez zmian (proporcje między latami zostają poprawne)."""
    if not dil:
        return dil
    ref = sorted((r[0], r[1]) for r in sh or [] if _wiarygodna(r[1]))
    out = []
    for r in dil:
        if not r[2] or r[2] <= 0 or _wiarygodna(r[2]):
            out.append(r)
            continue
        w = None
        if ref:
            bl = min(ref, key=lambda x: abs((D(x[0]) - D(r[1])).days))
            w = _skaluj_do(r[2], bl[1]) if abs((D(bl[0]) - D(r[1])).days) <= 400 else None
        out.append(r[:2] + [w if w is not None else r[2]] + r[3:])
    return out


def przychody_banku_ifrs(g, cur):
    """Banki MSSF (ING: tag „Revenue” raz z przychodami odsetkowymi brutto, raz bez — 30,4 → 18,1 mld EUR): jak banki GPW, przychód = wynik
    z tytułu odsetek (InterestRevenueExpense) + wynik z tytułu prowizji (FeeAndCommissionIncomeExpense). None = nie bank."""
    if "InterestRevenueExpense" not in g or "FeeAndCommissionIncomeExpense" not in g:
        return None
    def pierwsze(t):
        d = {}
        for x in sorted((g.get(t) or {}).get("units", {}).get(cur, []), key=lambda x: x["filed"]):
            if "start" in x:
                d.setdefault((x["start"], x["end"]), (x["val"], x["filed"]))
        return d
    a, b = pierwsze("InterestRevenueExpense"), pierwsze("FeeAndCommissionIncomeExpense")
    rows = [[s_, e, v + b[(s_, e)][0], max(f, b[(s_, e)][1])] for (s_, e), (v, f) in a.items() if (s_, e) in b]
    return {"_wynik_odsetkowy_i_prowizyjny": rows} if rows else None


def scal_fakty(stare, nowe):
    """Reorganizacja w holding z nowym CIK (XOM 2026: nowy CIK ma tylko 2026 r.): fakty poprzednika + nowe, nowe złożenia na końcu."""
    out = {}
    for ns in set(stare) | set(nowe):
        a, b = stare.get(ns, {}), nowe.get(ns, {})
        out[ns] = {}
        for t in set(a) | set(b):
            u_a, u_b = (a.get(t) or {}).get("units", {}), (b.get(t) or {}).get("units", {})
            out[ns][t] = {"units": {u: (u_a.get(u) or []) + (u_b.get(u) or []) for u in set(u_a) | set(u_b)}}
    return out


# CIK agentów składających raporty za spółki (pierwsze 10 cyfr accn to składający, nie spółka): Workiva, DFIN, Toppan Merrill, Broadridge, EdgarAgents…
AGENCI_SEC = {1628280, 1564590, 1410578, 950170, 1193125, 950103, 950123, 950134, 950124, 950162, 1104659, 1047469, 1558370, 1140361, 1213900,
              1437749, 1493152, 1477932, 1654954, 1829126, 897069, 1062993, 930413, 1011034, 1144204, 1185185, 1096906, 1079973, 1019687, 1003297,
              1017386, 1171843, 1214659, 1387131, 1615774, 1683168, 1731122, 1999371}


def poprzednik(facts, cik):
    """CIK poprzednika z numerów złożeń (accn = CIK składającego): nowy CIK z krótką historią przychodów, a jego wartości złożył inny CIK.
    Pomijamy agentów składających (AGENCI_SEC) i kandydatów, którzy złożyli też najnowsze dane (agent składa wszystkie lata, poprzednik — tylko dawne)."""
    g = facts.get("us-gaap", {})
    rows = [r for t in TAGI["rev"][1] for r in (g.get(t) or {}).get("units", {}).get("USD", []) if r.get("accn")]
    lata = {r["end"][:4] for r in rows if r.get("form") in ("10-K", "20-F", "40-F")}
    if len(lata) >= 3 or not rows:
        return None
    najnowsza = max(r["end"] for r in rows)
    from collections import Counter
    c = Counter(r["accn"][:10] for r in rows)
    for a, _ in c.most_common():
        if not a.isdigit() or int(a) == int(cik) or int(a) in AGENCI_SEC:
            continue
        if max(r["end"] for r in rows if r["accn"][:10] == a) < najnowsza:
            return int(a)
    return None


def wyciag(facts):
    """companyfacts['facts'] -> {klucz: {tag: wiersze}} dla przepływów (start, end, val, filed) i stanów (end, val, filed), dług osobno, liczba akcji.
    Spółki zmieniają tagi w czasie (np. Revenues -> RevenueFromContract...), więc zapisujemy wszystkie tagi z listy i wybieramy wartość dla
    każdej daty z pierwszego tagu, który ją ma (`polacz`). Bez us-gaap -> ifrs-full (MSSF). Kwoty w walucie sprawozdań (`waluta`);
    przeliczenie na USD: `przelicz`."""
    g = facts.get("us-gaap", {})
    tagi, chwile, dlug_t = {k: t for k, (_, t) in TAGI.items()}, CHWILE, DLUG
    if not any(t in g for t in TAGI["rev"][1]) and "ifrs-full" in facts:
        g, tagi, chwile, dlug_t = facts["ifrs-full"], TAGI_IFRS, CHWILE_IFRS, []
    cur = _waluta(g, tagi["rev"]) or "USD"
    out = {"waluta": cur}
    for k, tags in tagi.items():
        unit = f"{cur}/shares" if k == "eps" else cur
        d = {}
        for t in tags:
            rows = [[x["start"], x["end"], x["val"], x["filed"]] for x in (g.get(t) or {}).get("units", {}).get(unit, []) if "start" in x]
            if rows:
                d[t] = rows
        if k == "capex":                    # zapasy po zwykłych tagach: `polacz` bierze je tylko dla dat bez zwykłego capexu
            if rows := capex_nieruchomosci(g, cur):
                d["_nieruchomosci"] = rows
            for t in CAPEX_OGOLNE:          # VZ, ROP, ADP; po nieruchomościach, bo u REIT-ów bywają drobną częścią
                if rows := [[x["start"], x["end"], x["val"], x["filed"]] for x in (g.get(t) or {}).get("units", {}).get(cur, []) if "start" in x]:
                    d[t] = rows
        if d:
            out[k] = d
    bank = przychody_banku(g, cur) if g is facts.get("us-gaap") else przychody_banku_ifrs(g, cur)
    if bank and not wyglada_na_bank(bank, out.get("rev") or {}):
        bank = None
    if bank:
        out["rev"], out["rev_bank"] = bank, ("ifrs" if g is not facts.get("us-gaap") else True)
    for k, tags in chwile.items():
        d = {}
        for t in tags:
            rows = [[x["end"], x["val"], x["filed"]] for x in (g.get(t) or {}).get("units", {}).get(cur, []) if "start" not in x]
            if rows:
                d[t] = rows
        if d:
            out[k] = d
    dl = {}
    for t in dlug_t:
        rows = [[x["end"], x["val"], x["filed"]] for x in (g.get(t) or {}).get("units", {}).get(cur, []) if "start" not in x]
        if rows:
            dl[t] = rows
    out["debt"] = dl if dlug_t else None      # MSSF: tagów długu nie czytamy = dług nieznany, nie zero
    sh = [[x["end"], x["val"], x["filed"]] for x in facts.get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])]
    # zapas dla spółek z kilkoma klasami akcji (META, PLTR: brak dei): średnia rozwodniona liczba akcji z rachunku zysków
    out["sh_dil"] = [[x["start"], x["end"], x["val"], x["filed"]] for x in (g.get("WeightedAverageNumberOfDilutedSharesOutstanding") or {}).get("units", {}).get("shares", [])
                     if "start" in x and x["val"]]
    out["shares"] = akcje_bez_bledow([r for r in sh if r[1] and r[1] > 0], out["sh_dil"])
    out["sh_dil"] = rozwodnione_bez_bledow(out["sh_dil"], out["shares"])
    out["v"] = 17
    return out


def przelicz(ex, kurs):
    """Kwoty wyciągu × kurs (waluta -> USD, jeden bieżący kurs dla całej historii: dynamika wzrostu jak w walucie spółki)."""
    if not kurs or kurs == 1:
        return ex
    bez = ("waluta", "waluta_zrodlo", "kurs", "shares", "sh_dil", "v", "rev_bank")      # bez przeliczania (liczby akcji, metadane)
    out = {k: ex[k] for k in bez if k in ex}
    out.update(waluta="USD", waluta_zrodlo=ex.get("waluta"), kurs=kurs)
    for k, d in ex.items():
        if k in bez:
            continue
        if d is None:
            out[k] = None
            continue
        out[k] = {t: [r[:-2] + [r[-2] * kurs, r[-1]] for r in rows] for t, rows in d.items()}
    return out


def polacz(d, fn, najwieksza=False):
    """{tag: wiersze} -> {data: wartość}: fn(wiersze) każdego tagu, dla każdej daty pierwszy tag (wg kolejności listy), który ją ma;
    `najwieksza` = największa wartość spośród tagów (przychody: inne tagi bywają częścią przychodów, np. segment). Przyjmuje też samą listę wierszy."""
    if isinstance(d, list):
        return fn(d)
    serie = {t: fn(rows) for t, rows in d.items()}
    if najwieksza and len(serie) > 1:
        # inna definicja (np. MA 2018–2021: przychód brutto przed rabatami w RevenueFromContract… obok przychodu netto w Revenues) dawałaby
        # mieszany szereg i fałszywe spadki / wzrosty: tag, który na wspólnych datach jest systematycznie > 1,15× tagu z najnowszymi danymi, pomijamy
        # (CPT: przychody z najmu 1,57 mld obok RevenueFromContract… 0,01 mld)
        # kandydaci = tagi z danymi do 120 dni od najnowszej daty (pełny tag spóźniony o kwartał nie przegrywa z wąskim — review drugiego modelu),
        # z nich największy na swoją ostatnią datę; usuwamy tylko tagi, które skończyły się wcześniej (MA, AHR: stara inna definicja)
        konce = {t: max(ser) for t, ser in serie.items() if ser}
        najn = max(konce.values(), default=None)
        kand = [t for t in konce if (D(najn) - D(konce[t])).days <= 120]
        glowny = max(kand, key=lambda t: (serie[t][konce[t]] or 0, konce[t]), default=None)
        if glowny:
            g = serie[glowny]
            for t in list(serie):
                if t in kand:
                    continue
                # 3 ostatnie wspólne daty: stary tag głównej serii bywa częścią przychodów (IHG 2015–2017: same opłaty 1,8 mld obok 3,9 mld)
                wsp = sorted(e for e in serie[t] if e in g and g[e] and serie[t][e] is not None and g[e] > 0)[-3:]
                ilorazy = sorted(serie[t][e] / g[e] for e in wsp)
                if t != glowny and ilorazy and ilorazy[len(ilorazy) // 2] > 1.15:
                    del serie[t]
    out = {}
    for ser in serie.values():
        for e, v in ser.items():
            if e not in out or (najwieksza and v is not None and v > out[e]):
                out[e] = v
    return dict(sorted(out.items()))


def dlug(d, end):
    """Dług na dzień `end`: część długoterminowa + bieżąca (bez podwójnego liczenia), zapas: LongTermDebt, suma łączna, instrumenty.
    None = nieznany (spółka miała dług długoterminowy w ostatnich 2 latach, a na `end` go nie podała); 0 = nie ma długu."""
    if d is None:
        return None
    w = {t: chwilowe(rows).get(end) for t, rows in d.items()}
    nc = w.get("LongTermDebtNoncurrent") or w.get("LongTermDebtAndCapitalLeaseObligations")
    cur = w.get("LongTermDebtCurrent") or w.get("DebtCurrent") or w.get("LongTermDebtAndCapitalLeaseObligationsCurrent")
    st = (w.get("ShortTermBorrowings") or 0) + (w.get("CommercialPaper") or 0)
    if nc is not None:
        return nc + (cur or 0) + st
    if w.get("LongTermDebt") is not None:
        return w["LongTermDebt"] + st
    if w.get("DebtLongtermAndShorttermCombinedAmount") is not None:
        return w["DebtLongtermAndShorttermCombinedAmount"]
    grupy = [sum(w.get(t) or 0 for t in g) for g in DLUG_GRUPY if any(w.get(t) is not None for t in g)]
    if grupy:
        return max(grupy) + st
    krotkie = ("DebtCurrent", "ShortTermBorrowings", "CommercialPaper", "LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "LineOfCredit")
    for t, rows in d.items():
        if t not in krotkie and any(v and 0 < (D(end) - D(e)).days <= 730 for e, v, _ in rows):
            return None
    return (cur or 0) + st


def dlug_krotki(d, end):
    """Lynch: dług bankowy / krótkoterminowy (wymagalny szybko) jest groźniejszy niż obligacje długoterminowe — część bieżąca + pożyczki + papiery komercyjne."""
    w = {t: chwilowe(rows).get(end) for t, rows in d.items()}
    cur = w.get("LongTermDebtCurrent") or w.get("DebtCurrent") or w.get("LongTermDebtAndCapitalLeaseObligationsCurrent") or 0
    return cur + (w.get("ShortTermBorrowings") or 0) + (w.get("CommercialPaper") or 0)


def cagr(a, b, lat):
    return (b / a) ** (1 / lat) - 1 if a and b and a > 0 and b > 0 else None


def wartosc_lata_temu(seria, end, lat):
    """[(end, val)] -> wartość z punktu ok. `lat` lat przed `end` (± 45 dni)."""
    cel = D(end) - dt.timedelta(days=round(365.25 * lat))
    best = None
    for e, v in seria:
        if abs((D(e) - cel).days) <= 45:
            best = v
    return best
