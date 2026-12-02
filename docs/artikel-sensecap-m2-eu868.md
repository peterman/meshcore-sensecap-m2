# SenseCAP M2 als MeshCore-Repeater auf 868 MHz

*2. Dezember 2026 · Peter*

Ein ausgedienter LoRaWAN-Gateway vom Typ **Seeed SenseCAP M2** läuft jetzt auch auf 868 MHz als vollwertiger MeshCore-Repeater. Die Firmware dafür stammt aus dem Projekt [meshcore-sensecap-m2](https://github.com/andyfowler/meshcore-sensecap-m2) von Andy Fowler. Sie war bisher nur für die US-Variante (915 MHz) ausgelegt.

In meinem Fork [peterman/meshcore-sensecap-m2](https://github.com/peterman/meshcore-sensecap-m2) habe ich sie für die europäische EU868-Variante angepasst und auf die openHop-Entwicklungsversion 1.1.5 gebracht, die noch nicht offiziell veröffentlicht ist. Ein und dasselbe Image erkennt jetzt selbst, ob es auf 868 oder 915 MHz arbeitet. Hier beschreibe ich, wie das Gerät funktioniert, was geändert werden musste und wie ihr es selbst nachbauen könnt.

## Die Ausgangslage

Der M2 ist eigentlich ein LoRaWAN-Gateway: ein MT7628-SoC mit 128 MB RAM unter OpenWrt, dazu ein WM1302-Modul mit dem Gateway-Chip **SX1302**, zwei Funk-Frontends **SX1250** und einem Frontend-Modul (FEM) mit Leistungsverstärker. Viele dieser Geräte liegen nach dem Ende von Helium-Hotspots oder LoRaWAN-Projekten ungenutzt herum.

Für MeshCore hat der SX1302 einen Haken: Seine Demodulatoren kennen nur 125, 250 und 500 kHz Bandbreite. MeshCore nutzt aber 62,5 kHz. Der Trick des Projekts: Jeder SX1250 enthält ein vollständiges LoRa-Modem aus der SX126x-Familie, also derselben wie der SX1262 in den meisten MeshCore-Nodes. Ein kleiner C-Dienst namens `m2modem` schaltet Radio A aus dem I/Q-Streaming in den normalen Transceiver-Betrieb. Der SX1302 dient dann nur noch als SPI-Durchreiche. Radio B bleibt im Streaming-Modus und liefert den Takt, ohne den sich das FEM nicht zwischen Senden und Empfangen umschalten lässt.

`m2modem` spricht das Modem-Protokoll von [openHop Repeater](https://github.com/openhop-dev/openhop_repeater) über TCP. openHop läuft unverändert darüber und bringt Dashboard, MeshCore-Fernverwaltung, MQTT-Observer und optional einen Companion mit.

## Warum der WM1302 eigentlich nicht geeignet ist

Der WM1302 ist ein Gateway-Konzentrator und für MeshCore von Haus aus die falsche Hardware. Dass der M2 trotzdem als Repeater läuft, liegt nur daran, dass `m2modem` den Konzentrator praktisch umgeht.

Ein Konzentrator ist für LoRaWAN gebaut. Die SX1250 liefern dort nur Rohdaten (I/Q-Samples), die eigentliche Demodulation übernimmt der SX1302. Er hört mit mehreren Demodulatoren gleichzeitig auf festen Kanälen und kann so viele Geräte parallel empfangen. Gesendet wird selten und zeitlich vom Netzwerkserver geplant.

Ein MeshCore-Repeater braucht das Gegenteil:

- **Eine schmale Bandbreite.** Die Demodulatoren des SX1302 arbeiten erst ab 125 kHz, Semtechs Treiber kennt nur 125, 250 und 500 kHz. Die 62,5 kHz der MeshCore-Presets sind damit nicht erreichbar.
- **Kanalprüfung vor jedem Senden.** Vor jeder Weiterleitung muss der Repeater per CAD prüfen, ob der Kanal frei ist, und schnell zwischen Empfang und Senden wechseln. Das Gateway-Konzept ist darauf nicht ausgelegt.
- **Ein einziger Kanal.** Die Mehrkanal-Fähigkeit des Konzentrators bringt in einem Mesh auf einer Frequenz nichts.

Deshalb unterstützt auch Meshtastic SX1302/SX1303-Boards offiziell nicht, und frühere Versuche, Gateways für MeshCore zu nutzen, sind genau hier gescheitert (siehe den Artikel von William Dillon unten).

Der Umweg über das LoRa-Modem im SX1250 löst das, hat aber seinen Preis:

- Der M2 wird zu einem **Einkanal-Gerät** wie jeder andere MeshCore-Node. Der eigentliche Vorteil des Konzentrators fällt weg.
- **Radio B** hat keinen Sendepfad und wird nur als Taktquelle gebraucht.
- Das **Frontend-Modul** lässt sich nur über Register des SX1302 schalten, und die reagieren nur, solange er getaktet ist. Fällt der Takt aus, sendet der M2 nur noch sehr schwach. Im Log erscheint dann `FEM control registers not responding`.
- Die BUSY-Leitung der Funkchips ist auf dieser Platine nicht lesbar. `m2modem` wartet deshalb zwischen SPI-Befehlen fest eine Millisekunde.
- Mit **128 MB RAM** ist wenig Luft. Repeater, Dashboard und ein Companion passen, weitere openHop-Plugins oft nicht.

Mein Fazit: Wer einen M2 ohnehin hat, bekommt einen robusten Repeater mit Gehäuse, Ethernet, PoE und bis zu 27 dBm. Wer neu kauft, ist mit einem Board mit direkt angebundenem SX1262 einfacher und günstiger dran.

## Warum es auf 868 MHz nicht einfach lief

Der Ansatz selbst ist bandunabhängig. Drei Stellen im Code waren aber fest auf die US-Variante eingestellt:

| Stelle | Original (US915) | Folge auf 868 MHz |
| --- | --- | --- |
| Image-Kalibrierung des SX1250 | für 902–928 MHz | Spiegelfrequenz-Unterdrückung falsch kalibriert, schlechtere Empfindlichkeit |
| TX-Gain-Tabelle | Seeeds Kalibrierung für das 915-MHz-Frontend | eingestellte und tatsächliche Sendeleistung weichen ab |
| Standardwerte | 910,525 MHz, SF7 | falsches Preset; das Takt-Radio wird beim Start auf 910 MHz kalibriert |

Dazu kommt die Hardware selbst: Die EU868- und die US915-Variante des M2 haben unterschiedliche Filter und eine unterschiedlich abgestimmte Endstufe. Ein US-Gerät taugt auf 868 MHz kaum, und umgekehrt.

## Der Umbau

Statt zwei getrennter Images wählt `m2modem` das Band jetzt zur Laufzeit: Liegt die eingestellte Frequenz unter 880 MHz, gilt EU868, sonst US915. Davon hängen zwei Dinge ab.

- **Image-Kalibrierung:** für 863–870 MHz mit den Werten `0xD7 0xDB`, für 902–928 MHz wie bisher `0xE1 0xE9`. Es sind dieselben Werte, die Semtechs eigene Treiberbibliothek `sx1302_hal` verwendet.
- **Sendeleistung:** Neben der US-Tabelle gibt es jetzt Seeeds EU868-Tabelle aus deren Open-Source-Firmware. Sie legt für jede Leistung zwischen 1 und 27 dBm fest, ob der Verstärker im FEM zugeschaltet wird und wie stark der SX1250 ihn ansteuert. In der EU-Variante schaltet der Verstärker erst ab 17 statt ab 16 dBm zu.

Als Standard ist jetzt das **MeshCore-EU/UK-Preset** eingestellt: 869,618 MHz, 62,5 kHz Bandbreite, SF8, CR 4/5. Wer in den USA unterwegs ist, wählt im openHop-Wizard einfach das US-Preset; Bandwahl und Kalibrierung ziehen automatisch nach. Im Log ist sofort sichtbar, was aktiv ist, z. B. `radio config (EU868 LUT): 869.618 MHz …`.

Außerdem habe ich openHop auf die Entwicklungsversion gehoben: Repeater 1.1.5.dev249 und Core 1.1.4.dev9. Weil die neue Web-Oberfläche anders minifiziert ist, greifen die M2-spezifischen Anpassungen am Dashboard jetzt über reguläre Ausdrücke statt fester Textstellen.

**Wichtig:** openHop 1.1.5 ist eine **Development-Version**. Sie ist noch nicht als Release getaggt, kann Fehler enthalten und sich jederzeit ändern. Für den Dauerbetrieb ist die stabile openHop 1.1.4 (Image v0.2.0 des Originalprojekts) die sichere Wahl. Die EU868-Anpassung lässt sich unverändert auch auf diesen Stand übernehmen, ein fertiges Image dafür gibt es aber noch nicht.

## Sendeleistung und Rechtliches

Das EU-Preset liegt im Teilband 869,4–869,65 MHz. Dort sind **500 mW ERP** (27 dBm ERP) bei 10 % Duty Cycle erlaubt. Die Kanalbreite von 62,5 kHz um 869,618 MHz passt vollständig hinein.

Der M2 kann bis zu 27 dBm am Antennenanschluss abgeben. Mit der mitgelieferten 3-dBi-Antenne ergibt das rund 27,9 dBm ERP und damit etwas zu viel. Stellt die Sendeleistung deshalb auf **höchstens 26 dBm** ein, bei Antennen mit mehr Gewinn entsprechend weniger. openHop startet mit 22 dBm, damit seid ihr ab Werk auf der sicheren Seite.

## Wie geprüft wurde und wo wir stehen

Das Image läuft auf meinem eigenen EU868-M2, der Dauertest steht noch aus.

- `m2modem` kompiliert gegen Semtechs `sx1302_hal` 2.1.0 mit Seeeds SPI-Patch ohne eine einzige Compiler-Warnung.
- Die Leistungsauswahl habe ich mit einem kleinen Testprogramm durchgespielt. Bei 869,618 MHz greift die EU-Tabelle, bei 910 und 915 MHz die US-Tabelle. Werte über 27 dBm werden auf 27 begrenzt, eine feste Obergrenze per `-P` wirkt ebenfalls.
- Das komplette OpenWrt-Image wurde über GitHub Actions in rund 53 Minuten erfolgreich gebaut.
- Die Änderungen sind per Pull Request in den Branch `openhop-1.1.5` gemergt. Dort liegen auch ein Changelog und eine ausführliche technische Beschreibung ([docs/eu868.md](https://github.com/peterman/meshcore-sensecap-m2/blob/openhop-1.1.5/docs/eu868.md)).

Der Funktest auf echter Hardware ist erfolgreich. Offen sind noch der Dauerbetrieb über längere Zeit und eine Messung der tatsächlichen Sendeleistung. Über die Ergebnisse berichte ich in einem Nachtrag.

## Selber nachbauen

Ihr braucht einen **SenseCAP M2 Multi-Platform in der EU868-Variante** und am besten eine Ethernet-Verbindung für die Einrichtung. Das Image enthält die Development-Version openHop 1.1.5, ist also zum Testen gedacht, nicht für einen wichtigen Standort. Achtung: Nach dem ersten Schritt lässt sich die Original-SenseCAP-Firmware nicht mehr über die Weboberfläche zurückspielen.

1. Am M2 anmelden (`https://<adresse>`, Zugangsdaten vom Aufkleber auf der Unterseite).
2. Seeeds Open-Source-Firmware in der **EU868-Variante** aus den [Seeed-Releases](https://github.com/Seeed-Solution/LoRa_Gateway_OpenWRT/releases) flashen, *Keep settings* abwählen.
3. Das MeshCore-Image (`…-squashfs-sysupgrade.bin`) aus dem Build meines Forks laden. Bis zum ersten Release liegt es als Artifact beim Build in den [GitHub Actions](https://github.com/peterman/meshcore-sensecap-m2/actions).
4. In der OpenWrt-Oberfläche (`http://<adresse>`, Benutzer `root`, ohne Passwort) unter *System → Backup / Flash Firmware* flashen, wieder ohne *Keep settings*. Der erste Start dauert etwa fünf Minuten.
5. Das openHop-Dashboard auf `http://<adresse>:8000` öffnen und im Wizard *SenseCAP M2 / other GPIO device*, *SenseCAP M2 (built-in radio)* und das **EU/UK-Preset** wählen.
6. Per SSH mit `logread -e m2modem` prüfen, ob `FEM control OK` und `radio config (EU868 LUT): 869.618 MHz …` erscheinen.

Danach läuft der M2 als Repeater und lässt sich wie gewohnt über die MeshCore-App oder das Dashboard verwalten, inklusive Regionen, Observer-Upload und Companion.

## Ausblick

Als Nächstes stehen der Dauertest, die Leistungsmessung und ein erstes eigenes Release mit fertigem Image an. Die EU868-Anpassung möchte ich nach dem Test auch dem Originalprojekt anbieten, damit sie allen zugutekommt. Langfristig soll mein openHop-Plugin simpleBot mit ins Image.

Wer einen M2 in der Schublade hat und mittesten möchte, meldet sich gern. Jeder zusätzliche Repeater stärkt das Netz.

## Danke und Links

- [andyfowler/meshcore-sensecap-m2](https://github.com/andyfowler/meshcore-sensecap-m2): das Originalprojekt, ohne das es diesen Umbau nicht gäbe
- [peterman/meshcore-sensecap-m2](https://github.com/peterman/meshcore-sensecap-m2): mein Fork mit EU868-Unterstützung (Branch `openhop-1.1.5`)
- [openHop Repeater und Core](https://github.com/openhop-dev): Repeater, Dashboard und MeshCore-Stack
- [Semtech sx1302\_hal](https://github.com/Lora-net/sx1302_hal): Treiberbibliothek, Quelle der Kalibrierwerte
- [Seeed LoRa\_Gateway\_OpenWRT](https://github.com/Seeed-Solution/LoRa_Gateway_OpenWRT): Open-Source-Firmware und Gain-Tabellen für den M2
- [MeshCore](https://github.com/meshcore-dev/MeshCore): Quelle des EU-Presets
- [William Dillon: The Unfortunate Unsuitability of using LoRa Gateway Concentrators with MeshCore](https://housedillon.com/blog/meshcore-and-lorawan/): Hintergrund zum 62,5-kHz-Problem
