# Plan — Script Dynamo: Refuerzo NSR-10 a partir de resultados de ETABS

## 0. Alcance acordado

- **Elementos**: vigas, columnas, muros de corte y losas/placas.
- **Salida**: Fase 0 = creación de la geometría estructural en Revit a partir de ETABS (nuevo, ver sección 3bis). Fase 1 = parámetros + planillas de cálculo en Revit. Fase 2 = geometría 3D de refuerzo (Rebar elements) reutilizando la Fase 1.
- **Origen de datos**: conexión directa a ETABS vía su API (CSI OAPI), no exportación manual de tablas.
- **Dos flujos posibles según el proyecto** (ver sección 3bis):
  1. **Creación directa** (Módulo 0): el modelo de Revit no existe aún o se genera desde cero — se crean columnas/vigas/muros/losas 1:1 desde ETABS, y el `element_id` de Revit queda conocido en el momento de crear (no hace falta emparejar por geometría).
  2. **Correlación** (Módulo 2): el modelo de Revit ya fue modelado de forma independiente — se empareja cada elemento ETABS con su elemento Revit existente por geometría + nivel.
- **Correlación ETABS↔Revit**: ver recomendación en sección 3 (geometría + validación por Nivel/Mark) — aplica solo al flujo 2.

---

## 1. Arquitectura general

```
[ETABS .EDB abierto]
        │  CSI OAPI (COM) vía Python.CPython3 node
        ▼
[Módulo 1: Extracción]  → fuerzas de diseño y As requerido por elemento/combo (envolvente)
        ▼
        ├──[Modelo Revit ya existe]────────────────┐
        │                                            ▼
        │                                [Módulo 2: Correlación] → mapea cada elemento ETABS a su ElementId de Revit existente
        │                                            │
        ▼                                            │
[Módulo 0: Creación] → crea columna/viga/muro/losa   │
en Revit 1:1 desde geometría ETABS,                  │
el ElementId de Revit queda conocido de inmediato     │
        │                                            │
        └───────────────────┬────────────────────────┘
                             ▼
                [Módulo 3: Motor NSR-10] → reglas de diseño puras en Python (sin dependencias de Revit)
                             ▼
                [Módulo 4: Escritura Revit - Fase 1] → parámetros compartidos + planillas
                             ▼
                [Módulo 5: Geometría Rebar - Fase 2] → Rebar.CreateFromCurves sobre los mismos resultados
                             ▼
                [Módulo 6: QA/Reporte] → As provisto vs As requerido, elementos no emparejados, excepciones
```

El Módulo 0 y el Módulo 2 son **excluyentes para un mismo elemento** (o se crea desde ETABS, o se empareja con algo ya modelado) pero producen la misma salida (un `ElementId` de Revit vinculado al `id` de origen de ETABS), por lo que ambos alimentan el Módulo 4 de la misma forma — ver sección 3bis.

Cada módulo se implementa como un **nodo/script Python independiente** dentro de Dynamo, para poder probar el Módulo 3 (motor NSR-10) de forma aislada (con datos de prueba) antes de tocar Revit o ETABS.

---

## 2. Módulo 1 — Extracción de datos vía CSI OAPI

- Conexión: `ETABSv1.cHelper` → `GetObject`/`AttachToInstance` para tomar el ETABS ya abierto (evita reabrir el modelo).
- Tablas/objetos clave del API:
  - **Vigas/Columnas (Frame)**: `FrameObj.GetLabelNameList`, `DesignConcrete.GetSummaryResultsBeam` / `GetSummaryResultsColumn` → As longitudinal requerido, As de refuerzo transversal (Av/s), ubicación por estación (0, L/2, L).
  - **Muros (Pier/Spandrel)**: `PierLabel` / `SpandrelLabel` + `DesignConcrete.GetSummaryResultsPier` (o tablas de "Pier Design") → As vertical, As horizontal, refuerzo de elementos de borde.
  - **Losas (Shell/Area)**: tablas de "Shell Design" → As requerido por capa (Top/Bottom) y dirección (Layer A/B) en franjas o por punto de malla.
  - Siempre extraer el **envolvente de combinaciones** (no una combo aislada): pedir resultados para la combinación envolvente de diseño (ETABS ya la calcula si el análisis de diseño se corrió).
- Extraer también: `Story`, coordenadas de los joints/insertion points, sección asignada, material (f'c, fy).
- Resultado: una estructura de datos intermedia (diccionario/JSON) por elemento, independiente de Revit — este es el "contrato" entre Módulo 1 y Módulo 3.

**Riesgo principal**: el diseño en ETABS debe haberse corrido y estar vigente (sin cambios pendientes) antes de extraer; conviene que el script valide `DesignConcrete.GetCodeStatus` o similar y avise si el diseño está desactualizado.

---

## 3. Módulo 2 — Correlación ETABS ↔ Revit (recomendación)

No hay un ID común entre ambos modelos, así que se recomienda una estrategia **híbrida en 3 pasos**:

1. **Calibración de transformación geométrica**: antes de emparejar elemento por elemento, calcular el offset (traslación, y verificar rotación) entre el origen de ETABS y el Punto Base del proyecto Revit, usando 2-3 puntos de referencia conocidos e inequívocos (p. ej. intersección de ejes/grillas que existan en ambos modelos). Esto evita falsos negativos por diferencias de origen, muy comunes entre modelos hechos por separado.
2. **Emparejamiento primario por geometría + nivel**:
   - Vigas/Columnas: comparar el punto medio del eje del Frame (ETABS) contra la línea de ubicación del elemento estructural en Revit, dentro de una tolerancia (p. ej. 5–10 cm), filtrando primero por `Story` = `Level`.
   - Muros: centroide del Pier vs. centerline del muro en Revit, mismo filtro por nivel.
   - Losas: centroide del Shell vs. el `Floor` de Revit que lo contiene (point-in-polygon), mismo nivel.
3. **Confirmación/desempate por texto**: cuando hay ambigüedad geométrica (p. ej. dos columnas muy próximas), usar `Mark` de Revit vs. `Label` de ETABS como segundo criterio — pero solo como desempate, no como método primario, porque requiere disciplina de nomenclatura que no siempre está garantizada.
4. **Todo lo que no se pueda emparejar con confianza queda en un reporte de excepciones** para asignación manual — nunca asignar "a lo más parecido" en silencio, porque eso genera refuerzo mal asignado sin que nadie lo note.

---

## 3bis. Módulo 0 — Creación de elementos estructurales en Revit desde ETABS

Cubre el pedido de que, una vez corrido el modelo de ETABS, se genere directamente en Revit la geometría de columnas, vigas, losas y muros de corte (no solo el refuerzo) — sin depender de que alguien ya haya modelado esos elementos a mano.

- **Cuándo usarlo**: proyectos donde Revit parte de cero o solo tiene arquitectura/otras disciplinas — la estructura se genera 1:1 desde ETABS. Si el modelo estructural de Revit ya fue construido de forma independiente, usar el Módulo 2 (correlación) en su lugar; no tiene sentido duplicar elementos.
- **Entrada**: los mismos `DatoViga/DatoColumna/DatoMuro/DatoLosa` del Módulo 1, pero con **geometría completa** (no solo punto medio/centroide): puntos extremos del Frame para vigas/columnas, contorno completo (lista de vértices) para muros/losas. Se agrega en `motor_etabs/modelo_datos.py` y se puebla vía nuevas funciones en `motor_correlacion/etabs_geometria.py` (`puntos_extremos_frame`, `poligono_area`).
- **Mapeo de nivel**: cada `Story` de ETABS debe corresponder a un `Level` de Revit con el mismo nombre (o una tabla de equivalencia); si un Story no tiene Level correspondiente, el elemento queda en la lista de excepciones y no se crea.
- **Resolución de tipo/familia**:
  - Columnas/vigas: sección rectangular `b_cm x h_cm` → se busca un `FamilySymbol` con ese nombre de tipo dentro de una familia base configurada por el proyecto (p. ej. `Concrete-Rectangular-Column`); si no existe, se duplica el tipo más parecido y se ajustan los parámetros `b`/`h` (nombres de parámetro dependientes de la familia usada, no genéricos — punto a confirmar por proyecto).
  - Muros: tipo de muro por `espesor_cm`, mismo mecanismo de buscar-o-duplicar sobre un tipo base.
  - Losas: tipo de piso por `h_cm` (espesor), igual mecanismo sobre un `FloorType` base.
  - La convención de nombres (`"30x50cm"`, `"Muro 20cm"`, etc.) es pura y se prueba con casos unitarios; la parte de "buscar o duplicar el `FamilySymbol`/`WallType`/`FloorType` en el documento" no se puede probar sin Revit abierto.
- **Geometría de creación**:
  - Vigas/columnas: `doc.Create.NewFamilyInstance` con los dos puntos extremos ya transformados al sistema de coordenadas de Revit (curva de ubicación).
  - Muros: `Wall.Create` con el contorno como línea base — **solo cubre el caso de contorno recto/rectangular en el primer intento**; muros curvos o con quiebres complejos quedan para revisión manual.
  - Losas: `Floor.Create` con un `CurveLoop` armado a partir del contorno completo del `Shell` de ETABS.
- **Salida**: por cada elemento, un `ElementId` de Revit nuevo vinculado al `id` de origen de ETABS — la misma forma de salida que produce el Módulo 2 (`ResultadoEmparejamiento`), así que el Módulo 4 (escritura de parámetros/refuerzo) no necesita saber si el vínculo vino de crear o de emparejar.
- **Después de crear**: el flujo continúa igual que el resto del plan — Módulo 3 (diseño NSR-10) → Módulo 4 (parámetros/planillas, Fase 1) → Módulo 5 (geometría de Rebar, Fase 2) usando el `ElementId` recién creado. Es decir, "con los aceros necesarios" se resuelve con los módulos que ya existían; el Módulo 0 solo agrega el paso de generar el elemento anfitrión antes de reforzarlo.
- **Qué queda fuera del primer intento** (revisión manual, igual que en el resto del plan): geometrías no rectangulares/no rectas, aberturas en losas/muros, juntas de construcción, y cualquier `Story` sin `Level` equivalente.

---

## 4. Módulo 3 — Motor de reglas NSR-10 (Título C)

Diseñado como **funciones Python puras** (entrada: As requerido + geometría de sección + f'c/fy → salida: barras/estribos), para poder testear con casos de prueba sin abrir Revit ni ETABS.

- **Vigas** (C.10.5, C.21):
  - ρmin = máx(0.25·√f'c / fy , 1.4 / fy)
  - Verificación de sección controlada por tracción (εt ≥ 0.004, C.10.3.5)
  - Estribos: espaciamiento máximo por corte (C.11.4) y espaciamiento en zona de confinamiento sísmico en los extremos (C.21.3.4) si el sistema es DES/DMO según la zona de amenaza sísmica del proyecto.
- **Columnas** (C.10.9, C.21.6):
  - ρmin = 1%, ρmax = 4% (6% en empalmes)
  - Confinamiento en zona de rótula plástica: espaciamiento de estribos/zunchos según C.21.6.4.
- **Muros de corte** (C.21.9):
  - Cuantías mínimas horizontal/vertical, refuerzo distribuido en dos capas si el espesor lo exige, elementos de borde (boundary elements) si aplica según el nivel de desempeño.
- **Losas** (C.13, C.7.12):
  - ρmin por retracción/temperatura, reparto de As requerido en franjas de diseño (column strip / middle strip si es losa en dos direcciones, o por metro lineal si es en una dirección).
- **Selección de barras** (común a todos): catálogo colombiano (PDR60/grado 60): #3 (3/8"), #4 (1/2"), #5 (5/8"), #6 (3/4"), #7 (7/8"), #8 (1"), #10 (1-1/4"). Algoritmo: elegir combinación (n° barras, diámetro) que cumpla As_provisto ≥ As_requerido, minimice exceso, y respete separación mínima libre (C.7.6) y máximo de barras por capa según el ancho disponible y recubrimiento.

Este módulo es el corazón del proyecto y el que más vale la pena escribir con **casos de prueba unitarios** (valores conocidos de memorias de cálculo) antes de conectarlo a datos reales.

---

## 5. Módulo 4 — Escritura en Revit (Fase 1: parámetros y planillas)

- Parámetros compartidos a crear (si no existen): `As_Req_Top`, `As_Req_Bottom`, `N_Barras_Top`, `Diam_Barras_Top`, `Sep_Estribos`, `As_Provisto`, `Ratio_Cumplimiento` (As_prov/As_req), `Estado_Diseño` (OK/Revisar).
- Escribir estos valores en los elementos ya emparejados (Módulo 2) usando `Element.SetParameterByName`.
- Generar una planilla (Schedule) en Revit filtrable por `Estado_Diseño` para revisión rápida del ingeniero.

## 6. Módulo 5 — Geometría 3D de Rebar (Fase 2)

- Usar los nodos nativos de Rebar en Dynamo (`Rebar.CreateFromCurves`, `RebarShape`, `RebarBarType`) o el paquete **Rebar Toolkit / Genius Loci** para casos que los nodos nativos no cubren bien (formas complejas, ganchos).
- Requiere por elemento: host (viga/columna/muro/losa ya modelado en Revit, creado por el Módulo 0 o emparejado por el Módulo 2), curvas guía (según la forma: recta para longitudinal, cerrada para estribos/zunchos), `RebarBarType` (diámetro+grado) y regla de distribución (número fijo, espaciamiento fijo, máximo espaciamiento).
- Casos que conviene **dejar para revisión manual** en vez de automatizar en el primer intento: empalmes (splices), ganchos sismorresistentes de 135°, zonas de transición de confinamiento, refuerzo de aberturas en losas/muros.

### Arquitectura implementada (`DYNAMO_NSR10/motor_rebar/`)

El módulo se separó en una capa de **geometría pura** (calculable y probable sin Revit ni ETABS) y una capa delgada que sí toca la API real de Revit, siguiendo el mismo patrón que el Módulo 0:

- `geometria_rebar.py` — vectores/curvas guía puros: ejes locales de un elemento tipo Frame (`ejes_locales_frame`), distribución de barras longitudinales en vigas (por capas) y en el perímetro de columnas (esquinas obligatorias + reparto proporcional por lado), estaciones de estribos/zunchos con zona de confinamiento (`estaciones_estribos`), y mallas de barras verticales/horizontales para muros y top/bottom para losas.
- `construccion.py` — traduce `ResultadoViga/Columna/Muro/Losa` (Módulo 3) + la geometría completa del `Dato*` (Módulo 1, poblada por `motor_creacion/geometria_etabs.py`) en una lista de `SolicitudRebar` por elemento (una por rol: `longitudinal_top`, `longitudinal_bottom`, `estribo`, `vertical`, `horizontal`, `malla_top_x/y`, `malla_bottom_x/y`).
- `tipos_barra_revit.py` — convención de nombre de `RebarBarType` (`"#6"` → `"PDR60 #6"`); a diferencia del Módulo 0, aquí **no se duplica/crea un tipo si no existe** (se asume que la plantilla estructural del proyecto ya trae el catálogo estándar de barras) — si falta, queda como aviso.
- `creacion_revit.py` — llama `Rebar.CreateFromCurves` por cada curva de cada `SolicitudRebar` sobre el host que resuelve `doc.GetElement(ElementId(...))` (mismo patrón que `motor_escritura/escritura_revit.py`).
- `pipeline.py` — `construir_todas_las_solicitudes(...)` (pura, probada) combina Módulo 1+3 con el vínculo ETABS→Revit que produce el Módulo 0 (`resultados_emparejamiento`) o el Módulo 2, sin que le importe cuál de los dos lo generó; `crear_refuerzo_en_revit(...)` acepta un creador inyectable para poder probar la agregación de resultados sin Revit abierto.

### Limitaciones deliberadas de la geometría (primer intento, no bloqueantes para Fase 2 inicial)

1. La rotación en planta de columnas no se modela — se asume la sección alineada con los ejes globales X/Y (ver `ejes_locales_frame`).
2. Muros y losas se tratan como un único panel plano recto (misma simplificación que `centroide_area` del Módulo 2); la malla de losa se aproxima por la caja envolvente del contorno en planta.
3. Columnas: el motor NSR-10 solo calcula un espaciamiento de confinamiento (zona `lo`); no hay un espaciamiento "central" propio, así que se usa el de confinamiento en todo el largo (conservador, más estribos de los estrictamente necesarios fuera de `lo`).
4. Empalmes, ganchos sismorresistentes de 135°, zonas de transición de confinamiento y refuerzo de aberturas siguen fuera de alcance (revisión manual), como ya establecía este plan antes de implementar el módulo.

## 7. Módulo 6 — QA / Reporte de validación

- Comparar As provisto (de la geometría o de la selección de barras) contra As requerido de ETABS y marcar cualquier déficit.
- Listar elementos no emparejados (Módulo 2) y elementos con diseño de ETABS desactualizado (Módulo 1).
- Exportar un resumen (Excel o vista de Revit) para que el ingeniero estructural firme la revisión — el script **apoya** el diseño, no reemplaza la revisión profesional que exige la norma.

---

## 8. Stack técnico

- Dynamo for Revit (nodo Python 3, `Python Script` con `import clr` para CSI OAPI).
- Ensamblados CSI OAPI (`ETABSv1.dll`) referenciados vía `clr.AddReference`.
- Revit API estándar (ya disponible en el contexto de Dynamo).
- Opcional Fase 2: paquete Dynamo de Rebar (Rebar Toolkit / Genius Loci) si los nodos nativos quedan cortos.

## 9. Riesgos y puntos críticos

1. El **emparejamiento geométrico** (Módulo 2) es el punto más frágil del flujo completo — vale la pena invertir tiempo ahí antes de avanzar al motor de diseño.
2. El motor NSR-10 (Módulo 3) debe validarse con **casos de memorias de cálculo reales** conocidas, no solo lógicamente.
3. Confinamiento sísmico y detallado especial (C.21) dependen del **nivel de disipación de energía (DES/DMO/DMI)** del proyecto — esto debe ser un parámetro de entrada del script, no algo que se infiera solo.
4. La geometría 3D de Rebar (Fase 2) es notablemente más costosa de construir y depurar que los parámetros/planillas — confirmar que Fase 1 ya está validada en un proyecto real antes de invertir en Fase 2.

## 10. Hoja de ruta sugerida

1. ✅ Módulo 3 (motor NSR-10) con casos de prueba, sin Revit ni ETABS de por medio. Implementado en `DYNAMO_NSR10/motor_nsr10/` (49 pruebas, todas pasando).
2. ✅ Módulo 1 (extracción OAPI), implementado en `DYNAMO_NSR10/motor_etabs/` (16 pruebas adicionales sobre la capa de parseo/mapeo/extracción). **Pendiente de verificación contra un ETABS real** antes de producción — ver sección 11.
3. ✅ Módulo 2 (correlación), implementado en `DYNAMO_NSR10/motor_correlacion/` (17 pruebas adicionales). **Pendiente de probar en un proyecto piloto real** — ver sección 12.
4. ✅ Módulo 4 (escritura de parámetros/planillas) — cierre de Fase 1, implementado en `DYNAMO_NSR10/motor_escritura/` (21 pruebas adicionales). **Pendiente de verificación contra un Revit real** — ver sección 13.
5. ✅ Módulo 6 (QA), implementado en `DYNAMO_NSR10/motor_qa/` (16 pruebas adicionales). A diferencia de los Módulos 1/2/4, **no depende de ETABS ni Revit** — está probado de punta a punta, sin pendientes de verificación en campo.
6. ✅ Módulo 0 (creación de elementos en Revit desde ETABS), implementado en `DYNAMO_NSR10/motor_creacion/`. Cubre el flujo alternativo de la sección 3bis. **Pendiente de verificación contra un Revit real** antes de producción — ver sección 15.
7. ✅ Módulo 5 (geometría 3D de Rebar, Fase 2), implementado en `DYNAMO_NSR10/motor_rebar/`. La hoja de ruta original decía empezarlo solo tras validar Fase 1 en campo; se adelantó su implementación (con la misma separación geometría-pura/API-real que el resto de los módulos) a pedido del usuario, pero **sigue pendiente de verificación contra un Revit real** antes de producción, con más razón que los demás módulos — ver sección 16.

## 11. Módulo 1 — estado de la implementación y pendientes de verificación

Estructura en `DYNAMO_NSR10/motor_etabs/`:

- `modelo_datos.py` — esquema intermedio (`DatoViga`, `DatoColumna`, `DatoMuro`, `DatoLosa`).
- `tablas.py` — `filas_desde_tabla` (parser puro, probado) y `leer_tabla_cruda` (llamada real a `GetTableForDisplayArray`).
- `conexion.py` — conexión a una instancia de ETABS activa vía CSI OAPI (`Helper`/`GetObject`).
- `descubrimiento.py` — listar tablas disponibles y previsualizar columnas reales.
- `mapeo.py` — diccionarios `MAPEO_VIGA/COLUMNA/MURO/LOSA` **editables**, con nombres de columna de partida (no garantizados).
- `extraccion.py` — `extraer_vigas/columnas/muros/losas`: 100% probado con datos sintéticos, sin dependencia de ETABS.
- `pipeline.py` — `extraer_todo(sap_model, ...)`, orquestador de alto nivel.

**No se pudo probar contra un ETABS real en esta sesión** (no hay ETABS instalado en esta máquina). Antes de usar en un proyecto:

1. Confirmar el orden exacto de los parámetros de salida que devuelve `GetTableForDisplayArray` y `GetAvailableTables` vía pythonnet (marcado como "ORDEN A VERIFICAR" en `tablas.py` y `descubrimiento.py`) contra el archivo `ETABSv1.chm` de tu versión instalada.
2. Ejecutar `descubrimiento.listar_tablas_disponibles(sap_model, "Concrete")` (y `"Pier"`, `"Shell"`) para confirmar los nombres reales de tabla (`TABLA_VIGAS`, etc. en `pipeline.py` son un punto de partida, no un hecho confirmado).
3. Ejecutar `descubrimiento.previsualizar_columnas(sap_model, <table_key>)` y ajustar `mapeo.py` con los nombres de columna reales de tu versión de ETABS.
4. Confirmar las unidades en que ETABS reporta las áreas de acero (cm², mm², in²) y ajustar `factor_area_a_cm2` en consecuencia — no asumido por el código.
5. Confirmar el nombre del método para verificar que el diseño esté vigente (`conexion.verificar_diseno_actualizado`, marcado como no confirmado).

## 12. Módulo 2 — estado de la implementación y pendientes de verificación

Estructura en `DYNAMO_NSR10/motor_correlacion/`:

- `modelo.py` — `ElementoOrigen`, `ElementoDestino`, `ResultadoEmparejamiento`: estructuras genéricas, agnósticas de si vienen de ETABS/Revit reales o de datos de prueba.
- `calibracion.py` — ajuste de Procrustes en 2D (rotación + traslación, forma cerrada) a partir de puntos de referencia conocidos en ambos modelos; incluye `error_residual` para detectar puntos de referencia mal tomados. **100% probado** (incluye caso de traslación pura, rotación 90°, rotación 30° con verificación *round-trip*, y casos degenerados).
- `emparejamiento.py` — filtra por nivel+tipo, empareja dentro de una tolerancia (0.10 m por defecto), desempata por etiqueta (Mark↔Label) o por margen de distancia, y dejar en "ambiguo"/"sin_candidatos" todo lo que no se pueda resolver con confianza. **100% probado**, incluidos los 3 modos de desempate.
- `pipeline.py` — `correlacionar(...)`: calibra, transforma y empareja de punta a punta; probado con un caso sintético que incluye rotación+traslación reales y un elemento deliberadamente sin match.
- `revit_lookup.py` — capa delgada de API de Revit (`FilteredElementCollector`, `Location`, parámetro `Mark`, nombre de `Level`) para construir `ElementoDestino` reales. **No probado** (requiere Revit/Dynamo abiertos).
- `etabs_geometria.py` — capa delgada de CSI OAPI (`FrameObj.GetPoints`, `AreaObj.GetPoints`, `PointObj.GetCoordCartesian`) para construir `ElementoOrigen` reales a partir de los `Dato*` del Módulo 1. **No probado**, mismo "ORDEN A VERIFICAR" que en `motor_etabs/tablas.py`.

**Pendiente de verificar en un proyecto piloto real** antes de producción:

1. Elegir 2–3 puntos de referencia (intersecciones de ejes que existan en ambos modelos) y confirmar que `error_residual` da un valor pequeño (unos pocos cm) — si no, alguno de los puntos está mal tomado o hay un problema de escala/reflexión real entre los modelos.
2. Confirmar en el proyecto real si los muros estructurales tienen el parámetro `Structural`/`StructuralUsage` seteado de forma consistente (afecta el filtro de `revit_lookup.obtener_muros_revit`).
3. Revisar la tolerancia por defecto (0.10 m): puede necesitar ajuste según qué tan preciso es el modelado del proyecto (ejes coincidentes vs. centrado a ojo).
4. El centroide de losas y muros en `etabs_geometria.centroide_area` es un promedio de vértices, no el centroide geométrico exacto — válido para plantas regulares, revisar en plantas muy irregulares.
5. Correr `pipeline.correlacionar(...)` en un piso completo del proyecto piloto y revisar manualmente el `reporte_excepciones` antes de continuar al Módulo 4 (escritura de parámetros).

## 13. Módulo 4 — estado de la implementación y pendientes de verificación

Estructura en `DYNAMO_NSR10/motor_escritura/`:

- `modelo.py` — `ParametrosElemento` (element_id + diccionario de valores ya traducidos).
- `traduccion.py` — `parametros_viga/columna/muro/losa`, `formatear_barras`, `estado_diseno`, `ratio_cumplimiento`, `construir_paquete_escritura`. **100% probado** (21 casos), incluyendo un hallazgo corregido durante esta sesión: `disenar_columna` y `disenar_muro` agregaban una nota informativa permanente (distribución perimetral / elemento de borde) dentro de `advertencias`, lo que hacía que **todo** columna o muro quedara marcado "Revisar" sin importar si el diseño era correcto. Se separó en un campo `notas` (columnas) / se dejó solo en `nota_elemento_borde` (muros) que no afecta `Estado_Diseno` pero sigue apareciendo en `Observaciones`.
- `parametros_compartidos.py` — creación y enlace de los parámetros compartidos `NSR10_*` a las categorías estructurales. **No probado** (requiere Revit abierto); es la pieza más sensible a la versión de Revit (API de tipos `SpecTypeId` vs `ParameterType` según la versión).
- `escritura_revit.py` — escritura de valores dentro de una `Transaction`. **No probado**, mecánica estándar pero conviene usar `RevitServices.Transactions.TransactionManager` si corre dentro de un nodo de Dynamo.
- `planillas_revit.py` — crea una `ViewSchedule` por tipo de elemento con los campos `NSR10_*`, ordenada por `Estado_Diseno` descendente. **No probado.**
- `pipeline.py` — `escribir_resultados_en_revit(doc, resultados_emparejamiento, resultados_diseno_por_id)`: pega `construir_paquete_escritura` (probado) con `escribir_parametros` (no probado).

**Pendiente de verificar en un proyecto piloto real** antes de producción:

1. Confirmar la versión de Revit del proyecto y ajustar `parametros_compartidos.py` al sistema de tipos correspondiente (`SpecTypeId` en Revit 2022+, `ParameterType` en versiones anteriores).
2. Decidir si usar un archivo de parámetros compartidos nuevo y dedicado, o el que ya use el proyecto (para no duplicar definiciones).
3. Confirmar el constructor exacto de filtros de planilla si en el futuro se quiere filtrar en vez de solo ordenar por `Estado_Diseno` (dejado como orden descendente por ser menos sensible a la versión).
4. Si el pipeline corre dentro de un nodo Python de Dynamo, evaluar reemplazar las `Transaction` directas de `escritura_revit.py`/`parametros_compartidos.py` por `RevitServices.Transactions.TransactionManager`, que es el patrón estándar en Dynamo para no chocar con la transacción que el propio nodo ya administra.

## 14. Módulo 6 — estado de la implementación

Estructura en `DYNAMO_NSR10/motor_qa/`:

- `modelo.py` — `InformeQA`, `ResumenTipo`, `ElementoConDeficit`.
- `verificacion.py` — `generar_informe(...)`: combina el emparejamiento (Módulo 2) y el diseño NSR-10 (Módulo 3) en conteos por tipo (OK/Revisar/sin emparejar/ambiguos), y `verificar_deficit(...)`: un **chequeo cruzado independiente** que recorre los resultados crudos de `design_engine` (no los valores ya formateados de `traduccion.py`) para confirmar que el acero provisto sí cubre el requerido — en condiciones normales esta lista debe salir siempre vacía; que aparezca algo ahí es señal de un bug real en el Módulo 3, no una advertencia de diseño más.
- `exportacion.py` — exporta a texto plano (con espacio para firma del ingeniero revisor) y a CSV (abre directo en Excel, sin necesitar `openpyxl` ni Revit).
- `pipeline.py` — `ejecutar_qa(...)`: punto de entrada único.

**A diferencia de los Módulos 1, 2 y 4, el Módulo 6 completo está cubierto por pruebas unitarias** (16 casos, incluida una prueba que simula deliberadamente un bug del motor NSR-10 —sustituyendo `barras_top` por una combinación de acero insuficiente— para confirmar que `verificar_deficit` lo detecta). No depende de ETABS ni de Revit, por lo que no tiene pendientes de verificación en campo más allá de que el usuario decida si prefiere un `.xlsx` con formato en vez de `.csv` (mencionado como alternativa en `exportacion.py`).

## 15. Módulo 0 — estado de la implementación y pendientes de verificación

Estructura en `DYNAMO_NSR10/motor_creacion/`:

- `modelo.py` — `ResultadoCreacion` (id de origen ETABS, tipo, nivel, punto, `revit_element_id` opcional, `creado`, `aviso`) y `ResumenCreacion` (agregados por tipo + lista de avisos), agnósticos de si el `ElementId` vino de crear o de emparejar.
- `tipos_revit.py` — `nombre_tipo_rectangular/nombre_tipo_losa/nombre_tipo_muro`: convención de nombre de tipo Revit a partir de la sección de ETABS (p. ej. `"30x50cm"`). **100% probado**, es la única parte de este módulo que no depende de Revit ni ETABS.
- `geometria_etabs.py` — `poblar_geometria_vigas/columnas/muros/losas`: agrega puntos extremos completos (vigas/columnas) o contorno completo (muros/losas) a los `Dato*` del Módulo 1, usando las nuevas funciones `puntos_extremos_frame`/`poligono_area` de `motor_correlacion/etabs_geometria.py`. **No probado** (requiere ETABS abierto), mismo "ORDEN A VERIFICAR" que el resto de las llamadas OAPI del proyecto.
- `creacion_revit.py` — `crear_columna/crear_viga/crear_muro/crear_losa`: buscan o duplican el `FamilySymbol`/`WallType`/`FloorType` correspondiente y crean el elemento con `NewFamilyInstance`/`Wall.Create`/`Floor.Create`. **No probado** (requiere Revit abierto); es la pieza más sensible a la familia/plantilla real del proyecto — ver pendientes abajo.
- `pipeline.py` — `crear_elementos_desde_etabs(doc, vigas, columnas, muros, losas, mapa_niveles, **creadores)`: orquestador que acepta los creadores de `creacion_revit.py` como parámetros inyectables (con esos como valor por defecto), lo que permite probar la lógica de agregación/reporte con creadores falsos sin abrir Revit. `resultados_emparejamiento()`: convierte un `ResumenCreacion` en la misma forma de salida que el Módulo 2 (`ResultadoEmparejamiento`), para que el Módulo 4 (escritura de parámetros y refuerzo) reciba el vínculo ETABS↔Revit sin importar si vino de crear o de emparejar. **100% probado** con creadores falsos.

**Pendiente de verificar en un proyecto piloto real** antes de producción:

1. Confirmar el nombre real de los parámetros de dimensión de la familia base de columnas/vigas del proyecto (`b`/`h`, `Width`/`Depth`, u otro según la familia cargada) — `creacion_revit.py` los deja como constante configurable, no adivinados.
2. Confirmar que exista un `Level` de Revit por cada `Story` de ETABS con el nombre esperado (o construir la tabla de equivalencia); los `Story` sin `Level` quedan en la lista de excepciones, no se crean a ciegas.
3. Probar `Wall.Create`/`Floor.Create` contra un contorno real exportado de un `Shell`/`Pier` de ETABS — el primer intento solo cubre contornos rectos; confirmar qué tan frecuentes son los muros/losas curvos o con quiebres en los proyectos típicos antes de invertir en ese caso.
4. Decidir la familia base a duplicar para columnas/vigas (una por proyecto, o una plantilla estándar de la oficina) y confirmar que tenga los parámetros de tipo necesarios antes de la duplicación.
5. Confirmar las unidades internas de Revit (pies) al transformar los puntos de ETABS (metros) — la conversión debe hacerse en la capa de creación, no asumida implícitamente.

## 16. Módulo 5 — estado de la implementación y pendientes de verificación

Estructura en `DYNAMO_NSR10/motor_rebar/`:

- `modelo.py` — `SolicitudRebar` (host, id de origen, tipo de elemento, rol, designación de barra, curvas guía, si es cerrada) y `ResultadoRebar`/`ResumenRebar` (misma forma que `ResultadoCreacion`/`ResumenCreacion` del Módulo 0).
- `geometria_rebar.py` — ejes locales de un Frame, distribución de barras longitudinales (capas en vigas, perímetro con reparto proporcional por lado en columnas), estaciones de estribos/zunchos con zona de confinamiento, y mallas verticales/horizontales (muros) y top/bottom (losas). **100% probado** (27 casos) — es la parte más extensa y también la más comprobable sin Revit ni ETABS, a diferencia del resto del proyecto donde la geometría real siempre dependía de una API externa.
- `tipos_barra_revit.py` — `nombre_tipo_barra`: convención de nombre de `RebarBarType` (p. ej. `"#6"` → `"PDR60 #6"`). **100% probado.**
- `construccion.py` — `construir_solicitudes_viga/columna/muro/losa`: combina `ResultadoViga/Columna/Muro/Losa` (Módulo 3) con la geometría completa de los `Dato*` (Módulo 1 + `motor_creacion/geometria_etabs.py`) en `SolicitudRebar`. **100% probado** (9 casos), incluidas las simplificaciones documentadas en la sección 6 (espaciamiento de confinamiento de columna usado en todo el largo, espaciamiento de muro/losa derivado de `numero_barras` para ser consistente con `As_Provisto`).
- `creacion_revit.py` — `obtener_tipo_barra` (busca, no crea, un `RebarBarType` existente) y `crear_desde_solicitud` (`Rebar.CreateFromCurves` por curva, resolviendo el host vía `doc.GetElement(ElementId(...))`, igual que `motor_escritura/escritura_revit.py`). **No probado** (requiere Revit abierto); es la pieza más sensible a la versión de Revit y a la plantilla del proyecto — ver pendientes abajo.
- `pipeline.py` — `construir_todas_las_solicitudes(vigas, columnas, muros, losas, resultados_diseno_por_id, hosts_por_id)`: combina el diseño NSR-10 con el vínculo ETABS→Revit que produce el Módulo 0 o el Módulo 2, sin que le importe cuál de los dos lo generó (probado con la salida real de `motor_creacion.pipeline.resultados_emparejamiento`, ver `tests/test_integracion_creacion_rebar.py`). `crear_refuerzo_en_revit(doc, solicitudes, creador=None)`: acepta un creador inyectable, igual que `motor_creacion/pipeline.py`. **100% probado** con creadores falsos.

**Pendiente de verificar en un proyecto piloto real** antes de producción (con más razón que el resto de los módulos, por ser la pieza más nueva y la más costosa de depurar, tal como advertía este plan antes de implementarla):

1. Confirmar la firma exacta de `Rebar.CreateFromCurves` en la versión de Revit del proyecto (el orden y tipo de los parámetros de estilo/hook/host varía entre versiones de la API de Revit Structure).
2. Confirmar que la plantilla estructural del proyecto trae los `RebarBarType` con la convención de nombre de `tipos_barra_revit.nombre_tipo_barra` (`"PDR60 #6"`, etc.) — si no, ajustar la convención o crear los tipos faltantes antes de correr el Módulo 5.
3. Confirmar el vector `normal` que espera `Rebar.CreateFromCurves` para el plano de cada tipo de curva (recta vs. cerrada) contra un host real — el valor usado en `_normal_para` es un punto de partida razonable, no una garantía para toda geometría.
4. Validar contra un caso real que la distribución de barras perimetrales de columna (`offsets_perimetro_columna`) coincide con el criterio de detallado que usa la oficina (hoy: esquinas fijas + reparto proporcional por lado).
5. Revisar si el espaciamiento de estribos de columna "en todo el largo" (simplificación de la sección 6, punto 3) genera una cantidad de acero transversal aceptable para el proyecto, o si conviene primero agregar una regla explícita de espaciamiento central en `motor_nsr10.columns` antes de usar el Módulo 5 en producción.
6. Los casos ya marcados como fuera de alcance en la sección 6 (empalmes, ganchos de 135°, transición de confinamiento, aberturas) siguen requiriendo detallado manual — el Módulo 5 no los genera ni los señala automáticamente más allá de lo que ya reporta `motor_qa`.

Con esto, los 6 módulos del plan original más los Módulos 0 y 5 están implementados y probados (177 pruebas en total, `py -3 -m unittest discover -s tests` desde `DYNAMO_NSR10/`). Quedan pendientes: validar en un proyecto piloto real los puntos marcados "ORDEN A VERIFICAR" / "no probado" de los Módulos 0, 1, 2, 4 y 5 — con el Módulo 5 como el de mayor cuidado antes de usarlo en producción, dado que crea geometría de acero directamente en el modelo.
