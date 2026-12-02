# Spend

Prosta i lekka aplikacja webowa (PWA) do monitorowania budżetu domowego i codziennych wydatków. Zbudowana z myślą o urządzeniach mobilnych, zoptymalizowana pod szybkie wprowadzanie transakcji, z pełnym wsparciem motywu jasnego i ciemnego.

> 🎓 **Projekt tworzony przez studenta dla studentów.** Powstał, bo sam potrzebowałem prostego narzędzia do pilnowania studenckiego budżetu – bez reklam, bez zbędnych funkcji, bez opłat.

## Funkcje

- **Śledzenie wydatków** – szybkie dodawanie transakcji z predefiniowanymi kwotami i klawiaturą numeryczną na smartfonach.
- **Budżet ogólny i kategoryzowany** – limity na cały miesiąc oraz osobno dla kategorii, z paskami postępu.
- **Stałe wydatki (subskrypcje)** – powtarzalne opłaty (czynsz, abonamenty, serwisy streamingowe) rozliczane automatycznie w zadanym dniu; interwał miesięczny, roczny, co 2 lata lub własny.
- **Analiza i historia** – podsumowania kategorii, wykresy wydatków oraz filtry po dacie i kwocie.
- **Panel administratora** – podgląd użytkowników, resetowanie haseł i usuwanie kont wraz z powiązanymi danymi.
- **PWA** – instalacja na ekranie głównym iOS i Androida.
- **Dziennik zmian** – okno z nowościami po aktualizacji aplikacji (zobacz też [changelog.md](changelog.md)).

## Stos technologiczny

- **Backend:** Python 3, Flask, SQLAlchemy (SQLite), Flask-Login
- **Frontend:** HTML5, CSS (zmienne CSS), Jinja2, Chart.js
- **Wdrożenie:** Docker, Docker Compose (np. TrueNAS SCALE / Linux), gunicorn

## Uruchomienie lokalne

### Wymagania

- Python 3.10+
- `pip` oraz wirtualne środowisko (`venv`)

### Kroki

1. Sklonuj repozytorium:

   ```bash
   git clone https://github.com/kopersyn/spend.git
   cd spend
   ```

2. Utwórz i aktywuj środowisko wirtualne:

   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

3. Zainstaluj zależności:

   ```bash
   pip install -r requirements.txt
   ```

4. Uruchom serwer:

   ```bash
   python app.py
   ```

Aplikacja startuje pod adresem <http://localhost:5000>.

## Docker

1. Utwórz plik `.env` w katalogu projektu i ustaw własny, losowy klucz sesji:

   ```env
   SECRET_KEY=wpisz-tu-dlugi-losowy-ciag-znakow
   ```

   > Bez `SECRET_KEY` aplikacja użyje domyślnego klucza deweloperskiego – nie rób tak na serwerze dostępnym z internetu.

2. Zbuduj i uruchom kontener w tle:

   ```bash
   docker compose up -d --build
   ```

Aplikacja będzie dostępna pod adresem <http://localhost:8000>. Dane (baza SQLite) są przechowywane w katalogu `./instance`, więc przetrwają aktualizację kontenera.

Gotowy obraz jest też publikowany w GitHub Container Registry przy każdym tagu wersji: `ghcr.io/kopersyn/spend:latest`.

## Konto administratora

Aplikacja nie tworzy konta administratora automatycznie. Zarejestruj zwykłe konto, a następnie nadaj mu uprawnienia, ustawiając `is_admin = 1` w tabeli `user` bazy w katalogu `instance/` (np. przez `sqlite3`).

## Współpraca

Pomysły i poprawki są mile widziane – otwórz *issue* lub *pull request*.
