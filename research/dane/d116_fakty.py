"""Etap 177: surowe companyfacts -> jedna tabela faktów sec_czyste177.parquet (10-K, 10-Q i korekty; roczne i kwartalne razem)."""
import json, gzip, os, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
SUR = os.environ.get('SUROWE', '/tmp/surowe177')
# klucz: lista tagów w kolejności pierwszeństwa; dług ma osobne klucze na części (składane w d117)
T = dict(
    rev=['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet', 'RevenueFromContractWithCustomerIncludingAssessedTax'],
    gp=['GrossProfit'], koszt=['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold', 'CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization', 'CostOfServices'],
    sga=['SellingGeneralAndAdministrativeExpense'], sm=['SellingAndMarketingExpense', 'SellingExpense'], ga=['GeneralAndAdministrativeExpense'],
    rd=['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost'], ebit=['OperatingIncomeLoss'], kosztcalk=['CostsAndExpenses'],
    ni=['NetIncomeLoss', 'ProfitLoss'], ocf=['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    capex=['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsForCapitalImprovements', 'PaymentsForProceedsFromProductiveAssets', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquireMachineryAndEquipment', 'PaymentsToAcquireOtherProductiveAssets'],
    capex_wn=['PaymentsToAcquireIntangibleAssets', 'PaymentsToAcquireSoftware', 'PaymentsForSoftware', 'PaymentsToDevelopSoftware'],
    d_ruch=['ProceedsFromIssuanceOfLongTermDebt', 'RepaymentsOfLongTermDebt', 'RepaymentsOfDebt', 'ProceedsFromIssuanceOfSeniorLongTermDebt', 'RepaymentsOfSeniorDebt', 'ProceedsFromDebtNetOfIssuanceCosts', 'ProceedsFromIssuanceOfDebt', 'ProceedsFromLinesOfCredit', 'ProceedsFromConvertibleDebt', 'RepaymentsOfOtherDebt'],
    sbc=['ShareBasedCompensation', 'AllocatedShareBasedCompensationExpense'], int=['InterestExpense', 'InterestExpenseNonoperating', 'InterestAndDebtExpense', 'InterestExpenseDebt', 'InterestPaidNet', 'InterestPaid'],
    pod=['IncomeTaxExpenseBenefit'], przed=['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
    bb=['PaymentsForRepurchaseOfCommonStock'], emi=['ProceedsFromIssuanceOfCommonStock', 'ProceedsFromStockOptionsExercised'], dyw=['PaymentsOfDividendsCommonStock', 'PaymentsOfDividends'],
    wad=['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfSharesOutstandingBasic'],
    akt=['Assets'], ao=['AssetsCurrent'], zkr=['LiabilitiesCurrent'], zob=['Liabilities'], pas=['LiabilitiesAndStockholdersEquity'],
    eq=['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], eqc=['StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], temp=['TemporaryEquityCarryingAmountAttributableToParent', 'RedeemableNoncontrollingInterestEquityCarryingAmount'],
    cash=['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents', 'Cash'],
    inw=['ShortTermInvestments', 'MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent', 'AvailableForSaleSecuritiesCurrent', 'HeldToMaturitySecuritiesCurrent', 'OtherShortTermInvestments', 'DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent'],
    got_suma=['CashCashEquivalentsAndShortTermInvestments'],
    # dług: część długoterminowa
    d_nc=['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'],
    # dług długoterminowy razem z częścią bieżącą
    d_tot=['LongTermDebt', 'LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities', 'DebtAndCapitalLeaseObligations'],
    d_all=['DebtLongtermAndShorttermCombinedAmount'],
    # części (gdy brak sumy)
    c_conv=['ConvertibleDebtNoncurrent', 'ConvertibleLongTermNotesPayable', 'ConvertibleNotesPayableNoncurrent'],
    c_sen=['SeniorLongTermNotes', 'SeniorNotes'], c_note=['LongTermNotesPayable', 'NotesPayable'], c_unsec=['UnsecuredLongTermDebt', 'UnsecuredDebt'], c_sec=['SecuredLongTermDebt', 'SecuredDebt'],
    c_loc=['LongTermLineOfCredit', 'LineOfCredit'], c_loan=['LongTermLoansPayable', 'LoansPayable', 'OtherLongTermDebtNoncurrent'], c_convt=['ConvertibleNotesPayable', 'ConvertibleDebt'],
    # dług krótkoterminowy
    k_all=['DebtCurrent'], k_lt=['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent'], k_st=['ShortTermBorrowings'], k_cp=['CommercialPaper'],
    k_inne=['NotesPayableCurrent', 'ConvertibleNotesPayableCurrent', 'ConvertibleDebtCurrent', 'SeniorNotesCurrent', 'LinesOfCreditCurrent', 'LoansPayableCurrent'],
)
INV = {}
for k, l in T.items():
    for i, t in enumerate(l): INV.setdefault(t, []).append((k, i))
JEDN = {'wad': 'shares'}
def wyciag(f):
    c = int(f.split('.')[0]); d = json.load(gzip.open(f'{SUR}/{f}', 'rt')); out = []
    for tag, g in d.get('us-gaap', {}).items():
        for k, pr in INV.get(tag, []):
            for x in g['units'].get(JEDN.get(k, 'USD'), []):
                if str(x.get('form', '')).startswith(('10-K', '10-Q')): out.append((c, k, pr, x.get('start'), x['end'], float(x['val']), x['filed']))
    for x in d.get('dei', {}).get('EntityCommonStockSharesOutstanding', {}).get('units', {}).get('shares', []): out.append((c, 'dei', 0, None, x['end'], float(x['val']), x['filed']))
    return out
if __name__ == '__main__':
    w = [r for f in sorted(os.listdir(SUR)) for r in wyciag(f)]
    d = pd.DataFrame(w, columns=['cik', 'k', 'pr', 'start', 'end', 'val', 'filed'])
    for c in ('start', 'end', 'filed'): d[c] = pd.to_datetime(d[c], errors='coerce')
    d = d[d.end.notna() & d.filed.notna() & (d.filed >= d.end) & (d.end >= '2004-01-01')]
    d = d.sort_values('filed').drop_duplicates(['cik', 'k', 'pr', 'start', 'end', 'val'], keep='first')
    d.to_parquet('sec_czyste177.parquet', index=False, compression='zstd'); print(d.cik.nunique(), len(d))
