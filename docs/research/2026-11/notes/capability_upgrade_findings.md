# ממצאים לתכנית שדרוג היכולות — 29/11/2026

**מה זה:** השלמת פערים למחקר 26–27/11 (`docs/research/2026-11/`, PR #111) לפני כתיבת `docs/CFO_CAPABILITY_UPGRADE_PLAN.md`.
**איך נאסף:** מסמכים ציבוריים בלבד. בלי מפתחות, בלי התחברות, בלי קריאה מחויבת ל-SUMIT או ל-Open Finance. ה-GET היחידים לשרתים של הספקים היו לא-מאומתים: המפרט הציבורי (`swagger.json`), מסמכי `.well-known` ונקודת ה-MCP, שהחזירה 401.
**אימות:** שלושה סוכני מחקר אספו את החומר. הטענות שהתכנית נשענת עליהן אומתו ידנית מול המקור, ומסומנות **[אומת 29/11]**. שאר הטענות מגיעות מסיכום הסוכנים, ולכל אחת מצוין המקור שלה.
**הסימונים:** **(הסקה)** = מסקנה שלנו ולא טענת מקור. **(לא אומת)** = לא נמצא מקור ראשי.

---

## 1. SUMIT

### 1.1 המפרט הציבורי לא השתנה מאז 27/11

- **88 נתיבים.** `/creditguy/gateway/getreferencenumbers/` ו-`/customerservice/tickets/create/` עדיין חסרים. שישת הנתיבים החדשים קיימים, כולם `POST`. אין נתיב שקורא או כותב התאמות בנק או יומן: חיפוש של `match`, `reconc` ו-`journal` בשמות הנתיבים לא החזיר כלום. **[אומת 29/11]** — [swagger.json](https://api.sumit.co.il/swagger/v1/swagger.json)
- **חדש מאז 27/11:** לכל פעולה במפרט יש עכשיו סעיף "Required scopes". אפשר להזדהות במפתח (`Credentials`) או ב-OAuth bearer. כשמזדהים ב-OAuth, שדה `Credentials` חייב להיות ריק. — [swagger.json](https://api.sumit.co.il/swagger/v1/swagger.json)

**ההרשאות והמגבלות של הנתיבים החדשים, לפי המפרט:**

| נתיב | הרשאה (scope) | אפליקציה נדרשת | הערות |
|---|---|---|---|
| `/banks/accounts/listaccounts/` | `full` או `banks` | בנקים | כל החשבונות, כולל היסטוריים, בתשובה אחת. בלי דפדוף |
| `/banks/transactions/listtransactions/` | `full` או `banks` | — | `AccountID` חובה. `DateFrom`/`DateTo` כוללים. `PageSize` בין 10 ל-1,000, וברירת המחדל 10. השורות מהחדשה לישנה; ממשיכים כל עוד `HasNextPage`. לא כולל תנועות שהספק הסיר |
| `/accounting/customers/list/` | `full`, `readonly` או `customers` | הנהלת חשבונות | `PageSize` בין 10 ל-1,000. התאמה חלקית בשם. מייל, טלפון וח.פ — התאמה מדויקת |
| `/accounting/customers/get/` | כמו `list` | הנהלת חשבונות | לפי `CustomerID` פנימי, לא לפי ח.פ |
| `/books/databases/listdatabases/` | `full`, `readonly`, `booksbasic` או `booksreadonly` | Books | `PageSize` בין 10 ל-100 |
| `/books/databases/getdatabase/` | כמו `listdatabases` | Books | לפי `DatabaseID`. מחזיר הגדרות הנהלת חשבונות והגדרות מס ודיווח |

- **triggers:** `/triggers/triggers/subscribe/` דורש הרשאת `full` בלבד, וגם את אפליקציית Triggers. האירועים: CreateOrUpdate, Create, Update, Archive, Delete על תיקיית ישות. אין אירוע בנק או יומן. לא נמצא אם משלוח של trigger נספר כקריאה. — [swagger.json](https://api.sumit.co.il/swagger/v1/swagger.json)

### 1.2 ה-MCP של SUMIT: עדיין בלי רשימת כלים

- `GET https://api.sumit.co.il/mcp` מחזיר 401. **[אומת 29/11]**
- מסמך ההרשאות של המשאב לא השתנה. הוא מציע עשר הרשאות: `readonly`, `customers`, `accounting`, `expenses`, `booksbasic`, `banks`, `booksreadonly`, `booksfileexpenses`, `booksmatching`, `booksreporting`. ההרשאה `full` לא ביניהן. — [oauth-protected-resource/mcp](https://api.sumit.co.il/.well-known/oauth-protected-resource/mcp)
- שרת ההרשאות תומך רק ב-`authorization_code` עם PKCE S256. אין endpoint לרישום לקוח דינמי, ולכן נדרש client ID קבוע שמונפק מראש (הסקה). — [oauth-authorization-server](https://app.sumit.co.il/.well-known/oauth-authorization-server)
- לא נמצאו רשימת כלים, מדריך חיבור, הצהרה על אופן ספירת הקריאות או מאמר עזרה. מאמר ה-AI של SUMIT (עודכן 25/05/2025) עוסק בהתאמה חכמה, בזיהוי קבצים ובבוט תמיכה, ולא ב-MCP. — [שימוש ב-AI במערכת SUMIT](https://help.sumit.co.il/books/he/articles/11454182)

**המשמעות לרצף (הסקה):** טוקן OAuth ל-MCP אינו מפתח API עם תקרה חודשית בצד SUMIT. לכן השכבה השנייה של משמעת העלויות, תקרה לכל מפתח, לא קיימת בו.

### 1.3 האוטומציות בתוך SUMIT Books (התאמות ותיוק)

**התאמות אוטומטיות** — [מאמר 18555743](https://help.sumit.co.il/books/he/articles/18555743), עודכן 24/11/2026:
- רצות כל בוקר וסוגרות התאמות שזוהו, בכרטיסי מזומן/בנק, לקוחות, ספקים, ולקוחות-וספקים.
- מתחילות מ-1 בינואר של השנה הקודמת, ומתאימות רק כשפער התאריכים עד 45 יום.
- **הפעלה בתיק אחד:** "התאמות מהירות > הגדרות" ← "ביצוע התאמות אוטומטיות".
- **הפעלה בכמה תיקים:** "ניהול המשרד > הגדרות של כל התיקים" ← עמודת "ביצוע התאמות אוטומטיות".
- **תור הביקורת:** "היסטוריית התאמות", במסנן "סטטוס ביקורת = התאמות אוטומטיות לפני ביקורת". המבקר מסמן ולוחץ "אישור ביקורת". אפשר לבטל התאמה אוטומטית מתוך ההיסטוריה, כלומר הפעולה **הפיכה**.
- המאמר לא מזכיר API, MCP או עלות.

**אוטומציית התאמות (חוקי טקסט)** — [מאמר 17884120](https://help.sumit.co.il/books/he/articles/17884120), עודכן 11/11/2026:
- נמצאת ב"התאמות > קישורים נוספים > אוטומציית התאמות".
- כל חוק מגדיר כרטיס, טקסט מזהה בשדה הפרטים וחשבון נגדי.
- **החוקים רושמים פקודות נגדיות בפועל רק כש"ביצוע התאמות אוטומטיות" פעיל בתיק.** אחרת הם נשארים המלצות.

**תיוק קבצים אוטומטי** — [מאמר 17764764](https://help.sumit.co.il/books/he/articles/17764764), עודכן 25/11/2026:
- **הפעלה:** "הגדרות התיק > תיוק קבצים" ← "הפעלת תיוק קבצים אוטומטי".
- **שתי הגדרות:** אחוז ודאות ותקרת סכום.
- **מה ה-AI מחלץ:** אסמכתא, מספר הקצאה, תאריך, סכום וח.פ. אם יש לספק סוג תנועה וחשבון הוצאה ברירת מחדל, גם הם ממולאים.
- הפקודה **נשמרת במנה אוטומטית**.
- **נעצר לאישור ידני** כשהסכום מעל התקרה או כשיש אזהרה, למשל כפילות או תאריך חריג.
- **תצוגת טבלה** עם אחוז הדיוק ועם הפעולות "שמירה" ו"החזרה".

**מתי זה נכנס:** יומן העדכונים מונה "אוטומציית התאמות + ביקורת התאמות" כפריט 10 של אוקטובר 2026. אין שם רשומות מנובמבר. — [עדכונים](https://help.sumit.co.il/books/he/articles/6413230), עודכן 08/11/2026

**עוד מספטמבר–אוקטובר 2026, לפי אותו מקור:**
- סביבת הבדיקות נפתחה לכל הלקוחות.
- מעקב 2.0 ומעקב סטטוס דיווחים חודשי ושנתי לכל המשרד.
- סקירת קבצים משרדית במנה.
- ייצוא Excel במסכי בדיקת כפילויות, מעקב דיווחים וגיול חובות.

**ביקורת התאמות:** "התאמות > קישורים נוספים > ביקורת התאמות". — [מאמר 10333516](https://help.sumit.co.il/books/he/articles/10333516)

**המשמעות לרצף (הסקה):** אין ערוץ API לקריאת תור "לפני ביקורת". ערוצי הביקורת האפשריים היום:
- ריצת runbook בדפדפן, בתוך הסקילים המאושרים.
- ייצוא שהבעלים מעלה.
- בעתיד, כלי MCP, אם יפורסם.

### 1.4 תמחור וספירה

אין שינוי מ-27/11:
- פעולות וקריאות הן שני מונים נפרדים.
- הקריאות הכלולות הן פי 5 ממספר הפעולות.
- חריגה עולה כ-25% ממחיר פעולה.

מקור: [איך עובד המחירון](https://help.sumit.co.il/he/articles/5507895). לא נקרא מחדש היום.

---

## 2. Open Finance ו-Financy

### 2.1 ה-MCP של Financy: רשימת הכלים פורסמה

- **כלי קריאה:** `get_status`, `list_connections`, `list_accounts`, `list_transactions`, `list_integrations`, `get_receivables`, `list_invoicing_documents`, `list_invoicing_customers`, `get_proposal`. בתכנית Pro ומעלה: `list_clearing_settlements` ו-`list_card_transactions`.
- **כלי טיוטה:** `draft_receipt`, `draft_invoice`, `draft_invoice_receipt`, `draft_credit_note`.
- **[אומת 29/11]** — [cli.md](https://docs-financy.open-finance.ai/docs/cli.md), [mcp-chatgpt-claude.md](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)

**המחבר המתארח מול השרת המקומי:**

| | מחבר מתארח (`https://mcp.open-finance.ai/mcp`) | שרת מקומי (stdio) |
|---|---|---|
| הרשאה | OAuth, audience `https://mcp.open-finance.ai/`, scope `mcp:read` | מפתח API |
| רענון (`refresh_connections`) | אין. גם תשלומים ומחיקות אינם במחבר | יש. **20 קרדיטים לקריאה** |

**[אומת 29/11]** — [cli.md](https://docs-financy.open-finance.ai/docs/cli.md)

- **הגדרת בטיחות לכל מערכת:** "הגדרות ← חיבור ל-MCP ← גישה מאפליקציות AI חיצוניות" = כבוי / קריאה בלבד / גישה מלאה.
  - בגישה מלאה, טיוטות מונפקות בלי אישור ב-Financy.
  - בכל מצב אחר, הנפקה רק אחרי אישור בממשק Financy.
  - **[אומת 29/11]** — [mcp-chatgpt-claude.md](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)
- **בצד Claude:** המדריך ממליץ להשאיר את הכלים על **Needs approval**. **[אומת 29/11]**
- **תכניות:** Starter, Pro ו-Ultra בלבד; ב-Free אין MCP. חייב להיות מחובר בנק או כרטיס. — [mcp-chatgpt-claude.md](https://docs-financy.open-finance.ai/docs/mcp-chatgpt-claude.md)

### 2.2 SUMIT דרך Financy

הדף עודכן 28/11/2026, אחרי המחקר.

**מה Financy קוראת מ-SUMIT:** רק צד המכירות.

**כמה קריאות זה עולה ללקוח:**
- עדכון בערך כל 4 שעות, ועוד אחד לפני תדריך הבוקר. סך הכול כ-7 ביום.
- סריקה מלאה פעם בשבוע.
- "רענן עכשיו" לכל היותר פעם בשעה.
- **בפועל:** כ-350 קריאות בחודש בעסק קטן, וכ-450 בעסק עם כ-100 מסמכים בחודש.
- **אין הגדרה שמורידה את הקצב.**
- **[אומת 29/11]** — [sumit.md](https://docs-financy.open-finance.ai/docs/sumit.md)

**הסתירה על טיוטות נפתרה:** חמש מערכות חשבוניות מקבלות טיוטות: Invoice4U, Morning, SUMIT, iCount, Invoice Maven. AccountBook ו-Yesh Invoice לקריאה בלבד. — [sumit.md](https://docs-financy.open-finance.ai/docs/sumit.md), [business-systems-api.md](https://docs-financy.open-finance.ai/docs/business-systems-api.md) (עודכן 25/11)

**Business Systems API:**
- ספקים, חשבוניות ספק וספר ראשי — רק במחברי ERP (Priority, Rivhit, SAP B1), בתכנית Pro ומעלה.
- 600 בקשות לדקה למפתח.
- עד 20 טיוטות בשעה.
- רענון אחד לשעה לכל אינטגרציה.
- פיד השינויים נשמר 35 יום.
- מנהל ארגון יכול להגביל מפתח לפי מחבר ולחסום הכנת טיוטות.
- מקור: [business-systems-api.md](https://docs-financy.open-finance.ai/docs/business-systems-api.md)

### 2.3 פלטפורמת ה-B2B (docs.open-finance.ai)

**Webhooks** — [webhooks-event-types.md](https://docs.open-finance.ai/docs/webhooks-event-types.md):
- **שלושה אירועים:** שינוי סטטוס חיבור, שינוי סטטוס תשלום, עדכון נתוני session.
- **בלי חתימה.** האימות הוא header סודי שמגדירים, או טוקן OAuth.
- **מגבלת זמן:** 5 שניות.
- **אין לסמוך על שליחה חוזרת.**
- **מה חסר באירוע:** אין מזהה אירוע ואין חותמת זמן, ואין הבטחת סדר.
- **מה זה מחייב:** עיבוד אידמפוטנטי ואימות ב-`GET`.

**תשלומים:** יש תיעוד לתשלום בודד, מרוכז ומחזורי, וגם לסטטוסים. — [llms.txt](https://docs.open-finance.ai/llms.txt)

**מה לא נמצא:** הסכמת מייצג/רואה חשבון, מגבלות קצב, ושינויים מנובמבר. יומן השינויים ריק. — [changelog](https://docs.open-finance.ai/changelog/welcome-to-open-finance.md)

### 2.4 תנאי שימוש

- את נוסח תנאי השימוש לא הצלחנו לשלוף מחדש. סעיף האיסור על חיבור חשבונות של לקוחות (מ-02.08.2026) נשאר כפי שתועד ב-27/11 **(לא אומת מחדש)**.
- דף שיווקי טוען ש"עם גישה מלאה Claude/ChatGPT יכולים להנפיק מסמכים ישירות". — [financy terms/FAQ](https://financy.open-finance.ai/terms)

---

## 3. רשות המסים (חשבוניות ישראל)

### 3.1 סף מספר ההקצאה

לפי סיכומי חיפוש של הודעת הרשות מ-30.12.2025:
- ₪10,000 לפני מע"מ, מ-1.1.2026 עד 31.5.2026.
- **₪5,000 לפני מע"מ מ-1.6.2026.**

מקורות: [הודעה pa301225-2](https://www.gov.il/he/pages/pa301225-2), [שירות בקשת מספר הקצאה](https://www.gov.il/he/service/request-assignment-number-for-tax-invoice).

הדף הראשי החזיר 403 לשולף, ולכן **(לא אומת מול המקור הראשי)**. דף שאלות ותשובות ([faq_israel_invoice](https://www.gov.il/he/pages/faq_israel_invoice)) מנסח את הסף לפי סכום המע"מ, וזו סתירה שטרם הוכרעה.

**לרצף:** בדיקת "חשבונית מעל הסף בלי מספר הקצאה" צריכה לקרוא את הסף מטבלת חוקי המס לפי תאריך המסמך (`israeli_tax_rules.py`), לא מקבוע.

### 3.2 ה-API

- **מספר ההקצאה במשיכה המרוכזת:** עדיין לא אומת אם תשובת `MultiInvoiceInformationApi/v1/Details` כוללת אותו.
- **כתובות:** סביבת הניסוי `https://openapi.taxes.gov.il/shaam/tsandbox/...`, והייצור `.../shaam/production/...`. — [מסמך בתי תוכנה](https://www.gov.il/BlobFolder/generalpage/hor-software-other/he/IncomeTax_software-houses-260224.pdf)
- **מדריך:** [OpenApiUserGuide](http://secapp.taxes.gov.il/OpenApiUserGuide/OpenApiUserGuide.pdf) (לא נקרא).
- **תוקף ההרשאה:** קוד ההרשאה של העסק תקף 3 חודשים. מקור משני, תואם ל"התחברות כל 90 יום" מ-27/11.
- **אין חדש מאוקטובר–נובמבר 2026.**
- **לא נמצא:** חובת IP ישראלי, ומי חותם על נספח האבטחה.

---

## 4. "מנהל כספים מדבר" בתוך Claude — מה Claude מאפשר היום

**[אומת 29/11]** — [custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

**זמינות:** מחברים מותאמים (MCP מרוחק) זמינים ב-Free (אחד בלבד), Pro, Max, Ultra, Team ו-Enterprise.

**OAuth:** אפשר "Use your own OAuth client" עם Client ID (וסוד, אם יש). ב-SUMIT מוסיפים את `https://claude.ai/api/mcp/auth_callback` ככתובת חזרה. זה מכסה שרת בלי רישום דינמי, כמו של SUMIT. בפועל זה דורש שהבעלים יקבלו client ID מ-SUMIT **(לא אומת שהם מנפיקים)**.

**בקרת כלים, לכל משתמש:**
- אפשר לכבות כלים בודדים מתפריט "Search and tools".
- ההנחיה היא ללחוץ "Allow always" רק על כלי שסומכים עליו.

**בקרת כלים, לארגון:** ב-Team ו-Enterprise הבעלים קובעים לכל קטגוריה או כלי Always allow / Needs approval / Blocked. הקטגוריות הן קריאה מול כתיבה/מחיקה. **[אומת 29/11]** — [use connectors](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities). שהמשתמשים לא יכולים לעקוף את ההגדרה — לפי סיכום הסוכן בלבד.

**מצב מחקר:** במצב Research כלי מחבר יכולים לרוץ בלי אישור נוסף, ולכן יש לכבות מראש כלים שכותבים. **(לא אומת — לפי סיכום הסוכן בלבד.)**

---

## 5. מה השתנה מול המחקר של 27/11

| נושא | 27/11 | 29/11 |
|---|---|---|
| נתיבי SUMIT | 88, שניים הוסרו | זהה, עם הרשאה מוצהרת לכל נתיב |
| SUMIT MCP | אין רשימת כלים | זהה |
| אוטומציות SUMIT | ידוע שקיימות | נתיבי הפעלה, תור ביקורת והפיכות מתועדים; הושקו באוקטובר |
| Financy MCP | הכלים לא פורטו | רשימה מלאה; המחבר המתארח בלי רענון ובלי תשלום |
| Financy↔SUMIT | 350–450 קריאות; סתירה על טיוטות | הקצב מתועד (כ-7 ביום); טיוטות ל-SUMIT קיימות |
| סף הקצאה | — | ₪5,000 לפני מע"מ מ-1.6.2026 (לא אומת מול המקור הראשי) |
| Claude | — | OAuth client קבוע נתמך; בקרת כלים לארגון רק ב-Team/Enterprise |

## 6. עדיין לא אומת

- רשימת הכלים של ה-MCP של SUMIT, אופן ספירת הקריאות, ושער התכנית.
- האם משלוח trigger של SUMIT נספר כקריאה.
- האם האוטומציות של SUMIT עולות פעולות.
- האם SUMIT מנפיקה OAuth client ID לבעלי עסק.
- האם המשיכה המרוכזת מרשות המסים מחזירה מספר הקצאה; חובת IP ישראלי.
- הנוסח העדכני של תנאי Financy.
- התנאי במפתח SUMIT על "טכנולוגיות שאינן שומרות מידע" (D8).
