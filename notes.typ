= Poznatky

== Kalkulační problematika

Koeficienty nastavené do původní simulace se liší od koeficientů ve výsledné tabulce, protože model nevidí mnou nastavená čísla. Vidí jen výsledky (předjel / nepředjel) a z nich se snaží původní hodnoty zpětně odhadnout.

Pravidlo, že s DRS má útočník šanci 27 %, se v náhodně vygenerovaných datech neprojeví přesně. Ze 100 takových situací předjetí nastane třeba 31krát, jindy 24krát. Proto se odhad od zadané hodnoty mírně liší a s více daty se k ní přibližuje.

Model se dívá na tabulku skutečných výsledků a koeficienty odhadne metodou maximální věrohodnosti. Vrchol log-věrohodnosti hledá Newtonovou metodou: v okolí odhadu nahradí derivaci log-věrohodnosti její tečnou a průsečík tečny s nulou použije jako další, přesnější odhad. Opakuje to, dokud se odhad nepřestane měnit.

== Výsledky logit regrese

=== Df Model

Počet vysvětlujících proměnných modelu (bez interceptu).

=== Log-Likelihood

Známka, jak dobře model předpovídal, co se stalo.
Pro každou příležitost model řekne šanci na předjetí a pak se porovná se skutečností. Log-likelihood je součet všech trestů (nestalo se při 80 % = velký trest, stalo se při 10 % = velmi velký trest).

Čím více se číslo blíží nule, tím méně se model mýlil.

=== LL-Null

Hloupý model, který nic neví o DRS, pneumatikách atd. a každé příležitosti dá stejnou šanci 22 % (průměrná úspěšnost v datech). Opět součet jeho trestů.

=== Pseudo $R^2$

O kolik je model se znalostmi lepší než ten bez nich (McFaddenovo pseudo $R^2$).

$ 1 - (-1370) / (-1587) = 0.137 $

== Overtake options

Podle *location.csv* mám body $(x_k, y_k)$ zhruba 3,7× za sekundu.

Vzdálenost mezi dvěma po sobě jdoucími body:

$ d_k = sqrt((x_k - x_(k-1))^2 + (y_k - y_(k-1))^2) $

Vzdálenost ujetá od začátku aktuálního kola (sečtu úseky od prvního bodu kola $k_0$ po poslední bod před časem $t$):

$ s(t) = sum_(k = k_0 + 1)^(m) d_k $

Celková ujetá vzdálenost, kde $n(t)$ je počet dokončených kol a $L$ délka kola:

$ D(t) = n(t) dot L + s(t) $

Kdo má v daném okamžiku větší $D$, je na trati vepředu.

== Čištění dat

- Body $(0, 0)$ znamenají neznámou polohu. Na Monze 2024 jsou jen mimo závod (garáž), během závodu žádné.
- Start a cíl beru z *race_control.csv* (zprávy SESSION STARTED a SESSION FINISHED), ne natvrdo.
- Souřadnice jsou v decimetrech. Délka kola $L = 57 589$, tedy 5,76 km (oficiálně 5,793 km, ideální stopa je kratší).
- Rychlost mezi body nad 1000 km/h = chyba polohy (9 bodů), $d_k = 0$. Hranice 400 km/h chytala jen šum v časech (23 174 bodů).

== Cílová čára a začátek kola

- Cílová čára $P$ = medián polohy aut v časech začátků kol z *laps.csv*. Monza: $P = (-1364, -572)$. Časy v *laps.csv* jsou přesné asi na 7 m.
- První bod nového kola je kus za čarou. Celé $d_k$ by se přičetlo novému kolu, i když část auto ujelo ještě ve starém. U prvního bodu kola proto beru jen vzdálenost za čarou (průmět do směru jízdy):

$ "along" = ((x - P_x) dot d x + (y - P_y) dot d y) / d $

- Každé celé kolo přepočítám na přesně $L$ (normalizace), aby $D$ neskákalo na čáře.
- 1. kolo začíná na roštu, ne na čáře. Natáhnu ho tak, aby začínalo ve vzdálenosti startovního místa od čáry a končilo v $L$.

== Detekce předjetí

- $D$ všech jezdců přepočítám na společnou časovou osu po 0,5 s (interpolace).
- Pro každou dvojici jezdců hledám změnu znaménka $D_A - D_B$ z mínus na plus = A předjel B. Celkem 649 prohození.
- Filtry:
  - kmitání: pořadí musí vydržet 3 s a útočník být vepředu aspoň o 5 m (649 → 439),
  - 1. kolo,
  - boxy: *date* v *pit.csv* je čas *výjezdu* z boxů, ne vjezdu. Okno = výjezd - lane_duration - 5 s až výjezd + 15 s,
  - zastavené auto: obránce ujede za 3 s méně než 10 m (Tsunoda).
- Výsledek: *81 čistých předjetí*.
- Předjetí o kolo se nedostanou do výsledků samy: vedoucí auto má oproti autu o kolo pozadu $D$ větší o celé $L$.

== Ověření detekce

- Pořadí podle $D$ na konci sedí s oficiálním výsledkem až na MAG/ALB a RIC/COL. To vysvětlují časové penalizace (MAG +10 s, RIC +5 s a +10 s). $D$ je pořadí na trati, ne klasifikace.
- OpenF1 *overtakes.csv* má 225 záznamů, ale počítá každou výměnu pozic: 143 kvůli boxům, 21 v 1. kole.
- Shoda s OpenF1: 51 předjetí. Úplnost vůči OpenF1 (bez boxů a 1. kola) 51 / 65 = 78 %.
- 30 předjetí jen moje: souboje tam a zpět během kola (OpenF1 zapisuje pozici jen v měřicích bodech) a podezřelá opakování na stejném místě (Ocon/Tsunoda, Gasly/Ocon).
- Na mapě okruhu jsou předjetí tam, kde se na Monze předjíždí: cílová rovinka do 1. šikany, rovinka do Roggie, úsek k Ascari.

== Příležitosti k předjetí

Časová mezera: kdy byl obránce na místě, kde je teď útočník.

$ "gap"(t) = t - t_"obránce" (D_"útočník" (t)) $

- Měřím v sekundách, ne v metrech: 50 m je na rovince půl sekundy, v šikaně skoro 2 s.
- Počítám jen tam, kde je obránce vepředu o méně než půl kola (vyřadí předjetí o kolo).
- Příležitost = jedna dvojice v jednom kole: útočník byl v kole aspoň chvíli do 1 s za obráncem a už na začátku kola byl za ním.
- Vyřazeno: 1. kolo, kolo se zastávkou a kolo po ní.
- *overtake* = 1, pokud je ve *overtakes_clean.csv* stejná dvojice ve stejném kole.
- 880 → 376 → *316 příležitostí*.

*Pozor, únik informace:* původně jsem měl *min_gap* (nejmenší mezera v kole). U každého předjetí musí klesnout na nulu, takže proměnná obsahovala výsledek. Nahrazeno *gap_start* (mezera na začátku kola).

== Model

$ P("overtake") = Lambda(beta_0 + beta_1 dot "gap_start" + beta_2 dot "tyre_age_diff" + beta_3 dot "compound_diff" + beta_4 dot "lap") $

- Směrodatné chyby clusterované po dvojicích útočník-obránce (stejná dvojice jede za sebou víc kol).
- *gap_start*: každá desetina sekundy mezery sníží šanci asi o 2,4 p. b. (p = 0,001).
- *tyre_age_diff*: každé kolo čerstvějších pneumatik zvýší šanci asi o 1,1 p. b. (p < 0,001).
- *compound_diff* a *lap*: bez prokazatelného vlivu.
- Pseudo $R^2 = 0,40$.

== Úspěšnost modelu

- Učení na kolech 2-35, test na kolech 36-53.
- AUC: trénink 0,87, test 0,92 (test má jen 47 příležitostí, číslo je rozkolísané).
- Při hranici 50 % trefil 37 ze 47, z 14 předjetí našel 12, 8 planých poplachů.
- V druhé půlce závodu šanci přeceňuje (predikce 40 %, skutečnost 30 %).