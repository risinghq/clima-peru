"""The themes that group the questions, in the order the site shows them."""

THEMES: dict[str, tuple[str, ...]] = {
    "agua": (
        "agua-de-los-glaciares",
        "cuanto-hielo-se-perdio",
        "agua-de-lima",
        "siembra-del-agua",
        "bofedales",
        "lagunas-peligrosas",
        "hidroelectricas",
    ),
    "clima": (
        "cuanto-subio-la-temperatura",
        "lluvias-del-futuro",
        "sequias-en-los-andes",
        "el-nino-mas-fuerte",
        "danos-de-el-nino",
        "huaicos-e-inundaciones",
        "alerta-temprana",
    ),
    "campo": (
        "papa",
        "quinua-y-maiz",
        "cafe-y-cacao",
        "cultivos-de-la-costa",
        "alpacas-y-ganado",
        "que-hacen-los-agricultores",
        "heladas",
    ),
    "mar": (
        "anchoveta",
        "mar-peruano",
        "nivel-del-mar",
    ),
    "bosques": (
        "sequia-en-la-amazonia",
        "deforestacion",
        "proteger-el-bosque",
        "carbono-del-bosque",
        "incendios",
        "animales-y-plantas",
    ),
    "gente": (
        "dengue",
        "malaria-y-otras-enfermedades",
        "ninos-y-nutricion",
        "calor-en-las-ciudades",
        "migracion",
        "a-quien-golpea-mas",
        "saber-indigena",
    ),
    "energia": (
        "sol-y-viento",
        "de-donde-salen-las-emisiones",
        "basura",
        "que-hace-el-estado",
    ),
}

THEME_OF = {slug: theme for theme, slugs in THEMES.items() for slug in slugs}
