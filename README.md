# Movie Creator (Lemo-Opuscar)

One-command automated short-film generator powered by [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar).

## פקודה אחת להרצה וצפייה (One Command)

הריצו את הפקודה הבאה בטרמינל — היא תוריד את כל התלויות, תרנדר את הסרטון עם סאונד ומוזיקה, ותפתח אותו לצפייה אוטומטית:

```bash
curl -fsSL https://raw.githubusercontent.com/1003115406-hub/movie-creator/main/run.sh | bash
```

או אם כבר שכפלתם את המאגר:

```bash
git clone https://github.com/1003115406-hub/movie-creator.git && cd movie-creator && bash run.sh
```

## מה הסקריפט עושה?
1. בודק התקנת `git`, `node` (20+), `python3` (3.11+) ו-`ffmpeg`.
2. מתקין את ספריית `lemo-opuscar` לתיקיית `~/lemo-opuscar` (או לפי `LEMO_OPUSCAR_HOME`).
3. מתקין את חבילות ה-Node, הדפדפן Headless Chromium (Playwright) ואת סביבת ה-Python (`.venv`).
4. מייצר פסקול ואפקטים קוליים (`film/out/mix.wav`).
5. מריץ בדיקת קריאות טקסט (`readcheck.mjs`), מרנדר את הווידאו ב-1080p 24fps (`film/out/video.mp4`), ומאחד אותם לסרטון סופי (`film/out/film.mp4`).
6. פותח ומציג את הסרטון המוכן באופן אוטומטי.

## קבצי הפרויקט
- `run.sh` — פקודה אחת שמתקינה, בונה ופותחת את הסרטון.
- `build.sh` — סקריפט הבנייה (אודיו, בדיקת טקסט, רינדור וידאו, Mux).
- `film/index.html` — הסרטון בקוד (1920×1080, 24 שניות, סגנון Isometric Blueprint).
- `film/mix.py` — מחולל מוזיקה ואפקטים קוליים מסונכרנים לפריימים.
- `film/TREATMENT.md` — תסריט והוראות בימוי.
