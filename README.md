# Spend

Prosta i lekka aplikacja webowa (PWA) do monitorowania budżetu domowego oraz codziennych wydatków. Zbudowana z myślą o urządzeniach mobilnych, zoptymalizowana pod kątem szybkiego wprowadzania transakcji oraz pełnym wsparciem dla motywu jasnego i ciemnego.

## Funkcje

- Śledzenie wydatków: Szybkie dodawanie transakcji z predefiniowanymi kwotami i klawiaturą numeryczną na smartfonach.
- Budżet ogólny i kategoryzowany: Ustalanie limitów na cały miesiąc oraz osobno dla poszczególnych kategorii z wizualnymi paskami postępu.
- Stałe wydatki (Subskrypcje): Moduł powtarzalnych opłat (czynsz, abonamenty, serwisy streamingowe) rozliczanych automatycznie w zadanym dniu miesiąca.
- Panel administratora: Podgląd bazy użytkowników, bezpośrednie resetowanie haseł oraz usuwanie kont wraz z danymi powiązanymi.
- Analiza i historia: Podsumowania kategorii, wykresy wydatków oraz zaawansowane filtry po dacie i kwocie.
- Progresywna Aplikacja Webowa (PWA): Możliwość instalacji na ekranie głównym iOS i Androida.
- Dziennik zmian: Wbudowane okno powiadomień prezentujące nowości po aktualizacji aplikacji.

## Stos technologiczny

- Backend: Python 3, Flask, SQLAlchemy (SQLite), Flask-Login
- Frontend: HTML5, CSS (CSS Variables), Jinja2, Chart.js
- Deployment: Docker, Docker Compose (TrueNAS SCALE / Linux)

## Uruchomienie lokalne

### Wymagania

- Python 3.10+
- pip oraz wirtualne środowisko (venv)

### Konfiguracja

1. Sklonuj repozytorium:
   git clone https://github.com/kopersyn/spend.git
   cd spend

2. Utwórz i aktywuj środowisko:
   python3 -m venv venv
   source venv/bin/activate

3. Zainstaluj biblioteki:
   pip install -r requirements.txt

4. Uruchom serwer:
   python app.py

Aplikacja domyślnie startuje pod adresem http://localhost:5000.

## Docker

Uruchomienie w tle przez Docker Compose:

docker compose up -d --build