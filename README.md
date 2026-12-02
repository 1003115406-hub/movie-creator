# Movie Creator (Lemo-Opuscar)

מחולל סרטונים בקוד מבוסס [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar), עם תמיכה בריבוי סרטונים ושמירה אוטומטית ב-GitHub Releases.

## הרצה מהירה

### בתוך GitHub Codespaces
1. פתחו Codespace על המאגר (ההתקנה החד-פעמית רצה אוטומטית ברקע).
2. הריצו את הסרטון הרצוי:
   ```bash
   bash build.sh three-meatballs
   ```
   *(או `bash build.sh` לבניית הסרטון העדכני ביותר).*
3. לחצו על `films/<name>/out/film.mp4` בסייר הקבצים כדי לצפות.

### בכל מחשב בפקודה אחת
```bash
curl -fsSL https://raw.githubusercontent.com/1003115406-hub/movie-creator/main/run.sh | bash
```

## מבנה הפרויקט
- `films/<name>/` — תיקייה נפרדת לכל סרטון (`TREATMENT.md`, `index.html`, `mix.py`).
  - `films/three-meatballs/` — סרטון קצר: *"3 קציצות ב-80 שקל?!"*.
- `build.sh` — מרנדר סרטון ספציפי (`bash build.sh <name>`).
- `run.sh` — התקנה + רינדור + פתיחת הסרטון.
- `.github/workflows/build-movie.yml` — מרנדר בענן בכל `push` ל-`films/` ומפרסם את ה-MP4 תחת **Releases** במאגר.
