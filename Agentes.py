import agentpy as ap
import random
import math

from Configuracion import ANCHO_CALLE, MAPA_X, MAPA_Z, CONFIGURACIONES_CARROS

class CarroAgente(ap.Agent):
    def setup(self):
        # Posicion dentro de la ciudad
        self.x = 0.0
        self.z = 0.0
        self.velocidad = 0.0

        self.caracteristicas = {
            "velocidad_maxima": 0.8,
            "distancia_sensor": 45.0,
            "distancia_segura": 30.0,
            "distancia_parada": 25.0,
            "longitud_entre_ejes": 3.0,
            "radio_giro": 10.0
        }

        # Percepciones del entorno
        self.percepcion = {
            "vehiculo_delante": None,
            "distancia_delante": float("inf"),
            "interseccion_cercana": None,
            "distancia_interseccion": float("inf"),
            "en_interseccion": False,
            "vehiculos_interseccion": [],
            "salida_libre": True
        }

        # Control de reservas
        self.reserva = {
            "interseccion": None,
            "entro": False,
            "direccion": None,
            "permiso": False,
            "solicitada": None
        }

        # Estado del semaforo
        self.estado_semaforo = "ROJO"

        # Direccion de circulacion
        self.direccion = "+Z"

        # Orientacion continua del vehiculo
        self.angulo = 270.0

        # Modelo de bicicleta
        self.angulo_direccion = 0.0

        # Control del giro programado
        self.girando_bicicleta = False
        self.giro_completado = False
        self.angulo_girado = 0.0

        self.direccion_salida = None
        self.angulo_objetivo = None
        self.sentido_giro = 1

        self.decision = {
            "estado": "AVANZANDO",
            "movimiento": None,
            "movimiento_elegido": False,
            "interseccion_decidida": None,
            "bloqueado": False
        }

        # Comunicacion
        self.buzon = []

        self.tiempo_espera = 0.0
        self.tiempo_espera_maximo = 0.0

    def enviar_mensaje(self, receptor, performativa, contenido):
        mensaje = {
            "remitente": self,
            "performativa": performativa,
            "contenido": contenido
        }
        receptor.buzon.append(mensaje)

    def procesar_buzon(self):
        for mensaje in self.buzon:
            performativa = mensaje["performativa"]
            contenido = mensaje["contenido"]

            if performativa == "AGREE":
                self.reserva["permiso"] = True

                self.reserva["interseccion"] = (contenido["interseccion"])
                self.reserva["direccion"] = self.direccion
            elif performativa == "INFORM":
                if contenido.get("accion") == "liberar_tarea()":
                    self.reserva["interseccion"] = None
                    self.reserva["entro"] = False
                    self.reserva["solicitada"] = None
                    self.reserva["direccion"] = None
                    self.reserva["permiso"] = False
                    self.decision["movimiento"] = None
                    self.decision["movimiento_elegido"] = False
                    self.giro_completado = False
        self.buzon.clear()

    def percibir(self):
        self.percepcion["vehiculo_delante"] = None
        self.percepcion["distancia_delante"] = float("inf")

        self.percepcion["vehiculos_interseccion"] = []
        self.percepcion["salida_libre"] = True

        for otro in self.model.carros:
            if otro is self:
                continue

            # Detectar vehiculos en calles verticales
            if self.direccion in ("+Z", "-Z"):
                if abs(self.x - otro.x) <= 2.5:
                    if self.direccion == "+Z":
                        distancia = otro.z - self.z
                    else:
                        distancia = self.z - otro.z

                    if 0 < distancia < self.percepcion["distancia_delante"]:
                        self.percepcion["distancia_delante"] = distancia
                        self.percepcion["vehiculo_delante"] = otro
            # Detectar vehiculos en calles horizontales
            else:
                if abs(self.z - otro.z) <= 2.5:
                    if self.direccion == "+X":
                        distancia = otro.x - self.x
                    else:
                        distancia = self.x - otro.x

                    if 0 < distancia < self.percepcion["distancia_delante"]:
                        self.percepcion["distancia_delante"] = distancia
                        self.percepcion["vehiculo_delante"] = otro

            # Detectar vehiculos dentro de la interseccion
            if self.percepcion["interseccion_cercana"] is not None:
                ix, iz = self.percepcion["interseccion_cercana"]

                if (abs(otro.x - ix) <= 10 and abs(otro.z - iz) <= 10):
                    self.percepcion["vehiculos_interseccion"].append(otro)

        # Comprobar que la salida de la interseccion este libre
        if (
            self.decision["movimiento_elegido"]
            and self.decision["movimiento"] is not None
            and self.percepcion["interseccion_cercana"] is not None
            and self.decision["interseccion_decidida"]
            == self.percepcion["interseccion_cercana"]
        ):

            ix, iz = self.percepcion["interseccion_cercana"]
            direcciones = ["+Z", "+X", "-Z", "-X"]
            indice = direcciones.index(self.direccion)

            candidatos = {
                "RECTO": self.direccion,
                "DERECHA": direcciones[(indice + 1) % 4],
                "IZQUIERDA": direcciones[(indice - 1) % 4]
            }

            direccion_salida = candidatos[self.decision["movimiento"]]

            for otro in self.model.carros:
                if otro is self:
                    continue
                if direccion_salida == "+X":
                    alineado = abs(otro.z - iz) <= 2.5
                    distancia = otro.x - ix
                elif direccion_salida == "-X":
                    alineado = abs(otro.z - iz) <= 2.5
                    distancia = ix - otro.x
                elif direccion_salida == "+Z":
                    alineado = abs(otro.x - ix) <= 2.5
                    distancia = otro.z - iz
                else:
                    alineado = abs(otro.x - ix) <= 2.5
                    distancia = iz - otro.z
                if alineado and 0 <= distancia <= 12:
                    self.percepcion["salida_libre"] = False
                    break

    def solicitar_paso(self):
        if self.percepcion["interseccion_cercana"] is None:
            return
        if self.percepcion["distancia_interseccion"] > self.caracteristicas["distancia_parada"]:
            return
        if not self.decision["movimiento_elegido"]:
            return
        if self.decision["movimiento"] is None:
            return

        # No solicitar otro permiso si ya existe una reserva
        if self.reserva["permiso"]:
            return
        if self.reserva["interseccion"] is not None:
            return

        # Evitar solicitudes duplicadas
        if (self.reserva["solicitada"] == self.percepcion["interseccion_cercana"]):
            return

        for interseccion in self.model.agentes_interseccion:
            if (interseccion.x, interseccion.z) == self.percepcion["interseccion_cercana"]:
                flujo = (
                    "VERTICAL"
                    if self.direccion in ("+Z", "-Z")
                    else "HORIZONTAL"
                )
                contenido = {
                    "direccion": self.direccion,
                    "movimiento": self.decision["movimiento"],
                    "flujo": flujo
                }

                self.enviar_mensaje(interseccion, "REQUEST", contenido)
                self.reserva["solicitada"] = (self.percepcion["interseccion_cercana"])

                break

    def detectar_interseccion(self):

        self.percepcion["interseccion_cercana"] = None
        self.percepcion["distancia_interseccion"] = float("inf")
        self.percepcion["en_interseccion"] = False

        for ix, iz in self.model.intersecciones:
            if self.direccion in ("+Z", "-Z"):
                if abs(self.x - ix) > 10:
                    continue

                distancia = (
                    iz - self.z
                    if self.direccion == "+Z"
                    else self.z - iz
                )
            else:
                if abs(self.z - iz) > 10:
                    continue

                distancia = (
                    ix - self.x
                    if self.direccion == "+X"
                    else self.x - ix
                )

            # Seleccionar la interseccion mas cercana
            if (distancia >= 0 and distancia < self.percepcion["distancia_interseccion"]):
                self.percepcion["distancia_interseccion"] = distancia
                self.percepcion["interseccion_cercana"] = (ix, iz)

        self.percepcion["en_interseccion"] = (self.percepcion["distancia_interseccion"] <= 10)

    def sentido_permitido(self, direccion, ix, iz):

        # Calles verticales
        if direccion in ("+Z", "-Z"):
            indice = self.model.centros_x.index(ix)

            sentido = (
                "+Z"
                if indice % 2 == 0
                else "-Z"
            )

        # Calles horizontales
        else:
            indice = self.model.centros_z.index(iz)
            sentido = (
                "-X"
                if indice % 2 == 0
                else "+X"
            )

        return direccion == sentido

    def obtener_movimientos_validos(self, interseccion):
        ix, iz = interseccion

        direcciones = ["+Z", "+X", "-Z", "-X"]
        indice = direcciones.index(self.direccion)

        candidatos = {
            "RECTO": self.direccion,
            "DERECHA": direcciones[(indice + 1) % 4],
            "IZQUIERDA": direcciones[(indice - 1) % 4]
        }

        movimientos_validos = []

        for movimiento, direccion_salida in candidatos.items():

            # Evitar salir de los limites de las calles
            if (
                direccion_salida == "+Z"
                and iz >= max(self.model.centros_z)
            ):
                continue

            if (
                direccion_salida == "-Z"
                and iz <= min(self.model.centros_z)
            ):
                continue

            if (
                direccion_salida == "+X"
                and ix >= max(self.model.centros_x)
            ):
                continue

            if (
                direccion_salida == "-X"
                and ix <= min(self.model.centros_x)
            ):
                continue

            # Respetar el sentido de circulacion
            if not self.sentido_permitido(
                direccion_salida,
                ix,
                iz
            ):
                continue

            movimientos_validos.append(movimiento)

        return movimientos_validos

    def elegir_movimiento(self):
        if self.percepcion["interseccion_cercana"] is None:
            return False

        movimientos = self.obtener_movimientos_validos(
            self.percepcion["interseccion_cercana"]
        )

        if not movimientos:
            self.decision["movimiento"] = None
            self.decision["movimiento_elegido"] = False
            return False

        self.decision["movimiento"] = random.choice(movimientos)
        self.decision["movimiento_elegido"] = True

        return True

    def iniciar_giro(self):
        direcciones = ["+Z", "+X", "-Z", "-X"]
        indice = direcciones.index(self.direccion)

        candidatos = {
            "RECTO": self.direccion,
            "DERECHA": direcciones[(indice + 1) % 4],
            "IZQUIERDA": direcciones[(indice - 1) % 4]
        }

        self.direccion_salida = candidatos[self.decision["movimiento"]]

        orientaciones = {
            "+X": 0.0,
            "-Z": 90.0,
            "-X": 180.0,
            "+Z": 270.0
        }

        angulo_final = orientaciones[self.direccion_salida]

        diferencia = (
            angulo_final - self.angulo + 180
        ) % 360 - 180

        self.sentido_giro = (
            1 if diferencia > 0 else -1
        )

        self.angulo_objetivo = angulo_final
        self.angulo_girado = 0.0

        # Calcular el angulo de direccion de las ruedas
        delta = math.atan(
            self.caracteristicas["longitud_entre_ejes"]
            / self.caracteristicas["radio_giro"]
        )

        self.angulo_direccion = (
            math.degrees(delta) * self.sentido_giro
        )

        self.girando_bicicleta = True
        self.giro_completado = False

    def decidir(self):
        # Continuar un giro que ya fue iniciado
        if self.girando_bicicleta:
            self.velocidad = self.caracteristicas["velocidad_maxima"]
            self.decision["estado"] = "GIRANDO"
            return

        # Consultar el semaforo de la interseccion cercana
        if self.percepcion["interseccion_cercana"] is not None:
            for interseccion in self.model.agentes_interseccion:
                if (
                    interseccion.x,
                    interseccion.z
                ) == self.percepcion["interseccion_cercana"]:

                    if self.direccion in ("+Z", "-Z"):

                        self.estado_semaforo = (
                            interseccion.estado_vertical
                        )

                    else:

                        self.estado_semaforo = (
                            interseccion.estado_horizontal
                        )

                    break

        # Detectar una nueva interseccion
        if (
            self.percepcion["interseccion_cercana"] is not None
            and self.percepcion["interseccion_cercana"]
            != self.decision["interseccion_decidida"]
        ):

            self.decision["interseccion_decidida"] = (
                self.percepcion["interseccion_cercana"]
            )

            self.decision["movimiento"] = None
            self.decision["movimiento_elegido"] = False
            self.giro_completado = False

        # Elegir movimiento al aproximarse al cruce
        if (
            self.percepcion["interseccion_cercana"] is not None
            and self.percepcion["distancia_interseccion"]
            <= self.caracteristicas["distancia_parada"]
            and not self.decision["movimiento_elegido"]
        ):
            if not self.elegir_movimiento():
                self.velocidad = 0.0
                self.decision["estado"] = "DETENIDO"
                return

            # Actualizar percepcion con el movimiento elegido
            self.percibir()

        # Comprobar el permiso de la interseccion
        if (
            self.percepcion["interseccion_cercana"] is not None
            and self.percepcion["distancia_interseccion"]
            <= self.caracteristicas["distancia_parada"]
        ):
            propietario = self.model.reservas_interseccion.get(
                self.percepcion["interseccion_cercana"]
            )

            if (
                propietario is not self
                or not self.reserva["permiso"]
            ):

                self.velocidad = 0.0
                self.decision["estado"] = "ESPERANDO"
                return

        # Respetar el semaforo antes de entrar
        if (
            self.percepcion["interseccion_cercana"] is not None
            and self.percepcion["distancia_interseccion"]
            <= self.caracteristicas["distancia_parada"]
            and not self.percepcion["en_interseccion"]
            and self.estado_semaforo in ("ROJO", "AMARILLO")
        ):
            self.velocidad = 0.0
            self.decision["estado"] = "ESPERANDO"
            return

        # Comprobar que existe un movimiento valido
        if self.decision["movimiento_elegido"] and self.decision["movimiento"] is None:
            self.velocidad = 0.0
            self.decision["estado"] = "DETENIDO"
            return

        # Iniciar el giro
        if (
            self.decision["movimiento_elegido"]
            and self.decision["movimiento"] in ("DERECHA", "IZQUIERDA")
            and self.percepcion["distancia_interseccion"] <= 10
            and not self.giro_completado
            and self.reserva["permiso"]
        ):
            self.iniciar_giro()
            self.velocidad = self.caracteristicas["velocidad_maxima"]
            self.decision["estado"] = "GIRANDO"
            return

        # Mantener distancia segura con otros vehiculos
        if self.percepcion["distancia_delante"] <= self.caracteristicas["distancia_segura"]:
            self.velocidad = 0.0
            self.decision["estado"] = "DETENIDO"

        elif self.percepcion["distancia_delante"] < self.caracteristicas["distancia_sensor"]:
            proporcion = (
                self.percepcion["distancia_delante"] - self.caracteristicas["distancia_segura"]
            ) / (
                self.caracteristicas["distancia_sensor"] - self.caracteristicas["distancia_segura"]
            )

            self.velocidad = (
                self.caracteristicas["velocidad_maxima"] * proporcion
            )

            self.decision["estado"] = "REDUCIENDO"

        else:
            self.velocidad = self.caracteristicas["velocidad_maxima"]
            self.decision["estado"] = "AVANZANDO"

    def step(self):
        # Movimiento durante un giro
        if self.girando_bicicleta:
            delta = math.radians(self.angulo_direccion)

            curvatura = (
                math.tan(delta)
                / self.caracteristicas["longitud_entre_ejes"]
            )

            incremento = (
                self.velocidad * abs(curvatura)
            )

            restante = (
                math.radians(90)
                - self.angulo_girado
            )

            incremento = min(incremento, restante)

            incremento_firmado = (
                incremento * self.sentido_giro
            )

            curvatura_firmada = (
                abs(curvatura) * self.sentido_giro
            )

            theta_inicial = math.radians(self.angulo)

            theta_final = (
                theta_inicial + incremento_firmado
            )
            # Integracion de la trayectoria circular
            nueva_x = self.x + (
                math.sin(theta_final)
                - math.sin(theta_inicial)
            ) / curvatura_firmada

            nueva_z = self.z + (
                math.cos(theta_final)
                - math.cos(theta_inicial)
            ) / curvatura_firmada

            # Comprobar los limites del mapa
            if not (
                0 <= nueva_x <= MAPA_X
                and 0 <= nueva_z <= MAPA_Z
            ):

                self.decision["bloqueado"] = True
                self.girando_bicicleta = False
                self.velocidad = 0.0
                self.decision["estado"] = "DETENIDO"
                return

            self.x = nueva_x
            self.z = nueva_z

            # Actualizar orientacion
            self.angulo = math.degrees(theta_final) % 360
            self.angulo_girado += incremento

            # Terminar el giro de 90 grados
            if (
                self.angulo_girado
                >= math.radians(90) - 0.0001
            ):

                self.angulo = self.angulo_objetivo
                self.direccion = self.direccion_salida
                self.angulo_direccion = 0.0
                self.girando_bicicleta = False
                self.giro_completado = True

                self.decision["estado"] = "AVANZANDO"

            return

        # Movimiento rectilineo
        nueva_x = self.x
        nueva_z = self.z

        if self.direccion == "+Z":
            nueva_z += self.velocidad
        elif self.direccion == "-Z":
            nueva_z -= self.velocidad
        elif self.direccion == "+X":
            nueva_x += self.velocidad
        elif self.direccion == "-X":
            nueva_x -= self.velocidad

        # Validar los limites de la ciudad
        if not (
            0 <= nueva_x <= MAPA_X
            and 0 <= nueva_z <= MAPA_Z
        ):

            self.decision["bloqueado"] = True
            self.velocidad = 0.0
            self.decision["estado"] = "DETENIDO"
            return

        self.x = nueva_x
        self.z = nueva_z

class InterseccionAgente(ap.Agent):
    def setup(self):

        # Ubicacion de la interseccion
        self.x = 0.0
        self.z = 0.0

        # Estados de los semaforos
        self.estado_vertical = "ROJO"
        self.estado_horizontal = "ROJO"
        self.fase = "ROJO"
        self.flujo_actual = None

        # Control de tiempos
        self.tiempo_fase = 0.0
        self.tiempo_verde = 0.0

        self.duracion_amarillo = 1.0
        self.verde_minimo = 2.0
        self.verde_maximo = 8.0

        self.ultimo_flujo_atendido = None

        # Comunicacion
        self.buzon = []
        self.solicitudes = []

        self.flujo_vertical = {
            "vehiculos": []
        }

        self.flujo_horizontal = {
            "vehiculos": []
        }

    def enviar_mensaje(self, receptor, performativa, contenido):
        mensaje = {
            "remitente": self,
            "performativa": performativa,
            "contenido": contenido
        }

        receptor.buzon.append(mensaje)

    def procesar_buzon(self):

        # Recibir solicitudes nuevas
        for mensaje in self.buzon:
            performativa = mensaje["performativa"]
            contenido = mensaje["contenido"]
            remitente = mensaje["remitente"]

            if performativa == "REQUEST":
                self.solicitudes.append({
                    "carro": remitente,
                    "contenido": contenido,
                    "estado": "PENDIENTE"
                })

                print(
                    f"Interseccion ({self.x}, {self.z}): "
                    f"solicitud recibida del carro "
                    f"{remitente.id} para flujo "
                    f"{contenido['flujo']}"
                )

        self.buzon.clear()

        # Conservar solicitudes pendientes validas
        self.solicitudes = [
            solicitud
            for solicitud in self.solicitudes
            if (
                solicitud["estado"] == "PENDIENTE"
                and solicitud["carro"].percepcion["interseccion_cercana"]
                == (self.x, self.z)
            )
        ]

        # Comprobar si existe una reserva activa
        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        if propietario is not None:
            return

        # No conceder permisos durante el amarillo o rojo
        if self.fase != "VERDE":
            return

        # Obtener solicitudes del flujo activo
        solicitudes_validas = []

        for solicitud in self.solicitudes:

            carro = solicitud["carro"]
            contenido = solicitud["contenido"]

            if contenido["flujo"] != self.flujo_actual:
                continue

            if carro.reserva["interseccion"] is not None:
                continue

            if carro.reserva["permiso"]:
                continue

            if not carro.percepcion["salida_libre"]:
                continue

            if carro.percepcion["distancia_delante"] <= carro.caracteristicas["distancia_segura"]:
                continue

            solicitudes_validas.append(solicitud)

        # Si no hay solicitudes validas, esperar
        if not solicitudes_validas:
            return

        # Priorizar al vehiculo mas cercano a la interseccion
        solicitud_elegida = min(
            solicitudes_validas,
            key=lambda solicitud:
                solicitud["carro"].percepcion["distancia_interseccion"]
        )

        carro = solicitud_elegida["carro"]
        flujo = solicitud_elegida["contenido"]["flujo"]

        # Conceder la reserva
        self.model.reservas_interseccion[
            (self.x, self.z)
        ] = carro

        solicitud_elegida["estado"] = "AUTORIZADA"
        self.ultimo_flujo_atendido = flujo

        # Enviar permiso al agente vehicular
        self.enviar_mensaje(
            carro,
            "AGREE",
            {
                "interseccion": (self.x, self.z)
            }
        )

        print(
            f"Interseccion ({self.x}, {self.z}): "
            f"permiso concedido al carro {carro.id} "
            f"del flujo {flujo}"
        )

    def actualizar_reservas(self):
        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        if propietario is None:
            return

        dentro_interseccion = (
            abs(propietario.x - self.x) <= 10
            and abs(propietario.z - self.z) <= 10
        )

        # Registrar que el carro ya entro
        if dentro_interseccion:
            propietario.reserva["entro"] = True

        # Liberar cuando el carro haya salido
        elif propietario.reserva["entro"]:

            del self.model.reservas_interseccion[
                (self.x, self.z)
            ]

            self.enviar_mensaje(
                propietario,
                "INFORM",
                {
                    "accion": "liberar_tarea()",
                    "interseccion": (self.x, self.z)
                }
            )

            print(
                f"Interseccion ({self.x}, {self.z}): "
                f"reserva liberada por el carro "
                f"{propietario.id}"
            )


    def calcular_prioridad(self, datos_flujo):
        vehiculos = datos_flujo["vehiculos"]

        cantidad = len(vehiculos)

        espera_total = sum(
            carro.tiempo_espera
            for carro in vehiculos
        )

        espera_maxima = max(
            (carro.tiempo_espera for carro in vehiculos),
            default=0.0
        )

        prioridad = (
            2.0 * cantidad
            + 0.5 * espera_total
            + 1.0 * espera_maxima
        )
        return prioridad


    def seleccionar_flujo(self):
        vertical = self.flujo_vertical
        horizontal = self.flujo_horizontal

        demanda_vertical = len(vertical["vehiculos"]) > 0
        demanda_horizontal = len(horizontal["vehiculos"]) > 0

        if not demanda_vertical and not demanda_horizontal:
            return None

        if demanda_vertical and not demanda_horizontal:
            return "VERTICAL"

        if demanda_horizontal and not demanda_vertical:
            return "HORIZONTAL"

        prioridad_vertical = self.calcular_prioridad(vertical)
        prioridad_horizontal = self.calcular_prioridad(horizontal)

        if prioridad_vertical > prioridad_horizontal:
            return "VERTICAL"

        if prioridad_horizontal > prioridad_vertical:
            return "HORIZONTAL"

        # Si hay empate, alternar respecto al último flujo atendido
        if self.ultimo_flujo_atendido == "VERTICAL":
            return "HORIZONTAL"

        return "VERTICAL"

    def actualizar_semaforos(self):
        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        # Mantener el verde mientras exista una reserva
        if propietario is not None:

            if propietario.reserva["direccion"] in ("+Z", "-Z"):
                self.flujo_actual = "VERTICAL"
            else:
                self.flujo_actual = "HORIZONTAL"

            self.fase = "VERDE"

        # Ejecutar la transición amarilla
        elif self.fase == "AMARILLO":

            self.tiempo_fase += self.model.dt_simulacion

            if self.tiempo_fase >= self.duracion_amarillo:
                self.tiempo_fase = 0.0
                self.ultimo_flujo_atendido = self.flujo_actual

                self.flujo_actual = None
                self.fase = "ROJO"

        # Administrar el verde actual
        elif self.fase == "VERDE":

            self.tiempo_verde += self.model.dt_simulacion

            datos_actuales = (
                self.flujo_vertical
                if self.flujo_actual == "VERTICAL"
                else self.flujo_horizontal
            )

            datos_opuestos = (
                self.flujo_horizontal
                if self.flujo_actual == "VERTICAL"
                else self.flujo_vertical
            )

            demanda_actual = len(datos_actuales["vehiculos"])
            demanda_opuesta = len(datos_opuestos["vehiculos"])

            # Si ambos flujos están vacíos, apagar el verde
            if (
                self.tiempo_verde >= self.verde_minimo
                and demanda_actual == 0
                and demanda_opuesta == 0
            ):
                self.ultimo_flujo_atendido = self.flujo_actual
                self.flujo_actual = None
                self.fase = "ROJO"
                self.tiempo_verde = 0.0

            prioridad_actual = self.calcular_prioridad(
                datos_actuales
            )

            prioridad_opuesta = self.calcular_prioridad(
                datos_opuestos
            )

            puede_cambiar = (
                self.tiempo_verde >= self.verde_minimo
                and demanda_opuesta > 0
            )

            if puede_cambiar:

                # Cambiar si el flujo actual se quedó sin demanda
                flujo_vacio = demanda_actual == 0

                # Cambiar si el otro flujo tiene mayor prioridad
                prioridad_mayor = (
                    prioridad_opuesta > prioridad_actual * 1.25
                )

                # Evitar que un flujo monopolice el cruce
                tiempo_maximo = (
                    self.tiempo_verde >= self.verde_maximo
                )

                if flujo_vacio or prioridad_mayor or tiempo_maximo:

                    self.fase = "AMARILLO"
                    self.tiempo_fase = 0.0

        # Seleccionar un flujo cuando el cruce está en rojo
        elif self.fase == "ROJO":

            nuevo_flujo = self.seleccionar_flujo()

            if nuevo_flujo is not None:

                self.flujo_actual = nuevo_flujo
                self.fase = "VERDE"
                self.tiempo_verde = 0.0

        # Actualizar los estados visuales de los semáforos
        self.estado_vertical = "ROJO"
        self.estado_horizontal = "ROJO"

        if self.flujo_actual == "VERTICAL":

            if self.fase in ("VERDE", "AMARILLO"):
                self.estado_vertical = self.fase

        elif self.flujo_actual == "HORIZONTAL":

            if self.fase in ("VERDE", "AMARILLO"):
                self.estado_horizontal = self.fase

    def actualizar_demanda(self):
        estados_espera = (
            "DETENIDO",
            "ESPERANDO"
        )

        vehiculos_fila = []

        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        # 1. Detectar vehículos que se aproximan a la intersección
        for carro in self.model.carros:

            # Ignorar vehículos que ya tienen permiso
            if carro is propietario:
                continue

            if carro.reserva["permiso"]:
                continue

            if (
                carro.percepcion["interseccion_cercana"] == (self.x, self.z)
                and 0 <= carro.percepcion["distancia_interseccion"] <= 45
            ):
                vehiculos_fila.append(carro)

        # 2. Detectar vehículos adicionales que forman una fila
        cambio = True

        while cambio:
            cambio = False

            for carro in self.model.carros:

                if carro is propietario:
                    continue

                if carro.reserva["permiso"]:
                    continue

                if carro in vehiculos_fila:
                    continue

                if (
                    carro.percepcion["interseccion_cercana"] == (self.x, self.z)
                    and carro.percepcion["vehiculo_delante"] in vehiculos_fila
                    and carro.decision["estado"] in estados_espera
                ):
                    vehiculos_fila.append(carro)
                    cambio = True

        # 3. Clasificar los vehículos por flujo
        self.flujo_vertical["vehiculos"] = [
            carro
            for carro in vehiculos_fila
            if carro.direccion in ("+Z", "-Z")
        ]

        self.flujo_horizontal["vehiculos"] = [
            carro
            for carro in vehiculos_fila
            if carro.direccion in ("+X", "-X")
        ]



class ModeloTrafico(ap.Model):

    def setup(self):
        # Duracion de cada paso de simulacion
        self.dt_simulacion = 1 / 30

        # Centros de las calles
        self.centros_x = [
            x + ANCHO_CALLE / 2
            for x in [20, 145, 270, 380]
        ]

        self.centros_z = [
            z + ANCHO_CALLE / 2
            for z in [20, 145, 270, 380]
        ]

        # Crear las intersecciones de la ciudad
        self.intersecciones = [
            (x, z)
            for x in self.centros_x
            for z in self.centros_z
        ]

        # Crear agentes de interseccion
        self.agentes_interseccion = ap.AgentList(
            self,
            len(self.intersecciones),
            InterseccionAgente
        )

        # Asignar posiciones a las intersecciones
        for agente, (x, z) in zip(
            self.agentes_interseccion,
            self.intersecciones
        ):
            agente.x = x
            agente.z = z

        for interseccion in self.agentes_interseccion:
            print(
                f"Interseccion {interseccion.id}: "
                f"({interseccion.x}, {interseccion.z})"
            )

        # Crear agentes vehiculares
        self.carros = ap.AgentList(
            self,
            len(CONFIGURACIONES_CARROS),
            CarroAgente
        )

        # Relacion entre orientaciones y direcciones
        direcciones = {
            0.0: "+X",
            90.0: "-Z",
            180.0: "-X",
            270.0: "+Z"
        }

        # Asignar configuraciones iniciales
        for carro, (x, z, orientacion, color) in zip(
            self.carros,
            CONFIGURACIONES_CARROS
        ):
            carro.x = x
            carro.z = z
            carro.direccion = direcciones[orientacion]
            carro.angulo = orientacion

        # Diccionario global de reservas
        self.reservas_interseccion = {}

        # Metricas globales
        self.tiempo_simulacion = 0.0
        self.maximo_tiempo_espera = 0.0
        self.carro_mayor_espera = None

    def step(self):
        # 1. Detectar intersecciones
        for carro in self.carros:
            carro.detectar_interseccion()

        # 2. Percibir el entorno
        for carro in self.carros:
            carro.percibir()

        # 3. Actualizar demanda y tiempos de espera
        for interseccion in self.agentes_interseccion:
            interseccion.actualizar_demanda()

        # 3.1 Actualizar tiempos de espera individuales
        for carro in self.carros:

            esta_en_fila = any(
                carro in interseccion.flujo_vertical["vehiculos"]
                or carro in interseccion.flujo_horizontal["vehiculos"]
                for interseccion in self.agentes_interseccion
            )

            esperando = (
                esta_en_fila
                and carro.decision["estado"] in ("DETENIDO", "ESPERANDO")
            )

            if esperando:

                carro.tiempo_espera += self.dt_simulacion

                # Actualizar el maximo individual
                carro.tiempo_espera_maximo = max(
                    carro.tiempo_espera_maximo,
                    carro.tiempo_espera
                )

                # Actualizar el maximo global
                if carro.tiempo_espera > self.maximo_tiempo_espera:

                    self.maximo_tiempo_espera = carro.tiempo_espera
                    self.carro_mayor_espera = carro.id

            else:
                carro.tiempo_espera = 0.0

        # 4. Calcular prioridades y actualizar semaforos
        for interseccion in self.agentes_interseccion:
            interseccion.actualizar_semaforos()

        # 5. Tomar decisiones de los vehiculos
        for carro in self.carros:
            carro.decidir()

        # 6. Enviar solicitudes de paso
        for carro in self.carros:
            carro.solicitar_paso()

        # 7. Procesar solicitudes en las intersecciones
        for interseccion in self.agentes_interseccion:
            interseccion.procesar_buzon()

        # 8. Recibir permisos de paso
        for carro in self.carros:
            carro.procesar_buzon()

        # 9. Actualizar movimiento de los vehiculos
        for carro in self.carros:
            carro.step()

        # 10. Liberar reservas de las intersecciones
        for interseccion in self.agentes_interseccion:
            interseccion.actualizar_reservas()

        self.tiempo_simulacion += self.dt_simulacion

if __name__ == "__main__":
    modelo = ModeloTrafico()
    modelo.run(steps=300)