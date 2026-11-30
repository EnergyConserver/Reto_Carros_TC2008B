import math
import numpy as np
from OpenGL.GL import glPushMatrix, glPopMatrix, glMultMatrixf, glTranslatef, glRotatef, glScalef

class Carro:
    def __init__(self, dim, vel, Scale, inicio=None):
        self.DimBoard = dim
        self.vel = float(vel)
        self.Scale = Scale

        self.Position = list(inicio or (155.0, 3.1, 80.0))
        self.Body_Ry = 0.0
        self.component = []

        # Comunicación con AgentPy
        self.buzon = []
        self.instruccion = "DETENERSE"
        self.estado = "DETENIDO"

        # Parámetros del movimiento
        self.radio_giro = 10.0
        self.angulo_giro_restante = 0.0
        self.direccion_giro = 1.0
        
        self.angulo_ruedas = 0.0
        self.radio_rueda = 0.7
        self.angulo_direccion = 0.0
        self.distancia_entre_ejes = 3.0

        self.centro_FL = None
        self.centro_FR = None
        self.centro_TR = None

    def getComponents(self, componentes):
        self.component = componentes

    def actualizar_ruedas(self, distancia):
        radio_real = self.radio_rueda * self.Scale
        self.angulo_ruedas -= math.degrees(
            distancia / radio_real
        )
        self.angulo_ruedas %= 360.0

    # MOVIMIENTO
    def update(self, agente):
        # 1. Calcular distancia recorrida respecto a la posición anterior
        dx = agente.x - self.Position[0]
        dz = agente.z - self.Position[2]
        distancia = math.hypot(dx, dz)

        # 2. Animar rodamiento de ruedas según distancia física recorrida
        if distancia > 0.0001:
            self.actualizar_ruedas(distancia)

        # 3. Sincronizar posición 3D (Y fija a 3.1 para altura de chasis)
        self.Position[0] = agente.x
        self.Position[1] = 3.1
        self.Position[2] = agente.z

        # 4. Sincronizar ángulo del cuerpo y dirección de llantas delanteras
        self.Body_Ry = agente.angulo
        self.angulo_direccion = agente.angulo_direccion
    
    # RENDERIZADO

    def draw(self):
        if len(self.component) != 4:
            return

        glPushMatrix()

        theta = math.radians(self.Body_Ry)

        sx = self.Scale
        sy = self.Scale
        sz = self.Scale

        tx, ty, tz = self.Position

        matriz = np.array([
            [sx * math.cos(theta), 0, sz * math.sin(theta), tx],
            [0, sy, 0, ty],
            [-sx * math.sin(theta), 0, sz * math.cos(theta), tz],
            [0, 0, 0, 1]
        ], dtype=np.float32)

        glMultMatrixf(np.ascontiguousarray(matriz.T))

        # Carrocería
        self.component[0].render()

        # Ruedas delanteras
        for centro, componente in (
            (self.centro_FL, self.component[1]),
            (self.centro_FR, self.component[2])
        ):
            glPushMatrix()

            if centro is not None:
                cx, cy, cz = centro

                theta = math.radians(self.angulo_direccion)
                phi = math.radians(self.angulo_ruedas)

                matriz_rueda = np.array([
                    [
                        (math.cos(theta + phi) + math.cos(theta - phi)) / 2,
                        (-math.sin(theta + phi) + math.sin(theta - phi)) / 2,
                        math.sin(theta),
                        (2*cx - cx*math.cos(theta + phi) - cx*math.cos(theta - phi)
                        - 2*cz*math.sin(theta) + cy*math.sin(theta + phi)
                        - cy*math.sin(theta - phi)) / 2
                    ],
                    [
                        math.sin(phi),
                        math.cos(phi),
                        0,
                        cy - cy*math.cos(phi) - cx*math.sin(phi)
                    ],
                    [
                        (-math.sin(theta + phi) - math.sin(theta - phi)) / 2,
                        (-math.cos(theta + phi) + math.cos(theta - phi)) / 2,
                        math.cos(theta),
                        (2*cz - 2*cz*math.cos(theta) + cy*math.cos(theta + phi)
                        - cy*math.cos(theta - phi) + cx*math.sin(theta + phi)
                        + cx*math.sin(theta - phi)) / 2
                    ],
                    [0, 0, 0, 1]
                ], dtype=np.float32)

                glMultMatrixf(np.ascontiguousarray(matriz_rueda.T))

            componente.render()

            glPopMatrix()

        # Rueda trasera
        glPushMatrix()

        if self.centro_TR is not None:
            cx, cy, cz = self.centro_TR

            theta = math.radians(self.angulo_ruedas)

            matriz_rueda = np.array([
                [
                    math.cos(theta), -math.sin(theta), 0,
                    cx - cx * math.cos(theta) + cy * math.sin(theta)
                ],
                [
                    math.sin(theta), math.cos(theta), 0,
                    cy - cy * math.cos(theta) - cx * math.sin(theta)
                ],
                [0, 0, 1, 0],
                [0, 0, 0, 1]
            ], dtype=np.float32)

            glMultMatrixf(np.ascontiguousarray(matriz_rueda.T))

        self.component[3].render()

        glPopMatrix()
        glPopMatrix()
