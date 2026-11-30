# Simulación Multiagente y Visualización 3D de Tráfico Urbano

Documentación técnica, propuesta formal de solución y análisis del sistema multiagente y control gráfico desarrollado para la simulación de tráfico vehicular en una ciudad cuadriculada con intersecciones semaforizadas adaptativas.

---

## Tabla de Contenidos

1. [Propuesta Formal de Solución del Reto](#1-propuesta-formal-de-solución-del-reto)
   - [1.1 Descripción del reto y de la ciudad](#11-descripción-del-reto-y-de-la-ciudad)
   - [1.2 Identificación de los agentes involucrados](#12-identificación-de-los-agentes-involucrados)
   - [1.3 Mecanismos y estrategias de comunicación y colaboración](#13-mecanismos-y-estrategias-de-comunicación-y-colaboración)
   - [1.4 Políticas de control de tráfico y gestión de prioridades](#14-políticas-de-control-de-tráfico-y-gestión-de-prioridades)
2. [Análisis de la Solución Desarrollada](#2-análisis-de-la-solución-desarrollada)
   - [2.1 ¿Por qué seleccionaron el modelo multiagentes utilizado?](#21-por-qué-seleccionaron-el-modelo-multiagentes-utilizado)
   - [2.2 ¿Cuáles fueron las variables que se tomaron al momento de tomar la decisión?](#22-cuáles-fueron-las-variables-que-se-tomaron-al-momento-de-tomar-la-decisión)
   - [2.3 ¿Cuál es la interacción de esas variables con respecto al resultado de la simulación?](#23-cuál-es-la-interacción-de-esas-variables-con-respecto-al-resultado-de-la-simulación)
   - [2.4 ¿Por qué seleccionaron el diseño gráfico presentado?](#24-por-qué-seleccionaron-el-diseño-gráfico-presentado)
   - [2.5 ¿Cuáles son las ventajas que encuentras en la solución final presentada?](#25-cuáles-son-las-ventajas-que-encuentras-en-la-solución-final-presentada)
   - [2.6 ¿Cuáles son las desventajas que existen en la solución presentada?](#26-cuáles-son-las-desventajas-que-existen-en-la-solución-presentada)
   - [2.7 ¿Qué modificaciones podrían hacer para reducir o eliminar las desventajas mencionadas?](#27-qué-modificaciones-podrían-hacer-para-reducir-o-eliminar-las-desventajas-mencionadas)
3. [Análisis del Control Gráfico Desarrollado](#3-análisis-del-control-gráfico-desarrollado)
   - [3.1 ¿Cómo se controla cada uno de los movimientos de los carritos a nivel de simulación?](#31-cómo-se-controla-cada-uno-de-los-movimientos-de-los-carritos-a-nivel-de-simulación)
   - [3.2 ¿Qué se tiene que hacer para que el control lógico de los agentes esté sincronizado con las acciones visuales de su par gráfico?](#32-qué-se-tiene-que-hacer-para-que-el-control-lógico-de-los-agentes-esté-sincronizado-con-las-acciones-visuales-de-su-par-gráfico)
   - [3.3 ¿Qué retos existen para el control gráfico de los carritos dentro de la ciudad?](#33-qué-retos-existen-para-el-control-gráfico-de-los-carritos-dentro-de-la-ciudad)
   - [3.4 Visualmente hablando, ¿bajo qué condiciones se observa que el tránsito en la ciudad es fluido o cuándo empiezan a haber problemas de congestionamiento?](#34-visualmente-hablando-bajo-qué-condiciones-se-observa-que-el-tránsito-en-la-ciudad-es-fluido-o-cuándo-empiezan-a-haber-problemas-de-congestionamiento)
   - [3.5 ¿Cómo sirve una simulación visual para entender el tránsito vehicular de una ciudad?](#35-cómo-sirve-una-simulación-visual-para-entender-el-tránsito-vehicular-de-una-ciudad)
4. [Estructura del Proyecto y Ejecución](#4-estructura-del-proyecto-y-ejecución)

---

## 1. Propuesta Formal de Solución del Reto

### 1.1 Descripción del reto y de la ciudad

El reto consiste en diseñar e implementar un sistema multiagente acoplado a una visualización 3D en tiempo real capaz de coordinar la circulación de múltiples vehículos autónomos dentro de una ciudad con intersecciones semaforizadas, evitando colisiones, bloqueos en los cruces (*gridlock*) y tiempos de espera excesivos, respetando en todo momento la geometría urbana y los sentidos viales.

#### Topología y dimensiones de la ciudad
De acuerdo con `Configuracion.py`, `Ciudad.py` y `Agentes.py`, la ciudad presenta las siguientes características y restricciones:

- **Dimensiones del mapa:** Plano `XZ` de `420 × 420` unidades (`MAPA_X = 420`, `MAPA_Z = 420`), con centro geométrico en `(210.0, 210.0)`.
- **Red vial (retícula 4×4):**
  - **4 calles verticales** ubicadas en `CALLES_VERTICALES = [20, 145, 270, 380]` (centros en `X = [30.0, 155.0, 280.0, 390.0]`).
  - **4 calles horizontales** ubicadas en `CALLES_HORIZONTALES = [20, 145, 270, 380]` (centros en `Z = [30.0, 155.0, 280.0, 390.0]`).
  - **Ancho de calle:** `ANCHO_CALLE = 20` unidades por vialidad, operando como vialidades de un solo carril y un único sentido.
- **Intersecciones:** Se generan `4 × 4 = 16` intersecciones en todas las combinaciones `(cx, cz)` de los centros de calle, cubriendo cada una un área crítica de `20 × 20` unidades (`±10` unidades respecto a su centro).
- **Sentidos de circulación alternados** (`CarroAgente.sentido_permitido` en `Agentes.py` y `Ciudad.dibujar_flechas` en `Ciudad.py`):
  - **Calles verticales** (índices `0, 1, 2, 3`): índices pares (`X = 30.0`, `X = 280.0`) circulan en `+Z`; índices impares (`X = 155.0`, `X = 390.0`) circulan en `-Z`.
  - **Calles horizontales** (índices `0, 1, 2, 3`): índices pares (`Z = 30.0`, `Z = 280.0`) circulan en `-X`; índices impares (`Z = 155.0`, `Z = 390.0`) circulan en `+X`.
- **Manzanas y edificaciones:** Entre las vialidades se conforman **9 manzanas urbanas interiores** (de `105×105`, `105×90`, `90×105` y `90×90` unidades, filtradas por la condición `>= 35 × 35` en `Ciudad.dibujar_ciudad`), cada una equipada con terreno verde y **4 casas 3D (`casa.obj`) en arreglo 2×2** (`dibujar_manzana_2x2`). Los bordes exteriores (`20` unidades) quedan libres como perímetro del mapa.
- **Flota inicial (`CONFIGURACIONES_CARROS`):** **12 vehículos** diferenciados por color:
  - 6 carros sobre `X = 30.0` orientados hacia `+Z` (`270.0°`) en `Z = 60, 100, 140, 180, 220, 260`.
  - 6 carros sobre `X = 155.0` orientados hacia `-Z` (`90.0°`) en `Z = 300, 260, 220, 180, 140, 100`.
- **Restricciones operativas:**
  1. Ningún vehículo puede salir de los límites `[0, 420] × [0, 420]`.
  2. Ningún vehículo puede circular ni girar hacia una dirección contraria al sentido de la calle destino ni hacia un tramo inexistente fuera de la retícula (`obtener_movimientos_validos`).
  3. Solo un vehículo autorizado a la vez puede ocupar la zona crítica (`±10` unidades) de una intersección (`reservas_interseccion`).

---

### 1.2 Identificación de los agentes involucrados

El sistema está modelado sobre el framework **AgentPy** (`Agentes.py`), integrado por dos tipos principales de agentes autónomos coordinados dentro del entorno de simulación `ModeloTrafico(ap.Model)`.

| Agente | Clase | Cantidad | Tipo de Agente | Rol Principal |
| :--- | :--- | :---: | :--- | :--- |
| **Agente Vehicular** | `CarroAgente(ap.Agent)` | 12 | **Híbrido (reactivo + deliberativo local con protocolo de reserva)** | Percibir el entorno inmediato, elegir maniobras válidas en cruces, solicitar paso, regular su velocidad y ejecutar su cinemática rectilínea o de giro. |
| **Agente de Intersección** | `InterseccionAgente(ap.Agent)` | 16 | **Coordinador basado en utilidad y gestor de recurso compartido** | Medir demanda vehicular por flujo, calcular prioridades, conmutar fases semafóricas adaptativas y conceder/liberar acceso exclusivo a su cruce. |

#### Autonomía de cada agente
- **`CarroAgente`:**
  - *Autonomía perceptual:* Detecta de forma autónoma qué intersección tiene delante (`detectar_interseccion`), la distancia al vehículo precedente en su mismo eje (`<= 2.5` unidades de tolerancia lateral), si hay vehículos ocupando el cruce y si la calle de salida tras su maniobra elegida está libre (`salida_libre` en `percibir`).
  - *Autonomía decisional:* Al aproximarse a un cruce (`distancia_interseccion <= 25.0`), filtra los movimientos físicamente y normativamente válidos (`RECTO`, `DERECHA`, `IZQUIERDA`) mediante `obtener_movimientos_validos` y escoge aleatoriamente su trayectoria. Decide acelerar, desacelerar, detenerse, esperar permiso o iniciar un giro cinemático (`decidir`).
- **`InterseccionAgente`:**
  - *Autonomía de control:* Opera sin un controlador central de tráfico que dicte ciclos globales. Calcula de manera local la longitud de cola y espera acumulada de sus flujos `VERTICAL` y `HORIZONTAL` (`actualizar_demanda`), evalúa cuándo conmutar de `VERDE` a `AMARILLO` y `ROJO` (`actualizar_semaforos`), y decide a qué vehículo otorgar el recurso compartido de cruce (`procesar_buzon`, `actualizar_reservas`).

#### Arquitectura de coordinación y relaciones
La arquitectura es **híbrida: descentralizada por intersección y jerárquica localmente en cada cruce**, apoyada por un ciclo síncrono discreto (`ModeloTrafico.step()`) y un registro compartido de exclusión mutua (`reservas_interseccion`).

- **Relación `CarroAgente` ↔ `InterseccionAgente` (Negociación explícita):** Un vehículo no puede entrar al cruce únicamente viendo el semáforo en verde; debe **negociar el acceso exclusivo** con el agente de intersección correspondiente.
- **Relación `CarroAgente` ↔ `CarroAgente` (Coordinación implícita / estigmergia espacial y análisis de coaliciones):** No hay intercambio directo de mensajes entre vehículos. Los carros se coordinan observando las posiciones espaciales de los demás (seguimiento vehicular y verificación de `salida_libre`), mientras que el agente de intersección detecta colas encadenadas propagando la dependencia `vehiculo_delante`.
  - *¿Existen coaliciones entre agentes?*
    - **Formalmente (Teoría de Juegos / SMA): NO.** No hay comunicación horizontal V2V (*Vehicle-to-Vehicle*), acuerdos vinculantes, reparto de utilidad ni contratos explícitos entre vehículos. Los carros no deciden voluntariamente formar un grupo ni subordinan su autonomía individual.
    - **Informalmente (De facto / A nivel sistema): SÍ.** Existe una **"coalición implícita o temporal inducida por la infraestructura"**. Al hacer fila en el mismo carril, los vehículos suman conjuntamente su número y sus tiempos de espera dentro de la función de prioridad de la intersección ($2.0 \cdot N + 0.5 \cdot \sum t_{\text{espera}} + 1.0 \cdot \max t_{\text{espera}}$). De este modo, ejercen "presión de bloque" para arrebatarle el semáforo en verde al flujo transversal, beneficiándose mutuamente aunque cada agente opere de manera individualista.
- **Relación `InterseccionAgente` ↔ `InterseccionAgente`:** Es indirecta y emergente a través del flujo de vehículos que salen de una intersección y entran en la fila o bloquean la salida de otra.

---

### 1.3 Mecanismos y estrategias de comunicación y colaboración

#### 1. Comunicación explícita por buzones y performativas (FIPA-ACL simplificado)
Tanto `CarroAgente` como `InterseccionAgente` implementan los métodos `enviar_mensaje(receptor, performativa, contenido)` y `procesar_buzon()`, intercambiando diccionarios con estructura `{"remitente", "performativa", "contenido"}`:

1. **`REQUEST` (`CarroAgente` → `InterseccionAgente`):**
   - En `solicitar_paso()`, cuando el vehículo está a `distancia_interseccion <= 25.0`, ya eligió movimiento (`RECTO`, `DERECHA`, `IZQUIERDA`) y no tiene permiso ni solicitud pendiente (`reserva["solicitada"]`), envía un `REQUEST` con `{"direccion", "movimiento", "flujo"}`.
2. **`AGREE` (`InterseccionAgente` → `CarroAgente`):**
   - En `procesar_buzon()`, la intersección filtra solicitudes válidas (fase `"VERDE"`, flujo igual a `flujo_actual`, cruce sin propietario actual, `salida_libre == True` y distancia al auto delantero `> 30.0`), selecciona al vehículo más cercano al cruce (`min(..., distancia_interseccion)`), registra al carro en `reservas_interseccion[(ix, iz)]` y le envía `AGREE` con `{"interseccion": (ix, iz)}`.
   - El vehículo procesa el `AGREE` activando `reserva["permiso"] = True`, lo que habilita su entrada al cruce.
3. **Liberación del recurso (`InterseccionAgente.actualizar_reservas`):**
   - Cuando el propietario entra en la zona `abs(x - ix) <= 10` y `abs(z - iz) <= 10`, se marca `reserva["entro"] = True`. Al abandonar dicha zona, la intersección elimina la entrada de `reservas_interseccion` y limpia el estado de reserva del vehículo.

```mermaid
sequenceDiagram
    participant C as CarroAgente
    participant I as InterseccionAgente
    participant R as reservas_interseccion

    Note over C: Aproximación <= 25 u<br/>Elige movimiento y valida salida_libre
    C->>I: REQUEST {direccion, movimiento, flujo}
    Note over I: Verifica fase == VERDE,<br/>flujo == flujo_actual, cruce libre,<br/>salida_libre == True y distancia_delante > 30
    I->>R: Registra propietario = C
    I-->>C: AGREE {interseccion: (ix, iz)}
    Note over C: reserva["permiso"] = True<br/>Cruza o ejecuta giro 90°
    Note over I: Detecta entrada (±10 u) -> entro = True<br/>Al salir (±10 u) libera reserva
    I->>R: Elimina reserva de (ix, iz)
```

#### 2. Colaboración por percepción compartida y propagación de colas
- **Detección encadenada de demanda (`InterseccionAgente.actualizar_demanda`):** La intersección no se limita a contar carros a `<= 45` unidades; mediante un ciclo iterativo, incorpora a todos los vehículos más atrás cuyo `vehiculo_delante` ya pertenezca a la fila y cuyo estado sea `"DETENIDO"` o `"ESPERANDO"`. Esto permite estimar con precisión la congestión real de una cuadra.
- **Protección contra bloqueo de intersección (`salida_libre`):** Antes de conceder `AGREE`, la intersección verifica la percepción del vehículo sobre el tramo de salida (`0 <= distancia <= 12` unidades tras el cruce en `direccion_salida`), evitando que un carro entre al cruce si no tiene espacio para salir.

#### 3. Sincronización por fases dentro de `ModeloTrafico.step()`
Cada paso lógico (`dt_simulacion = 1/30 s`) ejecuta 10 subfases estrictamente ordenadas:
1. Detectar intersección cercana (`carro.detectar_interseccion()`).
2. Percibir vehículos delanteros, dentro del cruce y salida libre (`carro.percibir()`).
3. Calcular demanda en filas (`interseccion.actualizar_demanda()`) y acumular `tiempo_espera` individual/global.
4. Evaluar prioridades y actualizar estado de semáforos (`interseccion.actualizar_semaforos()`).
5. Decidir movimiento y velocidad (`carro.decidir()`).
6. Enviar mensajes `REQUEST` (`carro.solicitar_paso()`).
7. Arbitrar solicitudes en intersecciones y enviar `AGREE` (`interseccion.procesar_buzon()`).
8. Procesar permisos `AGREE` en vehículos (`carro.procesar_buzon()`).
9. Ejecutar movimiento físico (`carro.step()`).
10. Liberar reservas de vehículos que ya salieron del cruce (`interseccion.actualizar_reservas()`).

---

### 1.4 Políticas de control de tráfico y gestión de prioridades

#### Políticas vehiculares (seguridad y flujo)
1. **Respeto estricto a sentidos únicos y fronteras:** Solo se permiten giros o cruces cuyo sentido de salida coincida con la orientación de la calle destino y que no conduzcan fuera de la retícula (`obtener_movimientos_validos`).
2. **Control longitudinal de distancia (*Car-Following*):**
   - `distancia_delante <= 30.0` (`distancia_segura`): detención total (`velocidad = 0.0`, estado `"DETENIDO"`).
   - `30.0 < distancia_delante < 45.0` (`distancia_sensor`): reducción lineal proporcional:
     $$v = v_{\max} \cdot \frac{d_{\text{delante}} - d_{\text{segura}}}{d_{\text{sensor}} - d_{\text{segura}}}$$
   - `distancia_delante >= 45.0`: velocidad crucero (`velocidad_maxima = 0.8`, estado `"AVANZANDO"`).
3. **Doble validación para entrar al cruce:** A `distancia_interseccion <= 25.0` (`distancia_parada`), el carro solo puede cruzar si:
   - El semáforo de su flujo está en `"VERDE"` (se detiene ante `"ROJO"` y `"AMARILLO"` antes de entrar).
   - Posee la reserva exclusiva vigente (`reservas_interseccion[(ix, iz)] is self` y `reserva["permiso"] == True`).
4. **Regla anti-gridlock:** No se autoriza entrada al cruce si `salida_libre == False` o si el vehículo delante está a `<= 30.0` unidades.

#### Políticas semafóricas adaptativas (`InterseccionAgente`)
Cada intersección opera como una máquina de estados de 3 fases (`ROJO`, `VERDE`, `AMARILLO`) con los parámetros `verde_minimo = 2.0 s`, `verde_maximo = 8.0 s` y `duracion_amarillo = 1.0 s`:

```mermaid
stateDiagram-v2
    [*] --> ROJO
    ROJO --> VERDE : Hay demanda -> seleccionar_flujo()
    VERDE --> VERDE : Existe propietario en reserva\no no cumple condición de cambio
    VERDE --> ROJO : tiempo_verde >= 2.0s y ambos flujos vacíos
    VERDE --> AMARILLO : tiempo_verde >= 2.0s y demanda_opuesta > 0\ny (flujo_vacio o prioridad_opuesta > 1.25*actual o tiempo_verde >= 8.0s)
    AMARILLO --> ROJO : tiempo_fase >= 1.0s (limpia flujo_actual)
```

- **Protección de cruce en curso:** Mientras exista un `propietario` en `reservas_interseccion`, el semáforo fuerza el estado `"VERDE"` en el flujo del propietario para garantizar que ningún vehículo quede atrapado en el cruce.
- **Apagado por inactividad:** Si `tiempo_verde >= 2.0 s` y ambos flujos tienen `0` vehículos en espera, el semáforo vuelve a `"ROJO"` hasta nueva demanda.
- **Condiciones de cambio (`VERDE` → `AMARILLO`):** Se requieren `tiempo_verde >= 2.0 s` y `demanda_opuesta > 0`, disparándose si:
  - El flujo actual se vació (`demanda_actual == 0`), **o**
  - El flujo opuesto supera al actual con un margen de histéresis del **25%** (`prioridad_opuesta > prioridad_actual * 1.25`), **o**
  - Se alcanzó el tope anti-inanición (`tiempo_verde >= 8.0 s`).

#### Gestión de prioridades
1. **Prioridad entre flujos (`calcular_prioridad`):**
   $$\text{Prioridad} = 2.0 \cdot N_{\text{vehículos}} + 0.5 \cdot \sum_{i=1}^{N} t_{\text{espera},i} + 1.0 \cdot \max_{i}(t_{\text{espera},i})$$
   Esta ponderación combina **volumen de cola** ($2.0 \cdot N$), **espera acumulada** ($0.5 \cdot \sum t$) y **justicia individual** ($1.0 \cdot t_{\max}$) para evitar que un solo carro olvidado espere indefinidamente.
2. **Desempate equitativo (`seleccionar_flujo`):** Ante igualdad de prioridad entre ambos flujos, se alterna respecto a `ultimo_flujo_atendido`.
3. **Prioridad dentro del mismo flujo (`procesar_buzon`):** Entre solicitudes válidas del flujo en verde, el acceso exclusivo al cruce se otorga al vehículo con menor `distancia_interseccion`.

---

## 2. Análisis de la Solución Desarrollada

### 2.1 ¿Por qué seleccionaron el modelo multiagentes utilizado?

Se eligió un **modelo multiagente heterogéneo en AgentPy** (`CarroAgente` + `InterseccionAgente` dentro de `ModeloTrafico`) con **coordinación descentralizada por intersección y protocolo explícito de reserva (`REQUEST`/`AGREE`)** por cuatro razones principales:

1. **Correspondencia natural con el dominio:** El tráfico urbano está compuesto por entidades con objetivos propios (vehículos que desean avanzar y girar sin chocar) y recursos compartidos en contienda (intersecciones). Separar `CarroAgente` de `InterseccionAgente` evita acoplar la lógica semafórica dentro de los vehículos o centralizar decisiones microscópicas en un único "dios" planificador.
2. **Determinismo y separación lógica-visual:** AgentPy permite encapsular toda la simulación en un paso discreto fijo (`dt_simulacion = 1/30 s`) independiente de la capa gráfica OpenGL, posibilitando incluso ejecutar la simulación sin interfaz (`python Agentes.py`, que corre 300 pasos) y registrar métricas limpias.
3. **Seguridad garantizada mediante reservas:** Un modelo puramente basado en semáforos reactivos puede sufrir choques dentro del cruce durante transiciones o bloqueos si dos vehículos entran al mismo tiempo. Combinar el control adaptativo del semáforo con un mecanismo de reserva exclusiva (`reservas_interseccion`) asegura invariantes de seguridad en el cruce.
4. **Adaptabilidad frente a semáforos de tiempo fijo:** La evaluación continua de colas y tiempos de espera permite que los cruces respondan a la carga real de tráfico en lugar de desperdiciar verde en calles vacías.

---

### 2.2 ¿Cuáles fueron las variables que se tomaron al momento de tomar la decisión?

Se consideraron variables en tres niveles del sistema:

- **Variables del agente vehicular (`CarroAgente`):**
  - Cinemáticas y geométricas: `velocidad_maxima = 0.8` unidades/paso (`24.0 u/s`), `longitud_entre_ejes = 3.0`, `radio_giro = 10.0`, `angulo`, `angulo_direccion`, `direccion`.
  - Sensoriales y de seguridad: `distancia_sensor = 45.0`, `distancia_segura = 30.0`, `distancia_parada = 25.0`, tolerancia de alineación lateral (`<= 2.5`), ventana de verificación de salida (`0 <= distancia <= 12`).
  - Estado de negociación y desempeño: `reserva` (`interseccion`, `entro`, `direccion`, `permiso`, `solicitada`), `tiempo_espera`, `tiempo_espera_maximo`.
- **Variables del agente intersección (`InterseccionAgente`):**
  - Temporización semafórica: `verde_minimo = 2.0 s`, `verde_maximo = 8.0 s`, `duracion_amarillo = 1.0 s`, `tiempo_verde`, `tiempo_fase`.
  - Demanda y prioridad: radio de detección inicial de cola (`<= 45.0` unidades + propagación en cadena), pesos de prioridad (`2.0` cantidad, `0.5` espera total, `1.0` espera máxima), umbral de histéresis (`1.25`), `ultimo_flujo_atendido`.
- **Variables globales del entorno (`Configuracion.py`, `ModeloTrafico`):**
  - Geometría vial: `MAPA_X = 420`, `MAPA_Z = 420`, `ANCHO_CALLE = 20`, ubicación de calles `[20, 145, 270, 380]`, zona de intersección `±10` unidades.
  - Temporalidad y flota: `INTERVALO_SIMULACION = 1/30 s`, `FPS = 60`, `CONFIGURACIONES_CARROS` (12 vehículos iniciales).
  - Métricas de evaluación: `tiempo_simulacion`, `maximo_tiempo_espera`, `carro_mayor_espera`.

---

### 2.3 ¿Cuál es la interacción de esas variables con respecto al resultado de la simulación?

Las variables interactúan directamente generando equilibrios observables en el comportamiento emergente:

- **Capacidad de cuadra vs. distancias de seguridad (`distancia_segura = 30.0`, `distancia_sensor = 45.0`):**
  Entre centros de calles consecutivas existen tramos de `125` unidades (`30→155`, `155→280`) y `110` unidades (`280→390`), con `20` unidades ocupadas por los propios cruces (dejando `105` y `90` unidades libres por cuadra). Con `distancia_segura = 30.0`, en una cuadra caben a lo sumo 3 vehículos detenidos en fila antes de saturar el tramo. Por ello, los 6 vehículos iniciales en `X = 30.0` y `X = 155.0` espaciados cada `40.0` unidades arrancan dentro de la zona de frenado suave (`30 < 40 < 45`) y se redistribuyen progresivamente hacia otras calles al girar.
- **Ventana de parada (`distancia_parada = 25.0`) vs. tiempo de cruce (`velocidad_maxima = 0.8`, `verde_minimo = 2.0 s`):**
  A `24.0 u/s`, cruzar una intersección de `20` unidades en línea recta toma `~0.83 s` y completar un giro de 90° de radio `10.0` ($\frac{\pi \cdot 10}{2} \approx 15.71$ unidades) toma `~0.65 s`. Como `verde_minimo = 2.0 s` es mayor que el tiempo de cruce, un vehículo autorizado alcanza a despejar la intersección antes de que el semáforo considere cambiar de fase.
- **Histéresis (`1.25`) + `verde_maximo (8.0 s)` + pesos `(2.0, 0.5, 1.0)`:**
  La histéresis del 25% impide conmutaciones erráticas (*ping-pong*) cuando ambos flujos tienen demanda similar; a su vez, conforme pasan los segundos, los términos `0.5 * espera_total` y `1.0 * espera_maxima` crecen linealmente hasta superar el umbral del `1.25`, y en última instancia `verde_maximo = 8.0 s` garantiza la rotación forzosa para acotar `maximo_tiempo_espera`.
- **Relación `salida_libre` (`12` unidades) con `reservas_interseccion`:**
  Si la cuadra siguiente tiene un carro detenido cerca de la salida del cruce, `salida_libre` se vuelve `False` y el `InterseccionAgente` bloquea nuevas autorizaciones `AGREE`. Esto sacrifica flujo inmediato en ese acceso pero previene que un vehículo quede detenido dentro de los `±10` unidades del cruce bloqueando al flujo perpendicular en la siguiente fase.

---

### 2.4 ¿Por qué seleccionaron el diseño gráfico presentado?

Se seleccionó un entorno **3D en Python con Pygame + PyOpenGL + cargador Wavefront OBJ/MTL** (`objloader.py`, `Carro.py`, `Ciudad.py`, `Skybox.py`, `Camara.py`) por las siguientes razones:

- **Integración nativa con AgentPy:** Al estar tanto la lógica como el motor de renderizado en Python, el acoplamiento ocurre en memoria directa en el mismo proceso sin necesidad de sockets, serialización JSON o motores externos (Unity/Unreal).
- **Claridad visual para depurar el sistema multiagente:**
  - Los **colores diferenciados** en `CONFIGURACIONES_CARROS` (rojo, azul, verde, amarillo, morado, cian) permiten rastrear visualmente trayectorias, esperas y giros individuales de cada agente.
  - Los **semáforos 3D elevados** (`dibujar_semaforo`) muestran simultáneamente la caja con luces roja, amarilla y verde encendidas según el estado lógico real del `InterseccionAgente`.
  - Las **flechas en el pavimento** (`dibujar_flechas`) y líneas discontinuas comunican de inmediato los sentidos únicos alternados.
  - Las **manzanas con casas 2×2 (`casa.obj`) y el `Skybox` (`alps.png`)** brindan referencia espacial y profundidad para evaluar distancias y velocidades.
- **Inspección interactiva:** La cámara orbital libre (`Camara.py`) permite observar tanto una vista panorámica completa de las 16 intersecciones (`radio = 410.0`, `altura = 350.0`) como acercamientos a cruces específicos mediante zoom (`fov` de `10°` a `90°`) y traslación (`WASD`).

---

### 2.5 ¿Cuáles son las ventajas que encuentras en la solución final presentada?

1. **Arquitectura modular y desacoplada:** La separación entre `Configuracion.py`, `Agentes.py`, `Carro.py`, `Ciudad.py`, `Camara.py`, `Skybox.py`, `objloader.py` y `main.py` facilita modificar parámetros viales o lógica de agentes sin reescribir el renderizador.
2. **Seguridad y ausencia de colisiones en cruces:** La combinación de exclusión mutua (`reservas_interseccion`), `distancia_segura`, verificación de `salida_libre`, transición amarilla de `1.0 s` y retención del verde mientras haya propietario evita colisiones frontales, laterales y *deadlocks* dentro de intersecciones.
3. **Semáforos verdaderamente adaptativos:** Consideran tamaño real de cola (incluyendo propagación de vehículos detenidos detrás), espera acumulada, espera máxima, histéresis del 25% y cota máxima de `8.0 s`.
4. **Cinemática realista en giros:** El modelo de bicicleta con integración exacta del arco circular produce trayectorias suaves y sincronizadas con el ángulo de dirección de las llantas delanteras y el giro de rodamiento de las 4 ruedas.
5. **Determinismo temporal:** El acumulador de paso fijo (`1/30 s`) independiza el resultado de la simulación respecto a variaciones del framerate de visualización (`60 FPS`).

---

### 2.6 ¿Cuáles son las desventajas que existen en la solución presentada?

1. **Exclusión total a un solo vehículo por intersección:** `reservas_interseccion` guarda un único propietario por cruce `(ix, iz)`. En consecuencia, incluso si dos vehículos van en fila en el mismo sentido y en verde, el segundo debe esperar a que el primero salga completamente de la caja `±10` unidades antes de recibir su `AGREE`, limitando la capacidad de descarga por ciclo verde.
2. **Inconsistencia visual en la orientación de semáforos verticales (`Ciudad.py`):** En `Ciudad.dibujar_semaforos()` (línea 208), la expresión `direccion_vertical = "-Z" if indice_x % 2 == 0 else "+Z"` está invertida respecto al sentido real de circulación de las calles verticales (`"+Z" if i % 2 == 0 else "-Z"` en `dibujar_flechas()` y `sentido_permitido()`). Lógicamente los carros leen `interseccion.estado_vertical` sin error, pero visualmente los postes de semáforos verticales miran hacia el lado opuesto al flujo que llega.
3. **Código duplicado/no utilizado en `Carro.py`:** La clase `Carro` incluye un buzón y máquina de estados propia (`buzon`, `ejecutar_comando`, `update`), pero `main.py` no llama a `vehiculo.update(dt)` sino que sobrescribe directamente `Position`, `Body_Ry` y `angulo_direccion` desde `CarroAgente`.
4. **Ruteo aleatorio sin destinos ni rebasamiento:** Al ser calles de un carril y elecciones aleatorias (`random.choice`) en cada cruce, los vehículos circulan indefinidamente sin objetivos origen-destino ni optimización global de ruta.
5. **Escalabilidad computacional y percepción por ejes:** `percibir()` y `actualizar_demanda()` ejecutan bucles cuadráticos $O(N^2)$ sobre `self.model.carros`, y la detección lateral `<= 2.5` asume alineación ortogonal a los ejes `X` o `Z`, reduciendo precisión mientras un carro está a mitad de un giro.
6. **Ausencia de HUD en pantalla y duplicación de display lists:** Las métricas se imprimen en consola únicamente al cerrar la aplicación (`main.py` líneas 196–199), y `cargar_carros()` instancia un objeto `OBJ` completo (con su propia *display list* en OpenGL) por cada uno de los 12 vehículos.

---

### 2.7 ¿Qué modificaciones podrían hacer para reducir o eliminar las desventajas mencionadas?

1. **Reserva por pelotón o por subceldas de trayectoria:** Permitir múltiples vehículos simultáneos en `reservas_interseccion` siempre que pertenezcan al mismo flujo y mantengan `distancia_segura` (o dividir cada cruce en 4 cuadrantes de conflicto), aumentando significativamente el rendimiento en verde.
2. **Corregir la orientación de los semáforos verticales en `Ciudad.py`:** Unificar la regla de `dibujar_semaforos()` con `dibujar_flechas()` y `sentido_permitido()` (`"+Z" if indice_x % 2 == 0 else "-Z"`) para que las luces visibles enfrenten correctamente al conductor que se aproxima.
3. **Alineación al eje al terminar cada giro y limpieza de `Carro.py`:** Ajustar la coordenada transversal del `CarroAgente` al centro exacto de la calle destino al concluir los 90° (eliminando cualquier deriva sub-unidad acumulada por el paso discreto al iniciar el giro) y eliminar los métodos de simulación no usados en `Carro.py` para dejarlo exclusivamente como entidad de vista/renderizado.
4. **Rutas origen-destino e indexación espacial:** Asignar destinos mediante algoritmos de camino mínimo sobre el grafo dirigido de las 16 intersecciones (A* o Dijkstra ponderado por congestión) e indexar los vehículos por segmento vial para reducir la percepción de $O(N^2)$ a $O(1)$ local.
5. **Optimización gráfica y telemetría en tiempo real:** Compartir las *display lists* de las llantas entre todos los carros, incorporar interpolación visual entre pasos lógicos a 60 FPS y renderizar un **HUD 2D** con métricas en vivo (tiempo simulado, espera máxima, conteo de colas y velocidad promedio).

---

## 3. Análisis del Control Gráfico Desarrollado

### 3.1 ¿Cómo se controla cada uno de los movimientos de los carritos a nivel de simulación?

El movimiento de cada vehículo se controla en dos etapas consecutivas dentro de cada paso lógico (`INTERVALO_SIMULACION = 1/30 s`):

1. **Cálculo lógico del estado y velocidad (`CarroAgente.decidir()` en `Agentes.py`):**
   - Evalúa restricciones de intersección (permiso de reserva y semáforo en `"VERDE"`) y distancia al vehículo delantero (`distancia_segura = 30.0`, `distancia_sensor = 45.0`), fijando `self.velocidad` entre `0.0` y `0.8`.
   - Cuando está a `distancia_interseccion <= 10` con permiso y eligió `"DERECHA"` o `"IZQUIERDA"`, llama a `iniciar_giro()`, que calcula el ángulo de las ruedas delanteras según el **modelo de bicicleta**:
     $$\delta = \arctan\left(\frac{L}{R}\right) \cdot \text{sentido\_giro}, \quad L = 3.0,\; R = 10.0 \implies |\delta| \approx 16.70^\circ$$
2. **Integración de posición y orientación (`CarroAgente.step()` en `Agentes.py`):**
   - **Movimiento rectilíneo:** Suma o resta `self.velocidad` sobre `x` o `z` según `self.direccion` (`+X`, `-X`, `+Z`, `-Z`), validando que permanezca dentro de `[0, 420] × [0, 420]`.
   - **Movimiento curvo (giro de 90°):** Calcula la curvatura $\kappa = \tan(\delta) / L$, el incremento angular $\Delta\theta = \min(v \cdot |\kappa|, \frac{\pi}{2} - \theta_{\text{girado}})$ e integra analíticamente el arco circular:
     $$x_{\text{nuevo}} = x + \frac{\sin(\theta_f) - \sin(\theta_i)}{\kappa_{\text{firmada}}}, \qquad z_{\text{nuevo}} = z + \frac{\cos(\theta_f) - \cos(\theta_i)}{\kappa_{\text{firmada}}}$$
     Al completar $90^\circ$, fija la orientación exacta (`angulo_objetivo`), actualiza `direccion`, centra las ruedas (`angulo_direccion = 0.0`) y retorna a avance recto.
3. **Transformación cinemática en el modelo 3D (`Carro.draw()` y `Carro.actualizar_ruedas()` en `Carro.py`):**
   - Calcula la rotación de rodamiento de las ruedas según la distancia real recorrida:
     $$\Delta\phi = -\text{deg}\left(\frac{d}{r_{\text{rueda}} \cdot \text{Scale}}\right), \quad r_{\text{rueda}} = 0.7,\; \text{Scale} = 2.7$$
   - Aplica una matriz afín 4×4 de escala (`2.7`), rotación en `Y` (`Body_Ry`) y traslación (`Position = [x, 3.1, z]`) para la carrocería, y matrices independientes respecto a los pivotes `centro_FL`, `centro_FR` (rotación combinada de dirección `angulo_direccion` y rodamiento `angulo_ruedas`) y `centro_TR` (rodamiento `angulo_ruedas`).

---

### 3.2 ¿Qué se tiene que hacer para que el control lógico de los agentes esté sincronizado con las acciones visuales de su par gráfico?

En `main.py` se garantizan cinco mecanismos de sincronización estricta:

1. **Bucle desacoplado con acumulador de paso fijo:** El render corre a `FPS = 60` (`dt = reloj.tick(FPS) / 1000.0`), acumulando tiempo en `acumulador`. Cada vez que `acumulador >= INTERVALO_SIMULACION` (`1/30 s`), se ejecuta exactamente un paso de `modelo.sim_step()` y se descuenta `INTERVALO_SIMULACION`. Así la física y la toma de decisiones avanzan a velocidad constante sin depender del rendimiento gráfico.
2. **Instanciación simétrica 1 a 1:** Tanto la lista gráfica `carros` (`cargar_carros()`) como `modelo.carros` (`ModeloTrafico.setup()`) se construyen desde la misma secuencia `CONFIGURACIONES_CARROS`, asegurando correspondencia exacta por índice.
3. **Transferencia de estado pos-paso (`main.py` líneas 171–190):** Antes de `modelo.sim_step()` se guardan `posiciones_anteriores`, y justo después se recorre `zip(modelo.carros, carros, posiciones_anteriores)` para actualizar `vehiculo.actualizar_ruedas(distancia)`, `vehiculo.Position = [agente.x, 3.1, agente.z]`, `vehiculo.Body_Ry = agente.angulo` y `vehiculo.angulo_direccion = agente.angulo_direccion`.
4. **Convenciones de coordenadas y escala compartidas:** Ambos módulos utilizan el mismo sistema XZ (`0..420`), el mismo diccionario de orientaciones (`+X: 0°`, `-Z: 90°`, `-X: 180°`, `+Z: 270°`) y los mismos parámetros cinemáticos (`distancia_entre_ejes = 3.0`, `radio_giro = 10.0`).
5. **Lectura directa del estado semafórico:** `Ciudad.dibujar_semaforos(modelo)` consulta directamente `interseccion.estado_vertical` e `interseccion.estado_horizontal` de los objetos `InterseccionAgente` en cada cuadro dibujado.

---

### 3.3 ¿Qué retos existen para el control gráfico de los carritos dentro de la ciudad?

1. **Pivotes locales y transformación de ruedas (`obtener_centro_obj` y `Carro.draw`):** Las mallas `.obj` de carrocería y llantas no comparten el mismo sistema de ejes ni están centradas en el origen. Fue necesario intercambiar ejes (`swapyz=True` en carros, `False` en casas), calcular centros de caja envolvente (`centro_FL`, `centro_FR`, `centro_TR`) y componer matrices afines que trasladen cada llanta a su pivote antes de rotar en dirección y rodamiento, evitando que las llantas "orbiten" fuera de la carrocería.
2. **Convención matricial de OpenGL (*Column-Major*):** NumPy almacena arreglos en orden *row-major*, mientras que `glMultMatrixf` espera orden *column-major*, obligando a transponer explícitamente cada matriz (`np.ascontiguousarray(matriz.T)`) para evitar traslaciones o rotaciones erróneas.
3. **Alineación entre trayectorias discretas y geometría vial:** Como `step()` evalúa el inicio de giro cuando `distancia_interseccion <= 10`, un carro que avanza a `0.8` unidades/paso puede iniciar su arco entre `9.2` y `10.0` unidades antes del centro `(ix, iz)`. Aunque el arco de radio `10.0` está pensado para calzar en la esquina de la calle de ancho `20`, esa variación discreta puede introducir un ligero desplazamiento lateral respecto al centro del carril de salida.
4. **Escalado visual vs. distancias de colisión:** La escala `Scale = 2.7` debe ser compatible con `ANCHO_CALLE = 20` y `distancia_segura = 30.0` para que los modelos 3D no sufran *clipping* (atravesamiento visual) entre sí ni con las esquinas de las manzanas al girar.
5. **Consistencia de estados OpenGL y escalabilidad de render:** El `Skybox` desactiva iluminación y prueba de profundidad (`GL_LIGHTING`, `GL_DEPTH_TEST`), por lo que `dibujar()` debe restaurar esos estados antes de dibujar la ciudad y los carros. Además, la renderización inmediata (`glBegin`/`glEnd`) de calles y semáforos y las *display lists* repetidas por vehículo imponen límites de rendimiento si creciera mucho el número de agentes.

---

### 3.4 Visualmente hablando, ¿bajo qué condiciones se observa que el tránsito en la ciudad es fluido o cuándo empiezan a haber problemas de congestionamiento?

- **Condiciones de tránsito fluido:**
  - Los vehículos circulan con amplia separación (`>= 30` a `45` unidades entre carrocerías), manteniendo rotación constante y uniforme de sus llantas.
  - Al llegar a una intersección con luz verde, los carros cruzan o ejecutan arcos de giro continuos sin detenerse completamente (o con pausas mínimas) y desalojan rápido el área de `20×20` del cruce.
  - Los semáforos permanecen apagados en `"ROJO"` cuando no hay demanda o alternan rápidamente tras `verde_minimo = 2.0 s` al vaciarse un flujo.
- **Inicio y señales de congestionamiento:**
  - **Formación de filas rígidas:** Se observan 3 o más vehículos detenidos en fila dentro de una misma cuadra (`105` o `90` unidades entre intersecciones) separados exactamente por `distancia_segura = 30.0` unidades.
  - **Bloqueo en verde por salida obstruida:** Un semáforo permanece en `"VERDE"`, pero el primer carro de la fila no avanza porque su `salida_libre` es `False` (otro vehículo ocupa los primeros `12` unidades tras la intersección) o porque el propietario previo aún no abandona la zona `±10` del cruce.
  - **Efecto dominó (*spillback*):** Cuando una cuadra corta (e.g. `90` unidades entre `Z = 270` y `Z = 380`) se llena con 3 carros detenidos, la cola impide liberar la intersección anterior y comienza a detener también flujos perpendiculares.
  - **Saturación de ciclos máximos:** Se observan semáforos agotando repetidamente `verde_maximo = 8.0 s` y pasando por `"AMARILLO"` (`1.0 s`) mientras persisten colas en ambos ejes (`VERTICAL` y `HORIZONTAL`).

---

### 3.5 ¿Cómo sirve una simulación visual para entender el tránsito vehicular de una ciudad?

1. **Identificación inmediata de cuellos de botella espaciales:** Permite observar en qué cuadras cortas se acumulan las colas y cómo un estancamiento puntual se propaga aguas arriba hacia cruces vecinos (*spillback*), fenómeno difícil de diagnosticar únicamente con promedios numéricos.
2. **Validación y depuración de reglas multiagente:** Revela de forma evidente discrepancias entre la intención lógica y el comportamiento espacial —por ejemplo, si un giro desplaza el vehículo fuera de eje, si dos carros invaden el cruce o si un elemento gráfico (como la orientación visual de los semáforos verticales en `Ciudad.py`) está invertido respecto al sentido de circulación.
3. **Comprensión intuitiva de sensibilidad paramétrica:** Facilita visualizar cómo cambios en `distancia_segura`, `verde_minimo`, `verde_maximo` o los pesos de prioridad modifican la formación de pelotones, la fluidez de los giros y la equidad entre avenidas.
4. **Comunicación técnica y evaluación integral:** Convierte variables abstractas (`tiempo_espera`, `reserva["permiso"]`, `salida_libre`) en un fenómeno observable comprensible tanto para desarrolladores como para tomadores de decisiones urbanas.

---

## 4. Estructura del Proyecto y Ejecución

### Archivos principales
- [Configuracion.py](Configuracion.py): Parámetros de ventana, mapa (`420×420`), calles (`[20, 145, 270, 380]`), FPS, intervalo de simulación y configuración inicial de los 12 vehículos.
- [Agentes.py](Agentes.py): Implementación en AgentPy de `CarroAgente`, `InterseccionAgente` y `ModeloTrafico` (percepción, negociación `REQUEST`/`AGREE`, reservas, prioridad de semáforos y cinemática lógica).
- [main.py](main.py): Inicialización de Pygame/OpenGL, carga de vehículos, bucle principal de sincronización lógica/gráfica y reporte de métricas al cierre.
- [Carro.py](Carro.py): Representación 3D del vehículo y transformaciones matriciales de carrocería y llantas.
- [Ciudad.py](Ciudad.py): Renderizado de asfalto, manzanas 2×2 con casas 3D (`casa.obj`), flechas de sentido, líneas discontinuas y semáforos.
- [Camara.py](Camara.py): Cámara orbital 3D controlada por teclado.
- [Skybox.py](Skybox.py): Esfera envolvente texturizada (`alps.png`).
- [objloader.py](objloader.py): Cargador de modelos Wavefront `.obj` y materiales `.mtl` con compilación en *display lists* de OpenGL.

### Ejecución y controles
- **Simulación completa con visualización 3D:**
  ```bash
  python main.py
  ```
- **Simulación lógica sin interfaz gráfica (300 pasos en AgentPy):**
  ```bash
  python Agentes.py
  ```
- **Controles interactivos en ventana:**
  - `W` / `A` / `S` / `D`: Desplazar la cámara sobre el plano de la ciudad.
  - `←` / `→`: Rotar el ángulo orbital de la cámara.
  - `↑` / `↓`: Acercar / alejar zoom (ajuste de `fov` entre `10°` y `90°`).
  - `ESPACIO`: Pausar / reanudar la simulación.
  - `ESC`: Cerrar la ventana e imprimir métricas finales (`Tiempo simulado` y `Maximo tiempo de espera`).
