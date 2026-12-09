from django.db import migrations

# Search texts of the live site's services, approved by the owner on 2026-12-09 (docs/seo-drafts.md, audit items 04 and 08).
# Only empty fields are filled, so texts edited in the admin stay; services are found by their Russian slug.
TEXTS = {'montazh-oborudovaniya': {'ru': {'seo_title': 'Монтаж промышленного оборудования в Ташкенте | HITIUM',
                                  'h1': 'Монтаж промышленного оборудования в Ташкенте',
                                  'meta_description': 'Монтаж линий розлива, танков и производственного оборудования '
                                                      'в Ташкенте: от подготовки площадки до пусконаладки. Проекты '
                                                      'для Coca-Cola и Tetra Pak.'},
                           'uz': {'seo_title': 'Toshkentda sanoat uskunalarini montaj qilish | HITIUM',
                                  'h1': 'Toshkentda sanoat uskunalarini montaj qilish',
                                  'meta_description': 'Toshkentda quyish liniyalari, tanklar va zavod uskunalarini '
                                                      'montaj qilish: maydon tayyorlashdan ishga tushirishgacha. '
                                                      'Coca-Cola va Tetra Pak loyihalari.'},
                           'en': {'seo_title': 'Industrial Equipment Installation in Tashkent | HITIUM',
                                  'h1': 'Industrial Equipment Installation in Tashkent',
                                  'meta_description': 'Installation of bottling lines, tanks and production '
                                                      'equipment in Tashkent, from site preparation to '
                                                      'commissioning. Projects for Coca-Cola and Tetra Pak.'}},
 'izgotovlenie-oborudovaniya': {'ru': {'seo_title': 'Изготовление промышленного оборудования в Ташкенте | HITIUM',
                                       'h1': 'Изготовление промышленного оборудования и резервуаров в Ташкенте',
                                       'meta_description': 'Изготавливаем танки, резервуары и оборудование для '
                                                           'производств в Ташкенте: от чертежей до монтажа и '
                                                           'обучения персонала. Гарантия 1 год. Оставьте заявку.'},
                                'uz': {'seo_title': 'Toshkentda sanoat uskunalarini tayyorlash | HITIUM',
                                       'h1': 'Toshkentda sanoat uskunalari va rezervuarlarni tayyorlash',
                                       'meta_description': 'Toshkentda ishlab chiqarish uchun tanklar, rezervuarlar '
                                                           'va uskunalar tayyorlaymiz: chizmadan montaj va '
                                                           'xodimlarni o‘qitishgacha. 1 yil kafolat. Ariza '
                                                           'qoldiring.'},
                                'en': {'seo_title': 'Industrial Equipment Manufacturing in Tashkent | HITIUM',
                                       'h1': 'Industrial Equipment and Tank Manufacturing in Tashkent',
                                       'meta_description': 'We make tanks, vessels and production equipment in '
                                                           'Tashkent, from drawings to installation and staff '
                                                           'training. 1-year warranty. Send us a request today.'}},
 'izolyatsiya-emkostey': {'ru': {'seo_title': 'Изоляция емкостей и резервуаров в Ташкенте | HITIUM',
                                 'h1': 'Теплоизоляция емкостей и резервуаров в Ташкенте',
                                 'meta_description': 'Теплоизоляция технологических емкостей и резервуаров в '
                                                     'Ташкенте для пищевых, химических и нефтегазовых производств. '
                                                     'Меньше теплопотерь. Оставьте заявку.'},
                          'uz': {'seo_title': 'Toshkentda idish va rezervuarlar izolyatsiyasi | HITIUM',
                                 'h1': 'Toshkentda idish va rezervuarlarni issiqlik izolyatsiyasi',
                                 'meta_description': 'Toshkentda oziq-ovqat, kimyo va neft-gaz korxonalari uchun '
                                                     'idish va rezervuarlarni issiqlik izolyatsiyasi. Kamroq '
                                                     'issiqlik yo‘qotish. Ariza qoldiring.'},
                          'en': {'seo_title': 'Tank and Vessel Insulation in Tashkent | HITIUM',
                                 'h1': 'Thermal Insulation of Tanks and Vessels in Tashkent',
                                 'meta_description': 'Thermal insulation of process tanks and vessels in Tashkent '
                                                     'for food, chemical and oil and gas plants. Less heat loss, '
                                                     'lower running costs. Send a request.'}},
 'izolyatsiya-truboprovodov': {'ru': {'seo_title': 'Теплоизоляция трубопроводов в Ташкенте | HITIUM',
                                      'h1': 'Теплоизоляция трубопроводов в Ташкенте',
                                      'meta_description': 'Изоляция трубопроводов ППУ и минеральной ватой в '
                                                          'Ташкенте: защита от теплопотерь, замерзания и коррозии на '
                                                          'промышленных объектах. Оставьте заявку на расчёт.'},
                               'uz': {'seo_title': 'Toshkentda quvurlarni issiqlik izolyatsiyasi | HITIUM',
                                      'h1': 'Toshkentda quvurlarni issiqlik izolyatsiyasi',
                                      'meta_description': 'Toshkentda quvurlarni PPU va mineral paxta bilan '
                                                          'izolyatsiya qilish: sanoat obyektlarida issiqlik '
                                                          'yo‘qotilishi, muzlash va korroziyadan himoya. Ariza '
                                                          'qoldiring.'},
                               'en': {'seo_title': 'Pipe Insulation in Tashkent | HITIUM',
                                      'h1': 'Thermal Insulation of Pipelines in Tashkent',
                                      'meta_description': 'Pipe insulation with polyurethane foam and mineral wool '
                                                          'in Tashkent: protection from heat loss, freezing and '
                                                          'corrosion at industrial sites. Request a quote.'}},
 'konditsionirovanie-i-kholodosnabzhenie': {'ru': {'seo_title': 'Кондиционирование и чиллеры в Ташкенте | HITIUM',
                                                   'h1': 'Кондиционирование и промышленное холодоснабжение в '
                                                         'Ташкенте',
                                                   'meta_description': 'Монтаж VRF-систем, чиллеров и холодильных '
                                                                       'камер в Ташкенте: проект, монтаж, '
                                                                       'обслуживание. Установили чиллеры Ferroli в '
                                                                       'ТЦ «Самарканд Дарвоза». Звоните.'},
                                            'uz': {'seo_title': 'Toshkentda konditsionerlash va chillerlar | HITIUM',
                                                   'h1': 'Toshkentda konditsionerlash va sanoat sovuq ta’minoti',
                                                   'meta_description': 'Toshkentda VRF-tizimlar, chillerlar va '
                                                                       'sovutish kameralarini montaj qilish: loyiha, '
                                                                       'montaj, xizmat. «Samarqand Darvoza» savdo '
                                                                       'markazida Ferroli chillerlari.'},
                                            'en': {'seo_title': 'Air Conditioning and Chillers in Tashkent | HITIUM',
                                                   'h1': 'Air Conditioning and Industrial Cooling in Tashkent',
                                                   'meta_description': 'VRF systems, chillers and cold rooms in '
                                                                       'Tashkent: design, installation and service. '
                                                                       'We installed Ferroli chillers at Samarkand '
                                                                       'Darvoza mall. Call us today.'}},
 'montazh-kotelnykh': {'ru': {'seo_title': 'Монтаж котельных под ключ в Ташкенте | HITIUM',
                              'h1': 'Монтаж котельных под ключ в Ташкенте',
                              'meta_description': 'Проектирование, монтаж и пусконаладка котельных под ключ в '
                                                  'Ташкенте: газовые, электрические и твердотопливные котлы. '
                                                  'Котельная для TENGE BANK. Звоните.'},
                       'uz': {'seo_title': 'Toshkentda qozonxonalarni montaj qilish | HITIUM',
                              'h1': 'Toshkentda qozonxonalarni «kalit topshirish» sharti bilan montaj qilish',
                              'meta_description': 'Toshkentda qozonxonalarni loyihalash, montaj qilish va ishga '
                                                  'tushirish: gaz, elektr va qattiq yoqilg‘i qozonlari. TENGE BANK '
                                                  'uchun qozonxona. Qo‘ng‘iroq qiling.'},
                       'en': {'seo_title': 'Turnkey Boiler Room Installation in Tashkent | HITIUM',
                              'h1': 'Turnkey Boiler Room Installation in Tashkent',
                              'meta_description': 'Design, installation and commissioning of turnkey boiler rooms in '
                                                  'Tashkent: gas, electric and solid fuel boilers. A boiler room for '
                                                  'TENGE BANK. Call us today.'}},
 'ventilyaciya-bassejnov': {'ru': {'seo_title': 'Вентиляция бассейнов в Ташкенте | HITIUM',
                                   'h1': 'Вентиляция бассейнов в Ташкенте',
                                   'meta_description': 'Проектирование и монтаж вентиляции бассейнов в Ташкенте: '
                                                       'нормальная влажность и температура, без духоты и конденсата '
                                                       'на стенах и потолке. Оставьте заявку.'},
                            'uz': {'seo_title': 'Toshkentda basseynlar shamollatishi | HITIUM',
                                   'h1': 'Toshkentda basseynlar uchun shamollatish',
                                   'meta_description': 'Toshkentda basseyn shamollatishini loyihalash va montaj '
                                                       'qilish: me’yoriy namlik va harorat, dimlik va devor hamda '
                                                       'shiftda kondensatsiz. Ariza qoldiring.'},
                            'en': {'seo_title': 'Pool Ventilation in Tashkent | HITIUM',
                                   'h1': 'Swimming Pool Ventilation in Tashkent',
                                   'meta_description': 'Design and installation of swimming pool ventilation in '
                                                       'Tashkent: the right humidity and temperature, no stuffy air '
                                                       'and no condensation on walls or ceiling.'}},
 'vodoprovod-i-kanalizaciya': {'ru': {'seo_title': 'Водопровод и канализация под ключ в Ташкенте | HITIUM',
                                      'h1': 'Монтаж водопровода и канализации под ключ в Ташкенте',
                                      'meta_description': 'Проект и монтаж водопровода и канализации под ключ в '
                                                          'Ташкенте для домов любой планировки по санитарным нормам '
                                                          'и стандартам. Оставьте заявку на расчёт.'},
                               'uz': {'seo_title': 'Toshkentda suv quvuri va kanalizatsiya | HITIUM',
                                      'h1': 'Toshkentda suv quvuri va kanalizatsiyani montaj qilish',
                                      'meta_description': 'Toshkentda istalgan rejadagi uylar uchun suv quvuri va '
                                                          'kanalizatsiyani loyihalash va «kalit topshirish» sharti '
                                                          'bilan montaj qilish. Ariza qoldiring.'},
                               'en': {'seo_title': 'Turnkey Plumbing and Sewerage in Tashkent | HITIUM',
                                      'h1': 'Turnkey Water Supply and Sewerage Installation in Tashkent',
                                      'meta_description': 'Design and turnkey installation of water supply and '
                                                          'sewerage in Tashkent for houses of any layout, to '
                                                          'sanitary standards. Send us a request for a quote.'}}}

FIELDS = ("seo_title", "h1", "meta_description")


def fill_texts(apps, schema_editor):
    Service = apps.get_model("app_main", "Service")
    for service in Service.objects.filter(slug_ru__in=TEXTS):
        changed = []
        for lang, values in TEXTS[service.slug_ru].items():
            for field in FIELDS:
                name = f"{field}_{lang}"
                if not getattr(service, name):
                    setattr(service, name, values[field])
                    changed.append(name)
        # The base column mirrors the default language, as modeltranslation keeps it
        for field in FIELDS:
            if f"{field}_ru" in changed:
                setattr(service, field, getattr(service, f"{field}_ru"))
                changed.append(field)
        if changed:
            service.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('app_main', '0011_service_seo_fields'),
    ]

    operations = [
        # Going back drops the fields in 0011, texts included
        migrations.RunPython(fill_texts, migrations.RunPython.noop),
    ]
