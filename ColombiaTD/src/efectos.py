"""Efectos visuales ligeros, sin dependencias ni reproducción de audio."""

from __future__ import annotations

import math
import random

import pygame


CALIDAD_FOTOGRAMAS = {"baja": 4, "media": 6, "alta": 8}
CALIDAD_PARTICULAS = {"baja": 5, "media": 9, "alta": 14}
COLORES_CONFETI = (
    (255, 207, 63),
    (34, 160, 95),
    (55, 180, 230),
    (240, 80, 80),
)


class EfectoTemporal:
    """Sprite visual con fotogramas precalculados de escala y opacidad."""

    def __init__(
        self,
        posicion: pygame.Vector2,
        sprite: pygame.Surface,
        duracion: float = 0.35,
        calidad: str = "alta",
    ):
        self.posicion = pygame.Vector2(posicion)
        self.duracion = max(0.01, float(duracion))
        self.tiempo_restante = self.duracion
        cantidad = CALIDAD_FOTOGRAMAS.get(calidad, CALIDAD_FOTOGRAMAS["alta"])
        ancho, alto = sprite.get_size()
        self.fotogramas = []
        for indice in range(cantidad):
            progreso = indice / max(1, cantidad - 1)
            escala = 0.78 + progreso * 0.48
            fotograma = pygame.transform.smoothscale(
                sprite,
                (max(1, round(ancho * escala)), max(1, round(alto * escala))),
            )
            fotograma.set_alpha(round(255 * (1 - 0.78 * progreso)))
            self.fotogramas.append(fotograma)

    def actualizar(self, delta_tiempo: float) -> bool:
        self.tiempo_restante -= delta_tiempo
        return self.tiempo_restante <= 0

    def dibujar(self, superficie: pygame.Surface) -> None:
        progreso = 1 - max(0.0, self.tiempo_restante) / self.duracion
        indice = min(
            len(self.fotogramas) - 1,
            int(progreso * len(self.fotogramas)),
        )
        fotograma = self.fotogramas[indice]
        superficie.blit(
            fotograma,
            fotograma.get_rect(
                center=(round(self.posicion.x), round(self.posicion.y))
            ),
        )


class ParticulaVisual:
    """Partícula geométrica con movimiento, gravedad y vida limitada."""

    def __init__(
        self,
        posicion: pygame.Vector2 | tuple[float, float],
        velocidad: pygame.Vector2 | tuple[float, float],
        color: tuple[int, int, int],
        duracion: float,
        radio: int = 3,
        gravedad: float = 0.0,
        cuadrada: bool = False,
    ):
        self.posicion = pygame.Vector2(posicion)
        self.velocidad = pygame.Vector2(velocidad)
        self.color = color
        self.duracion = max(0.05, duracion)
        self.tiempo_restante = self.duracion
        self.radio = max(1, radio)
        self.gravedad = gravedad
        self.cuadrada = cuadrada

    def actualizar(self, delta_tiempo: float) -> bool:
        self.tiempo_restante -= delta_tiempo
        self.velocidad.y += self.gravedad * delta_tiempo
        self.posicion += self.velocidad * delta_tiempo
        return self.tiempo_restante <= 0

    def dibujar(self, superficie: pygame.Surface) -> None:
        opacidad = max(0.0, min(1.0, self.tiempo_restante / self.duracion))
        color = tuple(round(componente * opacidad) for componente in self.color)
        centro = (round(self.posicion.x), round(self.posicion.y))
        if self.cuadrada:
            pygame.draw.rect(
                superficie,
                color,
                pygame.Rect(
                    centro[0] - self.radio,
                    centro[1] - self.radio,
                    self.radio * 2,
                    self.radio * 2,
                ),
                border_radius=2,
            )
        else:
            pygame.draw.circle(superficie, color, centro, self.radio)


class EfectoImpacto:
    """Destello circular barato para indicar que un proyectil causó daño."""

    def __init__(self, posicion: pygame.Vector2):
        self.posicion = pygame.Vector2(posicion)
        self.duracion = 0.18
        self.tiempo_restante = self.duracion

    def actualizar(self, delta_tiempo: float) -> bool:
        self.tiempo_restante -= delta_tiempo
        return self.tiempo_restante <= 0

    def dibujar(self, superficie: pygame.Surface) -> None:
        progreso = 1 - max(0.0, self.tiempo_restante) / self.duracion
        radio = 4 + round(12 * progreso)
        pygame.draw.circle(
            superficie,
            (255, round(240 * (1 - progreso)), 125),
            (round(self.posicion.x), round(self.posicion.y)),
            radio,
            width=2,
        )


class Explosion(EfectoTemporal):
    """Explosión caricaturesca con partículas opcionales y cantidad acotada."""

    def __init__(
        self,
        posicion: pygame.Vector2,
        sprite: pygame.Surface,
        calidad: str = "alta",
        particulas_activas: bool = True,
    ):
        super().__init__(posicion, sprite, 0.42, calidad)
        cantidad = (
            CALIDAD_PARTICULAS.get(calidad, CALIDAD_PARTICULAS["alta"])
            if particulas_activas
            else 0
        )
        self.particulas = []
        for indice in range(cantidad):
            angulo = math.tau * indice / max(1, cantidad)
            velocidad = pygame.Vector2(math.cos(angulo), math.sin(angulo))
            velocidad *= 45 + (indice % 3) * 12
            color = (255, 214, 75) if indice % 2 else (250, 92, 82)
            self.particulas.append(
                ParticulaVisual(
                    posicion,
                    velocidad,
                    color,
                    0.28 + (indice % 3) * 0.07,
                    radio=2 + indice % 2,
                )
            )

    def actualizar(self, delta_tiempo: float) -> bool:
        efecto_terminado = super().actualizar(delta_tiempo)
        self.particulas = [
            particula
            for particula in self.particulas
            if not particula.actualizar(delta_tiempo)
        ]
        return efecto_terminado and not self.particulas

    def dibujar(self, superficie: pygame.Surface) -> None:
        super().dibujar(superficie)
        for particula in self.particulas:
            particula.dibujar(superficie)


class TextoFlotante:
    """Texto de recompensa que asciende y desaparece sin crear fuentes por cuadro."""

    def __init__(
        self,
        texto: str,
        posicion: pygame.Vector2 | tuple[float, float],
        fuente: pygame.font.Font,
        color: tuple[int, int, int] = (255, 220, 90),
        duracion: float = 0.8,
    ):
        self.posicion = pygame.Vector2(posicion)
        self.imagen = fuente.render(texto, True, color)
        self.duracion = duracion
        self.tiempo_restante = duracion

    def actualizar(self, delta_tiempo: float) -> bool:
        self.tiempo_restante -= delta_tiempo
        self.posicion.y -= 24 * delta_tiempo
        return self.tiempo_restante <= 0

    def dibujar(self, superficie: pygame.Surface) -> None:
        opacidad = round(
            255 * max(0.0, min(1.0, self.tiempo_restante / self.duracion))
        )
        self.imagen.set_alpha(opacidad)
        superficie.blit(
            self.imagen,
            self.imagen.get_rect(
                center=(round(self.posicion.x), round(self.posicion.y))
            ),
        )


class ConfetiVisual:
    """Lluvia breve de confeti para la pantalla de victoria."""

    def __init__(self, calidad: str = "alta"):
        cantidad = {"baja": 24, "media": 42, "alta": 64}.get(calidad, 64)
        self.particulas = []
        for _ in range(cantidad):
            posicion = (random.randrange(0, 1280), random.randrange(-220, 0))
            velocidad = (random.uniform(-35, 35), random.uniform(35, 115))
            self.particulas.append(
                ParticulaVisual(
                    posicion,
                    velocidad,
                    random.choice(COLORES_CONFETI),
                    random.uniform(2.2, 4.0),
                    radio=random.randrange(3, 6),
                    gravedad=30,
                    cuadrada=True,
                )
            )

    def actualizar(self, delta_tiempo: float) -> bool:
        self.particulas = [
            particula
            for particula in self.particulas
            if not particula.actualizar(delta_tiempo)
        ]
        return not self.particulas

    def dibujar(self, superficie: pygame.Surface) -> None:
        for particula in self.particulas:
            particula.dibujar(superficie)
