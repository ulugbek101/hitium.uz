from django.db import migrations

# Drafts of the new service blocks for the live site (owner's decision of 2026-12-09): only what the site already
# says in the service descriptions and projects, no invented figures. Duration and price stay empty for the owner.
# Only empty fields are filled and FAQs are added only to services that have none, so edits made in the admin
# are never overwritten; services are found by their Russian slug, missing ones are skipped.
LANGUAGES = ("ru", "uz", "en")

PRICE_FAQ = {
    "ru": (
        "Как узнать стоимость?",
        "Стоимость рассчитывается при подготовке коммерческого предложения. Оставьте заявку на сайте или позвоните нам — подготовим предложение под ваш объект.",
    ),
    "uz": (
        "Narxini qanday bilsam bo‘ladi?",
        "Narx tijorat taklifini tayyorlashda hisoblanadi. Saytda ariza qoldiring yoki bizga qo‘ng‘iroq qiling — obyektingiz uchun taklif tayyorlaymiz.",
    ),
    "en": (
        "How do I find out the price?",
        "The price is worked out when we prepare a commercial offer. Leave a request on the site or call us and we will prepare an offer for your site.",
    ),
}

DRAFTS = {
    "montazh-oborudovaniya": {
        "equipment": {
            "ru": ["Линии розлива KHS", "Оборудование по технологии Tetra Pak", "Технологические танки и резервуары",
                   "Насосное оборудование", "Вентиляционное и отопительное оборудование", "Производственные линии"],
            "uz": ["KHS quyish liniyalari", "Tetra Pak texnologiyasidagi uskunalar", "Texnologik tanklar va rezervuarlar",
                   "Nasos uskunalari", "Shamollatish va isitish uskunalari", "Ishlab chiqarish liniyalari"],
            "en": ["KHS bottling lines", "Tetra Pak technology equipment", "Process tanks and vessels",
                   "Pumping equipment", "Ventilation and heating equipment", "Production lines"],
        },
        "steps": {
            "ru": ["Подготовка площадки", "Установка оборудования", "Подключение к коммуникациям",
                   "Пусконаладка и ввод в эксплуатацию"],
            "uz": ["Maydonni tayyorlash", "Uskunani o‘rnatish", "Kommunikatsiyalarga ulash",
                   "Ishga tushirish-sozlash va foydalanishga topshirish"],
            "en": ["Site preparation", "Equipment installation", "Connection to utilities", "Commissioning and handover"],
        },
        "faqs": [{
            "ru": ("С каким оборудованием вы уже работали?",
                   "Монтировали линию розлива KHS для завода Coca-Cola в Намангане, линию розлива по технологии Tetra Pak на заводе «Mehnat» и технологические танки для DINAY в Ахангаране. Подробнее — в разделе «Наши проекты по этой услуге»."),
            "uz": ("Qaysi uskunalar bilan ishlagansiz?",
                   "Namangandagi Coca-Cola zavodi uchun KHS quyish liniyasini, «Mehnat» zavodida Tetra Pak texnologiyasidagi quyish liniyasini va Ohangarondagi DINAY uchun texnologik tanklarni montaj qilganmiz. Batafsil — «Ushbu xizmat bo‘yicha loyihalarimiz» bo‘limida."),
            "en": ("What equipment have you installed?",
                   "A KHS bottling line for the Coca-Cola plant in Namangan, a Tetra Pak technology bottling line at the Mehnat plant and process tanks for DINAY in Akhangaran. See “Our projects for this service” for details."),
        }],
    },
    "izgotovlenie-oborudovaniya": {
        "equipment": {
            "ru": ["Технологические танки", "Промышленные резервуары для производства и хранения",
                   "Резервуары для хранения воды", "Оборудование для цехов товаров народного потребления"],
            "uz": ["Texnologik tanklar", "Ishlab chiqarish va saqlash uchun sanoat rezervuarlari",
                   "Suv saqlash rezervuarlari", "Xalq iste’moli mollari sexlari uchun uskunalar"],
            "en": ["Process tanks", "Industrial tanks for production and storage", "Water storage tanks",
                   "Equipment for consumer goods workshops"],
        },
        "steps": {
            "ru": ["Разработка чертежей", "Изготовление оборудования", "Монтаж и наладка — по запросу",
                   "Обучение персонала — по запросу", "Гарантия 1 год"],
            "uz": ["Chizmalarni ishlab chiqish", "Uskunani tayyorlash", "Montaj va sozlash — so‘rov bo‘yicha",
                   "Xodimlarni o‘qitish — so‘rov bo‘yicha", "1 yil kafolat"],
            "en": ["Drawings", "Manufacturing", "Installation and setup — on request", "Staff training — on request",
                   "1-year warranty"],
        },
        "faqs": [
            {
                "ru": ("Даёте ли вы гарантию?", "Да, на всё изготовленное нами оборудование даётся 1 год гарантии."),
                "uz": ("Kafolat berasizmi?", "Ha, biz tayyorlagan barcha uskunalarga 1 yil kafolat beriladi."),
                "en": ("Do you give a warranty?", "Yes, all equipment we make comes with a 1-year warranty."),
            },
            {
                "ru": ("Можете ли вы смонтировать оборудование, которое изготовили?",
                       "Да, за отдельную плату выполняем монтаж и наладку оборудования и обучаем персонал."),
                "uz": ("O‘zingiz tayyorlagan uskunani montaj qila olasizmi?",
                       "Ha, alohida haq evaziga uskunani montaj qilamiz, sozlaymiz va xodimlarni o‘qitamiz."),
                "en": ("Can you install the equipment you make?",
                       "Yes, for a separate fee we install and set up the equipment and train your staff."),
            },
        ],
    },
    "izolyatsiya-emkostey": {
        "faqs": [{
            "ru": ("В каких отраслях нужна изоляция ёмкостей?",
                   "В нефтегазовой, химической, пищевой и других отраслях — везде, где ёмкости с жидкостями или газами нужно защитить от потерь тепла, перепадов температуры и воздействия окружающей среды."),
            "uz": ("Idishlar izolyatsiyasi qaysi sohalarda kerak?",
                   "Neft-gaz, kimyo, oziq-ovqat va boshqa sohalarda — suyuqlik yoki gaz saqlanadigan idishlarni issiqlik yo‘qotilishi, harorat o‘zgarishi va tashqi muhit ta’siridan himoya qilish kerak bo‘lgan joylarda."),
            "en": ("Which industries need tank insulation?",
                   "Oil and gas, chemical, food and other industries: wherever tanks holding liquids or gases must be protected from heat loss, temperature swings and the environment."),
        }],
    },
    "izolyatsiya-truboprovodov": {
        "equipment": {
            "ru": ["Пенополиуретан (ППУ)", "Минеральная вата", "Термостойкие защитные оболочки"],
            "uz": ["Penopoliuretan (PPU)", "Mineral paxta", "Issiqqa chidamli himoya qobiqlari"],
            "en": ["Polyurethane foam (PUR)", "Mineral wool", "Heat-resistant protective jackets"],
        },
        "faqs": [
            {
                "ru": ("Какие материалы вы используете?", "Пенополиуретан, минеральную вату и термостойкие оболочки."),
                "uz": ("Qanday materiallardan foydalanasiz?", "Penopoliuretan, mineral paxta va issiqqa chidamli qobiqlardan."),
                "en": ("What materials do you use?", "Polyurethane foam, mineral wool and heat-resistant jackets."),
            },
            {
                "ru": ("От чего защищает изоляция трубопроводов?",
                       "От теплопотерь, замерзания, коррозии и механических повреждений. Она снижает энергозатраты и продлевает срок службы трубопроводов."),
                "uz": ("Quvurlar izolyatsiyasi nimadan himoya qiladi?",
                       "Issiqlik yo‘qotilishi, muzlash, korroziya va mexanik shikastlanishlardan. U energiya sarfini kamaytiradi va quvurlarning xizmat muddatini uzaytiradi."),
                "en": ("What does pipe insulation protect against?",
                       "Heat loss, freezing, corrosion and mechanical damage. It cuts energy costs and makes pipelines last longer."),
            },
        ],
    },
    "konditsionirovanie-i-kholodosnabzhenie": {
        "equipment": {
            "ru": ["Сплит-системы", "VRF-системы", "Чиллеры, в том числе Ferroli", "Холодильные камеры"],
            "uz": ["Split-tizimlar", "VRF-tizimlar", "Chillerlar, jumladan Ferroli", "Sovutish kameralari"],
            "en": ["Split systems", "VRF systems", "Chillers, including Ferroli", "Cold rooms"],
        },
        "steps": {
            "ru": ["Проектирование", "Монтаж", "Обслуживание", "Модернизация"],
            "uz": ["Loyihalash", "Montaj", "Texnik xizmat ko‘rsatish", "Modernizatsiya"],
            "en": ["Design", "Installation", "Maintenance", "Upgrades"],
        },
        "faqs": [{
            "ru": ("Работаете ли вы с промышленными объектами?",
                   "Да: кроме кондиционирования помещений, делаем промышленное холодоснабжение — чиллеры и холодильные камеры для сохранности продукции."),
            "uz": ("Sanoat obyektlari bilan ishlaysizmi?",
                   "Ha: binolarni konditsionerlashdan tashqari, sanoat sovuq ta’minotini ham bajaramiz — mahsulotni saqlash uchun chillerlar va sovutish kameralari."),
            "en": ("Do you work with industrial sites?",
                   "Yes: besides air conditioning we do industrial cooling — chillers and cold rooms that keep products safe."),
        }],
    },
    "montazh-kotelnykh": {
        "equipment": {
            "ru": ["Газовые котлы", "Твердотопливные котлы", "Электрические котлы", "Комбинированные котлы"],
            "uz": ["Gaz qozonlari", "Qattiq yoqilg‘i qozonlari", "Elektr qozonlari", "Kombinatsiyalangan qozonlar"],
            "en": ["Gas boilers", "Solid fuel boilers", "Electric boilers", "Combination boilers"],
        },
        "steps": {
            "ru": ["Проектирование", "Подбор оборудования", "Монтаж трубопроводов", "Установка котлов и обвязка",
                   "Пусконаладка"],
            "uz": ["Loyihalash", "Uskunalarni tanlash", "Quvurlarni montaj qilish", "Qozonlarni o‘rnatish va ulash",
                   "Ishga tushirish-sozlash"],
            "en": ["Design", "Equipment selection", "Piping installation", "Boiler installation and connection",
                   "Commissioning"],
        },
        "faqs": [{
            "ru": ("Для каких объектов вы монтируете котельные?",
                   "Для жилых, коммерческих и промышленных объектов. Например, мы смонтировали котельную для TENGE BANK."),
            "uz": ("Qanday obyektlar uchun qozonxonalar montaj qilasiz?",
                   "Turar-joy, tijorat va sanoat obyektlari uchun. Masalan, TENGE BANK uchun qozonxona montaj qilganmiz."),
            "en": ("What sites do you build boiler rooms for?",
                   "Residential, commercial and industrial ones. For example, we installed a boiler room for TENGE BANK."),
        }],
    },
    "ventilyaciya-bassejnov": {
        "steps": {
            "ru": ["Проектирование системы", "Монтаж", "Регулировка и настройка"],
            "uz": ["Tizimni loyihalash", "Montaj", "Rostlash va sozlash"],
            "en": ["System design", "Installation", "Balancing and tuning"],
        },
        "faqs": [{
            "ru": ("Зачем бассейну отдельная вентиляция?",
                   "Вода в бассейне сильно испаряется из-за большой площади поверхности. Без правильно настроенной вентиляции не удастся удержать нужную влажность и температуру: будет душно, на стенах и потолке появится конденсат."),
            "uz": ("Basseynga alohida shamollatish nima uchun kerak?",
                   "Katta sirt maydoni tufayli basseyn suvi kuchli bug‘lanadi. To‘g‘ri sozlangan shamollatishsiz kerakli namlik va haroratni ushlab turib bo‘lmaydi: dim bo‘ladi, devor va shiftda kondensat paydo bo‘ladi."),
            "en": ("Why does a pool need its own ventilation?",
                   "A pool's large water surface evaporates a lot. Without properly tuned ventilation you can't hold the right humidity and temperature: the air gets stuffy and condensation forms on walls and ceiling."),
        }],
    },
    "vodoprovod-i-kanalizaciya": {
        "steps": {
            "ru": ["Разработка проектной документации", "Монтаж «под ключ»"],
            "uz": ["Loyiha hujjatlarini ishlab chiqish", "«Kalit topshirish» sharti bilan montaj"],
            "en": ["Design documentation", "Turnkey installation"],
        },
        "faqs": [{
            "ru": ("Делаете ли вы проект водопровода и канализации?",
                   "Да, разрабатываем проектную документацию и выполняем монтаж «под ключ» в доме любой планировки."),
            "uz": ("Suv quvuri va kanalizatsiya loyihasini qilasizmi?",
                   "Ha, loyiha hujjatlarini ishlab chiqamiz va istalgan rejadagi uyda «kalit topshirish» sharti bilan montaj qilamiz."),
            "en": ("Do you design water supply and sewerage?",
                   "Yes, we prepare the design documentation and do turnkey installation in a house of any layout."),
        }],
    },
}


def fill_drafts(apps, schema_editor):
    Service = apps.get_model("app_main", "Service")
    ServiceFAQ = apps.get_model("app_main", "ServiceFAQ")

    for service in Service.objects.filter(slug_ru__in=DRAFTS):
        draft = DRAFTS[service.slug_ru]

        changed = []
        for field in ("equipment", "steps"):
            for lang, lines in draft.get(field, {}).items():
                name = f"{field}_{lang}"
                if not getattr(service, name):
                    setattr(service, name, "\n".join(lines))
                    changed.append(name)
            # The base column mirrors the default language, as modeltranslation keeps it
            if f"{field}_ru" in changed:
                setattr(service, field, getattr(service, f"{field}_ru"))
                changed.append(field)
        if changed:
            service.save(update_fields=changed)

        if not ServiceFAQ.objects.filter(service=service).exists():
            faqs = [*draft.get("faqs", []), PRICE_FAQ]
            ServiceFAQ.objects.bulk_create(
                ServiceFAQ(
                    service=service,
                    order=order,
                    question=faq["ru"][0],
                    answer=faq["ru"][1],
                    **{f"question_{lang}": faq[lang][0] for lang in LANGUAGES},
                    **{f"answer_{lang}": faq[lang][1] for lang in LANGUAGES},
                )
                for order, faq in enumerate(faqs, start=1)
            )


class Migration(migrations.Migration):

    dependencies = [
        ('app_main', '0009_service_specifics_and_faq'),
    ]

    operations = [
        # Going back drops the fields and FAQs in 0009, drafts included
        migrations.RunPython(fill_drafts, migrations.RunPython.noop),
    ]
