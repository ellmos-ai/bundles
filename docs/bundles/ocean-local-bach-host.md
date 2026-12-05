# OCEAN Local BACH Host

![OCEAN Local BACH Host — Klarwasser (CONTROL-Säule)](../../assets/banners/ocean-local-bach-host.svg)

> Der lokale Host eines OCEAN-Systems in der BACH-Ausgabe: die BACH-Laufzeit und die gemeinsame Bedienoberfläche, die sie ausliefert.

| | |
|---|---|
| **Bundle-ID** | `ocean-local-bach-host` |
| **Säule** | `control` — steuert das System |
| **Klasse** | `platform` — funktional, zählt in der Deployment-Auflösung |
| **Version** | 1.0.0 |
| **Status / Lifecycle** | `registered` / `draft` |
| **Sichtbarkeit** | `private` (bis eine Welle freigegeben ist) |
| **Komponenten** | 3 — zwei erforderlich, eine empfohlen |
| **Ring** | Host der Komposition `ocean-local-bach-public-ring1` |

## Wofür dieses Bundle da ist

Die übrigen Bundles beschreiben Fähigkeiten. Dieses beschreibt den Ort, an dem sie laufen: die BACH-Laufzeit mit Chat- und Hintergrund-Workern, Aufgabenspeicher, Planer und authentifizierter Steuer-API, dazu die statische Bedienoberfläche, die diese Laufzeit ausliefert. Eine OCEAN-Komposition in der BACH-Ausgabe besteht aus ihren Fähigkeits-Bundles und genau einem solchen Host.

Das Bundle ist absichtlich generisch. Es nennt keinen Rechner, keinen Pfad und kein Konto. Welcher Rechner den Host trägt und wo die Laufzeit liegt, sind Instanzdaten der Komposition, nicht des Rezepts.

BACH selbst hat keinen Eintrag im Modulregister. Eine Komposition bindet die Laufzeit an ihre eigene Quelle, zum Beispiel als mitgelieferte Quelle neben dem Rezept. Die Oberfläche dagegen löst über das Modulregister auf, und die Komposition pinnt sie auf ein veröffentlichtes Release.

## Das Bild: Klarwasser

Das Klarwasser ist die Control-Säule, und ihr Zeichen ist das Steuerrad. Für den Host passt es wörtlich: Er ist das Steuerhaus, in dem Laufzeit und Bedienoberfläche zusammenkommen und von dem aus die übrigen Bundles gefahren werden.

## Komponenten

Zwei Module, ein Skill.

| Rolle | Komponente | Version | Bedarf | liefert | braucht |
|---|---|---|---|---|---|
| Host-Laufzeit | `module:bach` | `v4-shadow` | erforderlich | — | — |
| Bedienoberfläche | `module:ellmos-system-gui` | `v4-shadow` | erforderlich | — | — |
| Host einrichten | `skill:system-onboarding` | `registry-current` | empfohlen | `verified-onboarding-receipt`, `sanitized-sync-receipt` | `canonical-authorities` |

**Profil:** `full`, ohne Ein- oder Ausschlüsse.

## Ampel

Der Rollout ist inkrementell: Ein Bundle geht grün, wenn **jede** seiner Komponenten öffentlich und geprüft ist. BACH, die Bedienoberfläche und der Skill sind öffentlich. Dieses Bundle ist damit **grün-fähig**.

Grün-fähig heißt nicht veröffentlicht. Die Freigabe einer Welle ist eine ausdrückliche Entscheidung des Eigentümers (`PRIVATE.txt`), und keine Automatik nimmt sie vorweg.

## Herkunft und Prüfbarkeit

| | |
|---|---|
| Manifest | [`manifests/bundles/ocean-local-bach-host/bundle.v1.json`](../../manifests/bundles/ocean-local-bach-host/bundle.v1.json) |
| Katalog-Eintrag | [`manifests/bundles.catalog.v1.json`](../../manifests/bundles.catalog.v1.json) |
| Funktionsvertrag | [`contracts/bundle-family-contract.v1.json`](../../contracts/bundle-family-contract.v1.json) |
| Zusicherungsvertrag | `contract:mandatory-assurance-v1` (1.0.0) |
| `content_hash` | `9e159fcb256f6d1a12afaeac7eced5b592e70629e4150bea4987cd2c60d619d9` |

Der `content_hash` läuft über das Manifest ohne das Hash-Feld selbst. Er ist an Ort und Stelle nachrechenbar, ohne Zusatzdatei.

Das Manifest wird **nicht hier gepflegt**, sondern aus der privaten Kompositionsquelle projiziert (`tools/export_from_source.py`). Der Banner dagegen entsteht in diesem Repo, aus `assets/design/` heraus: `python tools/generate_banner.py ocean-local-bach-host`. Mit `--check` statt Schreiben meldet das Werkzeug Abweichungen.

---

*Teil der Banner- und Seitenserie über alle 14 Bundles — [Übersicht](README.md). Bildsprache und Regeln der Serie: [`assets/design/README.md`](../../assets/design/README.md).*
