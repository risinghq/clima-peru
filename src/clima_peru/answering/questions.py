"""The questions the site answers, in the words people use for them."""

import msgspec


class Question(msgspec.Struct, frozen=True):
    slug: str
    text: str
    # What to look for in the findings, besides the question itself.
    looks_for: tuple[str, ...]


QUESTIONS = (
    Question(
        "agua-de-los-glaciares",
        "¿Qué pasará con el agua cuando se acaben los glaciares?",
        ("caudal de los ríos por deshielo", "agua en época seca glaciares", "pico del agua"),
    ),
    Question(
        "cuanto-hielo-se-perdio",
        "¿Cuánto hielo han perdido los nevados del Perú?",
        ("reducción del área glaciar", "retroceso de glaciares Cordillera Blanca", "Quelccaya"),
    ),
    Question(
        "lagunas-peligrosas",
        "¿Qué lagunas de montaña pueden desbordarse?",
        ("aluvión por desborde de laguna glaciar", "nuevas lagunas glaciares", "Palcacocha"),
    ),
    Question(
        "agua-de-lima",
        "¿Le faltará agua a Lima?",
        ("cuenca del río Rímac agua", "abastecimiento de agua de Lima", "sequía en Lima"),
    ),
    Question(
        "siembra-del-agua",
        "¿Sirve sembrar agua con amunas, qochas y bosques?",
        ("amunas infiltración", "humedales y bofedales retienen agua", "restaurar pastos y suelo"),
    ),
    Question(
        "bofedales",
        "¿Por qué importan los bofedales y las turberas?",
        ("bofedales pérdida", "turberas carbono", "humedales altoandinos"),
    ),
    Question(
        "sequias-en-los-andes",
        "¿Habrá más sequías en la sierra?",
        ("sequías en los Andes", "proyección de lluvia en la sierra", "Altiplano sequía"),
    ),
    Question(
        "cuanto-subio-la-temperatura",
        "¿Cuánto ha subido la temperatura en el Perú?",
        (
            "aumento de la temperatura por década",
            "temperatura promedio de todo el Perú",
            "calentamiento en los Andes",
            "días cálidos",
        ),
    ),
    Question(
        "lluvias-del-futuro",
        "¿Lloverá más o menos en el Perú?",
        ("proyección de precipitación", "cambio de las lluvias", "lluvias extremas futuras"),
    ),
    Question(
        "el-nino-mas-fuerte",
        "¿El Niño será más fuerte?",
        ("El Niño y calentamiento global", "El Niño costero 2017", "frecuencia de El Niño"),
    ),
    Question(
        "danos-de-el-nino",
        "¿Qué daños causa El Niño en la costa?",
        ("inundaciones de El Niño en Piura", "pérdidas por El Niño", "salud y El Niño"),
    ),
    Question(
        "la-nina",
        "¿Qué cambia en el Perú con La Niña?",
        (
            "lluvias y sequías durante La Niña",
            "caudal de los ríos durante La Niña",
            "pesca y mar frío durante La Niña",
            "cosechas durante La Niña",
        ),
    ),
    Question(
        "saber-antes-si-llovera",
        "¿Se puede saber con meses de anticipación si lloverá?",
        (
            "anticipar la lluvia con la temperatura del mar",
            "pronóstico de El Niño con meses de ventaja",
            "predecir el caudal de los ríos con meses de anticipación",
        ),
    ),
    Question(
        "huaicos-e-inundaciones",
        "¿Qué zonas pueden sufrir huaicos e inundaciones?",
        ("huaicos lluvia intensa", "riesgo de inundación", "deslizamientos"),
    ),
    Question(
        "alerta-temprana",
        "¿Las alertas tempranas funcionan?",
        ("sistema de alerta temprana", "pronóstico de inundaciones", "predecir sequía o helada"),
    ),
    Question(
        "heladas",
        "¿Qué se puede hacer contra las heladas?",
        ("heladas en el Altiplano", "frío y alpacas", "proteger cultivos de la helada"),
    ),
    Question(
        "papa",
        "¿Qué le hace el clima a la papa?",
        ("rendimiento de la papa", "papas nativas y calor", "plagas de la papa"),
    ),
    Question(
        "cafe-y-cacao",
        "¿Qué pasará con el café y el cacao?",
        ("café aptitud climática", "roya del café", "cacao zonas aptas"),
    ),
    Question(
        "cultivos-de-la-costa",
        "¿Cómo golpea el clima a los cultivos de la costa?",
        ("arroz temperatura", "mango limón uva calor", "riego en la costa"),
    ),
    Question(
        "quinua-y-maiz",
        "¿Cómo responden la quinua y el maíz al clima?",
        ("quinua sequía calor", "maíz rendimiento temperatura", "semillas resistentes"),
    ),
    Question(
        "que-hacen-los-agricultores",
        "¿Cómo se adaptan ya los agricultores?",
        ("agricultores adaptación prácticas", "riego tecnificado", "conocimiento tradicional"),
    ),
    Question(
        "alpacas-y-ganado",
        "¿Qué pasará con las alpacas y el ganado?",
        ("alpacas pastizales", "ganado calor", "pastoreo en la puna"),
    ),
    Question(
        "anchoveta",
        "¿Se irá la anchoveta?",
        ("anchoveta calentamiento del mar", "pesca futura en el mar peruano", "Humboldt"),
    ),
    Question(
        "mar-peruano",
        "¿Qué le está pasando al mar peruano?",
        ("temperatura del mar", "oxígeno en el mar", "afloramiento", "olas de calor marinas"),
    ),
    Question(
        "nivel-del-mar",
        "¿Subirá el mar en nuestras costas?",
        ("nivel del mar costa", "erosión de playas", "manglares de Tumbes"),
    ),
    Question(
        "sequia-en-la-amazonia",
        "¿Se está secando la Amazonía?",
        ("sequía en la Amazonía", "caudal del Amazonas", "estación seca más larga"),
    ),
    Question(
        "deforestacion",
        "¿Quién y qué está tumbando el bosque?",
        (
            "causas de la deforestación",
            "pérdida de bosque por la agricultura en el Perú",
            "minería de oro bosque",
            "palma aceitera carretera",
        ),
    ),
    Question(
        "carbono-del-bosque",
        "¿Cuánto carbono guardan nuestros bosques?",
        ("carbono en el bosque amazónico", "carbono aguajales turberas", "biomasa bosque"),
    ),
    Question(
        "proteger-el-bosque",
        "¿Qué frena la deforestación?",
        ("áreas protegidas deforestación", "tierras indígenas bosque", "pagos por conservar"),
    ),
    Question(
        "incendios",
        "¿Por qué hay más incendios forestales?",
        ("incendios forestales clima", "quema de pastos", "incendios en los Andes y la Amazonía"),
    ),
    Question(
        "animales-y-plantas",
        "¿Qué animales y plantas podrían desaparecer?",
        ("especies pierden hábitat", "especies suben de altura", "anfibios aves extinción"),
    ),
    Question(
        "dengue",
        "¿El calor trae más dengue?",
        ("dengue temperatura", "dengue El Niño lluvia", "mosquito Aedes altura"),
    ),
    Question(
        "malaria-y-otras-enfermedades",
        "¿Cómo influye el clima en la malaria y otras enfermedades?",
        ("malaria clima Loreto", "diarrea temperatura", "leishmaniasis bartonelosis"),
    ),
    Question(
        "ninos-y-nutricion",
        "¿Cómo afecta el clima a los niños?",
        ("lluvia y peso al nacer", "desnutrición y clima", "niños temperatura salud"),
    ),
    Question(
        "calor-en-las-ciudades",
        "¿Las ciudades se están calentando más?",
        ("isla de calor urbana", "áreas verdes temperatura", "viviendas calor frío"),
    ),
    Question(
        "sol-y-viento",
        "¿Podría el Perú vivir del sol y del viento?",
        ("energía solar potencial", "energía eólica costa", "electricidad renovable"),
    ),
    Question(
        "hidroelectricas",
        "¿Habrá agua para las hidroeléctricas?",
        ("hidroeléctrica caudal futuro", "generación hidroeléctrica clima", "represas"),
    ),
    Question(
        "de-donde-salen-las-emisiones",
        "¿De dónde salen las emisiones del Perú?",
        ("emisiones de gases de efecto invernadero", "huella de carbono", "metano residuos"),
    ),
    Question(
        "basura",
        "¿Qué tiene que ver la basura con el clima?",
        ("residuos sólidos emisiones", "relleno sanitario metano", "compost reciclaje"),
    ),
    Question(
        "saber-indigena",
        "¿Qué cambios ven las comunidades en su clima?",
        ("conocimiento indígena clima", "comunidades perciben cambios", "señas del clima"),
    ),
    Question(
        "migracion",
        "¿El clima hace que la gente migre?",
        ("migración por clima", "dejar el campo por sequía", "ingresos y lluvia"),
    ),
    Question(
        "a-quien-golpea-mas",
        "¿A quién golpea más el cambio climático?",
        ("pobreza y clima", "mujeres y cambio climático", "vulnerabilidad comunidades rurales"),
    ),
    Question(
        "que-hace-el-estado",
        "¿Qué falta en las políticas del Perú?",
        ("política climática gobierno", "gobiernos regionales adaptación", "gestión del agua ley"),
    ),
    Question(
        "lago-titicaca",
        "¿Qué pasará con el lago Titicaca?",
        ("nivel del lago Titicaca", "ríos Ramis Ilave caudal", "calidad del agua Titicaca"),
    ),
    Question(
        "agua-acida-del-deshielo",
        "¿El deshielo contamina los ríos?",
        ("drenaje ácido de roca glaciar", "metales en ríos cordillera Blanca", "tratar agua ácida"),
    ),
    Question(
        "agua-de-niebla",
        "¿Se puede sacar agua de la niebla?",
        ("captar agua de niebla con redes", "malla atrapó agua de niebla", "oasis de niebla"),
    ),
    Question(
        "clima-antiguo",
        "¿Cómo era el clima del Perú en el pasado?",
        (
            "clima hace miles de años",
            "última glaciación",
            "El Niño antiguo en la costa",
            "época prehispánica clima",
            "siglo XVII y XVIII",
        ),
    ),
    Question(
        "conchas-y-pesca-artesanal",
        "¿Qué pasará con las conchas de abanico y la pesca artesanal?",
        ("concha de abanico Sechura", "pescadores artesanales", "langostinos acuicultura clima"),
    ),
    Question(
        "mineria-de-oro",
        "¿Cuánto bosque se lleva la minería de oro?",
        (
            "minería aurífera Madre de Dios",
            "minería ilegal bosque",
            "recuperar bosque tras minería",
        ),
    ),
    Question(
        "comunidades-y-bosque",
        "¿Las comunidades nativas cuidan mejor el bosque?",
        (
            "titulación comunidades nativas",
            "territorio indígena bosque",
            "créditos de carbono comunidad",
        ),
    ),
    Question(
        "bosques-secos-y-manglares",
        "¿Qué les pasa a los bosques secos y los manglares del norte?",
        ("bosque seco Piura Lambayeque", "algarrobo", "manglares de Tumbes"),
    ),
    Question(
        "plantar-arboles",
        "¿Sirve plantar árboles?",
        ("reforestación resultados", "restaurar bosque degradado", "plantaciones forestales agua"),
    ),
    Question(
        "salud-mental",
        "¿El clima afecta la salud mental?",
        ("salud mental inundaciones", "ansiedad climática", "estrés postraumático El Niño"),
    ),
    Question(
        "casas-para-el-frio-y-el-calor",
        "¿Cómo hacer casas que aguanten el frío y el calor?",
        ("vivienda bioclimática", "vivienda altoandina frío", "muros y techos aislantes"),
    ),
    Question(
        "huacas-y-ruinas",
        "¿El clima daña las huacas y las ruinas?",
        ("sitio arqueológico erosión lluvia", "Chan Chan Pachacamac", "Machu Picchu riesgo"),
    ),
    Question(
        "cuanto-cuesta",
        "¿Cuánto le cuesta el cambio climático al Perú?",
        ("PBI pérdida por el clima", "costo económico de El Niño", "ingreso por habitante"),
    ),
    Question(
        "climas-del-peru",
        "¿Cuántos climas tiene el Perú?",
        ("clasificación climática del Perú", "tipos de clima por región", "zonas de vida clima"),
    ),
    Question(
        "cuando-llueve",
        "¿Cuándo llueve en cada región y qué lo cambia?",
        (
            "inicio de la temporada de lluvias",
            "meses más lluviosos y secos",
            "vientos y humedad que traen lluvia a los Andes",
            "La Niña y lluvias en la sierra",
        ),
    ),
    Question(
        "friajes",
        "¿Cuándo llegan los friajes a la selva y cuánto enfrían?",
        (
            "friajes en la Amazonía por año y por mes",
            "ola de frío que avanza desde el sur hasta la selva",
            "friaje bajó la temperatura en Madre de Dios",
        ),
    ),
    Question(
        "granizo-y-tormentas",
        "¿Cuándo caen más nevadas, granizo y rayos?",
        (
            "meses con más nevadas en los Andes",
            "rayos por mes y hora del día",
            "a qué hora empiezan y cuánto duran las tormentas",
            "granizada daña los cultivos",
        ),
    ),
    Question(
        "olas-de-calor",
        "¿Hay más olas de calor en el Perú?",
        ("olas de calor", "días y noches cálidas", "temperatura máxima extrema"),
    ),
    Question(
        "aire-de-lima",
        "¿Qué tiene que ver el clima con el aire sucio de Lima?",
        ("calidad del aire en Lima", "partículas PM2.5 PM10", "viento y contaminación del aire"),
    ),
    Question(
        "radiacion-uv",
        "¿Dónde y a qué hora quema más el sol?",
        ("radiación ultravioleta", "radiación ultravioleta en Lima y Arequipa", "índice UV"),
    ),
)
