
# 🏛️ Ruta Patrimonial – Quito

Sistema conversacional multiagente para la planificación de rutas turísticas patrimoniales en el Centro Histórico de Quito, utilizando modelos de lenguaje, recuperación aumentada por generación (RAG), búsqueda semántica y algoritmos de optimización de rutas.

---

## 📌 Descripción del proyecto

**Ruta Patrimonial** es un asistente turístico inteligente que permite a los visitantes descubrir y recorrer los atractivos patrimoniales del Centro Histórico de Quito de acuerdo con sus intereses, preferencias y tiempo disponible.

El sistema utiliza una arquitectura multiagente basada en LangChain y Google Gemini para consultar información turística y normativa, identificar lugares relevantes, planificar itinerarios optimizados y analizar imágenes de atractivos patrimoniales.

La planificación de rutas utiliza el problema de **Orienteering**, que busca seleccionar y ordenar un conjunto de lugares maximizando el interés del visitante dentro de un presupuesto de tiempo determinado.

---

## 🎯 Objetivo general

Desarrollar un sistema conversacional multiagente que facilite la planificación personalizada de rutas patrimoniales en Quito, integrando recuperación de información, búsqueda semántica, análisis multimodal y algoritmos de optimización de recorridos.

## 🎯 Objetivos específicos

- Implementar un agente RAG para consultar información normativa y recomendaciones al visitante.
- Desarrollar un agente de búsqueda semántica de atractivos turísticos.
- Implementar algoritmos de rutas mediante Dijkstra y Orienteering.
- Incorporar capacidades multimodales para analizar imágenes de atractivos patrimoniales.
- Desarrollar herramientas para registrar itinerarios y validar información.
- Integrar los componentes mediante un orquestador multiagente con memoria conversacional.

---

## 🧠 Arquitectura del sistema

El proyecto contempla los siguientes componentes:

| Componente | Responsabilidad |
|---|---|
| Agente de normativa | Recuperar información de documentos mediante RAG. |
| Agente de lugares | Buscar atractivos turísticos según las preferencias del visitante. |
| Herramienta de rutas | Calcular recorridos mediante Dijkstra y Orienteering. |
| Agente multimodal | Analizar imágenes de atractivos patrimoniales. |
| Agente de acciones | Registrar itinerarios y validar datos requeridos. |
| Orquestador | Coordinar agentes y herramientas mediante LangChain. |

### Flujo general

1. El visitante realiza una consulta.
2. El orquestador interpreta la solicitud.
3. Se seleccionan los agentes o herramientas necesarios.
4. Los componentes consultan información y procesan los datos.
5. La herramienta de rutas calcula el itinerario cuando corresponde.
6. El sistema presenta una respuesta contextualizada y el mapa del recorrido.

---

## 🛠️ Tecnologías utilizadas

- **Python:** lenguaje principal.
- **LangChain:** construcción y coordinación de agentes.
- **Google Gemini:** modelo de lenguaje y capacidades multimodales.
- **Google Gemini Embeddings:** generación de representaciones vectoriales.
- **ChromaDB:** almacenamiento y recuperación vectorial.
- **NetworkX:** procesamiento de grafos y algoritmos de rutas.
- **OSMnx:** procesamiento de redes de calles.
- **Folium:** visualización de mapas interactivos.
- **Jupyter Notebook:** experimentación y pruebas.

---

## 📁 Estructura del repositorio

```text
ruta-patrimonial-fedora2026/
│
├── agentes/                     # un módulo por agente + orquestador
│   ├── agente_principal.py      # orquestador (create_agent + InMemorySaver)
│   ├── agente_normativa.py
│   ├── agente_lugares.py
│   ├── agente_multimodal.py
│   └── agente_accion.py
├── embeddings/                  # las dos colecciones de Chroma
│   ├── vectorstore_normativa.py
│   └── vectorstore_lugares.py
├── tools/                       # @tool del equipo y algoritmos
│   ├── dijkstra.py
│   ├── orienteering.py
│   ├── planificar_itinerario.py
│   └── registrar_itinerario.py
├── notebooks/                   # 01 … 07, uno por componente
├── base_conocimiento/           # ORIGINAL, no se modifica
├── datos_mapa/                  # fichas .txt + grafo .graphml (ORIGINALES)
├── imagenes/                    # placa de prueba
├── pruebas/                     # escenarios y casos de control
├── registros/                   # registro_itinerarios.txt (se genera)
├── salidas/                     # mapas HTML de folium (se generan)
├── docs/                        # enunciado, lineamientos, checklist
├── config.py · modelos.py · main.py
├── requirements.txt · .env.example · .gitignore · .gitattributes
└── README.md
```

---

## ⚙️ Requisitos previos

Antes de instalar el proyecto, se necesita:

- Python 3.10 o superior.
- Git.
- Visual Studio Code.
- Extensión Jupyter para VS Code.
- Una API Key de Google AI Studio.

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Abmint12/ruta-patrimonial-fedora2026.git
cd ruta-patrimonial-fedora2026
```

### 2. Crear entorno virtual

```bash
python -m venv .venv
```

Activar en Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Instalar dependencias

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install jupyter ipykernel
```

### 4. Configurar variables de entorno

Crear una copia de `.env.example` con el nombre `.env`.

En el archivo `.env`, colocar la API Key personal:

```env
GOOGLE_API_KEY=TU_API_KEY
```

**Importante:** No compartir ni subir el archivo `.env` a GitHub.

### 5. Ejecutar el proyecto

```bash
python main.py
```

---

## 🔑 Configuración de modelos

Los modelos se centralizan en `modelos.py` para facilitar su reutilización en los distintos componentes.

- **LLM:** `gemini-3.1-flash-lite`
- **Embeddings:** `gemini-embedding-2-preview`

Las credenciales se cargan desde `config.py` mediante variables de entorno.

---

## 🌿 Estrategia de ramas Git

El repositorio utiliza una estrategia de trabajo colaborativo:

| Rama | Propósito |
|---|---|
| `main` | Versión estable del proyecto. |
| `develop` | Integración y validación de funcionalidades. |
| `feature/orquestador` | Desarrollo del orquestador. |
| `feature/rag` | Desarrollo de los agentes RAG. |
| `feature/rutas` | Desarrollo de algoritmos de rutas. |
| `feature/multimodal` | Desarrollo multimodal y herramientas de acciones. |

### Flujo de trabajo

1. Cada integrante trabaja en su rama asignada.
2. Realiza commits de sus cambios.
3. Crea un Pull Request hacia `develop`.
4. El responsable del repositorio revisa y aprueba los cambios.
5. Las funcionalidades integradas se validan antes de pasar a `main`.

---

## 👥 Organización del equipo

**Equipo 4 – Ruta Patrimonial**

| Integrante | Responsabilidad |
|---|---|
| Zambrano Luis | Coordinación, orquestador e integración. |
| Jair Rodriguez| Agentes RAG y embeddings. |
| Carlos Franco | Algoritmos de rutas y optimización. |
| Javier Sancan | Agente multimodal, acciones y pruebas. |

---

## 📚 Decisiones de diseño

### Chunking
- **Normativa** (`embeddings/vectorstore_normativa.py`): un chunk por sección numerada de cada `.txt` (18 chunks). Se antepone `[Documento — sección N]` al texto y se guarda `archivo`, `documento`, `seccion` y `titulo` en la metadata para citar.
- **Lugares** (`embeddings/vectorstore_lugares.py`): un chunk por ficha (117). Se embebe Nombre + Categoría + Parroquia + Descripción. `lat`, `lon`, `horario`, `tipo`, `mascotas` y el horario estructurado (JSON en texto, porque Chroma solo acepta escalares) van en la metadata.
- Ambas colecciones usan coseno (`hnsw:space = cosine`) y se persisten en `chroma_db/` para no volver a pagar embeddings.

### `top_k`
Experimento en `notebooks/02_rag_normativa.ipynb`: 10 preguntas con la sección correcta conocida. Se mide si esa sección aparece entre los `k` chunks recuperados.

| top_k | Colección | Hit rate | Tokens de contexto (prom.) |
|---|---|---|---|
| 1 | normativa | 10/10 | 80 |
| 2 | normativa | 10/10 | 166 |
| **3** | normativa | **10/10** | **245** |
| 5 | normativa | 10/10 | 421 |
| 5 | lugares | — | Para buscar por nombre se comparan los 2 primeros (margen de ambigüedad 0,03). Para recomendar se puntúan los 42 lugares del Centro |

**Conclusión:** con solo 18 secciones bien separadas, ya `k=1` acierta las 10 preguntas. Elegimos `TOP_K = 3` porque cuesta apenas unos 165 tokens más por pregunta (≈ USD 0,00004) y deja margen para preguntas que tocan dos secciones a la vez, por ejemplo "silla de ruedas + qué lugares" (Recomendaciones §6 y Guía §3). Con `k=5` se duplica el contexto sin ganar aciertos.

Respuestas del agente de normativa con `k=3`, todas con su cita:

| Pregunta | Respuesta |
|---|---|
| ¿Puedo usar flash dentro de la iglesia? | No, está prohibido (Recomendaciones al Visitante, sección 4) |
| ¿Cuál es el mejor hotel del centro? | No tengo esa información. |
| ¿Cuánto paga un estudiante en un museo grande? | La mitad: USD 2,00 (Guía Operativa, sección 4) |
| Voy en silla de ruedas, ¿qué evito? | La Ronda y las subidas a San Juan (Recomendaciones al Visitante, sección 6) |

### Prompts
- System prompt del orquestador (rol, tarea, herramientas, reglas, formato y restricciones): [`agentes/agente_principal.py`](agentes/agente_principal.py).
- Prompt de normativa con "No tengo esa información.": [`agentes/agente_normativa.py`](agentes/agente_normativa.py).
- Few Shot con salida JSON:
  - pedido del turista (gustos, tipos a evitar, inicio, fecha, hora, minutos, lugares pedidos, movilidad): `PROMPT_PREFERENCIAS`;
  - horarios en texto libre a JSON: `PROMPT_HORARIO`.

  Ambos están en [`agentes/agente_lugares.py`](agentes/agente_lugares.py).
- Placa: [`agentes/agente_multimodal.py`](agentes/agente_multimodal.py).

### Tokens, modelo y costo
- Las 117 fichas son unos 55 000 caracteres (≈ 13 800 tokens). Mandarlas en cada turno costaría unos USD 0,0034 por turno y diluiría la atención del modelo.
- El grafo pesa 9,1 MB (≈ 2,3 M tokens): no cabe en la ventana y el LLM no puede correr Dijkstra. Por eso se usa RAG (unos 200 tokens de normativa por pregunta) y la tool calcula las rutas.
- `gemini-3.1-flash-lite` con `temperature=0`: es multimodal (lee la placa) y barato (USD 0,25 / 1,50 por 1M de tokens de entrada/salida, precio publicado por Google en mar-2026). La temperatura 0 hace estables el ruteo de tools y el JSON.
- Costo real medido con `usage_metadata` en el notebook 07:
  - el primer turno del escenario (recomendar + planificar) usó 8 025 tokens de entrada y 782 de salida, ≈ **USD 0,0032**;
  - las 10 conversaciones del notebook (escenario, placa, 5 casos de control, ambigüedad e inexistente) costaron **USD 0,0237** en total, ≈ **USD 0,0024 por turno**.

  Una conversación típica de 4–5 turnos cuesta alrededor de **un centavo de dólar**. La mayor parte es entrada: el system prompt, las descripciones de las tools y el historial que la memoria reenvía en cada turno.

### Fallo de la búsqueda semántica
Resultados reales de `notebooks/03_rag_lugares.ipynb`:

| Caso | Solo embeddings | Mitigación | Resultado |
|---|---|---|---|
| Negación: "…y no me interesan los teatros" | El Teatro Bolívar sube de 0,632 a **0,700** al embeber la frase completa: la palabra "teatros" lo acerca | El LLM separa `gustos` y `evitar_tipos` (Few Shot) y se filtra por tipo | El teatro queda fuera |
| Lugar inexistente: "Hotel Plaza Grande" | Salía como **ambiguo** (Plaza Grande o Plaza de Santa Clara) en vez de "no existe" | El LLM verifica los 3 primeros resultados (Few Shot `PROMPT_VERIFICAR`) y responde a cuáles se refiere o a ninguno | **no_encontrado** ✓ |
| "Museo de Cera" | Salía ambiguo | Misma verificación | El LLM lo asocia al **Museo Alberto Mena Caamaño**, conocido por su escena de 1810 con figuras de cera. Es una coincidencia razonable, pero usa conocimiento general: por eso la demo de "lugar inexistente" usa "Acuario de Quito" |
| Nombre popular: "la Compañía" | Acertó (0,649) | Alias en `tools/catalogo.py` (no depende del umbral) | ok (alias) |
| Error de escritura: "Basilca del Boto Nacional" | Acertó (0,713) | `difflib` (umbral 0,88) antes de la semántica | ok (corrección ortográfica) |
| "San Francisco" | Tres fichas con ese nombre | Se devuelve `ambiguo` y el orquestador pregunta | Convento, Mercado o Museo Fray Pedro Gocial |

**El umbral depende del modelo.** Con `gemini-embedding-2` los gustos del escenario dan similitudes entre **0,618 y 0,757** (mediana 0,661). Los 42 lugares superan el 0,35 de la Guía §5, así que esa regla se cumple pero no filtra nada. Los intereses quedan tan parejos que el optimizador tiende a maximizar el número de visitas. Sí ordenan bien: los 12 primeros son museos coloniales e iglesias. El 0,35 se mantiene porque lo exige la guía, y queda documentado como limitación.

**Horarios con Few Shot:** el LLM convirtió bien **12/12** horarios de la muestra al formato del contrato. Aun así, la tool usa la tabla revisada a mano, para que la demo no dependa del LLM.

---

## 🗺️ Algoritmo de rutas
Orienteering sobre el grafo peatonal (`tools/dijkstra.py`, `tools/orienteering.py`, `tools/planificar_itinerario.py`):

1. Cada tramo pesa `longitud / velocidad`: 3,5 km/h en plano y 2,5 km/h en las zonas de pendiente (Guía §2). Las zonas son círculos aproximados porque el grafo no trae altitud.
2. Se busca el nodo más cercano de cada lugar y se arma la matriz de tiempos con Dijkstra.
3. Cada secuencia se simula minuto a minuto. Se descarta si un lugar está cerrado a la llegada o cierra antes de terminar la visita (si llega antes de abrir, espera). También se descarta si no hay almuerzo de 45 min en un mercado empezando entre 13:00 y 13:45 (cuando la ventana lo cubre), si hay más de 2 museos grandes seguidos o si se pasa del tiempo. El Panecillo se hace a pie hasta Santo Domingo y en taxi de 10 min (USD 3) de subida y de bajada.
4. Algoritmos:
   - **Voraz**: elige en cada paso el mayor interés / minutos extra.
   - **Fuerza bruta**: DFS sobre los 10 mejores candidatos más los mercados, con poda por reglas y cota superior (*branch & bound*). Tiene un tope de 120 s.

Fixture del equipo (Plaza Grande, 10:00, 240 min, intereses ilustrativos), resultado real del notebook 04:

| Día | Método | Interés total | Minutos usados | Secuencias evaluadas | Tiempo de cómputo |
|---|---|---|---|---|---|
| Miércoles | Voraz (interés/minuto) | 3,26 | 225 | — | 0,006 s |
| Miércoles | Fuerza bruta (10 mejores + mercados) | 3,26 | 225 | 4 517 | 0,75 s |
| Lunes | Voraz | 3,26 | 225 | — | 0,003 s |
| Lunes | Fuerza bruta | 3,26 | 225 | 682 | 0,10 s |
| Sábado | Voraz | 3,26 | 225 | — | 0,004 s |
| Sábado | Fuerza bruta | 3,26 | 225 | 4 517 | 0,50 s |

Los dos métodos eligen los mismos 5 lugares (Catedral, San Francisco, La Merced, Santo Domingo y almuerzo en el Mercado Central), en distinto orden. Con el fixture, la voraz ya encuentra el óptimo y es unas 100 veces más rápida. El lunes la fuerza bruta evalúa muchas menos secuencias porque 6 museos del fixture están cerrados. Las cuatro iglesias abren el lunes, así que con este fixture el itinerario del lunes no cambia: solo cambian los descartados.

**Con los intereses reales de Gemini** (gustos del escenario, miércoles 10:00, 240 min; notebook 04, última celda):

| Método | Interés total | Lugares | Minutos | Tiempo | Orden |
|---|---|---|---|---|---|
| Voraz | 3,30 | 5 | 225 | 0,003 s | Plaza de Santa Clara → Compañía de Jesús → Santo Domingo → Museo Fray Pedro Bedón → Mercado de San Francisco |
| **Fuerza bruta** | **4,03** | **6** | **240** | 1,9 s | Museo de Arte Colonial → Museo Fray Pedro Gocial → Compañía de Jesús → Santo Domingo → Plaza de Santa Clara → Mercado de San Francisco |

Con los intereses reales, la fuerza bruta logra **un 22 % más de interés** y mete un lugar más, porque aprovecha los 240 minutos completos. La voraz se queda corta porque empieza por la plaza (15 min, la mejor razón interés/minuto) y luego ya no le alcanza para el Museo de Arte Colonial, que es el lugar de mayor interés (0,757). El costo es de unos 2 s frente a milisegundos, aceptable para un turista. Por eso la tool usa la fuerza bruta por defecto.

---|---|---|---|
| Heurística voraz (interés/minuto) | 3,26 | 225 | < 0,01 s |
| Fuerza bruta (10 mejores + mercados) | 3,26 | 225 | ≈ 0,08 s (4 517 secuencias) |

_Repetir con los intereses reales de Gemini (notebook 04, última celda). La fuerza bruta nunca da menos interés que la voraz; en las pruebas con intereses más parejos la voraz pierde (por ejemplo, 3,56 contra 3,64)._

---

## 🧪 Pruebas y evaluación

Se realizarán pruebas para evaluar:

- Recuperación de información normativa.
- Relevancia de los lugares encontrados.
- Calidad de los embeddings y búsqueda semántica.
- Optimización de itinerarios según el tiempo disponible.
- Funcionamiento del agente multimodal.
- Validación y registro de itinerarios.
- Memoria conversacional y coordinación de agentes.
- Generación y visualización de mapas.

También se analizarán las limitaciones y los resultados de los algoritmos utilizados.

---

Escenarios y casos de control: [`pruebas/escenarios.md`](pruebas/escenarios.md). Checklist contra la rúbrica: [`docs/CHECKLIST_ENTREGA.md`](docs/CHECKLIST_ENTREGA.md).

---

## 📍 Alcance del proyecto

El sistema está enfocado en la planificación de recorridos turísticos patrimoniales en el Centro Histórico de Quito, utilizando los datos y recursos proporcionados para el proyecto.

Los itinerarios deberán considerar los intereses del visitante, el tiempo disponible, los tiempos de desplazamiento y las restricciones aplicables.

---

## 🔒 Seguridad

- Las API Keys se almacenan en variables de entorno.
- El archivo `.env` está excluido del control de versiones.
- Cada integrante configura sus propias credenciales.
- No se deben publicar datos personales ni credenciales privadas.

---

## ⚠️ Limitaciones conocidas
- **Supuestos de la guía:** los museos y centros culturales que la sección 3 no nombra cuentan como museo pequeño (40 min, USD 3). Los teatros son tipo `otro`, sin duración, y quedan fuera. La Catedral se toma como gratis (horario de culto). El Panecillo no tiene precio de entrada en la guía.
- **Horarios:** los feriados y el "último ingreso" no se modelan. La Casa del Alabado lunes y martes (solo con reserva) se toma como cerrada.
- **Almuerzo:** solo en el Mercado Central y el de San Francisco, porque las fichas no tienen restaurantes.
- **Pendiente:** las zonas son aproximadas. Con movilidad reducida se quitan del grafo La Ronda, Morales y las calles de San Juan, y se excluye la Basílica.
- **Umbrales:** con `gemini-embedding-2` todas las similitudes caen entre 0,6 y 0,76. El 0,35 de la guía no filtra y `UMBRAL_LUGAR` (0,55) no basta para detectar lugares inexistentes. Por eso la búsqueda por nombre agrega una verificación con el LLM (una llamada extra por búsqueda semántica).
- **Estado compartido:** el "itinerario anterior" (para explicar qué cambió) es una variable del proceso, no se guarda por `thread_id`.
- **Fuerza bruta:** crece de forma exponencial; se limita a 10 candidatos y 120 s.
- **Grafo:** cubre 1,8 km alrededor de la Plaza Grande. Depende de la API de Gemini (capa gratuita con límite por minuto).

---

## 🎥 Video de demostración
_Pegar aquí el enlace (máx. 10 min, con todos los integrantes)._

---

## 📌 Estado del proyecto

**Primera versión integrada y ejecutada con Gemini.** Todos los componentes están implementados. Las pruebas sin API key pasan con `python -m pytest pruebas -q`, y los resultados reales de los notebooks están en este README.

---

**Equipo Fedora2026 – Ruta Patrimonial**  
Semillero IA NETLIFE
