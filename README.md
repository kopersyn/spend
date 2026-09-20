# Spend 💸

Nowoczesna, lekka aplikacja internetowa (PWA) do monitorowania i zarządzania wydatkami osobistymi oraz budżetem domowym. Zaprojektowana z myślą o urządzeniach mobilnych (mobile-first), wyposażona w płynny interfejs użytkownika w stylu fintech oraz pełne wsparcie dla trybu ciemnego i jasnego[cite: 1, 2].

---

## ✨ Funkcjonalności

- **Zarządzanie budżetem miesięcznym:** Ustalanie ogólnego limitu miesięcznego oraz dynamiczny wskaźnik zdrowia budżetu (statusy: *W normie*, *Uwaga*, *Przekroczono limit*)[cite: 1, 2].
- **Budżety kategorii:** Definiowanie niezależnych limitów wydatków na wybrane kategorie wraz z wizualnymi paskami postępu[cite: 1, 2].
- **Szybkie dodawanie wydatków:** Modal dodawania z pastylkami szybkiego wyboru kwot (`+10 zł`, `+20 zł`, `+50 zł`, `+100 zł`) automatycznie sumującymi wartość.
- **Dopasowanie mobilne:** Wymuszanie klawiatury numerycznej z separatorem dziesiętnym (`inputmode="decimal"`) na smartfonach[cite: 1].
- **Statystyki i wykresy:** Przejrzysta analiza wydatków według kategorii na interaktywnym wykresie[cite: 1, 2].
- **Filtrowanie i wyszukiwanie:** Wyszukiwarka transakcji oraz zaawansowane filtry po kategoriach, zakresie dat i przedziałach kwot[cite: 1].
- **Tryb ciemny / jasny:** Automatyczne wykrywanie preferencji systemowych z możliwością ręcznego przełączenia jednym kliknięciem[cite: 1, 2].
- **Zoptymalizowane PWA:** Gotowe do dodania do ekranu głównego telefonu (iOS / Android)[cite: 1].
- **Okienko aktualizacji (Changelog):** Informowanie użytkownika o nowościach w kolejnych wydaniach z możliwością przewijania listy zmian[cite: 1, 2].

---

## 🛠️ Stos technologiczny

- **Backend:** Python (Flask, Flask-Login, SQLAlchemy / SQLite)[cite: 1]
- **Frontend:** Jinja2 Templates, semantyczny HTML5, nowoczesny CSS (Custom Variables, Flexbox, CSS Grid)[cite: 1, 2]
- **Interaktywność:** Vanilla JavaScript (ES6+), Chart.js[cite: 1]
- **PWA:** Web App Manifest, Service Worker[cite: 1]

---

## 🚀 Uruchomienie lokalne

### Wymagania
- Python 3.10+
- `pip` oraz środowisko wirtualne (zalecane)

### Instalacja krok po kroku

1. **Sklonuj repozytorium:**
   ```bash
   git clone [https://github.com/kopersyn/spend.git](https://github.com/kopersyn/spend.git)
   cd spend