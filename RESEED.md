# שחזור חיבור ל-CareLink (Reseed) — מדריך שלב אחר שלב

## מתי צריך את זה?
כשהנתונים מפסיקים להגיע לדשבורד ולאפליקציה, **ובלוגים של Railway** מופיע שוב ושוב:
```
reauth failed: HTTP 401 — session likely expired, re-seed cookies
realtime: HTTP 401
```
זה אומר שה-session מול CareLink פג, וצריך להתחבר מחדש פעם אחת.

> ⚠️ **לא להריץ אם אין 401 בלוגים** — התחברות חדשה מבטלת את ה-session הפעיל.
> אם בדשבורד מופיע "אין נתונים מהמשאבה" — זו לא בעיית session, אלא שהמשאבה לא מסונכרנת עם הטלפון של המטופל.

### איך בודקים את הלוגים
railway.app ← פרויקט `desirable-transformation` ← שירות `carelink-uploader` ← **Logs**.
תקין = כל 5 דקות `reauth OK` ו-`realtime comms: live=True`.

---

## הכנה (פעם אחת בכל מחשב)

1. התיקייה `carelink-uploader` (מ-GitHub) עם סביבת Python:
   ```
   cd C:\Users\<user>\carelink-uploader
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt playwright
   ```
2. Railway CLI: `npm install -g @railway/cli`
3. קובץ `secrets.local` בתיקייה, עם שורה אחת:
   ```
   RAILWAY_TOKEN=<Project Token>
   ```
   יוצרים את הטוקן ב-Railway: הפרויקט ← **Settings** ← **Tokens** ← Create, סביבה **production**.
   (חייב להיות Project Token מהגדרות הפרויקט, לא Account Token.) לא להדביק אותו בצ'אט.

בדיקה שהטוקן עובד (מדפיס רשימת deployments, לא את הטוקן):
```
$l = Get-Content secrets.local | ? { $_ -match '^RAILWAY_TOKEN=' }; $env:RAILWAY_TOKEN = ($l -split '=',2)[1].Trim(); railway deployment list --service carelink-uploader --limit 1; $env:RAILWAY_TOKEN = $null
```

---

## שיטה א' — אוטומטית (מחשב אישי)

1. לסגור את **כל** חלונות Chrome (כולל באזור השעון).
2. בטרמינל:
   ```
   cd C:\Users\<user>\carelink-uploader
   .\reseed.ps1
   ```
3. נפתח Chrome על דף ההתחברות של CareLink ← **להתחבר** (שם משתמש, סיסמה, "אני לא רובוט").
4. הסקריפט עושה את כל השאר לבד. התוצאה הרצויה:
   ```
   Login captured.
   Pushed to Railway - waiting for the uploader to redeploy and confirm (up to 5 min)...
   Uploader accepted the new session.
   Removed RESEED and COOKIE_JAR, redeploying - ...
   SUCCESS: session restored and running from Firestore.
   ```

אם מופיע `ERROR: Chrome did not open its debug port (9222)` — במחשב יש תוכנת אבטחה שחוסמת את זה
(כך במחשב החברה, Elastic Endpoint). לעבור לשיטה ב'.

---

## שיטה ב' — העתקה ידנית מהדפדפן (כשהשיטה האוטומטית חסומה)

**חשוב:** את שלבים 1–5 לבצע ברצף, תוך כ-20 דקות.

### 1. התחברות באתר
ב-Chrome רגיל: **https://carelink.minimed.eu** ← להתחבר ← לחכות שהדשבורד ייטען.
(רק האתר במחשב — לא האפליקציה בטלפון.)

### 2. העתקת הבקשה
1. **F12** ← לשונית **Network**
2. **F5** (רענון הדף)
3. בתיבת הסינון למעלה להקליד: `users/me`
4. קליק ימני על השורה `me` ← **Copy** ← **Copy as cURL (bash)** (או cmd — שניהם עובדים)

### 3. שמירה לקובץ
לפתוח Notepad ← להדביק ← לשמור בשם:
```
C:\Users\<user>\carelink-uploader\curl.txt
```
(ב"שמור כסוג" לבחור **All Files**, כדי שלא ייווצר `curl.txt.txt`.)
**לא להדביק בצ'אט** — זה session חי.

### 4. לסגור את הלשונית של CareLink
רק לסגור. **לא להתנתק, ולא להתחבר שוב אחר כך.**

### 5. המרה ל-cookie_jar ודחיפה
```
cd C:\Users\<user>\carelink-uploader
.venv\Scripts\python.exe cookies_from_curl.py curl.txt
```
תקין:
```
found N cookies: ...
auth_tmp_token: valid for XX more min
check /patient/users/me -> HTTP 200  (session OK)
wrote cookie_jar.txt
```
ואז:
```
.\reseed.ps1 -CookieJar cookie_jar.txt
```
התוצאה הרצויה — אותה `SUCCESS` כמו בשיטה א'.

### 6. ניקוי
```
Remove-Item curl.txt
```
(`cookie_jar.txt` נמחק אוטומטית.)

---

## שיטה ג' — ידנית לגמרי דרך אתר Railway (אם גם הסקריפט נחסם)

אחרי שלב 5 של שיטה ב' (יש `cookie_jar.txt`):

1. Railway ← שירות `carelink-uploader` ← **Variables**:
   - `COOKIE_JAR` = כל התוכן של `cookie_jar.txt` (לפתוח ב-Notepad, Ctrl+A, Ctrl+C)
   - `RESEED` = `1`
   - Railway יעשה deploy לבד.
2. בלוגים לחכות ל:
   ```
   loaded N cookies from COOKIE_JAR env (seed)
   reauth OK
   ```
3. **ניקוי — קריטי:** למחוק את `RESEED` ואת `COOKIE_JAR` ← ואז **Redeploy** (מחיקה לבד לא מפעילה מחדש).
4. בלוגים לוודא: `loaded N cookies from Firestore` + `reauth OK`.
5. למחוק את `cookie_jar.txt` ו-`curl.txt` מהמחשב.

> למה חייבים למחוק את RESEED? אחרי ההתחברות הראשונה ה-uploader שומר את ה-session ב-Firestore ומחדש אותו שם.
> אם RESEED=1 נשאר — כל הפעלה מחדש תחזור ל-snapshot הישן (שכבר פג) וה-401 יחזרו.

---

## בדיקה סופית (בכל שיטה)

- **לוגים ב-Railway:** `loaded N cookies from Firestore` ← `reauth OK` ← `realtime comms: live=True` ← `written sg=...`
- **דשבורד** (https://voicecare-dashboard.web.app): ערך גלוקוז עם "עודכן לפני X דקות" (X קטן מ-20).
- **ב-Railway ← Variables** נשארים רק: `CARELINK_COUNTRY`, `FIREBASE_SERVICE_ACCOUNT`, `NS_HOST`, `UPLOAD_INTERVAL`.

---

## פתרון תקלות

| מה רואים | מה לעשות |
|---|---|
| `ERROR: add a line RAILWAY_TOKEN=...` | חסר `secrets.local` או השורה בו — ראה "הכנה" |
| `Invalid RAILWAY_TOKEN` | הטוקן פג או מסוג לא נכון — ליצור Project Token חדש (production) |
| `ERROR: Chrome did not open its debug port` | לסגור את כל חלונות Chrome ולנסות שוב; אם חוזר — שיטה ב' |
| `ERROR: no fresh CareLink login detected` | לא התחברת תוך 6 דקות — להריץ שוב; הסקריפט מציג את השגיאה של שלב הלכידה |
| `cookies_from_curl.py`: `no auth_tmp_token` / `expired` / `HTTP 401` | להתחבר שוב באתר, לרענן, להעתיק שוב |
| `FAILED: the uploader rejected the new session (401)` | ה-session פג לפני שנדחף — לחזור על התהליך מהר יותר |
| `TIMEOUT` | לבדוק את הלוגים ידנית לפני הרצה חוזרת |
| `COOKIE_JAR parse error` בלוגים | הערך הועתק לא שלם — להעתיק שוב את כל התוכן של `cookie_jar.txt` |
| הסקריפט נסגר בלי הודעה | במחשב יש תוכנת אבטחה שהורגת אותו — שיטה ג' (דרך אתר Railway) |

## 🔐 אבטחה
- `curl.txt` ו-`cookie_jar.txt` = session חי של CareLink. לא לשלוח, לא להדביק בצ'אט, למחוק בסוף.
- `secrets.local` = טוקן Railway. לא להעלות ל-GitHub (כבר ב-`.gitignore`).
- במחשב חברה: תוכנת האבטחה עלולה לסמן את התהליך כחשוד — כדאי לעדכן את ה-IT, או לבצע ממחשב אישי.
