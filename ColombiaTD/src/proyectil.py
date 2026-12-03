import math

import pygame
import pymunk

from src.defensor import Defensor
from src.globo import Globo


COLISION_GLOBO = 1
COLISION_PROYECTIL = 2


class Proyectil:
    """Proyectil cinemático con sensor Pymunk, sin respuesta física al impacto."""

    def __init__(
        self,
        origen: pygame.Vector2,
        objetivo: Globo,
        defensor: Defensor,
        recursos: dict[str, pygame.Surface],
        espacio: pymunk.Space,
    ):
        """Crea un sensor móvil apuntado hacia el objetivo elegido."""
        self.posicion_inicial = pygame.Vector2(origen)
        direccion = objetivo.posicion - self.posicion_inicial
        if direccion.length_squared() == 0:
            direccion = pygame.Vector2(1, 0)
        direccion = direccion.normalize()

        self.danio = defensor.danio
        self.radio_danio_area = defensor.radio_danio_area
        self.radio_colision = defensor.radio_colision_proyectil
        self.fraccion_ralentizacion = defensor.fraccion_ralentizacion
        self.duracion_ralentizacion = defensor.duracion_ralentizacion
        self.max_objetivos = defensor.max_objetivos_proyectil
        self.defensor_origen = defensor
        self.globos_impactados: set[Globo] = set()
        self.impactado = False
        self.tiempo_vida = 3.0
        self.ancho_mapa = 960
        self.alto_mapa = 720
        self.sprite = self._orientar_sprite(
            recursos[defensor.proyectil_key], direccion
        )

        self.cuerpo = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        self.cuerpo.position = tuple(self.posicion_inicial)
        self.cuerpo.velocity = tuple(direccion * defensor.velocidad_proyectil)
        self.forma = pymunk.Circle(self.cuerpo, self.radio_colision)
        self.forma.sensor = True
        self.forma.collision_type = COLISION_PROYECTIL
        espacio.add(self.cuerpo, self.forma)

    def registrar_impacto(self, globo: Globo) -> bool:
        """Registra un objetivo distinto y señala si el proyectil ya terminó."""
        if self.impactado or globo in self.globos_impactados:
            return False
        self.globos_impactados.add(globo)
        if self.radio_danio_area or len(self.globos_impactados) >= self.max_objetivos:
            self.impactado = True
        return True

    @property
    def posicion(self) -> pygame.Vector2:
        """Expone la posición actual del cuerpo en coordenadas Pygame."""
        return pygame.Vector2(self.cuerpo.position.x, self.cuerpo.position.y)

    def actualizar(self, delta_tiempo: float) -> bool:
        """Avanza su tiempo de vida; retorna True si debe retirarse."""
        self.tiempo_vida -= delta_tiempo
        x, y = self.cuerpo.position
        fuera_del_mapa = not (0 <= x <= self.ancho_mapa and 0 <= y <= self.alto_mapa)
        return self.impactado or fuera_del_mapa or self.tiempo_vida <= 0

    def dibujar(self, superficie: pygame.Surface) -> None:
        """Dibuja el sprite orientado en la posición física actual."""
        centro = self.posicion
        superficie.blit(
            self.sprite,
            self.sprite.get_rect(center=(round(centro.x), round(centro.y))),
        )

    def dibujar_sensor(self, superficie: pygame.Surface) -> None:
        """Muestra el radio del sensor cuando la depuración está activa."""
        centro = self.posicion
        pygame.draw.circle(
            superficie,
            (255, 75, 235),
            (round(centro.x), round(centro.y)),
            round(self.radio_colision),
            width=1,
        )

    @staticmethod
    def _orientar_sprite(
        sprite: pygame.Surface, direccion: pygame.Vector2
    ) -> pygame.Surface:
        """Orienta una sola vez el sprite según la dirección de vuelo."""
        angulo = -math.degrees(math.atan2(direccion.y, direccion.x))
        return pygame.transform.rotate(sprite, angulo)

