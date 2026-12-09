from django.db import migrations

# Projects of the live site linked to their services, by Russian slugs (owner's decision of 2026-12-09).
# A slug that isn't found is skipped, so the migration does nothing on databases with other content
# (the dev seed, tests) and never removes links set in the admin.
LINKS = {
    "montazh-oborudovaniya": [
        "tetra-pak",
        "coca-cola-namangan",
        "izgotovlenie-i-ustanovka-tankov-dlya-dinay-v-ahangarane",
    ],
    "izgotovlenie-oborudovaniya": [
        "izgotovlenie-i-ustanovka-tankov-dlya-dinay-v-ahangarane",
        "izgotovlenie-promyshlennyh-rezervuarov-dlya-proizvodstva-i-hraneniya",
        "izgotovili-rezervuar-dlya-hraneniya-vody-dlya-dinay",
    ],
    "izolyatsiya-emkostey": ["izolyaciya-yomkostej-i-truboprovodov-dlya-zavoda-raupxon-v-uzbekistane"],
    "izolyatsiya-truboprovodov": ["izolyaciya-yomkostej-i-truboprovodov-dlya-zavoda-raupxon-v-uzbekistane"],
    "konditsionirovanie-i-kholodosnabzhenie": ["ustanovka-chillerov-ferroli-v-tc-samarkand-darvoza"],
    "montazh-kotelnykh": ["montazh-kotelnoj-dlya-tenge-bank"],
    "ventilyaciya-bassejnov": ["ventilyaciya-bassejna-dlya-chastnogo-doma"],
}


def link_projects(apps, schema_editor):
    Service = apps.get_model("app_main", "Service")
    Project = apps.get_model("app_main", "Project")
    ProjectServices = Project.services.through

    service_ids = dict(Service.objects.filter(slug_ru__in=LINKS).values_list("slug_ru", "id"))
    project_slugs = {slug for slugs in LINKS.values() for slug in slugs}
    project_ids = dict(Project.objects.filter(slug_ru__in=project_slugs).values_list("slug_ru", "id"))

    ProjectServices.objects.bulk_create(
        [
            ProjectServices(service_id=service_ids[service], project_id=project_ids[project])
            for service, projects in LINKS.items() if service in service_ids
            for project in projects if project in project_ids
        ],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ('app_main', '0007_project_services'),
    ]

    operations = [
        # Going back drops the whole field in 0007, links included
        migrations.RunPython(link_projects, migrations.RunPython.noop),
    ]
