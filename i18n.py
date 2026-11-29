"""All texts in three languages. Tuple index: 0 English, 1 O'zbekcha (Latin), 2 Русский.

English is the default language (DEFAULT_LANG = 0). Crop and region names live in core.py.
"""
import streamlit as st

LANGS = {"English": 0, "O'zbekcha": 1, "Русский": 2}
# Short labels shown in the language switch in the top-right corner.
LANG_CODES = {"English": "EN", "O'zbekcha": "UZ", "Русский": "RU"}
DEFAULT_LANG = 0

MONTHS = (
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    ("yan", "fev", "mar", "apr", "may", "iyun", "iyul", "avg", "sen", "okt", "noy", "dek"),
    ("янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"),
)
WEEKDAYS = (
    ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    ("Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"),
    ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
)

TXT = {
    # ---------- navigation
    "nav_home": ("Home", "Bosh sahifa", "Главная"),
    "nav_explore": ("Explore Uzbekistan", "O'zbekistonni o'rganish", "Регионы Узбекистана"),
    "nav_recommend": ("Crop advisor", "Ekin maslahatchisi", "Подбор культур"),
    "nav_alerts": ("Early warnings", "Erta ogohlantirish", "Раннее предупреждение"),
    "nav_method": ("How it works", "Qanday ishlaydi", "Как это работает"),
    "nav_satellite": ("Satellite dashboard", "Sun'iy yo'ldosh monitoringi", "Спутниковый мониторинг"),
    "lang": ("Language", "Til", "Язык"),
    "brand_sub": ("Agricultural intelligence for Uzbekistan", "Qishloq xo'jaligi uchun aqlli tizim",
                  "Агроаналитика для Узбекистана"),

    # ---------- hero
    "hero_1": ("Smarter Agriculture.", "Aqlli qishloq xo'jaligi.", "Умное сельское хозяйство."),
    "hero_2": ("A More Resilient Future.", "Barqaror kelajak.", "Более устойчивое будущее."),
    "hero_sub": (
        "Empowering Uzbekistan's farmers with intelligent crop recommendations, environmental insights, and early disaster warnings.",
        "O'zbekiston fermerlariga aqlli ekin tavsiyalari, ekologik tahlil va erta ogohlantirishlar bilan yordam beramiz.",
        "Помогаем фермерам Узбекистана умными рекомендациями по культурам, анализом климата и ранними предупреждениями о бедствиях.",
    ),
    "cta_explore": ("Explore Your Region", "Hududingizni o'rganing", "Изучить ваш регион"),
    "cta_how": ("Discover How It Works", "Qanday ishlashini bilib oling", "Как это работает"),
    "cta_recommend": ("Get crop advice", "Ekin tavsiyasini oling", "Получить рекомендации"),
    "cta_alerts": ("See warnings", "Ogohlantirishlarni ko'ring", "Смотреть предупреждения"),
    "hero_note": ("Weather data: Open-Meteo. Crop numbers are rough guides.",
                  "Ob-havo: Open-Meteo. Ekin raqamlari taxminiy.",
                  "Погода: Open-Meteo. Цифры по культурам приблизительные."),

    # ---------- challenge
    "ch_eyebrow": ("The challenge", "Muammo", "Проблема"),
    "ch_title": ("Four pressures on every field", "Har bir dalaga ta'sir qiladigan to'rtta xavf",
                 "Четыре угрозы для каждого поля"),
    "ch_intro": (
        "Uzbekistan's farms depend on water, healthy soil and a climate that is harder to predict each year.",
        "O'zbekiston xo'jaliklari suv, sog'lom tuproq va yildan-yilga bashorat qilish qiyinlashayotgan iqlimga bog'liq.",
        "Хозяйства Узбекистана зависят от воды, здоровой почвы и климата, который с каждым годом сложнее предсказать.",
    ),
    "ch_water": ("Water scarcity", "Suv tanqisligi", "Нехватка воды"),
    "ch_water_t": ("Irrigation water does not always arrive on time or in the amount crops need. Summer is the hardest season.",
                   "Sug'orish suvi har doim o'z vaqtida va kerakli miqdorda kelmaydi. Eng og'ir fasl — yoz.",
                   "Поливная вода не всегда приходит вовремя и в нужном объёме. Тяжелее всего летом."),
    "ch_salt": ("Soil salinity", "Tuproq sho'rlanishi", "Засоление почв"),
    "ch_salt_t": ("Salt builds up under irrigation. Salt-sensitive crops lose yield long before the damage is visible.",
                  "Sug'orish natijasida tuproqda tuz to'planadi. Sho'rga sezgir ekinlar zarar ko'zga ko'rinmasdan oldin hosildan ayriladi.",
                  "Под поливом соли накапливаются. Чувствительные к засолению культуры теряют урожай задолго до видимого ущерба."),
    "ch_climate": ("Climate variability", "Iqlim o'zgaruvchanligi", "Изменчивость климата"),
    "ch_climate_t": ("Late spring frosts and hot spells come at different dates each year, so a fixed planting calendar is no longer enough.",
                     "Bahorgi kech sovuqlar va jazirama kunlar har yili boshqa sanada keladi. Qat'iy kalendar endi yetarli emas.",
                     "Поздние весенние заморозки и жара приходят в разные сроки каждый год, поэтому фиксированного календаря уже недостаточно."),
    "ch_vuln": ("Farm vulnerability", "Fermerlarning zaifligi", "Уязвимость фермеров"),
    "ch_vuln_t": ("One lost frost night or heat wave can wipe out a season's income for a small family farm.",
                  "Bitta sovuq tun yoki issiqlik to'lqini kichik oilaviy xo'jalikning butun mavsumlik daromadini yo'q qilishi mumkin.",
                  "Одна морозная ночь или волна жары может уничтожить доход за сезон для небольшого семейного хозяйства."),
    "ch_stat_note": ("Numbers below are calculated from the saved Open-Meteo history for these places (2015–2025). They are not outside estimates.",
                     "Quyidagi raqamlar shu joylarning Open-Meteo tarixi (2015–2025) asosida hisoblangan. Tashqi taxmin emas.",
                     "Цифры ниже посчитаны по сохранённой истории Open-Meteo для этих мест (2015–2025), это не внешние оценки."),
    "ch_stat_frost": ("years with a late frost (apricot)", "yil kech sovuq bo'lgan (o'rik uchun)",
                      "лет с поздним морозом (абрикос)"),

    # ---------- how it works (short on home, full on method page)
    "how_eyebrow": ("How it works", "Qanday ishlaydi", "Как это работает"),
    "how_title": ("From weather data to a decision", "Ob-havo ma'lumotidan qarorgacha",
                  "От данных о погоде к решению"),
    "st1_t": ("Select your region", "Hududingizni tanlang", "Выберите регион"),
    "st1_b": ("Pick a region on the map. The app loads its climate history.",
              "Xaritadan hududni tanlang. Ilova uning iqlim tarixini yuklaydi.",
              "Выберите регион на карте. Приложение загрузит его климатическую историю."),
    "st2_t": ("Analyze conditions", "Sharoitni tahlil qilish", "Анализ условий"),
    "st2_b": ("We compare frost dates, heat, rain and water need for each crop.",
              "Har bir ekin uchun sovuq sanalari, issiqlik, yog'in va suv talabini solishtiramiz.",
              "Сравниваем даты заморозков, жару, осадки и потребность в воде для каждой культуры."),
    "st3_t": ("Discover suitable crops", "Mos ekinlarni toping", "Найдите подходящие культуры"),
    "st3_b": ("Crops are ranked with a score and a short reason for each.",
              "Ekinlar ball va har biri uchun qisqa sabab bilan saralanadi.",
              "Культуры ранжируются по баллу, для каждой есть короткое объяснение."),
    "st4_t": ("Receive early warnings", "Erta ogohlantirish oling", "Получайте раннее предупреждение"),
    "st4_b": ("Frost, heat, heavy rain and water shortage are shown with a risk level and the day they are expected.",
              "Sovuq, issiqlik, kuchli yomg'ir va suv tanqisligi xavf darajasi va kutilayotgan kuni bilan ko'rsatiladi.",
              "Заморозки, жара, сильный дождь и нехватка воды показаны с уровнем риска и днём ожидания."),

    # ---------- final CTA + footer
    "final_title": ("Every Seed Deserves the Right Conditions.", "Har bir urug' munosib sharoitga loyiq.",
                    "Каждое семя заслуживает нужных условий."),
    "final_sub": ("Make informed decisions. Protect your harvest. Build a more resilient agricultural future for Uzbekistan.",
                  "Asosli qaror qabul qiling. Hosilni asrang. O'zbekiston uchun barqaror qishloq xo'jaligi kelajagini quring.",
                  "Принимайте обоснованные решения. Берегите урожай. Стройте устойчивое будущее сельского хозяйства Узбекистана."),
    "cta_start": ("Start Exploring", "Boshlash", "Начать"),
    "foot_about": ("About", "Loyiha haqida", "О проекте"),
    "foot_about_t": ("Plant + Frost is a hackathon project for Uzbek farmers. It gives crop and frost-risk guidance from public weather data.",
                     "Plant + Frost — o'zbek fermerlari uchun xakaton loyihasi. Ochiq ob-havo ma'lumotiga asoslangan ekin va sovuq xavfi bo'yicha maslahat beradi.",
                     "Plant + Frost — хакатон-проект для фермеров Узбекистана. Даёт рекомендации по культурам и риску заморозков на основе открытых данных о погоде."),
    "foot_tech": ("Technology", "Texnologiya", "Технологии"),
    "foot_tech_t": ("Python, Streamlit, Plotly, Folium.", "Python, Streamlit, Plotly, Folium.", "Python, Streamlit, Plotly, Folium."),
    "foot_data": ("Data sources", "Ma'lumot manbalari", "Источники данных"),
    "foot_data_t": ("Open-Meteo weather forecast and history. Other sources are planned, see the How it works page.",
                    "Open-Meteo ob-havo prognozi va tarixi. Boshqa manbalar rejalashtirilgan, «Qanday ishlaydi» sahifasiga qarang.",
                    "Прогноз и история погоды Open-Meteo. Остальные источники запланированы, см. страницу «Как это работает»."),
    "foot_contact": ("Contact", "Aloqa", "Контакты"),
    "foot_contact_todo": ("Contact details are added by the team before publishing.",
                          "Aloqa ma'lumotlarini nashrdan oldin jamoa qo'shadi.",
                          "Контакты добавляет команда перед публикацией."),
    "foot_rights": ("Estimates for planning only. Check important decisions with a local agronomist.",
                    "Faqat rejalashtirish uchun baholar. Muhim qarorlarni mahalliy agronom bilan tekshiring.",
                    "Оценки только для планирования. Важные решения проверяйте с местным агрономом."),

    # ---------- shared
    "step1": ("Where is your land?", "Yeringiz qayerda?", "Где ваш участок?"),
    "step2": ("Which crop should we watch for frost?", "Qaysi ekin uchun sovuqni kuzatamiz?",
              "Для какой культуры следим за заморозками?"),
    "pick_region": ("Choose a region", "Viloyatni tanlang", "Выберите область"),
    "map_hint": ("Click a region on the map", "Xaritada viloyatni bosing", "Нажмите регион на карте"),
    "subtitle": ("Find out what to plant on your land, and when a cold night could destroy it.",
                 "Yeringizga nima ekish kerakligini va qaysi tunda sovuq hosilni yo'q qilishi mumkinligini bilib oling.",
                 "Узнайте, что посадить на вашем участке и в какую ночь мороз может уничтожить урожай."),
    "loading": ("Loading weather data...", "Ob-havo ma'lumotlari yuklanmoqda...", "Загружаем данные о погоде..."),
    "api_error": ("Could not load weather data. Check your internet and try again.",
                  "Ob-havo ma'lumotini yuklab bo'lmadi. Internetni tekshirib, qayta urinib ko'ring.",
                  "Не удалось загрузить данные о погоде. Проверьте интернет и попробуйте снова."),
    "offline": ("The internet source did not answer, so saved data is shown.",
                "Internet manbasi javob bermadi, saqlangan ma'lumot ko'rsatilmoqda.",
                "Источник не ответил, показаны сохранённые данные."),
    "outside": ("This point looks outside Uzbekistan, so results may be less accurate.",
                "Bu nuqta O'zbekistondan tashqarida ko'rinadi, natija aniqligi past bo'lishi mumkin.",
                "Эта точка вне Узбекистана, результат может быть менее точным."),
    "lg_safe": ("Safe", "Xavfsiz", "Безопасно"),
    "lg_watch": ("Watch", "Diqqat", "Внимание"),
    "lg_danger": ("Frost danger", "Sovuq xavfi", "Опасность мороза"),
    "score": ("Fit score", "Mosligi (ball)", "Оценка пригодности"),
    "plant_after": ("Frost unlikely after", "Bu sanadan keyin sovuq kam", "После этой даты мороз маловероятен"),
    "irrigation": ("Extra water needed", "Qo'shimcha suv kerak", "Нужно воды на полив"),
    "income": ("Income level (rough)", "Daromad darajasi (taxminiy)", "Уровень дохода (примерно)"),
    "s_frost": ("Frost safety", "Sovuqdan xavfsizlik", "Защита от мороза"),
    "s_heat": ("Heat", "Issiqlik", "Жара"),
    "s_water": ("Water", "Suv", "Вода"),
    "s_salt": ("Salt in soil", "Tuproq sho'rligi", "Засоление почвы"),
    "why": ("Strengths and weak points", "Kuchli va zaif tomonlar", "Сильные и слабые стороны"),
    "why_hint": ("Green is good, red is a problem. 100 = perfect.", "Yashil — yaxshi, qizil — muammo. 100 = a'lo.",
                 "Зелёный — хорошо, красный — проблема. 100 = отлично."),
    "all_crops": ("All crops ranked", "Barcha ekinlar reytingi", "Рейтинг всех культур"),
    "m1": ("Coldest night (next 7 days)", "Eng sovuq tun (7 kun)", "Самая холодная ночь (7 дней)"),
    "m2": ("Typical last spring frost", "Odatdagi oxirgi bahorgi sovuq", "Обычный последний весенний мороз"),
    "m3": ("Years with a late frost", "Kech sovuq bo'lgan yillar", "Годы с поздним морозом"),
    "strip_title": ("Next 7 nights for {c}", "{c} uchun keyingi 7 tun", "Следующие 7 ночей: {c}"),
    "dmg_label": ("{c} is damaged below {t}°C", "{c} {t}°C dan past haroratda zararlanadi", "{c}: повреждение ниже {t}°C"),
    "sens_label": ("{c} becomes sensitive: {d}", "{c} sezgir bo'ladi: {d}", "{c}: уязвимость с {d}"),
    "zone_bad": ("Frost came late: damage", "Sovuq kech keldi: zarar", "Мороз пришёл поздно: ущерб"),
    "zone_ok": ("Frost came early: safe", "Sovuq erta keldi: xavfsiz", "Мороз пришёл рано: безопасно"),
    "no_frost_year": ("no frost", "sovuq yo'q", "без мороза"),
    "forecast_title": ("Next 7 days: night and day temperature", "Keyingi 7 kun: tun va kun harorati",
                       "Ближайшие 7 дней: ночная и дневная температура"),
    "fc_hint": ("Bar: from night low to day high. Dot: night temperature. The coloured zones show where the crop is in danger.",
                "Ustun: tungi eng past haroratdan kunduzgi eng yuqorigacha. Nuqta: tungi harorat. Rangli zonalar ekin xavf ostida bo'lgan haroratni ko'rsatadi.",
                "Столбик: от ночного минимума до дневного максимума. Точка: ночная температура. Цветные зоны показывают, где культуре опасно."),
    "hist_title": ("Last spring frost in each year", "Har yilgi oxirgi bahorgi sovuq sanasi",
                   "Дата последнего весеннего мороза по годам"),
    "hist_hint": ("Each dot is one year. Red dot: frost came after the crop became sensitive, so it was damaged. Green dot: frost came early, so the crop was safe.",
                  "Har bir nuqta — bitta yil. Qizil nuqta: sovuq ekin sezgir bo'lgandan keyin kelgan, hosil zarar ko'rgan. Yashil nuqta: sovuq erta kelgan, ekin xavfsiz bo'lgan.",
                  "Каждая точка — один год. Красная точка: мороз пришёл, когда культура уже была уязвима, урожай пострадал. Зелёная точка: мороз пришёл рано, культура была в безопасности."),
    "green_t": ("Safe: no frost expected in the next 7 days", "Xavfsiz: 7 kun ichida sovuq kutilmaydi",
                "Безопасно: мороза в ближайшие 7 дней не ожидается"),
    "green": ("Nights stay above the damage level for {c} ({t}°C).", "Tunlar {c} uchun zarar darajasidan ({t}°C) iliqroq bo'ladi.",
              "Ночи теплее уровня повреждения для культуры {c} ({t}°C)."),
    "yellow_t": ("Watch out: a cold night is coming", "Diqqat: sovuq tun yaqinlashmoqda", "Внимание: приближается холодная ночь"),
    "yellow": ("Lowest forecast is {m}°C ({d}). {c} is damaged at {t}°C, so be ready to cover or irrigate.",
               "Eng past prognoz {m}°C ({d}). {c} uchun zarar darajasi {t}°C, shuning uchun yopish yoki sug'orishga tayyor bo'ling.",
               "Минимум по прогнозу {m}°C ({d}). Культура {c} повреждается при {t}°C, будьте готовы укрыть или полить."),
    "red_t": ("Danger: frost expected", "Xavf: sovuq kutilmoqda", "Опасность: ожидается мороз"),
    "red": ("Forecast {m}°C ({d}), at or below the damage level ({t}°C) for {c}. Irrigate in the evening or cover the plants tonight.",
            "Prognoz {m}°C ({d}) — {c} uchun zarar darajasi ({t}°C) dan past yoki teng. Kechqurun sug'oring yoki o'simliklarni yoping.",
            "Прогноз {m}°C ({d}) — ниже или равно уровню повреждения ({t}°C) для культуры {c}. Вечером полейте или укройте растения."),
    "off_t": ("Not the frost season for this crop", "Bu ekin uchun hozir sovuq mavsumi emas",
              "Для этой культуры сейчас не сезон заморозков"),
    "off": ("In this period {c} is not frost-sensitive. Coldest forecast night: {m}°C ({d}).",
            "Bu davrda {c} sovuqqa sezgir emas. Eng sovuq prognoz: {m}°C ({d}).",
            "В этот период культура {c} не чувствительна к морозу. Самая холодная ночь по прогнозу: {m}°C ({d})."),
    "replay_intro": ("Pick a real cold night from the past. We show what the warning would have looked like 3 days before.",
                     "O'tmishdagi haqiqiy sovuq tunni tanlang. Ilova 3 kun oldin qanday ogohlantirgan bo'lardi — shuni ko'rsatamiz.",
                     "Выберите реальную холодную ночь из прошлого. Покажем, какое предупреждение вы получили бы за 3 дня."),
    "replay_pick": ("Choose a frost night", "Sovuq tunni tanlang", "Выберите ночь с морозом"),
    "replay_none": ("No damaging frost found for this crop at this place in recent years.",
                    "Oxirgi yillarda bu joyda bu ekin uchun xavfli sovuq topilmadi.",
                    "За последние годы здесь не найдено опасных заморозков для этой культуры."),
    "replay_warning": ("3 days before, the app would have said:", "3 kun oldin ilova shunday deyardi:",
                       "За 3 дня до этого приложение сказало бы:"),
    "replay_note": ("This replay uses measured temperatures. A real forecast can be off by 1 to 3 degrees.",
                    "Bu qayta ko'rishda o'lchangan haroratlar ishlatiladi. Haqiqiy prognoz 1–3 darajaga adashishi mumkin.",
                    "Повтор использует измеренные температуры. Настоящий прогноз может ошибаться на 1–3 градуса."),
    "replay_tab": ("Replay a real frost", "Oldingi sovuqni qayta ko'rish", "Повтор настоящих заморозков"),

    # ---------- explore page
    "ex_title": ("Explore Uzbekistan", "O'zbekistonni o'rganing", "Изучите Узбекистан"),
    "ex_intro": ("Thirteen regions. Click one on the map, then choose what to see: suitable crops or water.",
                 "O'n uch viloyat. Xaritada birini bosing, so'ng tanlang: mos ekinlar yoki suv.",
                 "Тринадцать регионов. Нажмите на регион на карте, затем выберите: подходящие культуры или вода."),
    "map_legend": ("Rain covers this share of a typical crop's water need (Apr–Sep)",
                   "Yomg'ir odatiy ekin suv talabining shuncha qismini qoplaydi (aprel–sentabr)",
                   "Доля потребности типичной культуры в воде, которую покрывают осадки (апр–сен)"),
    "ex_stat_regions": ("Regions mapped", "Xaritadagi viloyatlar", "Регионов на карте"),
    "ex_stat_high": ("Highest coverage · {r}", "Eng yuqori qoplash · {r}", "Наибольшее покрытие · {r}"),
    "ex_stat_low": ("Lowest coverage · {r}", "Eng past qoplash · {r}", "Наименьшее покрытие · {r}"),
    "map_tip": ("Rain covers {p}% of a typical crop's water need",
                "Yomg'ir odatiy ekin suv talabining {p}% ini qoplaydi",
                "Осадки покрывают {p}% потребности типичной культуры в воде"),
    "map_nodata": ("No saved weather history for this region", "Bu hudud uchun saqlangan ob-havo tarixi yo'q",
                   "Нет сохранённой истории погоды для этого региона"),
    "ex_list": ("Or choose a region from the list", "Yoki viloyatni ro'yxatdan tanlang", "Или выберите регион из списка"),
    "ex_back": ("All regions", "Barcha viloyatlar", "Все регионы"),
    "ex_menu_q": ("What do you want to see?", "Nimani ko'rmoqchisiz?", "Что вы хотите посмотреть?"),
    "ex_menu_hint": ("Choose one of the two cards above.", "Yuqoridagi ikki kartadan birini tanlang.",
                     "Выберите одну из двух карточек выше."),
    "ex_opt_crops": ("Suitable crops", "Mos ekinlar", "Подходящие культуры"),
    "ex_opt_crops_d": ("Crops ranked for this region's frost, heat, water and salt.",
                       "Ekinlar shu hududning sovuq, issiqlik, suv va sho'rlik sharoitiga qarab saralangan.",
                       "Культуры по пригодности к заморозкам, жаре, воде и засолению в этом регионе."),
    "ex_opt_crops_top": ("Best fit: {c}", "Eng mosi: {c}", "Лучше всего: {c}"),
    "ex_opt_water": ("Water percentage", "Suv foizi", "Процент воды"),
    "ex_opt_water_d": ("How much of the crops' water need rain covers, and how much must come from irrigation.",
                       "Ekinlar suv talabining qancha qismini yomg'ir qoplaydi va qanchasini sug'orish berishi kerak.",
                       "Какую долю потребности культур в воде дают осадки и сколько должен дать полив."),
    "ex_opt_water_top": ("Rain covers {p}%", "Yomg'ir {p}% ini qoplaydi", "Осадки покрывают {p}%"),
    "ex_to_advisor": ("Open the crop advisor", "Ekin maslahatchisini ochish", "Открыть подбор культур"),
    "ex_to_advisor_t": ("To plan a season with your own water, soil and planting time, use the crop advisor.",
                        "O'z suvingiz, tuprog'ingiz va ekish vaqtingiz bilan mavsumni rejalash uchun ekin maslahatchisidan foydalaning.",
                        "Чтобы спланировать сезон со своей водой, почвой и сроком посадки, используйте подбор культур."),
    "wa_title": ("Water from rain", "Yomg'irdan keladigan suv", "Вода от осадков"),
    "wa_big": ("From April to September, rain gives about {p}% of the water a typical crop needs here. "
               "The other {q}% must come from irrigation.",
               "Aprel–sentabr oylarida yomg'ir bu yerda odatiy ekinga kerakli suvning taxminan {p}% ini beradi. "
               "Qolgan {q}% sug'orishdan kelishi kerak.",
               "С апреля по сентябрь осадки дают здесь около {p}% воды, нужной типичной культуре. "
               "Остальные {q}% должен дать полив."),
    "wa_rain": ("Rain", "Yomg'ir", "Осадки"),
    "wa_irr": ("Irrigation", "Sug'orish", "Полив"),
    "wa_need": ("Typical crop need (average of {n} crops)", "Odatiy ekin talabi ({n} ta ekin o'rtachasi)",
                "Потребность типичной культуры (среднее по {n} культурам)"),
    "wa_extra": ("Irrigation for a typical crop", "Odatiy ekin uchun sug'orish", "Полив для типичной культуры"),
    "wa_crops": ("By crop", "Ekinlar bo'yicha", "По культурам"),
    "wa_needs": ("needs {w} mm", "{w} mm kerak", "нужно {w} мм"),
    "wa_row": ("Rain {p}% · irrigation {q}% ({i} m³/ha)", "Yomg'ir {p}% · sug'orish {q}% ({i} m³/ga)",
               "Осадки {p}% · полив {q}% ({i} м³/га)"),
    "wa_note": ("Rain is the April–September average for 2015–2025 (Open-Meteo). Crop water needs are rough numbers "
                "from the app's crop table. 1 mm of water = 10 m³ per hectare.",
                "Yomg'ir — 2015–2025 yillardagi aprel–sentabr o'rtachasi (Open-Meteo). Ekinlarning suv talabi ilovaning "
                "taxminiy ekin jadvalidan olingan. 1 mm suv = gektariga 10 m³.",
                "Осадки — среднее за апрель–сентябрь 2015–2025 гг. (Open-Meteo). Потребность культур в воде — "
                "приблизительные числа из таблицы культур приложения. 1 мм воды = 10 м³ на гектар."),
    "ex_climate": ("Climate", "Iqlim", "Климат"),
    "ex_temp": ("Average July daytime high", "Iyul kunduzgi o'rtacha harorati", "Средний дневной максимум июля"),
    "ex_rain": ("Rain, Apr–Sep, per year", "Yomg'ir, aprel–sentabr, yiliga", "Осадки, апр–сен, за год"),
    "ex_frost": ("Typical last spring frost", "Odatdagi oxirgi bahorgi sovuq", "Обычный последний весенний мороз"),
    "ex_soil": ("Soil salinity (rough regional label)", "Tuproq sho'rligi (taxminiy hududiy belgi)",
                "Засоление почвы (грубая региональная метка)"),
    "ex_soil_t": ("Only the salinity label is available here. Full soil data (texture, fertility) is not connected yet.",
                  "Bu yerda faqat sho'rlik belgisi bor. To'liq tuproq ma'lumoti (tarkibi, unumdorlik) hali ulanmagan.",
                  "Здесь есть только метка засоления. Полные данные о почве (состав, плодородие) пока не подключены."),
    "ex_crops": ("Suitable crops here", "Bu yerda mos ekinlar", "Подходящие культуры здесь"),
    "ex_nodata": ("The saved copy has no weather history for this region. The live app downloads it from Open-Meteo.",
                  "Saqlangan nusxada bu hudud uchun ob-havo tarixi yo'q. Jonli ilova uni Open-Meteo'dan yuklaydi.",
                  "В сохранённой копии нет истории погоды для этого региона. Живое приложение загрузит её из Open-Meteo."),
    "ex_selected": ("Selected region", "Tanlangan hudud", "Выбранный регион"),

    # ---------- crop advisor
    "rc_title": ("Crop advisor", "Ekin maslahatchisi", "Подбор культур"),
    "rc_intro": ("Answer a few questions. We compare your conditions with the crop table and show the best matches.",
                 "Bir necha savolga javob bering. Sharoitingizni ekinlar jadvali bilan solishtirib, eng mos ekinlarni ko'rsatamiz.",
                 "Ответьте на несколько вопросов. Сравним ваши условия с таблицей культур и покажем лучшие варианты."),
    "rc_region": ("Your region", "Hududingiz", "Ваш регион"),
    "rc_soil": ("Soil type (if known)", "Tuproq turi (bilsangiz)", "Тип почвы (если известен)"),
    "rc_soil_t": ("Soil type is used only for the salinity check. Other soil effects are not modelled yet.",
                  "Tuproq turi faqat sho'rlanishni tekshirish uchun ishlatiladi. Boshqa ta'sirlar hali modellashtirilmagan.",
                  "Тип почвы используется только для проверки засоления. Другие эффекты пока не моделируются."),
    "soil_unknown": ("I don't know", "Bilmayman", "Не знаю"),
    "soil_sandy": ("Sandy", "Qumli", "Песчаный"),
    "soil_loam": ("Loam", "Qumoq-loy", "Суглинистый"),
    "soil_clay": ("Clay", "Loy", "Глинистый"),
    "soil_salty": ("Salty, white crust on surface", "Sho'rli, yuzada oq qatlam", "Солёный, белый налёт на поверхности"),
    "rc_water": ("Water you can use this season (mm)", "Shu mavsumda ishlatiladigan suv (mm)",
                 "Доступная вода в этом сезоне (мм)"),
    "rc_season": ("Planting season", "Ekish mavsumi", "Сезон посадки"),
    "season_spring": ("Spring", "Bahor", "Весна"),
    "season_autumn": ("Autumn", "Kuz", "Осень"),
    "season_pick": ("Choose a season", "Mavsumni tanlang", "Выберите сезон"),
    "rc_cat": ("Crop type", "Ekin turi", "Тип культуры"),
    "cat_all": ("Any", "Istalgan", "Любой"),
    "cat_grain": ("Grain", "Don", "Зерновые"),
    "cat_veg": ("Vegetable", "Sabzavot", "Овощи"),
    "cat_fruit": ("Fruit and vine", "Meva va uzum", "Фрукты и виноград"),
    "rc_submit": ("Get recommendations", "Tavsiya olish", "Получить рекомендации"),
    "rc_err_season": ("Please choose a planting season first.", "Avval ekish mavsumini tanlang.",
                      "Сначала выберите сезон посадки."),
    "rc_err_water": ("Water must be between 0 and 3000 mm.", "Suv 0 dan 3000 mm gacha bo'lishi kerak.",
                     "Вода должна быть от 0 до 3000 мм."),
    "rc_demo": ("Demo result. Scores use the app's rough crop table and this region's weather history. They are not a scientific guarantee.",
                "Demo natija. Ballar ilovaning taxminiy ekin jadvali va hudud ob-havo tarixiga asoslangan. Ilmiy kafolat emas.",
                "Демо-результат. Баллы основаны на приблизительной таблице культур и истории погоды региона. Это не научная гарантия."),
    "rc_none": ("No crop matches this season and type. Try another option.",
                "Bu mavsum va tur bo'yicha mos ekin yo'q. Boshqa variantni sinab ko'ring.",
                "Для этого сезона и типа нет подходящих культур. Попробуйте другой вариант."),
    "rc_best": ("Best matches for your conditions", "Sharoitingizga eng mos ekinlar", "Лучшие культуры для ваших условий"),
    "rc_why": ("Why", "Nega", "Почему"),
    "rc_period": ("Planting period (rough)", "Ekish davri (taxminiy)", "Период посадки (примерно)"),
    "rc_water_req": ("Water need", "Suv talabi", "Потребность в воде"),
    "rc_water_t": ("Needs about {w} mm per season. You give {u} mm, rain gives about {r} mm. Extra irrigation: {i} m³/ha.",
                   "Mavsumda taxminan {w} mm kerak. Siz {u} mm berasiz, yomg'ir taxminan {r} mm beradi. Qo'shimcha sug'orish: {i} m³/ga.",
                   "Нужно около {w} мм за сезон. Вы даёте {u} мм, дождь даёт около {r} мм. Доп. полив: {i} м³/га."),
    "rc_temp": ("Temperature", "Harorat", "Температура"),
    "rc_temp_t": ("Frost damage below {t}°C. Heat trouble above {h}°C daytime in July.",
                  "{t}°C dan past sovuq zarar beradi. Iyulda kunduzgi {h}°C dan yuqori issiqlik qiyinchilik tug'diradi.",
                  "Заморозки повреждают ниже {t}°C. Проблемы с жарой выше {h}°C днём в июле."),
    "rc_soil_c": ("Soil compatibility", "Tuproqqa moslik", "Совместимость с почвой"),
    "rc_soil_t2": ("Salt tolerance: {s}. Region salinity: {r}.", "Sho'rga chidamlilik: {s}. Hudud sho'rligi: {r}.",
                   "Солеустойчивость: {s}. Засоление региона: {r}."),
    "rc_risks": ("Possible risks", "Mumkin bo'lgan xavflar", "Возможные риски"),
    "rc_fit": ("Suitability", "Mosligi", "Пригодность"),
    "fit_great": ("Great fit", "Juda mos", "Отлично подходит"),
    "fit_good": ("Good fit", "Mos", "Подходит"),
    "fit_ok": ("Possible, with care", "Ehtiyot bilan mumkin", "Возможно, с осторожностью"),
    "rc_more": ("More details", "Batafsil", "Подробнее"),
    "w_frost_ok": ("Late frost is rare here", "Bu yerda kech sovuq kam uchraydi", "Поздние заморозки здесь редки"),
    "w_frost_bad": ("Late frost is common here", "Bu yerda kech sovuq tez-tez uchraydi", "Поздние заморозки здесь частые"),
    "w_water_ok": ("Water is enough", "Suv yetarli", "Воды достаточно"),
    "w_water_bad": ("Water is short", "Suv yetishmaydi", "Воды не хватает"),
    "w_heat_ok": ("Handles summer heat", "Yoz issiqligiga chidaydi", "Выдерживает летнюю жару"),
    "w_heat_bad": ("Summer heat can hurt", "Yoz issig'i zarar berishi mumkin", "Летняя жара может навредить"),
    "w_salt_ok": ("Tolerates the local salt", "Mahalliy sho'rlikka chidaydi", "Выдерживает местное засоление"),
    "w_salt_bad": ("Sensitive to local salt", "Mahalliy sho'rlikka sezgir", "Плохо переносит местное засоление"),
    "rc_risk_frost": ("Late frost: {p}% of years", "Kech sovuq: yillarning {p}%", "Поздний мороз: {p}% лет"),
    "rc_risk_heat": ("Heat above the crop limit in July", "Iyulda ekin chegarasidan yuqori issiqlik", "Жара выше предела культуры в июле"),
    "rc_risk_water": ("Water gap: {g} mm", "Suv yetmasligi: {g} mm", "Нехватка воды: {g} мм"),
    "rc_risk_none": ("No big risk found", "Katta xavf topilmadi", "Серьёзных рисков не найдено"),

    # ---------- alerts page
    "al_title": ("Early warnings", "Erta ogohlantirishlar", "Раннее предупреждение"),
    "al_intro": ("The next 7 days for the region you choose. These are rough rules applied to the forecast. They are not official government warnings.",
                 "Tanlagan hudud uchun keyingi 7 kun. Bu prognozga qo'llangan taxminiy qoidalar. Rasmiy davlat ogohlantirishi emas.",
                 "Следующие 7 дней для выбранного региона. Это грубые правила, применённые к прогнозу. Это не официальные предупреждения властей."),
    "al_crop": ("Crop to protect", "Himoya qilinadigan ekin", "Культура для защиты"),
    "al_summary": ("Risk summary", "Xavf xulosasi", "Сводка рисков"),
    "al_timeline": ("Timeline, next 7 days", "Vaqt jadvali, keyingi 7 kun", "Хронология, 7 дней"),
    "al_worst": ("Worst day", "Eng xavfli kun", "Самый опасный день"),
    "al_none_day": ("no threat", "xavf yo'q", "угрозы нет"),
    "al_affects": ("How it affects crops", "Ekinga ta'siri", "Как влияет на культуры"),
    "al_do": ("What to consider", "Nimani o'ylab ko'rish kerak", "Что стоит учесть"),
    "al_live": ("Live detection is not connected. These warnings come from the weather forecast only.",
                "Jonli aniqlash ulanmagan. Bu ogohlantirishlar faqat ob-havo prognozidan.",
                "Живое обнаружение не подключено. Предупреждения основаны только на прогнозе погоды."),
    "al_tg_title": ("Get warnings on Telegram", "Ogohlantirishlarni Telegramda oling",
                    "Получайте предупреждения в Telegram"),
    "al_tg_btn": ("Open Telegram", "Telegramni ochish", "Открыть Telegram"),
    "al_tg_soon": ("Telegram bot is coming soon.", "Telegram boti tez orada ishga tushadi.",
                   "Telegram-бот скоро появится."),
    "tw_frost": ("Cold night can damage buds, flowers and young plants.", "Sovuq tun kurtak, gul va yosh o'simliklarga zarar berishi mumkin.",
                 "Холодная ночь может повредить почки, цветы и молодые растения."),
    "tk_frost": ("Irrigate in the evening or cover the plants. Check again before bed.", "Kechqurun sug'oring yoki o'simliklarni yoping. Yotishdan oldin yana tekshiring.",
                 "Полейте вечером или укройте растения. Проверьте ещё раз перед сном."),
    "tw_heat": ("Heat stops growth, dries leaves and lowers flowering and fruit set.", "Issiqlik o'sishni to'xtatadi, barglarni quritadi va gul hamda meva tugishini kamaytiradi.",
                "Жара останавливает рост, сушит листья и снижает цветение и завязь."),
    "tk_heat": ("Water early in the morning. Shade young plants and avoid midday work in the field.",
                "Ertalab erta sug'oring. Yosh o'simliklarni soyalang va tushlik payti dalada ishlamang.",
                "Поливайте рано утром. Затеняйте молодые растения и не работайте в поле в полдень."),
    "tw_rain": ("Heavy rain can wash out seeds, flood fields and spread disease.", "Kuchli yomg'ir urug'ni yuvib ketishi, dalani suv bosishi va kasallik tarqatishi mumkin.",
                "Сильный дождь может смыть семена, затопить поле и распространить болезни."),
    "tk_rain": ("Clear drainage channels. Delay fertilizer until the soil dries.", "Zovurlarni tozalang. Tuproq quriguncha o'g'itni kechiktiring.",
                "Очистите дренаж. Отложите удобрение, пока почва не подсохнет."),
    "tw_water": ("Evaporation is higher than rain. Plants wilt and yield falls.", "Bug'lanish yog'indan ko'p. O'simliklar so'liydi va hosil kamayadi.",
                 "Испарение выше осадков. Растения вянут, урожай падает."),
    "tk_water": ("Plan the next irrigation now. Mulch the soil to keep moisture.", "Keyingi sug'orishni hozirdan rejalashtiring. Namlikni saqlash uchun tuproqni mulchalang.",
                 "Спланируйте следующий полив сейчас. Замульчируйте почву, чтобы сохранить влагу."),
    "th_frost": ("Frost", "Sovuq urishi", "Заморозки"),
    "th_heat": ("Heatwave", "Issiqlik to'lqini", "Жара"),
    "th_rain": ("Heavy rain", "Kuchli yomg'ir", "Сильный дождь"),
    "th_water": ("Water shortage", "Suv tanqisligi", "Нехватка воды"),
    "r_low": ("Low", "Past", "Низкий"),
    "r_mod": ("Moderate", "O'rtacha", "Умеренный"),
    "r_high": ("High", "Yuqori", "Высокий"),
    "r_crit": ("Critical", "Juda xavfli", "Критический"),
    "al_not_season": ("not in season", "mavsum emas", "не сезон"),

    # ---------- method page
    "me_title": ("How it works", "Qanday ishlaydi", "Как это работает"),
    "me_intro": ("A short guide to the method and to what is really connected.",
                 "Usul va haqiqatan ulangan narsalar haqida qisqa qo'llanma.",
                 "Коротко о методе и о том, что реально подключено."),
    "me_convert": ("From weather to advice", "Ob-havodan maslahatgacha", "От погоды к рекомендациям"),
    "me_convert_t": (
        "1) We download daily temperature and rain for the exact point (Open-Meteo, free, no key). "
        "2) For each year we find the last cold night of spring and compare it with the date a crop becomes sensitive. "
        "3) Each crop has a rough damage temperature, heat limit, water need, salt tolerance and income level. "
        "4) Fit score = 35% frost safety + 20% heat + 25% water + 20% salt. Final rank = 80% fit + 20% income. "
        "5) The next 7 forecast nights are compared with the damage temperature: safe, watch or danger.",
        "1) Aniq nuqta uchun kunlik harorat va yog'in ma'lumotini yuklaymiz (Open-Meteo, bepul, kalit kerak emas). "
        "2) Har yil uchun bahorgi oxirgi sovuq tunni topamiz va uni ekin sezgir bo'ladigan sana bilan solishtiramiz. "
        "3) Har bir ekinning taxminiy zarar harorati, issiqlik chegarasi, suv talabi, sho'rga chidamliligi va daromad darajasi bor. "
        "4) Moslik balli = 35% sovuqdan xavfsizlik + 20% issiqlik + 25% suv + 20% sho'rlik. Yakuniy o'rin = 80% moslik + 20% daromad. "
        "5) Keyingi 7 kunlik prognoz tunlari zarar haroratiga solishtiriladi: xavfsiz, diqqat yoki xavf.",
        "1) Загружаем суточные температуры и осадки для точной точки (Open-Meteo, бесплатно, ключ не нужен). "
        "2) Для каждого года находим последнюю холодную весеннюю ночь и сравниваем с датой, когда культура становится уязвимой. "
        "3) У каждой культуры есть приблизительная температура повреждения, предел жары, потребность в воде, солеустойчивость и уровень дохода. "
        "4) Балл пригодности = 35% защита от мороза + 20% жара + 25% вода + 20% засоление. Итог = 80% пригодность + 20% доход. "
        "5) Ночи ближайших 7 дней прогноза сравниваются с температурой повреждения: безопасно, внимание или опасность.",
    ),
    "me_src_title": ("Data sources", "Ma'lumot manbalari", "Источники данных"),
    "me_src_on": ("Connected and used now", "Hozir ulangan va ishlatiladi", "Подключено и используется сейчас"),
    "me_src_off": ("Planned, not connected yet", "Rejalashtirilgan, hali ulanmagan", "Запланировано, пока не подключено"),
    "me_src_on_t": ("Open-Meteo: forecast and daily history since 2015.", "Open-Meteo: prognoz va 2015 yildan kunlik tarix.",
                    "Open-Meteo: прогноз и суточная история с 2015 года."),
    "me_src_off_t": ("NASA POWER, NASA SMAP soil moisture, ERA5-Land, FAO datasets, SoilGrids soil maps, official Uzbek agro-meteorological data. "
                     "None of these is connected in this version, so none of their numbers are shown.",
                     "NASA POWER, NASA SMAP (tuproq namligi), ERA5-Land, FAO ma'lumotlari, SoilGrids tuproq xaritalari, O'zbekistonning rasmiy agrometeorologik ma'lumotlari. "
                     "Bu versiyada bulardan hech biri ulanmagan, shuning uchun ularning raqamlari ko'rsatilmaydi.",
                     "NASA POWER, NASA SMAP (влажность почвы), ERA5-Land, данные FAO, карты почв SoilGrids, официальные агрометеоданные Узбекистана. "
                     "В этой версии ни один из них не подключён, поэтому их цифры не показываются."),
    "me_limits": ("What this app does not do", "Ilova nima qila olmaydi", "Чего приложение не делает"),
    "me_limits_t": ("It does not predict harvests, does not detect disasters in real time, and does not replace an agronomist. "
                    "The crop table and the warning thresholds are rough and must be checked with local data.",
                    "U hosilni bashorat qilmaydi, ofatlarni real vaqtda aniqlamaydi va agronom o'rnini bosmaydi. "
                    "Ekin jadvali va ogohlantirish chegaralari taxminiy, mahalliy ma'lumot bilan tekshirilishi kerak.",
                    "Оно не прогнозирует урожай, не обнаруживает бедствия в реальном времени и не заменяет агронома. "
                    "Таблица культур и пороги предупреждений приблизительные и должны проверяться по местным данным."),
    "demo_badge": ("Demo data", "Demo ma'lumot", "Демо-данные"),
}


from i18n_sat import SAT_TXT  # noqa: E402  (satellite dashboard texts)
TXT.update(SAT_TXT)


def lang() -> int:
    """Index of the language the user picked (0, 1 or 2)."""
    return st.session_state.get("lang", DEFAULT_LANG)


def t(key: str, **kw) -> str:
    """Text for a key in the chosen language. Extra keyword arguments fill {placeholders}."""
    s = TXT[key][lang()]
    return s.format(**kw) if kw else s


def region_name(key: str) -> str:
    """Region name shown in the chosen language. Input/output key stays English for the code."""
    from core import REGION_NAMES
    names = REGION_NAMES.get(key, (key, key))  # an unknown field region is displayed as-is
    i = lang()
    return key if i == 0 else names[i - 1]


def fmt_date(d) -> str:
    return f"{d.day:02d} {MONTHS[lang()][d.month - 1]}"


def weekday(d) -> str:
    return WEEKDAYS[lang()][d.weekday()]
