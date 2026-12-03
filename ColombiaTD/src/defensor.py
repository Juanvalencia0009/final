from typing import Any

import pygame

from src.globo import Globo


CONFIGURACIONES_DEFENSOR: dict[str, dict[str, Any]] = {
    "abelardo": {
        "nombre_personaje": "Abelardo",
        "sprite_key": "sprite_defensor_abelardo",
        "icono_key": "icono_defensor_abelardo",
        "niveles": (
            {
                "nombre": "El abogado",
                "precio_inicial": 150,
                "danio": 2,
                "alcance": 140,
                "ataques_por_segundo": 1.0,
                "proyectil_key": "sprite_proyectil_billete",
                "velocidad_proyectil": 360.0,
                "radio_colision_proyectil": 9.0,
            },
            {
                "nombre": "El millonario",
                "costo_mejora": 200,
                "danio": 4,
                "alcance": 160,
                "ataques_por_segundo": 1.5,
                "proyectil_key": "sprite_proyectil_fajo",
                "velocidad_proyectil": 380.0,
                "radio_colision_proyectil": 9.0,
            },
            {
                "nombre": "Modo Tigre",
                "costo_mejora": 400,
                "danio": 6,
                "alcance": 190,
                "ataques_por_segundo": 2.0,
                "proyectil_key": "sprite_proyectil_fajo",
                "velocidad_proyectil": 400.0,
                "radio_colision_proyectil": 9.0,
                "habilidad": "Rugido",
                "danio_habilidad": 5,
                "recarga_habilidad": 8.0,
            },
        ),
    },
    "petro": {
        "nombre_personaje": "Petro",
        "sprite_key": "sprite_defensor_petro",
        "icono_key": "icono_defensor_petro",
        "niveles": (
            {
                "nombre": "El orador",
                "precio_inicial": 250,
                "danio": 1,
                "alcance": 170,
                "ataques_por_segundo": 0.8,
                "proyectil_key": "sprite_proyectil_onda",
                "velocidad_proyectil": 320.0,
                "radio_danio_area": 58.0,
                "radio_colision_proyectil": 15.0,
            },
            {
                "nombre": "Discurso presidencial",
                "costo_mejora": 300,
                "danio": 2,
                "alcance": 200,
                "ataques_por_segundo": 1.0,
                "proyectil_key": "sprite_proyectil_onda_expansiva",
                "velocidad_proyectil": 340.0,
                "radio_danio_area": 58.0,
                "radio_colision_proyectil": 15.0,
            },
            {
                "nombre": "Discurso infinito",
                "costo_mejora": 500,
                "danio": 3,
                "alcance": 230,
                "ataques_por_segundo": 1.5,
                "proyectil_key": "sprite_proyectil_onda_expansiva",
                "velocidad_proyectil": 360.0,
                "radio_danio_area": 58.0,
                "radio_colision_proyectil": 15.0,
                "fraccion_ralentizacion": 0.4,
                "duracion_ralentizacion": 3.0,
            },
        ),
    },
    "uribe": {
        "nombre_personaje": "Uribe",
        "sprite_key": "sprite_defensor_uribe",
        "icono_key": "icono_defensor_uribe",
        "niveles": (
            {
                "nombre": "El madrugador",
                "precio_inicial": 350,
                "danio": 1,
                "alcance": 120,
                "ataques_por_segundo": 3.0,
                "proyectil_key": "sprite_proyectil_motosierra",
                "velocidad_proyectil": 430.0,
                "radio_colision_proyectil": 12.0,
            },
            {
                "nombre": "Motosierra doble",
                "costo_mejora": 350,
                "danio": 2,
                "alcance": 140,
                "ataques_por_segundo": 4.0,
                "proyectil_key": "sprite_proyectil_motosierra_mejorada",
                "velocidad_proyectil": 460.0,
                "radio_colision_proyectil": 12.0,
            },
            {
                "nombre": "Motosierra legendaria",
                "costo_mejora": 600,
                "danio": 3,
                "alcance": 160,
                "ataques_por_segundo": 5.0,
                "proyectil_key": "sprite_proyectil_motosierra_mejorada",
                "velocidad_proyectil": 480.0,
                "radio_colision_proyectil": 12.0,
                "max_objetivos_proyectil": 3,
            },
        ),
    },
}


def configuracion_defensor(tipo: str, nivel: int = 1) -> dict[str, Any]:
    """Obtiene los datos centrales de un nivel de defensor."""
    configuracion = CONFIGURACIONES_DEFENSOR[tipo]
    return configuracion["niveles"][nivel - 1]


class Defensor:
    """Base para los personajes que detectan globos y atacan automáticamente."""

    RADIO_HUELLA_DEFENSOR = 18
    RADIO_SELECCION = 36
    tipo = ""

    def __init__(self, posicion: tuple[float, float], recursos: dict):
        """Prepara los recursos y temporizadores del defensor."""
        self.posicion = pygame.Vector2(posicion)
        configuracion_personaje = CONFIGURACIONES_DEFENSOR[self.tipo]
        self.nombre_personaje = configuracion_personaje["nombre_personaje"]
        self.sprite = recursos[configuracion_personaje["sprite_key"]]
        self.sprite_previo = self.sprite.copy()
        self.sprite_previo.set_alpha(120)
        self.icono = recursos[configuracion_personaje["icono_key"]]
        self.radio_huella = self.RADIO_HUELLA_DEFENSOR
        self.nivel_mejora = 1
        self.precio_inicial = int(configuracion_defensor(self.tipo)["precio_inicial"])
        self.inversion_total = self.precio_inicial
        self.temporizador_ataque = 0.0
        self.temporizador_habilidad = 0.0
        self.tiempo_retroceso = 0.0
        self.vector_retroceso = pygame.Vector2()
        self._cargar_estadisticas(configuracion_defensor(self.tipo))

    @property
    def siguiente_mejora(self) -> dict[str, Any] | None:
        """Devuelve la configuración de mejora o None al nivel máximo."""
        niveles = CONFIGURACIONES_DEFENSOR[self.tipo]["niveles"]
        if self.nivel_mejora >= len(niveles):
            return None
        return niveles[self.nivel_mejora]

    @property
    def costo_siguiente_mejora(self) -> int | None:
        mejora = self.siguiente_mejora
        return None if mejora is None else int(mejora["costo_mejora"])

    @property
    def nivel_maximo(self) -> int:
        return len(CONFIGURACIONES_DEFENSOR[self.tipo]["niveles"])

    @property
    def tiempo_recarga_habilidad(self) -> float | None:
        if self.recarga_habilidad <= 0:
            return None
        return max(0.0, self.recarga_habilidad - self.temporizador_habilidad)

    @property
    def estado_habilidad(self) -> str:
        if self.habilidad:
            restante = self.tiempo_recarga_habilidad or 0
            return f"{self.habilidad}: listo" if restante == 0 else (
                f"{self.habilidad}: {restante:.1f} s"
            )
        if self.fraccion_ralentizacion:
            porcentaje = round(self.fraccion_ralentizacion * 100)
            return f"Ralentiza {porcentaje}% / {self.duracion_ralentizacion:g} s"
        if self.max_objetivos_proyectil > 1:
            return f"Perfora hasta {self.max_objetivos_proyectil} globos"
        if self.radio_danio_area:
            return "Daño en área"
        return "Ataque individual"

    def mejorar(self) -> int | None:
        """Aplica una mejora y retorna su costo; no altera el saldo del jugador."""
        mejora = self.siguiente_mejora
        if mejora is None:
            return None
        costo = int(mejora["costo_mejora"])
        self.nivel_mejora += 1
        self.inversion_total += costo
        self.temporizador_ataque = 0.0
        self.temporizador_habilidad = 0.0
        self._cargar_estadisticas(mejora)
        return costo

    def detectar_enemigo(self, enemigos: list[Globo]) -> Globo | None:
        """Devuelve el globo más avanzado que esté dentro del alcance."""
        objetivos = (
            globo
            for globo in enemigos
            if not globo.terminado
            and not globo.destruido
            and self.posicion.distance_to(globo.posicion) <= self.alcance
        )
        return max(objetivos, key=lambda globo: globo.progreso_ruta, default=None)

    def atacar_automaticamente(
        self, enemigos: list[Globo], delta_tiempo: float
    ) -> Globo | None:
        """Retorna el objetivo cuando vence el intervalo de ataque."""
        if delta_tiempo < 0:
            raise ValueError("El delta time no puede ser negativo.")

        objetivo = self.detectar_enemigo(enemigos)
        self.temporizador_ataque += delta_tiempo
        if objetivo is None:
            self.temporizador_ataque = min(
                self.temporizador_ataque, self.intervalo_ataque
            )
            return None
        if self.temporizador_ataque < self.intervalo_ataque:
            return None

        self.temporizador_ataque %= self.intervalo_ataque
        return objetivo

    def actualizar_habilidad(
        self, enemigos: list[Globo], delta_tiempo: float
    ) -> list[Globo]:
        """Actualiza las habilidades automáticas; la base no tiene ninguna."""
        return []

    def iniciar_animacion_ataque(self, objetivo: pygame.Vector2) -> None:
        direccion_retroceso = self.posicion - objetivo
        if direccion_retroceso.length_squared() == 0:
            direccion_retroceso.update(0, -1)
        else:
            direccion_retroceso = direccion_retroceso.normalize()
        self.vector_retroceso = direccion_retroceso
        self.tiempo_retroceso = 0.16

    def actualizar_animacion(self, delta_tiempo: float) -> None:
        self.tiempo_retroceso = max(0.0, self.tiempo_retroceso - delta_tiempo)

    def dibujar(
        self,
        superficie: pygame.Surface,
        posicion: tuple[float, float] | None = None,
        vista_previa: bool = False,
    ) -> None:
        """Dibuja el personaje o su versión translúcida de previsualización."""
        centro = (
            self.posicion.copy()
            if posicion is None
            else pygame.Vector2(posicion)
        )
        sprite = self.sprite_previo if vista_previa else self.sprite
        retroceso = (
            self.vector_retroceso
            * (4 * self.tiempo_retroceso / 0.16)
            if not vista_previa and self.tiempo_retroceso > 0
            else pygame.Vector2()
        )
        centro += retroceso
        superficie.blit(
            sprite,
            sprite.get_rect(center=(round(centro.x), round(centro.y))),
        )

    def dibujar_radio(
        self,
        superficie: pygame.Surface,
        posicion: tuple[float, float] | pygame.Vector2,
        valido: bool = True,
    ) -> None:
        """Dibuja el alcance del personaje con el color de validez indicado."""
        radio = self._radios["valido" if valido else "invalido"]
        centro = pygame.Vector2(posicion)
        superficie.blit(
            radio,
            radio.get_rect(center=(round(centro.x), round(centro.y))),
        )

    def dibujar_radio_debug(self, superficie: pygame.Surface) -> None:
        """Dibuja el contorno del alcance durante la depuración."""
        pygame.draw.circle(
            superficie,
            (60, 220, 110),
            (round(self.posicion.x), round(self.posicion.y)),
            round(self.alcance),
            width=1,
        )

    def _cargar_estadisticas(self, configuracion: dict[str, Any]) -> None:
        """Actualiza estadísticas y efectos a partir del nivel configurado."""
        self.nombre = configuracion["nombre"]
        self.danio = int(configuracion["danio"])
        self.alcance = int(configuracion["alcance"])
        self.ataques_por_segundo = float(configuracion["ataques_por_segundo"])
        self.intervalo_ataque = 1.0 / self.ataques_por_segundo
        self.proyectil_key = configuracion["proyectil_key"]
        self.velocidad_proyectil = float(configuracion["velocidad_proyectil"])
        self.radio_colision_proyectil = float(
            configuracion.get("radio_colision_proyectil", 10)
        )
        self.radio_danio_area = float(configuracion.get("radio_danio_area", 0))
        self.max_objetivos_proyectil = int(
            configuracion.get("max_objetivos_proyectil", 1)
        )
        self.fraccion_ralentizacion = float(
            configuracion.get("fraccion_ralentizacion", 0)
        )
        self.duracion_ralentizacion = float(
            configuracion.get("duracion_ralentizacion", 0)
        )
        self.habilidad = configuracion.get("habilidad", "")
        self.danio_habilidad = int(configuracion.get("danio_habilidad", 0))
        self.recarga_habilidad = float(configuracion.get("recarga_habilidad", 0))
        self._radios = {
            "valido": self._crear_radio((65, 225, 105)),
            "invalido": self._crear_radio((245, 70, 70)),
        }

    def _crear_radio(self, color: tuple[int, int, int]) -> pygame.Surface:
        """Crea una vez la superficie translúcida que representa el alcance."""
        diametro = self.alcance * 2 + 4
        radio = pygame.Surface((diametro, diametro), pygame.SRCALPHA)
        centro = (diametro // 2, diametro // 2)
        pygame.draw.circle(radio, (*color, 24), centro, self.alcance)
        pygame.draw.circle(radio, (*color, 210), centro, self.alcance, width=2)
        return radio


class Abelardo(Defensor):
    """Defensor de billetes con la habilidad de rugido en su nivel máximo."""

    tipo = "abelardo"

    def actualizar_habilidad(
        self, enemigos: list[Globo], delta_tiempo: float
    ) -> list[Globo]:
        """Lanza un rugido cada ocho segundos si hay enemigos a su alcance."""
        if not self.habilidad:
            return []
        self.temporizador_habilidad = min(
            self.recarga_habilidad,
            self.temporizador_habilidad + delta_tiempo,
        )
        if self.temporizador_habilidad < self.recarga_habilidad:
            return []

        cercanos = [
            globo
            for globo in enemigos
            if not globo.terminado
            and not globo.destruido
            and self.posicion.distance_to(globo.posicion) <= self.alcance
        ]
        if cercanos:
            self.temporizador_habilidad = 0.0
        return cercanos


class Petro(Defensor):
    """Defensor de ondas sonoras con daño de área y ralentización."""

    tipo = "petro"


class Uribe(Defensor):
    """Defensor de minimotosierras con proyectiles perforantes."""

    tipo = "uribe"


DEFENSORES = {
    Abelardo.tipo: Abelardo,
    Petro.tipo: Petro,
    Uribe.tipo: Uribe,
}
