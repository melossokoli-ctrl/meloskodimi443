# Debate Arena

**Projekti i Melos Sokoli** — dy agjentë debatojnë, i treti gjykon  
Niveli A · deri 20%

## Çfarë bën

Aplikacion web ku dy debatorë (Pro dhe Kundër) diskutojnë një temë në raunde të kontrolluara nga kodi. Në fund një Gjykatës i vlerëson me kritere fikse dhe jep pikë në JSON të validuar.

### Karakteristikat për nivelin A

| Kërkesa | Si është zbatuar |
|---------|------------------|
| Tre agjentë me role të ndara | `agents.py` — `SYSTEM_PRO`, `SYSTEM_KUNDER`, `SYSTEM_GJYKATES` |
| Raundet kontrollohen nga kodi | `app.py` → `/api/next` vendos kush flet dhe kur mbaron |
| Gjykatësi me kritere + JSON i validuar | Pydantic model `JudgeResult` + 4 kritere (0–10) |
| Përdoruesi mund të marrë rolin | Zgjedhja në formën e debatit të ri (`pro` / `kunder`) |
| Debatet ruhen dhe rishikohen | Skedarë JSON në `data/` + lista në faqen kryesore |
| Ndërfaqe e qartë | Faqe web me raundet, statusin dhe vendimin e gjykatësit |

**Nuk** është një LLM i vetëm që shkruan të tri rolet — çdo rol ka prompt dhe thirrje të veçantë.

## Instalimi

```bash
cd debate_arena
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Kopjo skedarin e shembullit dhe vendos çelësin:

```bash
cp .env.example .env
# Hap .env dhe vendos OPENAI_API_KEY (ose OpenRouter / Grok etj.)
```

## Nisja

```bash
python app.py
```

Hap në shfletues: [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Si përdoret

1. Kliko **+ Debat i ri**
2. Shkruaj temën (p.sh. „A duhet të lejohen telefonat në shkollë?”)
3. Zgjidh numrin e raundeve dhe rolin tënd (ose „Vetëm shiko”)
4. Kliko **Vazhdo raundin e radhës** — AI-të flasin njëri pas tjetrit
5. Nëse ke zgjedhur një rol, shkruaj argumentin kur të kërkohet
6. Pas raundeve, gjykatësi jep vendimin me pikë

## Struktura e projektit

```
debate_arena/
├── app.py              # Flask – raundet dhe ruajtja
├── agents.py           # Tre agjentët + validimi JSON
├── requirements.txt
├── .env.example
├── README.md
├── data/               # Debatet e ruajtura (JSON)
├── static/style.css
└── templates/
    ├── index.html
    ├── new.html
    └── debate.html
```

## Kriteret e gjykatësit

1. Forca e argumentit  
2. Përdorimi i fakteve / shembujve  
3. Cilësia e kundërpërgjigjes  
4. Qartësia dhe struktura  

Çdo kriter 0–10. Totali llogaritet dhe fituesi shpallet.

## Shënime

- Çelësi API vendoset vetëm në `.env` — **nuk** futet brenda `.zip`-it.
- Debatet ruhen lokalisht në `data/`.
- Për demo: krijo një debat me 2 raunde dhe rol „Vetëm shiko” që të shihet fluksi i plotë.

---

*Projekt shkollor — Agjent / Bot · Gjysmëvjetori I, 2026/27*