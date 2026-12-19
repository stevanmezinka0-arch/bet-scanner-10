# BET SCANNER 10 — početna verzija

Mobilna web aplikacija koja za današnje utakmice proverava poslednjih 10 završenih mečeva svakog tima i prikazuje timove koji imaju **najmanje 2 FTS, najmanje 2 Clean Sheet i najmanje 2 GG**. Tri uslova se broje nezavisno; ne moraju se desiti u istim utakmicama.

## Pokretanje na računaru

1. Instaliraj Python 3.11 ili noviji.
2. Raspakuj ZIP i otvori terminal u folderu `bet_scanner_10`.
3. Napravi virtuelno okruženje i instaliraj pakete:

   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Kopiraj `.env.example` u `.env`.
5. U `.env` nalepi NOVI API ključ iza `API_FOOTBALL_KEY=`. Ne stavljaj navodnike i ne šalji ključ u chat.
6. Pokreni `python app.py`.
7. Otvori `http://127.0.0.1:5000`.

Na telefonu možeš otvoriti adresu računara na istoj Wi-Fi mreži, npr. `http://192.168.1.20:5000` (IP računara proveri u mrežnim podešavanjima), ili kasnije postaviti aplikaciju na hosting sa HTTPS.

## Važna ograničenja prve verzije

- „Sve lige” znači sve lige koje tvoj API-Football paket vraća za izabrani datum.
- Skeniranje radi na zahtev klikom na dugme. Za automatsko jutarnje skeniranje potreban je server koji radi 24/7 i zakazivač; to nije uključeno u ovu lokalnu početnu verziju.
- Besplatna kvota može biti premala za proveru svih timova u svetu. Aplikacija zato ograničava broj istorijskih poziva preko `MAX_TEAM_CALLS_PER_SCAN` i jasno označava kada nisu provereni svi timovi.
- Rezultati se računaju iz poslednjih 10 dostupnih završenih utakmica po API-ju. FTS = tim je dao 0 golova; Clean Sheet = primio 0; GG = oba tima dala bar jedan gol.
- Proveri API potrošnju i pokrivenost u svom API-Football nalogu.

## Bezbednost

API ključ se čuva samo u lokalnom `.env` fajlu na serveru. Nemoj ga stavljati u HTML/JavaScript, GitHub ili javni chat. Pošto je raniji ključ bio podeljen u chatu, koristi samo regenerisani ključ.
