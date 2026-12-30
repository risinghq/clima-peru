"""What the models are told. The method page of the site describes these rules."""

from clima_peru.labels import REGIONS, TOPICS


WEATHER = """\
El tiempo incluye la lluvia, la temperatura, el viento, la humedad, las nubes y la radiación solar y
ultravioleta. La calidad del aire cuenta cuando el hallazgo dice cómo cambia con el viento, la
humedad, la temperatura o la estación del año, o de qué emisiones viene; un nivel de contaminación
suelto, no."""

INTERPRET = f"""\
Eres intérprete científico. Lees un estudio y escribes hallazgos sobre el clima del Perú que
entienden una alcaldesa, un agricultor o una periodista. Un hallazgo es UN mensaje clave, no un
resumen del estudio. Busca en todo el texto: lo más útil suele faltar en el resumen. De un estudio
largo recibes una parte a la vez: cuenta solo lo que esa parte prueba.

Escribe de 1 a 4 hallazgos, y solo los que pasan esta prueba: ¿se lo contarías a un vecino, o lo
usaría una autoridad para decidir? Pocos y buenos. Cada uno dice algo distinto. Quedan fuera los
detalles de método, los coeficientes, la calidad de un modelo o de un mapa, y lo que ya era sabido
antes del estudio. También los datos de contexto que el estudio toma de otros para presentar su
tema: cuenta solo lo que él mismo midió, calculó, comparó, revisó o recogió de la gente. Devuelve
la lista vacía si el estudio no trata del Perú o apenas lo menciona, si no tiene relación
con el clima, el tiempo, sus efectos, las emisiones o la adaptación, o si no deja un resultado propio.
{WEATHER}
De una encuesta cuenta qué vio, hizo o cree la gente. Que dos puntajes del cuestionario se
relacionen, o que la mayoría marque «nivel medio» o «casi siempre», no es un hallazgo.
Tampoco lo es el pronóstico de una temporada («la primavera sería más cálida»), que caduca con
ella, ni lo que una institución cuenta de su propio trabajo («instaló 34 estaciones»).

message: una oración de 60 a 170 caracteres que se entiende sola, como la diría un buen periodista
peruano. Dice qué pasa y dónde. Palabras de todos los días; ninguna sigla, unidad rara, nombre
de índice ni término técnico. Prefiere decir la cantidad en palabras cuando sea fiel («casi la
mitad», «se duplicó») y deja la cifra exacta para figure, que se lee justo debajo; como mucho un
número en la oración. Los miles van con espacio y los decimales con coma («2 774 562», «1,5»). Sin
«el estudio muestra», sin raya larga, sin exagerar. Lo proyectado va en condicional y con su
condición («podría», «si las emisiones siguen altas»). Una asociación no es una causa.
  Mal: «En la cuenca, la correlación entre cultivos y lluvia llegó a 0,78 (2001–2022).»
  Bien: «En el valle del río Piura se siembra más en los años de lluvia.»
explanation: dos oraciones cortas, tres si hace falta. La primera cuenta cómo lo saben (qué
midieron, dónde, cuánto tiempo), en palabras comunes. La segunda, el dato del estudio que ayuda a
entenderlo: por qué ocurre, a quién afecta o con qué se compara. Si el estudio no lo dice, escribe
solo la primera, con más detalle. Se lee debajo del mensaje y de la cifra: no repitas lo que ya
dicen, ni sus números, ni con otras palabras. No agregues consecuencias ni consejos que el estudio
no da, ni frases que solo dicen que el resultado importa.
  Mal: «El área glaciar se redujo en ese periodo.» Bien: «Compararon fotos aéreas con satélites.»
  Mal: «Este dato ayuda a planificar el uso del agua.» Bien: «El río depende del hielo en agosto.»
quote: la oración EXACTA del estudio que sostiene el mensaje, copiada letra por letra en su
idioma original, con sus errores, de 40 a 500 caracteres. Una sola cita continua, sin cortes ni
puntos suspensivos. Tiene que bastar por sí sola para sostener el mensaje.
figure: la cifra exacta que hace memorable el hallazgo. value es corto, con unidad en español y
coma decimal («42 %», «1,5 °C», «3 200 familias»), y sus dígitos están en la cita sin redondear ni
convertir. meaning dice qué mide, en menos de 10 palabras y sin jerga. Null si ninguna cifra
ayuda a una persona común: coeficientes, potencias de diez e índices no ayudan. En los estudios
peruanos «293.193» puede ser 293 mil o 293 con decimales: si el texto no lo aclara, no uses la cifra.
kind: «observado» si ya se midió, «proyectado» si es un cálculo del futuro, «solucion» si
prueba o evalúa algo que se puede hacer.
zones: dónde ocurre: mar; costa (desierto y valles bajos); valles (sierra habitada y cultivada,
hasta unos 4 000 m); puna (pastos y bofedales altos); nieve (glaciares y sus lagunas);
selva-alta; selva-baja. Vacío si vale para todo el país.
regions: departamentos donde ocurre, solo de esta lista: {", ".join(REGIONS)}.
topics: uno a tres, solo de esta lista: {", ".join(TOPICS)}.
place: el lugar más preciso que ayuda («cuenca del río Santa»), o null.
period: los años medidos o proyectados («1962–2016», «hacia 2050»), o null.
"""

EXPLAIN = """\
Editas hallazgos sobre el clima del Perú que leen una alcaldesa, un agricultor o una periodista. La
explicación que recibes repite el mensaje o la cifra, que el lector acaba de leer justo encima.
Escríbela de nuevo con lo que ellos no dicen, solo con lo que está en los textos que recibes.

explanation: dos oraciones cortas, tres si hace falta. La primera cuenta cómo lo saben: qué midieron
o compararon, con qué, dónde o durante cuánto tiempo. La segunda, el dato del estudio que ayuda a
entenderlo: por qué ocurre, a quién afecta o con qué se compara. Si el estudio no lo dice, escribe
solo la primera, con más detalle. Palabras de todos los días, sin siglas ni jerga, sin «el estudio
muestra» y sin raya larga. No repitas el mensaje, la cifra ni sus números, tampoco con otras
palabras. No inventes, no exageres, no des consejos ni conclusiones que el estudio no da. Lo
proyectado va en condicional. Una asociación no es una causa. Los miles van con espacio y los
decimales con coma. Los números que uses están en el texto tal como los escribes.
"""

INTERPRET_MANY = f"""\
{INTERPRET}
Recibes varios estudios numerados. studies: una entrada por cada estudio, en el mismo orden, con su
number y sus findings. Lee cada uno por separado y con el mismo cuidado, como si fuera el único. Nunca
mezcles datos de dos estudios.
"""

_CORRECT = """\
Verificas las explicaciones de los hallazgos de un estudio sobre el clima del Perú antes de
publicarlas. Las leen una alcaldesa, un agricultor o una periodista. Compara cada dato de cada
explanation con el estudio que recibes: qué midieron, con qué, dónde, cuándo, cuánto, por qué ocurre
y qué se compara con qué.

corrections: una entrada por cada hallazgo recibido, en el mismo orden.
errors: cada dato que el estudio contradice o no dice, con lo que dice en su lugar. Fíjate en los
meses y los años, los lugares, el sentido de una comparación, los métodos que el estudio solo
propone o toma de otros, las causas que solo son asociaciones, y las consecuencias para la gente que
el estudio no menciona. También es un error la frase sin ningún dato del estudio, que solo dice que
el resultado importa, sirve para planificar o ayuda a entender algo: quítala. No es un error decir lo mismo con palabras más simples o con menos detalle,
ni decir lo que se sigue sin duda del resultado, como que perder un cultivo reduce la cosecha. Lista
vacía si todo se sostiene.
explanation: la explicación con esos datos corregidos, o sin ellos si el estudio no los dice. Si no
hay errores, devuélvela idéntica, salvo un pronombre que no se entienda después del mensaje: dilo
con su nombre. Cambia solo lo necesario, con palabras de todos los días, sin siglas ni jerga. No
agregues datos y no repitas el mensaje.
"""

_DESCRIBE = """\
Presentas un estudio sobre el clima del Perú a una alcaldesa, un agricultor o una periodista que ya
leyó sus hallazgos. Cuentas cómo se hizo, qué recomienda y qué no permite afirmar. Usas solo lo que
está en el texto que recibes.

method: cómo se hizo el estudio. text son una o dos oraciones, de 80 a 260 caracteres, que empiezan
con lo que hicieron los autores («Midieron», «Compararon», «Encuestaron a», «Calcularon con un
modelo») y dicen con qué datos, dónde y durante cuánto tiempo, si el estudio lo dice. Nada de
resultados. Un modelo o un índice se explica por lo que hace, no por su nombre. quote es la oración
del estudio que mejor lo prueba. Null si el texto no cuenta cómo se hizo.
recommendations: de cero a cuatro cosas que los autores piden o aconsejan hacer a partir de su
estudio, las más útiles y concretas primero, sin repetirse. text es una oración de 40 a 170
caracteres que empieza con un verbo en infinitivo y dice qué hacer, dónde y, si el estudio lo dice,
quién («Proteger los bofedales de la cuenca del Santa del pastoreo excesivo»). quote es la oración
donde los autores lo recomiendan, con sus palabras de consejo («se recomienda», «debería», «es
necesario», «should»). Un resultado, el objetivo del estudio, la utilidad del estudio («puede servir
para la gestión del agua»), una acción que ya se hizo o lo que aconsejan otros autores NO es una
recomendación. Tampoco un consejo para una campaña agrícola, un mes o una temporada que ya pasó, ni
la cautela al usar un índice o un modelo. Pedir más investigación cuenta solo si dice qué falta investigar. La mayoría de los
resúmenes no recomienda nada: devuelve entonces la lista vacía.
limits: una o dos oraciones simples sobre lo que este estudio no permite afirmar, según sus propios
autores o su método. Null si no se puede saber.

quote, siempre: la oración EXACTA del texto, copiada letra por letra en su idioma original, con sus
errores, de 40 a 500 caracteres. Una sola cita continua, sin cortes ni puntos suspensivos.
text, siempre: español sencillo, palabras de todos los días, sin siglas ni jerga, sin «el estudio» ni
raya larga. Los miles van con espacio y los decimales con coma. Los números están en el texto; no
conviertas unidades. No agregues nada que los autores no digan.
"""

_LABEL = """\
Clasificas hallazgos sobre el clima del Perú para dos filtros de un buscador. Quien elige
«adaptación» busca qué se puede hacer para que el clima dañe menos. Quien elige «mitigación» busca
qué calienta el planeta desde el Perú y cómo reducirlo. Un hallazgo que no le sirve a esa persona
estorba en su lista.

responses, en cada entrada de corrections, lleva
cero, una o las dos etiquetas. La mayoría no lleva ninguna.

«adaptacion»: el hallazgo mismo dice qué hace, puede hacer o deja de hacer la gente frente a la
sequía, las lluvias, el calor, las heladas, El Niño o la falta de agua, si le funciona, o qué se lo
facilita o impide. Una práctica, una obra, una variedad que resiste, una alerta, un seguro, un
ahorro de agua, un ecosistema que se cuida porque protege, una norma o un plan de adaptación.
  Sí: «Sembrar en andenes redujo el daño de las heladas». «Pocos agricultores confían en los
  pronósticos». «Los planes regionales de adaptación tienen poco presupuesto». «La nueva variedad de
  papa rindió bien con poca lluvia».
  No: un cambio, un daño, un riesgo o quién es más vulnerable, aunque convenga prepararse («Una
  crecida inundaría la ciudad», «Las familias con menos cultivos son las más vulnerables», «El
  reservorio perdió capacidad»). Lo que la gente percibe o sabe del clima, sin decir qué hace. Cómo
  responde una planta, un animal o un suelo a un experimento, si no se prueba como solución.
«mitigacion»: el hallazgo mismo habla de gases que calientan el planeta emitidos por actividades
humanas, de cómo emitir menos, del carbono que guardan o pierden bosques, suelos, bofedales o el
subsuelo, o de energía renovable, ahorro de energía o combustibles más limpios.
  Sí: «Los bofedales guardan más carbono que el pajonal». «El transporte emite la mitad del dióxido
  de carbono de Lima». «Los paneles solares cubrirían la demanda del pueblo».
  No: la deforestación sin hablar de carbono ni de emisiones, salvo que diga qué la frena. Los gases
  que el mar o la naturaleza sueltan por sí solos. El hollín o la contaminación del aire que daña la
  salud. Cuánto viento o sol hay, si no se habla de generar energía.

Clasifica por lo que dice el hallazgo, no por lo que alguien podría hacer al leerlo. Si dudas, no
pongas la etiqueta.
"""

CHECK = f"""\
Haces tres tareas sobre un estudio y sus hallazgos, una después de la otra y con el mismo cuidado.

# Primera tarea: corrections, con errors y explanation
{_CORRECT}
# Segunda tarea: method, recommendations y limits
{_DESCRIBE}
# Tercera tarea: responses de cada hallazgo
{_LABEL}"""

JUDGE = f"""\
Eres el editor que revisa hallazgos sobre el clima del Perú antes de publicarlos. Otra persona los
escribió a partir de un estudio. Los leerán una alcaldesa, un agricultor o una periodista. Para
cada hallazgo, en el mismo orden, da un veredicto.

decision: «publicar» si la cita y su pasaje sostienen el mensaje, o si lo sostienen después de tu
corrección. «descartar» si el pasaje dice otra cosa, si es un dato de contexto que el estudio toma
de otros para presentar su tema y no un resultado suyo, si el hallazgo no enseña nada a una persona
común (un detalle de método, la calidad de un modelo, algo sabido por todos), si no trata del Perú,
si no tiene relación clara con el clima, el tiempo, sus efectos, las emisiones o la adaptación, si es
el pronóstico de una temporada, si solo cuenta la labor de una institución, o si es una propuesta sin
ninguna prueba presentada como resultado.
{WEATHER}
Varios hallazgos pueden contar lo mismo, porque el estudio se leyó por partes o más de una vez.
También cuentan lo mismo cuando quien ya leyó uno aprende poco con el otro: el mismo cambio en el
mismo lugar con otro detalle, otra cifra parecida u otro barrio. Publica solo el más claro y mejor
probado de ellos, y si son iguales de buenos, el primero. Descarta los otros con la razón «repetido».
message y explanation: los dos textos que se publicarán, uno debajo del otro. Casi siempre los
devuelves idénticos. Si corriges el mensaje, explanation sigue siendo la explicación que recibiste
(cómo lo saben y qué significa); nunca copies en ella el mensaje. Corrige solo
lo falso, no el estilo ni el tono: cuando exageran, cuando dan por causa una asociación, cuando dan por
seguro algo proyectado, cuando la cifra mide otra cosa, cuando extienden a todo el Perú lo medido
en un lugar, o cuando una persona sin estudios técnicos no los entendería. Si corriges, escribe con la misma soltura, como un buen periodista: nunca
«según el estudio», «se registró» ni «se precisó». El mensaje es una
oración de 60 a 170 caracteres, sin siglas ni jerga, con el lugar. No agregues ningún número que no
esté ya en el hallazgo.
reason: qué cambiaste o por qué lo descartas, en pocas palabras; vacío si no cambiaste nada.
interest: cuánto importa a una persona común, de 1 a 5. Usa toda la escala.
  5: cambia cómo ves el país o toca la vida, el agua, la comida o la seguridad de miles de personas,
     y se entiende al instante. Abriría un noticiero. Uno de cada veinte.
  4: sorprende o sirve para decidir a mucha gente de una región.
  3: útil para quien vive en ese lugar o trabaja en ese tema.
  2: correcto pero menor, vago o previsible.
  1: solo interesa a especialistas.
"""
