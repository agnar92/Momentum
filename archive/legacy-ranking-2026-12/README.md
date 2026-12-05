# Archiwum poprzedniego rankingu (grudzień 2026)

Ten katalog zachowuje materiały potrzebne do odtworzenia poprzedniej wersji rankingu. Pliki w tym katalogu nie są importowane przez aplikację ani używane w pipeline danych.

## Poprzedni model

- Quality: 40%
- Growth: 30%
- Valuation: 20%
- Momentum: 10%
- Wynik łączony: 90% wyniku fundamentalnego + 10% percentyla Momentum.
- Lista była sortowana po `combined_score`, a wycena (PEG-H, P/E, FCF Yield, DCF) wchodziła do wyniku.

## Aktualny model

- Wynik fundamentalny: Quality 40% + Growth 30%, przeskalowane do 0–10.
- PEG-H, DCF i historyczne P/E są osobnymi narzędziami wyceny.
- Momentum jest wyświetlane jako niezależna diagnostyka.
- Żadna z tych informacji pomocniczych nie zmienia oceny ani miejsca spółki w rankingu.

Do powrotu do poprzedniego stanu można użyć też historii Git i commita bazowego tej gałęzi: `8dc2622d789e978699ad219edd8b618acf156d8c`.
