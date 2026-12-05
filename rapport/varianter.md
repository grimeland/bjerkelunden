# Varianter: tall fra modellen

Laget automatisk av `blender/bygg.py`. Ikke rediger for hånd.

> **Terrenget er antatt.** Alle høyder over terreng, rekkverkslengder og regelvurderinger
> under bygger på anslag, ikke på målinger. De viser hvordan sammenligningen virker,
> ikke hva som blir riktig svar. Legg inn laserdata (se `data/README.md`) og mål
> høydene i plattingens hjørner før tallene brukes.

## Sammenligning

| Variant | Dekke (m²) | Største høyde over terreng (m) | Rekkverk (m) | Areal over 0,5 m (m²) |
|---|---|---|---|---|
| A | 82,1 | 1,13 | 20,6 | 40,6 |
| B | 82,1 | 1,29 | 40,8 | 82,1 |
| C | 82,1 | 0,81 | 16,4 | 21,8 |
| D | 49,4 | 0,93 | 8,7 | 7,9 |
| E | 85,9 | 1,12 | 19,6 | 40,0 |
| F | 86,2 | 1,13 | 11,0 | 40,3 |
| G | 82,1 | 1,13 | 19,1 | 40,6 |

Areal over 0,5 m er den delen som regnes med i bebygd areal (BYA).

## Per felt

### Variant A

Tegningen slik den er, ett nivå på dagens plattinghøyde

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 39,6 | -0,18 | 0,48 | 6,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 3,9 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,9 | -0,18 | 1,13 | 4,00 | 16,7 | Søknadspliktig |

### Variant B

Samme omriss, løftet til gulvhøyde

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 39,6 | -0,02 | 0,64 | 6,00 | 19,0 | Søknadspliktig |
| foran | 7,6 | -0,02 | 0,97 | 1,50 | 5,1 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,9 | -0,02 | 1,29 | 4,00 | 16,7 | Søknadspliktig |

### Variant C

To nivåer: lavt mot svaberget, eget lavere nivå bak

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 39,6 | -0,18 | 0,48 | 6,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 3,9 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,9 | -0,66 | 0,65 | 4,00 | 12,5 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |

### Variant D

Redusert bak: bare repos og trapp ved kjøkkendøra

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 39,6 | -0,18 | 0,48 | 6,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 5,4 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| repos | 2,2 | -0,18 | 0,93 | 2,55 | 3,3 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |

### Variant E

Buet kant foran glassveggen etter skissen, og lett avrundede hjørner bak

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 44,0 | -0,18 | 0,48 | 7,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 3,9 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,3 | -0,18 | 1,12 | 4,00 | 15,7 | Søknadspliktig |

### Variant F

Amfitrapp rundt hjørnet bak, ned mot snekkerbua, og buet kant foran glassveggen

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 44,0 | -0,18 | 0,48 | 7,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 3,9 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,6 | -0,18 | 1,13 | 6,80 | 7,1 | Søknadspliktig |

### Variant G

Mammas forslag: trapp opp fra stien til plattingen foran hoveddøra bak

| Felt | Areal (m²) | Overkant (m fra gulv) | Største høyde (m) | Ut fra vegg (m) | Rekkverk (m) | Regel |
|---|---|---|---|---|---|---|
| venstre | 39,6 | -0,18 | 0,48 | 6,00 | 0,0 | Inntil 0,5 m: normalt ikke søknadspliktig |
| foran | 7,6 | -0,18 | 0,81 | 1,50 | 3,9 | 0,5–1,0 m og høyst 4,0 m ut: kan være unntatt søknad |
| bak | 34,9 | -0,18 | 1,13 | 4,00 | 15,2 | Søknadspliktig |

Regelkolonnen følger de generelle reglene i plandokumentet. Lokal plan og strandsonen
i Fredrikstad kan være strengere, og må avklares før bygging.

## Kontroll av låste mål

| Kontroll | I modellen | Skal være | |
|---|---|---|---|
| Hyttas bredde (m) | 5,10 | 5,10 | OK |
| Hyttas lengde (m) | 7,22 | 7,22 | OK |
| Platting A, total lengde (m) | 15,10 | 15,10 | OK |
| Platting A, total bredde (m) | 8,72 | 8,72 | OK |
| Skråkant venstre felt (m) | 4,43 | 4,43 | OK |
| Dekkeareal A (m²), plan sier ca. 82 | 82,15 | 82,15 | OK |

## Sol i bildene

Tidspunkt (UTC): 2027-06-21T13:00:00+00:00. Solhøyde 50,0°, retning 217,9°.
Hyttas himmelretning er antatt (`georef.rotasjon`), så skyggene er ikke riktige ennå.

## Bilder

- `renders/A_landbit.jpg`
- `renders/A_oversikt_bak.jpg`
- `renders/A_oversikt_glass.jpg`
- `renders/A_oye_bak.jpg`
- `renders/A_oye_glass.jpg`
- `renders/A_plan.jpg`
- `renders/B_oversikt_bak.jpg`
- `renders/B_oversikt_glass.jpg`
- `renders/B_oye_bak.jpg`
- `renders/B_oye_glass.jpg`
- `renders/B_plan.jpg`
- `renders/C_oversikt_bak.jpg`
- `renders/C_oversikt_glass.jpg`
- `renders/C_oye_bak.jpg`
- `renders/C_oye_glass.jpg`
- `renders/C_plan.jpg`
- `renders/D_oversikt_bak.jpg`
- `renders/D_oversikt_glass.jpg`
- `renders/D_oye_bak.jpg`
- `renders/D_oye_glass.jpg`
- `renders/D_plan.jpg`
- `renders/E_oversikt_bak.jpg`
- `renders/E_oversikt_glass.jpg`
- `renders/E_oye_bak.jpg`
- `renders/E_oye_glass.jpg`
- `renders/E_plan.jpg`
- `renders/dagens_inne_stue.jpg`
- `renders/dagens_kikk_inn.jpg`
- `renders/dagens_landbit.jpg`
- `renders/dagens_oversikt_bak.jpg`
- `renders/dagens_oversikt_glass.jpg`
- `renders/dagens_oye_bak.jpg`
- `renders/dagens_oye_glass.jpg`
- `renders/dagens_plan.jpg`

## Antatte mål

Disse må bekreftes. Listen skal være tom før variantene vurderes.

| Mål | Verdi | Kilde |
|---|---|---|
| `hytte.veggtykkelse` | 15 cm | maales i en doeraapning |
| `hytte.gulvtykkelse` | 25 cm | bjelkelag og gulv, anslag |
| `hytte.hoyde_gulv_til_raft` | 240 cm | overkant vegg ved langside, anslag |
| `hytte.takvinkel` | 20 grader | lav takvinkel i bilder |
| `hytte.taktykkelse` | 20 cm | anslag |
| `hytte.takutstikk_langside` | 40 cm | anslag fra bilder |
| `hytte.takutstikk_gavl` | 30 cm | anslag fra bilder |
| `pipe.dybde` | 45 cm | hvor langt pipa stikker ut fra gavlen |
| `pipe.over_mone` | 70 cm | anslag |
| `dagens_platting.lengde` | 722 cm | Erlend 05.12.2026: stikker ikke ut forbi soveromsgavlen. Slutter ved hjoernet, ikke maalt |
| `dagens_platting.start_fra_pipegavl` | 0 cm | fra bilde: starter omtrent ved hjoernet mot pipegavlen |
| `dagens_platting.gulv_til_overkant` | 18 cm | ett trinn ned fra gulvet |
| `trinnstein.x` | -260 cm | midt i steinen, 25 cm utenfor plattingkanten |
| `trinnstein.y` | -20 cm | midt i steinen, like utenfor enden mot pipegavlen |
| `trinnstein.lengde` | 70 cm | anslag |
| `trinnstein.bredde` | 45 cm | anslag |
| `trinnstein.hoyde` | 22 cm | synlig over berget, anslag. Om lag halvveis opp til plattingen |
| `trinnstein.rotasjon` | 30 grader | lengderetning i forhold til X-aksen |
| `platting_a.dekketykkelse` | 25 cm | bjelkelag og bord, anslag |
| `orientering.pipegavl_mot_forkant` | 1 ja/nei | de 150 cm foran pipegavlen ligger ved forkanten der 600+510+400 er maalt |
| `orientering.venstre_felt_ved_glassvegg` | 1 ja/nei | venstre felt stikker 6 m ut fra glassveggen |
| `terreng_antatt.gulv_over_terreng_glassvegg` | 60 cm | fra bilde: ved pipegavlen ligger plattingen 40-45 cm over berget. Naer grensen paa 50 cm, maa maales |
| `terreng_antatt.gulv_over_terreng_glassvegg_soveromsende` | 65 cm | Erlend 05.12 (foto): enden mot soveromsgavlen har en hoeyere kant ned til terrenget, med murt sokkel under plattingkanten og spilepaneler under hytta. Anslag |
| `terreng_antatt.gulv_over_terreng_bak` | 100 cm | anslag fra bilder |
| `terreng_antatt.stigning_foran_per_meter` | 0 cm | fra bilde: berget foran glassveggen er omtrent flatt. Cm per meter, positivt = stiger ut fra hytta |
| `terreng_antatt.fall_bak_per_meter` | 7.5 cm | anslag, terrenget faller bak hytta |
| `bod.x` | 1380 cm | fra bilde, maa maales fra to hyttehjoerner |
| `bod.y` | 1100 cm | fra bilde, maa maales fra to hyttehjoerner |
| `bod.lengde` | 300 cm | fra bilde |
| `bod.bredde` | 240 cm | fra bilde |
| `bod.hoyde` | 215 cm | fra bilde |
| `bod.rotasjon` | 25 grader | fra bilde |
| `eiendom.punkt_i_hytta` | 1 ja/nei | antar at festepunktet ligger midt i hytta |
| `georef.ost` | 604289 m | adressepunkt, ikke kontrollert |
| `georef.nord` | 6562702 m | adressepunkt, ikke kontrollert |
| `georef.gulv_nn2000` | 0 m | 0 = ukjent. Regnes da fra terrengmodellen og gulv_over_terreng_bak |
| `georef.rotasjon` | 0 grader | leses av ortofoto |
| `georef.breddegrad` | 59.1906 grader | adressepunkt |
| `georef.lengdegrad` | 10.8255 grader | adressepunkt |
| `kledning.synlig_bordbredde` | 14.5 cm | anslag fra bilde av veggen ved vinduet, 05.12.2026 |
| `kledning.listbredde` | 9.5 cm | anslag fra samme bilde: sidebord ved vinduet |
| `kledning.hjornebord` | 9.5 cm | anslag fra samme bilde |
| `kledning.rund_list` | 7 cm | valgt: rund list rundt det runde vinduet |
| `plan.skillevegg_fra_pipegavl` | 450 cm | avstand fra utvendig pipegavl til stuesiden av skilleveggen. Anslag fra hvor vinduene sitter |
| `plan.skillevegg_tykkelse` | 10 cm | lett innervegg, anslag |
| `plan.bad_bredde` | 165 cm | badet ligger paa bakveggsiden, under badevinduet. Innvendig bredde, anslag |
| `plan.dor_bredde` | 80 cm | innerdoerer, anslag |
| `plan.dor_hoyde` | 200 cm | anslag |
| `plan.veggplate_tykkelse` | 1.2 cm | bjoerkefiner innvendig, anslag |
| `plan.gulvbord_tykkelse` | 2 cm | furugulv oppaa bjelkelaget. Gulvtykkelse ellers i maal.toml |
| `hems.gulv_over_stuegulv` | 210 cm | overkant hemsgulv, anslag |
| `hems.gulvtykkelse` | 12 cm | bjelker og bord, anslag |
| `hems.utstikk_over_stue` | 60 cm | hvor langt hemsen gaar forbi skilleveggen, anslag |
| `hems.front_hoyde` | 80 cm | brystning/rekkverk i hemsfronten, anslag |
| `bjelker.antall` | 3 cm | tre doble bjelker paa tvers i stua, fra bilder |
| `bjelker.bredde` | 5 cm | hver av de to bjelkene i paret |
| `bjelker.hoyde` | 20 cm | anslag |
| `bjelker.mellomrom` | 5 cm | luft mellom de to i paret |
| `bjelker.underkant_over_gulv` | 225 cm | anslag, litt under raftet |
| `peis.bredde` | 100 cm | hvit peis mot pipegavlen, anslag |
| `peis.dybde` | 55 cm | anslag |
| `peis.hoyde` | 110 cm | anslag |
| `peis.pipevegg_bredde` | 130 cm | graa pipevegg bak peisen, anslag |
| `kjokken.benk_dybde` | 60 cm | standard |
| `kjokken.benk_hoyde` | 90 cm | standard |
| `kjokken.overskap_dybde` | 35 cm | standard |
| `kjokken.overskap_underkant` | 145 cm | standard |
| `kjokken.overskap_hoyde` | 70 cm | standard |
| `kjokken.langs_bakvegg_fra` | 40 cm | benken langs bakveggen starter her, maalt fra pipegavlen. Slutter ved kjoekkendoera |
| `kjokken.langs_pipegavl_til` | 330 cm | benken langs pipegavlen gaar fra bakveggen hit, maalt fra glassveggen |
| `benk.lengde` | 180 cm | sittebenk under det hoeye vinduet paa pipegavlen |
| `benk.dybde` | 55 cm | anslag |
| `benk.hoyde` | 45 cm | anslag |
| `seng.bredde` | 160 cm | plassbygd seng, anslag |
| `seng.lengde` | 200 cm | anslag |
| `seng.hoyde` | 50 cm | ramme, anslag |
| `spisebord.lengde` | 160 cm | loest moebel, bare volum |
| `spisebord.bredde` | 80 cm |  |
| `spisebord.hoyde` | 75 cm |  |
| `lampe.diameter` | 75 cm | stor Akari-papirlampe i taket over bordet (Erlend 05.12.2026). Anslag |
| `lampe.underkant_over_gulv` | 160 cm | anslag |

I tillegg er alle dører og vinduer i `params/aapninger.toml` plassert etter bilder.
