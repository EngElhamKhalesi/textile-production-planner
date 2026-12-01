# برنامه‌ریز خط تولید نساجی | Textile Line Planner

پروژه استاتیک آماده GitHub Pages برای برنامه‌ریزی مفهومی خط تولید پارچه، با رابط فارسی راست‌به‌چپ.

## انتشار در GitHub Pages
1. محتوای این پوشه را در ریشه شاخه `main` مخزن GitHub قرار دهید.
2. به **Settings > Pages** بروید.
3. در **Build and deployment** گزینه **Deploy from a branch** را انتخاب کنید.
4. شاخه `main` و پوشه `/ (root)` را انتخاب و **Save** کنید.
5. آدرس معمولاً `https://YOUR-ACCOUNT.github.io/YOUR-REPOSITORY/` است؛ جایگزینی نام حساب و مخزن لازم است و این نمونه آدرس تضمین‌کننده آدرس دقیق نیست.

## GitHub Pages deployment (English)
Upload this folder to the root of `main`. Open **Settings > Pages**, choose **Deploy from a branch**, select `main` and `/ (root)`, then **Save**. A typical URL is `https://YOUR-ACCOUNT.github.io/YOUR-REPOSITORY/`; replace both placeholders.

## قابلیت‌ها / Features
- انتخاب فصل و محصولات: نخی خنک woven، تریکوی خنک circular knit، جین کاغذی، مانتویی، کتی رسمی، پشمی، فوتر، جیر مصنوعی نساجی، جین و پشمی فاستونی.
- رنگ، طرح محصول، عرض و ظرفیت اختیاری؛ مسیر چهار فازی آماده‌سازی، شکل‌دهی، رنگ/تکمیل و QC/بسته‌بندی. مسیر تریکو circular knit است و چله/آهارزنی تاری از آن حذف می‌شود.
- صحنه procedural سه‌بعدی ۵۰×۳۰ متر با چهار زون، ۶ راپیری، چله‌پیچ، استنتر، QC، خدمات، OrbitControls و کلیک ماشین‌ها.
- GLB اختیاری با فایل محلی یا کلیک صریح روی `assets/factory.glb`؛ نبود مدل باعث 404 خودکار نمی‌شود.
- localStorage، JSON export، print/PDF، رابط واکنش‌گرا و کنترل‌های قابل دسترس.

## Technical notes
صفحهٔ اولیه با HTML استاتیک و CSS بحرانی در خود `index.html` ساخته شده است؛ بنابراین با دوبارکلیک و `file://` هم متن فارسی، انتخاب محصول و کارت‌های فاز دیده می‌شوند. `data.js` و `app.js` اسکریپت کلاسیک و افزونه‌ای هستند. Three.js و CDN برای نمایش اولیه لازم نیستند و در نبودشان برنامهٔ انتخاب، ذخیره، خروجی JSON و چاپ کار می‌کند.

برای پیش‌نمایش محلی، `python3 -m http.server` را در این پوشه اجرا کنید و `http://localhost:8000` را باز کنید.
