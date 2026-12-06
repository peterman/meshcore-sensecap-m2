# Changelog

Änderungen dieses Forks (`peterman/meshcore-sensecap-m2`) gegenüber dem Upstream
[andyfowler/meshcore-sensecap-m2](https://github.com/andyfowler/meshcore-sensecap-m2).
Basis ist Upstream `v0.2.0` (`487f718`). Format angelehnt an
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [Unreleased] – Branch `m2-image-2026-12`

Sammelt `openhop-1.1.5` (EU868), `m2modem-false-preamble` (PR #2) und
`policy-transport-scope` (PR #3) für das nächste M2-Image.

### Hinzugefügt
- **Policy Engine: Feld `transport_scope`** (PR #3, Patch
  `feed/openhop-repeater/patches/002-policy-transport-scope.patch`). Liefert den
  Namen des Transport-Keys (Scope/Region, z. B. `de-sn-dd`), dessen Code zum Paket
  passt, sonst `null`. Wird nur berechnet, wenn eine Regel das Feld abfragt, und
  aktualisiert `last_used` der Keys nicht. Im Policy-Editor als „Transport Scope“
  wählbar (nur `equals`/`not_equals`; `in` wäre bei Text eine Teilstring-Suche).
- **EU868-Unterstützung für `m2modem`** (PR #1, `da94f45`, Merge `07d8f2c`).
  Das Band wird zur Laufzeit aus der eingestellten Frequenz bestimmt
  (`BAND_EU(f)`: unter 880 MHz = EU868, sonst US915). Ein Image läuft damit auf
  EU868- und US915-Geräten.
  - SX126x-Image-Kalibrierung (`CalibrateImage`, Opcode `0x98`): `0xD7 0xDB` für
    863–870 MHz, `0xE1 0xE9` für 902–928 MHz. Die Werte entsprechen
    `sx1302_hal` V2.1.0, `libloragw/src/loragw_sx1250.c`.
  - Zweite TX-Gain-Tabelle `TXLUT_EU868` aus Seeeds EU868-Kalibrierung
    (`LoRa_Gateway_OpenWRT`: `EU_863_870_TTN.json`, `tx_gain_lut_868_*` in
    `gen_lora_conf`). Die FEM-PA wird dort ab 17 dBm statt ab 16 dBm zugeschaltet.
  - Die Logzeile zeigt die aktive Tabelle an:
    `radio config (EU868 LUT): 869.618 MHz BW62500 SF8 CR4/5 …`
- `docs/eu868.md`: Hintergrund, Prüfungen, Testanleitung und Quellen zur
  EU868-Anpassung.
- `docs/artikel-sensecap-m2-eu868.md`: Artikel für die Webseite zum EU868-Umbau,
  einschließlich der Gründe, warum der WM1302-Konzentrator für MeshCore
  eigentlich nicht geeignet ist.

### Geändert
- **m2modem: falsche Preambles blockieren TX/CAD nicht mehr** (`cf884ca`, PR #2).
  Das SX1250 meldet im vollen Band viele Male pro Sekunde PreambleDetected auf
  Rauschen. TX und CAD gelten jetzt erst als „busy“, wenn HeaderValid kommt; ohne
  Header nach Ablauf der Haltezeit als frei. Die stündliche Logzeile zählt
  CAD busy/clear und ignorierte Preambles. Gemessen am M2: TX-Fehler 41 % → 16 %.
- **Default-CAD-Schwellen 22/10** statt openHops 10/5 (`b55bd4d`, PR #2). Mit
  10/5 meldete CAD Rauschen als Kanalbelegung, 38 % der TX liefen aus dem
  LBT-Budget; mit 22/10 noch 5 %. Ein Wert, der schon im Template steht, gewinnt.
- **Weniger RAM für openHop** (`7ec4536`, PR #2). SQLite-Cache auf 256 kB, WAL-
  Checkpoint alle 256 Seiten und höchstens 1 MB. `db-snapshot trim` läuft
  stündlich per Cron und vor jedem Save (CRC-Fehler/Netznutzung älter als 2 Tage,
  danach WAL-Truncate). Gemessen: MemAvailable 6,8 → 18,4 MB.
- `PKG_RELEASE`: m2modem und meshcore-m2-base r3, damit sie über die per Hand
  eingespielten Test-Builds (r2) hinausgehen.
- **Quellen aktualisiert (2026-12-05)**:
  - openHop Repeater `687aa56` (`1.1.5.dev268`, 19 Commits nach dev249), u. a.
    Offline-Funkpreset-Parsing, monotone Uptime, Fix für verzögerte Nachbarkarte.
  - openHop Core `1fb7305` (`1.1.4.dev11`), u. a. „Retain modem-reported TX power
    from TCP config replies“ (betrifft `modem_tcp`/m2modem) und konfigurierte
    Preamble in Companion-Timeouts.
  - `PKG_VERSION` openhop-repeater `2026.12.05`. Abhängigkeiten unverändert,
    Patches 001/002 und `openhop_tweaks.py` greifen weiterhin (geprüft).
  - waev:outpost 0.9.423 (vorher 0.9.416). Neu ist eine Gast-UI (`ui/guest/`),
    nach dem Trimmen ca. 3 MB mehr unkomprimiert. Die Trim-Liste passt weiterhin.
  - OpenWrt v24.10.8 (vorher v24.10.7).
- **openHop auf Dev-Stand 1.1.5 gepinnt** (`03deb68`).
  - Ursprünglich openHop Repeater `371cafe` (`1.1.5.dev249`) und Core `63f9d30`
    (`1.1.4.dev9`), seit 2026-12-05 siehe oben.
  - Der Setup-Wizard-Patch greift weiterhin.
  - `openhop_tweaks.py`: Die neu gebaute Web-UI hat andere minifizierte
    Variablennamen. Banner- und Sidebar-Badge-Edits greifen deshalb jetzt per
    Regex (`edit_re`). Geprüft gegen die Bundles von 1.1.4 und vom Dev-Stand.
- **Default-Funkpreset ist jetzt MeshCore EU/UK**: 869.618 MHz, BW 62.5 kHz,
  SF8, CR 4/5.
  - Geändert im `cfg`-Default von `m2modem.c`. Dieser Wert ist relevant, weil
    `sx1250_setup()` das Takt-Radio B damit kalibriert, bevor openHop seine
    Konfiguration sendet.
  - Geändert in `feed/meshcore-m2-base/files/meshcore.config`.
  - Für US/Canada wählt man im openHop-Wizard 910.525 MHz / 62.5 / SF7 / CR 4/5.
    Bandwahl und Kalibrierung passen sich automatisch an.
- `meshcore.config`: Der Kommentar zu `tx_power` nennt das EU-Limit. Im Band
  869,4–869,65 MHz sind 500 mW ERP erlaubt, mit der 3-dBi-Stock-Antenne also
  höchstens 26 dBm am Anschluss.
- README: Hinweis auf Seeeds EU868-Image (Install-Schritt 2) und auf das
  EU/UK-Preset im Setup-Wizard. Neuer Link auf `docs/eu868.md`.

### Hinweise
- openHop 1.1.5 ist eine **Development-Version** (noch nicht getaggt). Für den
  Dauerbetrieb ist openHop 1.1.4 (Upstream `v0.2.0`) die stabile Wahl.
- `meshcore.config` hat durch den API-Commit Mode `100644` statt `100755`
  bekommen. Das wirkt sich nicht aus, weil das Makefile die Datei per
  `INSTALL_CONF` mit festem Mode installiert.
- `build/build.sh` hat durch den API-Commit `63be5fd` ebenfalls Mode `100644`.
  Der GitHub-Workflow ruft das Skript direkt auf und schlägt so fehl. Lösung:
  im Workflow `bash /src/build/build.sh` aufrufen oder den Mode wieder auf
  `100755` setzen (beides über die API nicht möglich).
- Vor `sysupgrade` openHop stoppen: Das Image (ca. 26 MB) liegt in `/tmp` im
  RAM, und bei laufendem openHop sind nur ca. 14 MB frei.

### Builds
| Run | Commit | Ergebnis | Artifact |
|---|---|---|---|
| [#3](https://github.com/peterman/meshcore-sensecap-m2/actions/runs/46913031085) (2026-12-02) | `da94f45` (`eu868-support`) | erfolgreich, ~53 min | `meshcore-sensecap-m2-image` (ca. 25 MB) |
| lokal, Build-Host (2026-12-05) | `63be5fd` (`m2-image-2026-12`) | erfolgreich, ~66 min | `meshcore-sensecap-m2-24.10.8-…-squashfs-sysupgrade.bin`, 25 822 002 Byte, sha256 `37c5bab7…f0c2db` |

**Flash-Test 2026-12-06** (EU868-M2, `sysupgrade` mit Konfigurationsübernahme):
24.10.8 bootet, m2modem meldet `radio config (EU868 LUT) … pre 16`, openHop
`1.1.5.dev268` startet ohne Fehler. Die Companion-Identität mit 313 Kontakten
und 6 Kanälen bleibt erhalten, ebenso `policy.yaml`. Overlay 2,3 von 7,1 MB
belegt, MemAvailable ca. 15 MB.

### Offen
- [x] Funktest auf einem EU868-M2: erfolgreich.
- [x] Image `m2-image-2026-12` auf den EU868-M2 geflasht (2026-12-06).
- [ ] Dauertest auf dem EU868-M2 (Policy-Treffer, BBS-Verbindung).
- [ ] Tatsächliche Sendeleistung auf 869.618 MHz nachmessen.
- [ ] README Install-Schritt 3 und Badges auf die Releases dieses Forks umstellen,
      sobald ein eigenes Release existiert.
- [ ] Optional: `ports/rak2287-pi/m2modem_rak2287.c` hat dieselbe fest eingetragene
      US-Image-Kalibrierung (`0xE1 0xE9`).
- [ ] openHop wieder auf einen Release-Tag pinnen, sobald 1.1.5 getaggt ist.

## Upstream

Alles bis einschließlich `v0.2.0` stammt aus
[andyfowler/meshcore-sensecap-m2](https://github.com/andyfowler/meshcore-sensecap-m2/releases).
