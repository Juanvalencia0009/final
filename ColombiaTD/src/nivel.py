import json
from pathlib import Path
from typing import Any

import pygame


class Nivel:
    """Mapa, ruta de globos y configuración de las oleadas del nivel."""

    def __init__(
        self,
        configuracion: dict[str, Any],
        imagen: pygame.Surface,
        imagen_mascara: pygame.Surface,
    ):
        self.identificador = configuracion["id"]
        self.nombre = configuracion["nombre"]
        self.dificultad = configuracion["dificultad"]
        self.ancho = configuracion["ancho"]
        self.alto = configuracion["alto"]
        self.vidas_iniciales = configuracion["vidas"]
        self.monedas_iniciales = configuracion["monedas"]
        self.trayectoria = tuple(
            (int(x), int(y)) for x, y in configuracion["trayectoria"]
        )
        self.oleadas = tuple(configuracion["oleadas"])
        self.imagen = imagen
        self.imagen_mascara = imagen_mascara
        self.mascara_permitida = pygame.mask.from_threshold(
            imagen_mascara, (255, 255, 255), (1, 1, 1)
        )
        self.mascara_prohibida = pygame.mask.Mask(
            imagen_mascara.get_size(), fill=True
        )
        self.mascara_prohibida.erase(self.mascara_permitida, (0, 0))
        self._huellas: dict[int, pygame.mask.Mask] = {}
        self._capa_mascara_debug = self._crear_capa_mascara_debug()
        self._validar()

    @classmethod
    def cargar(cls, ruta: Path, imagen: pygame.Surface) -> "Nivel":
        """Carga la configuración JSON y valida que corresponda al mapa visible."""
        with ruta.open(encoding="utf-8") as archivo:
            configuracion = json.load(archivo)
        if not isinstance(configuracion, dict):
            raise ValueError(f"La configuración del nivel debe ser un objeto: {ruta}")
        ruta_mascara = ruta.parent.parent / configuracion["mascara"]
        imagen_mascara = pygame.image.load(str(ruta_mascara)).convert()
        return cls(configuracion, imagen, imagen_mascara)

    def _validar(self) -> None:
        if (
            not isinstance(self.identificador, int)
            or isinstance(self.identificador, bool)
            or not 1 <= self.identificador <= 4
        ):
            raise ValueError(f"Identificador de nivel inválido: {self.identificador}")
        if self.imagen.get_size() != (self.ancho, self.alto):
            raise ValueError(
                f"El mapa de {self.nombre} debe medir "
                f"{self.ancho}x{self.alto}; mide {self.imagen.get_width()}x"
                f"{self.imagen.get_height()}."
            )
        if self.imagen_mascara.get_size() != self.imagen.get_size():
            raise ValueError(
                f"La máscara de {self.nombre} debe medir "
                f"{self.ancho}x{self.alto}; mide "
                f"{self.imagen_mascara.get_width()}x"
                f"{self.imagen_mascara.get_height()}."
            )
        if len(self.trayectoria) < 2:
            raise ValueError(f"El nivel {self.nombre} requiere al menos dos waypoints.")
        if any(
            not 0 <= x <= self.ancho or not 0 <= y < self.alto
            for x, y in self.trayectoria
        ):
            raise ValueError(f"Hay waypoints fuera del mapa de {self.nombre}.")
        cantidad_oleadas = (5, 8, 10, 12)[self.identificador - 1]
        if len(self.oleadas) != cantidad_oleadas:
            raise ValueError(
                f"El nivel {self.nombre} debe tener {cantidad_oleadas} oleadas."
            )
        for numero, oleada in enumerate(self.oleadas, start=1):
            enemigos = oleada.get("enemigos", {})
            if not isinstance(enemigos, dict) or not enemigos:
                raise ValueError(f"La oleada {numero} de {self.nombre} está vacía.")
            if any(
                tipo not in (
                    "guerrillero",
                    "eln",
                    "colombia",
                    "ana_lucia",
                    "corrupto_premium",
                    "caos_nacional",
                )
                or not isinstance(cantidad, int)
                or isinstance(cantidad, bool)
                or cantidad < 0
                for tipo, cantidad in enemigos.items()
            ):
                raise ValueError(f"Composición inválida en oleada {numero}.")
            incluye_jefe = enemigos.get("caos_nacional", 0) > 0
            if incluye_jefe and not (
                self.identificador == 4
                and numero == len(self.oleadas)
                and enemigos["caos_nacional"] == 1
            ):
                raise ValueError("El jefe solo puede aparecer una vez en la oleada 12.")
        if self.identificador == 4 and (
            self.oleadas[-1]["enemigos"].get("caos_nacional") != 1
        ):
            raise ValueError("La oleada 12 del Capitolio debe incluir al jefe.")
    def dibujar(self, superficie: pygame.Surface) -> None:
        superficie.blit(self.imagen, (0, 0))

    def validar_huella(
        self,
        posicion: tuple[float, float] | pygame.Vector2,
        radio_defensor: float,
    ) -> tuple[bool, str]:
        """Comprueba con la máscara que la huella circular quepa en el mapa."""
        centro_x, centro_y = (round(float(coordenada)) for coordenada in posicion)
        radio = max(1, round(radio_defensor))
        if (
            centro_x - radio < 0
            or centro_y - radio < 0
            or centro_x + radio >= self.ancho
            or centro_y + radio >= self.alto
        ):
            return False, "Fuera del mapa."

        if self.mascara_permitida.get_at((centro_x, centro_y)) == 0:
            return False, "Zona prohibida según la máscara."

        huella = self._obtener_huella(radio)
        if self.mascara_prohibida.overlap_area(
            huella, (centro_x - radio, centro_y - radio)
        ):
            return False, "Espacio insuficiente para la base."
        return True, ""

    @staticmethod
    def _crear_huella(radio: int) -> pygame.mask.Mask:
        superficie = pygame.Surface(
            (radio * 2 + 1, radio * 2 + 1), pygame.SRCALPHA
        )
        pygame.draw.circle(
            superficie, (255, 255, 255, 255), (radio, radio), radio
        )
        return pygame.mask.from_surface(superficie)

    def _obtener_huella(self, radio: int) -> pygame.mask.Mask:
        if radio not in self._huellas:
            self._huellas[radio] = self._crear_huella(radio)
        return self._huellas[radio]

    def _crear_capa_mascara_debug(self) -> pygame.Surface:
        capa = pygame.Surface(self.imagen_mascara.get_size(), pygame.SRCALPHA)
        return self.mascara_permitida.to_surface(
            setcolor=(45, 235, 105, 92),
            unsetcolor=(240, 45, 45, 72),
            surface=capa,
        )

    def dibujar_mascara_debug(self, superficie: pygame.Surface) -> None:
        """Superpone permitidos/prohibidos y la ruta sobre el mapa original."""
        superficie.blit(self._capa_mascara_debug, (0, 0))
        puntos = list(self.trayectoria)
        pygame.draw.lines(superficie, (45, 225, 255), False, puntos, 3)
        for x, y in puntos:
            pygame.draw.circle(superficie, (255, 242, 105), (x, y), 5)
