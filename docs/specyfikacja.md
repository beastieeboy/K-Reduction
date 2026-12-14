# Specyfikacja badawcza — zgodność przetwarzania audio próbka po próbce

**Przeznaczenie:** dokument wykonawczy dla agenta programistycznego/DSP.  
**Cel:** opracować niezależną implementację przetwarzania dynamiki audio i rygorystycznie ocenić jej zgodność z referencyjnym procesorem, łącznie z testem różnicowym po odwróceniu polaryzacji.  
**Zakres:** tor audio, obwiednia, gain, filtracja, stany wewnętrzne, parametry, przetwarzanie blokowe, precyzja numeryczna i testy.  
**Poufność opisu:** pominięto nazwę aplikacji, autora i pochodzenie badanego materiału.

> **Ograniczenie fundamentalne:** na podstawie samego zapisu projektu nie można obiecać całkowitego zniesienia sygnału po odwróceniu polaryzacji. Taki wynik wymaga zgodności całego układu, w tym parametrów, inicjalizacji, opóźnienia, stanu, kolejności operacji i arytmetyki. W tym dokumencie żadne nieodzyskane liczby nie są przedstawiane jako fakty.

## 1. Stan dowodów

Analiza udostępnionego materiału pozwoliła zidentyfikować poniższe obszary. Zapis zawiera funkcje opisujące działanie programu, ale nie udostępnia jeszcze ich zweryfikowanego pseudokodu DSP ani wartości stałych z ciała tych funkcji.

| Element | Status | Co zidentyfikowano | Czego nadal nie wiadomo |
|---|---|---|---|
| Główna pętla audio | Potwierdzono obecność | Funkcja przetwarzania `double** -> double**` oraz liczba próbek | Dokładne obliczenia próbka po próbce, rozgałęzienia, buforowanie |
| Detektor obwiedni | Potwierdzono obecność | `Envelope::process`, `processLite`, `processFeedback` | Równania, kryterium ataku/zwolnienia, rodzaj detektora |
| Attack i release | Potwierdzono API | `setAttack`, `setRelease`, odczyt czasów i współczynników | Czasy domyślne, mapowanie parametrów, rzeczywiste wartości alfa |
| Hold | Potwierdzono API | `Envelope::setHold` | Jednostki, warunek wejścia, licznik, reset |
| Threshold | Potwierdzono API | `Envelope::setThresh` | Jednostka i położenie w algorytmie |
| Feedback | Potwierdzono API | `Envelope::processFeedback` | Czy tor główny używa feedback, feed-forward czy obu |
| Filtracja | Potwierdzono moduły | Filtr IIR oraz dwupunktowy FIR; funkcje LPF/HPF/shelf | Które działają w rzeczywistym torze audio i jakie mają współczynniki |
| Parametry | Potwierdzono obsługę | Zmiana parametrów i reset | Nazwy kontrolek, pełne zakresy, domyślne wartości, smoothing |
| FFT / maski / sieć neuronowa | Niepotwierdzone | Brak wystarczających dowodów w rozpoznanych elementach | Nie zakładać obecności architektury widmowej ani AI |

**Wniosek:** aktualne ślady są zgodne z procesorem dynamiki wykorzystującym detektor obwiedni i filtry. Nie stanowią dowodu, że jest to model separacji wokalu, wielopasmowy denoiser lub sieć neuronowa. Jeśli celem szerszego projektu jest usuwanie przesłuchu mikrofonowego, taki procesor może inspirować moduł kontroli gainu/release, lecz sam w sobie nie jest potwierdzonym separatorem źródeł.

## 2. Co oznacza „100% null” — wymaganie matematyczne

Niech `r[n,c]` oznacza wyjście referencji, a `i[n,c]` wyjście nowej implementacji przy identycznym wejściu, identycznych ustawieniach i identycznej historii przetwarzania. Po wyrównaniu opóźnienia:

```text
null[n,c] = r[n,c] - i[n,c]
```

Idealny null oznacza `null[n,c] = 0` dla **każdej** próbki i każdego kanału. Zwykłe „brzmi tak samo”, podobna krzywa gain reduction lub wysoka korelacja nie wystarczają.

### Metryki obowiązkowe

- `max_abs_error = max(abs(null))`.
- `rms_error = sqrt(mean(null²))`.
- `null_depth_dBFS = 20*log10(rms_error)` dla znormalizowanych próbek, z osobną obsługą dokładnego zera.
- `relative_error_dB = 20*log10(rms(null) / max(rms(reference), 1e-20))`.
- Liczba próbek bitowo identycznych i liczba próbek różnych, osobno dla L i R.
- Maksymalny błąd czasowy i opóźnienie wyznaczone pomiarem, **bez** dopasowywania gainu lub EQ w sposób ukrywający rozbieżności.

**Definicja sukcesu:**

1. **Poziom S0 — bit-perfect:** wszystkie próbki identyczne bitowo, 0 błędów; po odejmowaniu wynik jest dokładnie zerowy.
2. **Poziom S1 — numerycznie bliski:** wynik nie jest bit-perfect; raportować rzeczywiste `max_abs_error`, `rms_error` i głębokość null, bez nazywania tego 100%.
3. **Poziom S2 — funkcjonalnie zgodny:** zgodna dynamika i charakter brzmienia, lecz wykrywalna różnica; również nie nazywać 100% null.

Nawet identyczne równania nie muszą dać S0, jeśli różnią się `float`/`double`, FMA, kolejność sumowania, zaokrąglenia, denormale, kompilator czy stan początkowy.

## 3. Obowiązkowa ekstrakcja algorytmu: konkretne zadania

### P0 — odtworzyć pełną pętlę audio

Agent ma odczytać ciało funkcji odpowiadającej `ProcessDoubleReplacing`, narysować graf jej wywołań i stworzyć **pseudokod 1:1**, zachowujący oryginalną kolejność działań:

1. Przeczytanie L/R.
2. Przekształcenia wejścia i ścieżki sidechain.
3. Detekcja poziomu/obwiedni.
4. Wyznaczenie redukcji w skali liniowej lub dB.
5. Wygładzanie i pamięć stanów.
6. Każdy filtr, saturacja, dry/wet, makeup i ogranicznik (jeżeli występują).
7. Zapis L/R i obsługę wyjątkowych wartości.

Dla **każdego** kroku podać: równanie, dokładną stałą, źródło parametru, typ zmiennych, kolejność mnożeń/dodań, aktualizowany stan i warunki logiczne. Przy nierozstrzygniętej instrukcji oznaczyć `NIEUSTALONE`; nie zastępować domysłem.

### P1 — obwiednia, attack, hold, release

Przeanalizować `Envelope::process`, `processLite`, `processFeedback`, `setAttack`, `setRelease`, `setHold`, `setThresh`, `setCoeff`, `getAttackCoeff`, `getReleaseCoeff` i reset.

Sprawdzić, czy algorytm korzysta z:

```text
candidate[n] = detector(x[n])
if candidate[n] > state[n-1]:
    alpha = alpha_attack
else:
    alpha = alpha_release
state[n] = alpha*state[n-1] + (1-alpha)*candidate[n]
```

**To wyłącznie wzorzec testowy, nie potwierdzony wzór.** Ustalić rzeczywistą wersję: peak vs RMS, rectification, energy, log domain, feedback, hold, stały vs adaptacyjny release, warunki `>` vs `>=` i kolejność aktualizacji.

Jeżeli współczynniki są liczone wykładniczo, dopasować **dokładnie odzyskaną formułę**. Popularna konwencja `alpha = exp(-1/(tau * Fs))` ma znaczenie 63,2% zbieżności dla skoku, ale nie można jej zakładać bez potwierdzenia. Zbadać, czy `tau` podano w ms, s lub próbkach i czy wzór ma dodatkowy mnożnik.

Wymagany wynik: tabela `parametr UI → wartość fizyczna → współczynnik → rozmiar stanu → formuła → dowód` dla 44 100, 48 000 i 96 000 Hz.

### P2 — krzywa gain reduction

Zrekonstruować funkcję przejścia od poziomu detektora do gainu:

- próg (`threshold`), ratio, knee, ewentualny depth / range, makeup,
- czy są obliczenia w dB, mocy czy amplitudzie,
- czy gain jest stosowany przed czy po filtrach,
- czy połączenie kanałów to `max(|L|,|R|)`, suma energii, średnia lub niezależne detektory,
- gdzie w torze powstaje sygnał sterujący feedback,
- czy procesor zachowuje poziom przy zerowym tłumieniu (`identity`).

Dla co najmniej 21 poziomów wejściowych, `-100 ... 0 dBFS` co 5 dB, obliczyć tabelę `in_dBFS, detector, gain_dB, out_dBFS` w stanie ustalonym. Dodatkowo wykonać gęste próbkowanie wokół każdego punktu załamania krzywej (knee/threshold).

### P3 — filtry i ich miejsca w torze

Zidentyfikować wszystkie **rzeczywiście wywoływane** filtry z klas IIR/FIR. Sam fakt obecności kodu bibliotecznego nie oznacza użycia w torze audio. Dla aktywnych filtrów podać:

- równanie różnicowe i znak współczynników;
- kolejność state update;
- częstotliwość graniczną, `Q`, gain, typ, współczynniki w precyzji implementacyjnej;
- inicjalizację stanów i normalizację;
- różnice między L/R i zachowanie w mono;
- czy filtr służy analizie (sidechain), korekcji audio czy obu.

Jeśli końcowy tor to zwykły gain z obwiedni, nie wprowadzać hipotetycznej maski widmowej ani liczby pasm.

### P4 — parametry, sample rate, automatyka i stan

Odtworzyć wartości domyślne, zakresy, skale nieliniowe, skok parametru, mapowanie host → DSP, sample-rate dependence, inicjalizację i reset. Udokumentować zachowanie przy blokach `1, 2, 7, 64, 128, 512, 2048` próbek oraz po zmianach bufora i częstotliwości.

## 4. Protokół eksperymentu null — niezmienne warunki

Testowanie odbywa się wyłącznie za pomocą legalnie dostępnego uruchomienia referencyjnego procesora i nowej implementacji. Zapisać:

| Warunek | Wymaganie |
|---|---|
| Pliki wejściowe | Identical PCM, bez normalizacji, resamplingu i ditheringu |
| Format przetwarzania | To samo Fs, kanały i bit depth; wyjście float64 WAV jeśli możliwe |
| Stan startowy | Reset obu procesorów; porównywalny pre-roll |
| Parametry | Identyczna rzeczywista wartość i harmonogram automatyki, nie tylko podobne położenie gałki |
| Przetwarzanie blokowe | Ten sam podział na bloki i kolejność wywołań |
| Latencja | Zmierzona i wyrównana w całkowitych próbkach; nie arbitralnie „na ucho” |
| Render | Offline deterministyczny; bez resamplingu hosta i zmian poziomu |
| Porównanie | Pełna próbka po próbce oraz raport RMS/peak/null depth |

### Wektory testowe (minimalny zestaw)

1. Cisza 10 s i pojedynczy impuls o amplitudzie 1 w 1. sekundzie.
2. DC `+0.1`, `-0.1` oraz skok DC.
3. Sinus 100 Hz, 1 kHz i 10 kHz, poziomy od -60 do -1 dBFS.
4. Wolny sweep od 20 Hz do 20 kHz oraz wieloton.
5. Biały i różowy szum ze stałym seedem.
6. Skoki poziomu co 0.5 s, np. -48 → -12 → -36 → -6 dBFS.
7. Krótkie impulsy i transjenty o szerokości 1/5/20 ms.
8. Stereo: L=R, L=-R, L aktywny/R cisza, L/R nieskorelowane.
9. Automatyzacja parametrów w środku bloku i dokładnie na granicy bloku.
10. Wielokrotne start/stop, reset, zmiana Fs i zmiana wielkości bufora.

Zarejestrować nie tylko audio, lecz także — o ile można — wartości pośrednie: `detector[n]`, `envelope[n]`, `gain[n]`, filtry i stan po każdej próbce. **Pierwsza próbka, na której wyniki się rozchodzą, jest podstawowym punktem debugowania.**

## 5. Metoda dopasowania, jeśli nie można odczytać pełnego DSP

Zamiast zgadywać parametry:

1. Ustalić tor przez sygnały testowe: stała amplituda i narastające skoki określają statyczną krzywą gainu.
2. Skoki poziomu w obie strony pozwalają wyznaczyć opóźnienie detektora, attack, release i ewentualny hold.
3. Jednostkowy impuls i sweep pozwalają odróżnić filtrację toru audio od filtra wyłącznie w sidechainie.
4. Sygnały stereo pozwalają rozróżnić detekcję wspólną, niezależną i połączoną.
5. Dopasować parametry na części testów; pozostałe trzymać jako ślepą walidację, aby uniknąć przeuczenia.
6. Nie korygować wyjścia końcowym „matching EQ” lub gainem, jeśli maskuje niezgodność mechanizmu.

## 6. Wskazówki implementacyjne dla agenta

**Struktura projektu:** `ReferenceHarness`, `ParameterMapper`, `EnvelopeDetector`, `GainComputer`, `ChannelLink`, `SidechainFilter`, `AudioProcessor`, `StateSerializer`, `NullComparator`, `FixtureGenerator`. Zaimplementować tylko podsystemy, których obecność potwierdzono lub które są konieczne do izolowanego testu.

- Stosować `double` tam, gdzie tor referencyjny faktycznie korzysta z double; nie wymuszać float32 bez dowodu.
- W czasie reverse-engineering zachować dosłowną kolejność operacji; optymalizacje SIM(D)/FMA wprowadzać dopiero po uzyskaniu zgodności.
- Wykonać dwie kompilacje: z FMA/fast-math i bez, żeby wykryć wpływ arytmetyki.
- Przewidzieć jawne stany dla każdej instancji/kanału oraz precyzyjnie rozdzielić reset parametrów od resetu historii detektora.
- Unikać alokacji, blokad i logowania w callbacku audio; rejestrować ślady przez przygotowane bufory diagnostyczne.
- Zapewnić zgodność wyniku przy różnych rozmiarach bufora; jeśli referencja jest blokowo zależna, opisać ten fakt, zamiast go „naprawiać”.
- Testować zero, liczby subnormalne, NaN i Inf, ale nie zmieniać ich obsługi względem referencji, jeśli celem jest bit-perfect.

## 7. Tabela dokładnych liczb — co wolno wpisać teraz

| Parametr | Wartość potwierdzona | Status / źródło |
|---|---:|---|
| Rozmiar przesłanego archiwum | 6 596 218 bajtów | Pomiar pliku |
| Rozmiar rozpakowanego głównego rekordu | 23 674 880 bajtów | Pomiar strumienia danych |
| Format interfejsu próbek w rozpoznanej funkcji | `double**`, dwa wskaźniki buforów i liczba próbek | Odczyt symbolu funkcji; szczegóły ABI do weryfikacji |
| Liczba pasm przetwarzania audio | **NIEUSTALONA** | Nie można wnioskować z nazw filtrów |
| Attack [ms] | **NIEUSTALONY** | Odczyt ciała funkcji lub pomiar wymagany |
| Release [ms] | **NIEUSTALONY** | Odczyt ciała funkcji lub pomiar wymagany |
| Hold [ms] | **NIEUSTALONY** | Odczyt ciała funkcji lub pomiar wymagany |
| Threshold [dBFS] | **NIEUSTALONY** | Odczyt inicjalizacji / mapowania UI wymagany |
| Ratio i knee | **NIEUSTALONE** | Potwierdzić, czy w ogóle występują |
| Głębokość redukcji [dB] | **NIEUSTALONA** | Pomiar + analiza DSP |
| Latencja [próbki] | **NIEUSTALONA** | Pomiar impulsowy wymagany |
| Dokładne zniesienie w null teście | **NIEZWERYFIKOWANE** | Brak dwóch renderów z jednakowymi warunkami |

Nie wolno uzupełniać tabeli typowymi wartościami (np. 10 ms attack, 100 ms release) i nazywać ich odzyskanymi parametrami.

## 8. Format obowiązkowego raportu zwrotnego agenta

Agent ma oddać:

1. **Schemat sygnału**: każdy krok od wejścia do wyjścia, z rozróżnieniem sidechain/audio.
2. **Tabela parametrów**: dokładne zakresy, jednostki, wartości domyślne i mapowanie.
3. **Pseudokod**: próbka po próbce, w kolejności odpowiadającej implementacji.
4. **Równania**: detektor, gain computer, filtry, attack/hold/release, stereo link.
5. **Dowody**: identyfikatory/adresy odpowiednich funkcji albo odwołania do wyników pomiaru, bez nazw handlowych.
6. **Test suite**: kod generujący fixture oraz porównujący wyjście, ze stałym seedem.
7. **Tabela null**: osobne metryki L/R dla każdego testu, blokowania i sample rate.
8. **Lista luk**: wyraźnie oznaczone dane niedostępne i eksperyment potrzebny do ich rozstrzygnięcia.

### Kryterium ukończenia

Nie deklarować „100% identyczności”, dopóki zbiór testowy nie potwierdzi **zerowej różnicy każdej próbki** w zadanych warunkach. Jeśli celem końcowym jest też oczyszczanie wokalu z przesłuchu, przeprowadzić dodatkowo niezależne testy jakości wokalu: zachowanie spółgłosek, końcówek, oddechów, brak pompowania i różnicę między sygnałem czystym a z przesłuchem. **Null test zgodności algorytmów nie jest tym samym co jakość izolacji wokalu.**
