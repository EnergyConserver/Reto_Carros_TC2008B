import agentpy as ap
import random
import math

from Configuracion import (
    ANCHO_CALLE,
    MAPA_X,
    MAPA_Z,
    CONFIGURACIONES_CARROS
)

class CarroAgente(ap.Agent):

    def setup(self):
        # Posicion dentro de la ciudad
        self.x = 0.0
        self.z = 0.0

        # Caracteristicas del vehiculo
        self.velocidad = 0.0
        self.velocidad_maxima = 0.8
        self.distancia_sensor = 45.0
        self.distancia_segura = 30.0
        self.distancia_parada = 25.0

        # Percepciones del entorno
        self.vehiculo_delante = None
        self.distancia_delante = float("inf")
        self.interseccion_cercana = None
        self.distancia_interseccion = float("inf")
        self.en_interseccion = False

        self.vehiculos_interseccion = []
        self.salida_libre = True
        self.puede_entrar_interseccion = True

        # Control de reservas
        self.interseccion_reservada = None
        self.entro_interseccion_reservada = False
        self.direccion_reservada = None
        self.permiso_interseccion = False
        self.interseccion_solicitada = None

        # Estado del semaforo
        self.estado_semaforo = "ROJO"

        # Direccion de circulacion
        self.direccion = "+Z"

        # Orientacion continua del vehiculo
        self.angulo = 270.0

        # Modelo de bicicleta
        self.longitud_entre_ejes = 3.0
        self.radio_giro_bicicleta = 10.0
        self.angulo_direccion = 0.0

        # Control del giro programado
        self.girando_bicicleta = False
        self.giro_completado = False
        self.angulo_girado = 0.0

        self.direccion_salida = None
        self.angulo_objetivo = None
        self.sentido_giro = 1

        self.interseccion_decidida = None

        # Estado del vehiculo
        self.estado = "AVANZANDO"
        self.movimiento = None
        self.movimiento_elegido = False
        self.bloqueado = False

        # Comunicacion
        self.buzon = []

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
                self.permiso_interseccion = True

                self.interseccion_reservada = (contenido["interseccion"])
                self.direccion_reservada = self.direccion

                print(
                    f"Carro {self.id}: permiso concedido "
                    f"para la interseccion "
                    f"{contenido['interseccion']}"
                )
        self.buzon.clear()

    def percibir(self):
        self.vehiculo_delante = None
        self.distancia_delante = float("inf")

        self.vehiculos_interseccion = []
        self.salida_libre = True
        self.puede_entrar_interseccion = True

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

                    if 0 < distancia < self.distancia_delante:
                        self.distancia_delante = distancia
                        self.vehiculo_delante = otro
            # Detectar vehiculos en calles horizontales
            else:
                if abs(self.z - otro.z) <= 2.5:
                    if self.direccion == "+X":
                        distancia = otro.x - self.x
                    else:
                        distancia = self.x - otro.x

                    if 0 < distancia < self.distancia_delante:
                        self.distancia_delante = distancia
                        self.vehiculo_delante = otro

            # Detectar vehiculos dentro de la interseccion
            if self.interseccion_cercana is not None:
                ix, iz = self.interseccion_cercana

                if (
                    abs(otro.x - ix) <= 10
                    and abs(otro.z - iz) <= 10
                ):

                    self.vehiculos_interseccion.append(otro)

        if self.vehiculos_interseccion:
            self.puede_entrar_interseccion = False

        # Comprobar que la salida de la interseccion este libre
        if (
            self.movimiento_elegido
            and self.movimiento is not None
            and self.interseccion_cercana is not None
            and self.interseccion_decidida
            == self.interseccion_cercana
        ):

            ix, iz = self.interseccion_cercana
            direcciones = ["+Z", "+X", "-Z", "-X"]
            indice = direcciones.index(self.direccion)

            candidatos = {
                "RECTO": self.direccion,
                "DERECHA": direcciones[(indice + 1) % 4],
                "IZQUIERDA": direcciones[(indice - 1) % 4]
            }

            direccion_salida = candidatos[self.movimiento]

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
                    self.salida_libre = False
                    break

    def solicitar_paso(self):
        if self.interseccion_cercana is None:
            return

        if self.distancia_interseccion > self.distancia_parada:
            return

        if not self.movimiento_elegido:
            return

        if self.movimiento is None:
            return

        # No solicitar otro permiso si ya existe una reserva
        if self.permiso_interseccion:
            return
        if self.interseccion_reservada is not None:
            return

        # Evitar solicitudes duplicadas
        if (
            self.interseccion_solicitada
            == self.interseccion_cercana
        ):
            return

        for interseccion in self.model.agentes_interseccion:
            if (
                interseccion.x,
                interseccion.z
            ) == self.interseccion_cercana:
                flujo = (
                    "VERTICAL"
                    if self.direccion in ("+Z", "-Z")
                    else "HORIZONTAL"
                )
                contenido = {
                    "direccion": self.direccion,
                    "movimiento": self.movimiento,
                    "flujo": flujo
                }

                self.enviar_mensaje(
                    interseccion,
                    "REQUEST",
                    contenido
                )

                self.interseccion_solicitada = (
                    self.interseccion_cercana
                )

                break

    def detectar_interseccion(self):

        self.interseccion_cercana = None
        self.distancia_interseccion = float("inf")
        self.en_interseccion = False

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
            if (
                distancia >= 0
                and distancia < self.distancia_interseccion
            ):
                self.distancia_interseccion = distancia
                self.interseccion_cercana = (ix, iz)

        self.en_interseccion = (
            self.distancia_interseccion <= 10
        )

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
        if self.interseccion_cercana is None:
            return False

        movimientos = self.obtener_movimientos_validos(
            self.interseccion_cercana
        )

        if not movimientos:
            self.movimiento = None
            self.movimiento_elegido = False
            return False

        self.movimiento = random.choice(movimientos)
        self.movimiento_elegido = True

        return True

    def iniciar_giro(self):
        direcciones = ["+Z", "+X", "-Z", "-X"]
        indice = direcciones.index(self.direccion)

        candidatos = {
            "RECTO": self.direccion,
            "DERECHA": direcciones[(indice + 1) % 4],
            "IZQUIERDA": direcciones[(indice - 1) % 4]
        }

        self.direccion_salida = candidatos[self.movimiento]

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
            self.longitud_entre_ejes
            / self.radio_giro_bicicleta
        )

        self.angulo_direccion = (
            math.degrees(delta) * self.sentido_giro
        )

        self.girando_bicicleta = True
        self.giro_completado = False

    def decidir(self):
        # Continuar un giro que ya fue iniciado
        if self.girando_bicicleta:
            self.velocidad = self.velocidad_maxima
            self.estado = "GIRANDO"
            return

        # Consultar el semaforo de la interseccion cercana
        if self.interseccion_cercana is not None:
            for interseccion in self.model.agentes_interseccion:
                if (
                    interseccion.x,
                    interseccion.z
                ) == self.interseccion_cercana:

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
            self.interseccion_cercana is not None
            and self.interseccion_cercana
            != self.interseccion_decidida
        ):

            self.interseccion_decidida = (
                self.interseccion_cercana
            )

            self.movimiento = None
            self.movimiento_elegido = False
            self.giro_completado = False

        # Elegir movimiento al aproximarse al cruce
        if (
            self.interseccion_cercana is not None
            and self.distancia_interseccion
            <= self.distancia_parada
            and not self.movimiento_elegido
        ):
            if not self.elegir_movimiento():
                self.velocidad = 0.0
                self.estado = "DETENIDO"
                return

            # Actualizar percepcion con el movimiento elegido
            self.percibir()

        # Comprobar el permiso de la interseccion
        if (
            self.interseccion_cercana is not None
            and self.distancia_interseccion
            <= self.distancia_parada
        ):
            propietario = self.model.reservas_interseccion.get(
                self.interseccion_cercana
            )

            if (
                propietario is not self
                or not self.permiso_interseccion
            ):

                self.velocidad = 0.0
                self.estado = "ESPERANDO"
                return

        # Respetar el semaforo antes de entrar
        if (
            self.interseccion_cercana is not None
            and self.distancia_interseccion
            <= self.distancia_parada
            and not self.en_interseccion
            and self.estado_semaforo in ("ROJO", "AMARILLO")
        ):
            self.velocidad = 0.0
            self.estado = "ESPERANDO"
            return

        # Comprobar que existe un movimiento valido
        if self.movimiento_elegido and self.movimiento is None:
            self.velocidad = 0.0
            self.estado = "DETENIDO"
            return

        # Iniciar el giro
        if (
            self.movimiento_elegido
            and self.movimiento in ("DERECHA", "IZQUIERDA")
            and self.distancia_interseccion <= 10
            and not self.giro_completado
            and self.permiso_interseccion
        ):
            self.iniciar_giro()
            self.velocidad = self.velocidad_maxima
            self.estado = "GIRANDO"
            return

        # Mantener distancia segura con otros vehiculos
        if self.distancia_delante <= self.distancia_segura:
            self.velocidad = 0.0
            self.estado = "DETENIDO"

        elif self.distancia_delante < self.distancia_sensor:
            proporcion = (
                self.distancia_delante - self.distancia_segura
            ) / (
                self.distancia_sensor - self.distancia_segura
            )

            self.velocidad = (
                self.velocidad_maxima * proporcion
            )

            self.estado = "REDUCIENDO"

        else:
            self.velocidad = self.velocidad_maxima
            self.estado = "AVANZANDO"

    def step(self):
        # Movimiento durante un giro
        if self.girando_bicicleta:
            delta = math.radians(self.angulo_direccion)

            curvatura = (
                math.tan(delta)
                / self.longitud_entre_ejes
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

                self.bloqueado = True
                self.girando_bicicleta = False
                self.velocidad = 0.0
                self.estado = "DETENIDO"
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

                self.estado = "AVANZANDO"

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

            self.bloqueado = True
            self.velocidad = 0.0
            self.estado = "DETENIDO"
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
        self.flujo_siguiente = None

        # Control de tiempos
        self.tiempo_fase = 0.0
        self.duracion_amarillo = 1.5

        self.tiempo_verde = 0.0
        self.duracion_verde_minima = 2.0

        # NUEVO: pesos para calcular prioridades
        self.peso_vehiculos = 2.0
        self.peso_espera = 1.0

        # NUEVO: memoria del ultimo flujo atendido
        self.ultimo_flujo_atendido = None

        # Comunicacion
        self.buzon = []
        self.solicitudes = []

        # Informacion del flujo vertical
        self.flujo_vertical = {
            "vehiculos": [],
            "tiempo_espera": 0.0
        }

        # Informacion del flujo horizontal
        self.flujo_horizontal = {
            "vehiculos": [],
            "tiempo_espera": 0.0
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
                and solicitud["carro"].interseccion_cercana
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

            if carro.interseccion_reservada is not None:
                continue

            if carro.permiso_interseccion:
                continue

            if not carro.salida_libre:
                continue

            if carro.distancia_delante <= carro.distancia_segura:
                continue

            solicitudes_validas.append(solicitud)

        # Si no hay solicitudes validas, esperar
        if not solicitudes_validas:
            return

        # Priorizar al vehiculo mas cercano a la interseccion
        solicitud_elegida = min(
            solicitudes_validas,
            key=lambda solicitud:
                solicitud["carro"].distancia_interseccion
        )

        carro = solicitud_elegida["carro"]
        flujo = solicitud_elegida["contenido"]["flujo"]

        # Conceder la reserva
        self.model.reservas_interseccion[
            (self.x, self.z)
        ] = carro

        solicitud_elegida["estado"] = "AUTORIZADA"
        self.ultimo_flujo_atendido = flujo

        if flujo == "VERTICAL":
            self.flujo_vertical["tiempo_espera"] = 0.0
        else:
            self.flujo_horizontal["tiempo_espera"] = 0.0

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
            propietario.entro_interseccion_reservada = True

        # Liberar cuando el carro haya salido
        elif propietario.entro_interseccion_reservada:

            del self.model.reservas_interseccion[
                (self.x, self.z)
            ]

            propietario.interseccion_reservada = None
            propietario.entro_interseccion_reservada = False
            propietario.interseccion_solicitada = None
            propietario.direccion_reservada = None
            propietario.permiso_interseccion = False

            print(
                f"Interseccion ({self.x}, {self.z}): "
                f"reserva liberada por el carro "
                f"{propietario.id}"
            )

    def calcular_prioridad(self, datos_flujo):
        cantidad = len(datos_flujo["vehiculos"])
        espera = datos_flujo["tiempo_espera"]

        # Formula de prioridad:
        # P = 2N + T

        prioridad = (
            self.peso_vehiculos * cantidad
            + self.peso_espera * espera
        )
        return prioridad

    def seleccionar_flujo(self):
        cantidad_vertical = len(
            self.flujo_vertical["vehiculos"]
        )

        cantidad_horizontal = len(
            self.flujo_horizontal["vehiculos"]
        )

        if cantidad_vertical == 0 and cantidad_horizontal == 0:
            return None
        if cantidad_horizontal == 0:
            return "VERTICAL"
        if cantidad_vertical == 0:
            return "HORIZONTAL"

        prioridad_vertical = self.calcular_prioridad(
            self.flujo_vertical
        )

        prioridad_horizontal = self.calcular_prioridad(
            self.flujo_horizontal
        )

        if prioridad_vertical > prioridad_horizontal:
            return "VERTICAL"
        elif prioridad_horizontal > prioridad_vertical:
            return "HORIZONTAL"

        if self.ultimo_flujo_atendido == "VERTICAL":
            return "HORIZONTAL"
        elif self.ultimo_flujo_atendido == "HORIZONTAL":
            return "VERTICAL"

        return self.flujo_actual or "VERTICAL"

    def actualizar_semaforos(self):
        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        # Acumular tiempo de luz verde
        if self.fase == "VERDE":
            self.tiempo_verde += self.model.dt_simulacion

        # 1. Mantener el verde mientras exista una reserva
        if propietario is not None:
            if propietario.direccion_reservada in ("+Z", "-Z"):
                self.flujo_actual = "VERTICAL"
            else:
                self.flujo_actual = "HORIZONTAL"

            self.fase = "VERDE"
            self.tiempo_fase = 0.0

        # 2. Completar la transicion amarilla
        elif self.fase == "AMARILLO":
            self.tiempo_fase += self.model.dt_simulacion
            if self.tiempo_fase >= self.duracion_amarillo:
                
                # Reevaluar la demanda al terminar el amarillo
                self.flujo_actual = self.seleccionar_flujo()
                self.flujo_siguiente = None
                if self.flujo_actual is None:
                    self.fase = "ROJO"
                else:
                    self.fase = "VERDE"

                self.tiempo_fase = 0.0
                self.tiempo_verde = 0.0

        # 3. Deliberar sobre el flujo que debe recibir el paso
        else:
            flujo_deseado = self.seleccionar_flujo()

            # No hay demanda vehicular
            if flujo_deseado is None:
                if self.flujo_actual is not None:
                    self.flujo_siguiente = None
                    self.fase = "AMARILLO"
                    self.tiempo_fase = 0.0

                else:
                    self.fase = "ROJO"
                    self.tiempo_fase = 0.0
                    self.tiempo_verde = 0.0

            # No existe un flujo activo
            elif self.flujo_actual is None:
                self.flujo_actual = flujo_deseado
                self.fase = "VERDE"
                self.tiempo_fase = 0.0
                self.tiempo_verde = 0.0

            # Cambiar el flujo si otro tiene mayor prioridad
            elif flujo_deseado != self.flujo_actual:
                datos_actuales = (
                    self.flujo_vertical
                    if self.flujo_actual == "VERTICAL"
                    else self.flujo_horizontal
                )

                # Respetar el tiempo minimo de verde
                if (
                    self.tiempo_verde
                    >= self.duracion_verde_minima
                    or not datos_actuales["vehiculos"]
                ):

                    prioridad_vertical = self.calcular_prioridad(
                        self.flujo_vertical
                    )

                    prioridad_horizontal = self.calcular_prioridad(
                        self.flujo_horizontal
                    )

                    print(
                        f"Interseccion ({self.x}, {self.z}) | "
                        f"Prioridad vertical: "
                        f"{prioridad_vertical:.2f} | "
                        f"Prioridad horizontal: "
                        f"{prioridad_horizontal:.2f} | "
                        f"Nuevo flujo: {flujo_deseado}"
                    )

                    self.flujo_siguiente = flujo_deseado

                    self.fase = "AMARILLO"

                    self.tiempo_fase = 0.0

        # 4. Actualizar los semaforos visuales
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
            "REDUCIENDO",
            "ESPERANDO"
        )

        vehiculos_fila = []

        propietario = self.model.reservas_interseccion.get(
            (self.x, self.z)
        )

        # Detectar vehiculos que se aproximan al cruce
        for carro in self.model.carros:

            # No contar vehiculos que ya tienen permiso
            if carro is propietario:
                continue
            if carro.permiso_interseccion:
                continue

            if (
                carro.interseccion_cercana == (self.x, self.z)
                and 0 <= carro.distancia_interseccion <= 45
            ):
                vehiculos_fila.append(carro)

        # Detectar vehiculos adicionales que forman una fila
        cambio = True

        while cambio:
            cambio = False

            for carro in self.model.carros:
                if carro is propietario:
                    continue
                if carro.permiso_interseccion:
                    continue
                if carro in vehiculos_fila:
                    continue

                if (
                    carro.interseccion_cercana == (self.x, self.z)
                    and carro.vehiculo_delante in vehiculos_fila
                    and carro.estado in estados_espera
                ):
                    vehiculos_fila.append(carro)
                    cambio = True

        # Clasificar los vehiculos por flujo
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

        # Acumular tiempo de demanda sin atender
        if self.flujo_vertical["vehiculos"]:
            self.flujo_vertical["tiempo_espera"] += (
                self.model.dt_simulacion
            )

        else:
            self.flujo_vertical["tiempo_espera"] = 0.0
        if self.flujo_horizontal["vehiculos"]:
            self.flujo_horizontal["tiempo_espera"] += (
                self.model.dt_simulacion
            )
        else:
            self.flujo_horizontal["tiempo_espera"] = 0.0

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

    def obtener_sentido_calle(self, x, z):
        if x in self.centros_x:
            indice = self.centros_x.index(x)
            return (
                "+Z"
                if indice % 2 == 0
                else "-Z"
            )

        if z in self.centros_z:
            indice = self.centros_z.index(z)
            return (
                "-X"
                if indice % 2 == 0
                else "+X"
            )

        return None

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

if __name__ == "__main__":
    modelo = ModeloTrafico()
    modelo.run(steps=300)

    for carro in modelo.carros:
        print(
            f"Carro {carro.id}: "
            f"Posicion=({carro.x:.2f}, {carro.z:.2f}), "
            f"Direccion={carro.direccion}, "
            f"Interseccion={carro.interseccion_cercana}, "
            f"Distancia={carro.distancia_interseccion:.2f}, "
            f"En interseccion={carro.en_interseccion}"
        )