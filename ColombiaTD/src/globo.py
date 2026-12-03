import pygame


TIPOS_GLOBO = {
    "guerrillero": {
        "sprite": "sprite_globo_guerrillero",
        "resistencia": 2,
        "velocidad": 65.0,
        "recompensa": 10,
        "vidas_perdidas": 1,
        "radio_colision": 16,
    },
    "eln": {
        "sprite": "sprite_globo_eln",
        "resistencia": 3,
        "velocidad": 110.0,
        "recompensa": 15,
        "vidas_perdidas": 1,
        "radio_colision": 16,
    },
    "colombia": {
        "sprite": "sprite_globo_colombia",
        "resistencia": 8,
        "velocidad": 45.0,
        "recompensa": 25,
        "vidas_perdidas": 2,
        "radio_colision": 18,
    },
    "ana_lucia": {
        "sprite": "sprite_globo_ana_lucia",
        "resistencia": 6,
        "velocidad": 70.0,
        "recompensa": 30,
        "vidas_perdidas": 2,
        "radio_colision": 17,
    },
    "corrupto_premium": {
        "sprite": "sprite_globo_corrupto",
        "resistencia": 20,
        "velocidad": 40.0,
        "recompensa": 60,
        "vidas_perdidas": 3,
        "radio_colision": 19,
    },
    "caos_nacional": {
        "sprite": "sprite_globo_caos",
        "resistencia": 500,
        "velocidad": 22.0,
        "recompensa": 500,
        "vidas_perdidas": 20,
        "radio_colision": 34,
    },
}


class Globo:
    """Enemigo que sigue la ruta con velocidad independiente de los FPS."""

    def __init__(
        self,
        tipo: str,
        trayectoria: tuple[tuple[int, int], ...],
        recursos: dict[str, pygame.Surface],
    ):
        if tipo not in TIPOS_GLOBO:
            raise ValueError(f"Tipo de globo no configurado: {tipo}")
        if len(trayectoria) < 2:
            raise ValueError("Un globo necesita una trayectoria de al menos dos puntos.")

        datos = TIPOS_GLOBO[tipo]
        self.tipo = tipo
        self.posicion = pygame.Vector2(trayectoria[0])
        self._trayectoria = tuple(pygame.Vector2(punto) for punto in trayectoria)
        self._indice_waypoint = 1
        self.velocidad = float(datos["velocidad"])
        self.resistencia_maxima = int(datos["resistencia"])
        self.resistencia = self.resistencia_maxima
        self.recompensa = int(datos["recompensa"])
        self.vidas_perdidas = int(datos["vidas_perdidas"])
        self.terminado = False
        self.destruido = False
        self.progreso_ruta = 0.0
        self.factor_velocidad = 1.0
        self.factor_aura_velocidad = 1.0
        self.ralentizacion_restante = 0.0
        self.radio_colision = float(datos["radio_colision"])
        self.sprite = recursos[datos["sprite"]]
        self.danio_reciente = 0.0

    @property
    def es_jefe(self) -> bool:
        return False

    @property
    def velocidad_actual(self) -> float:
        return (
            self.velocidad
            * self.factor_velocidad
            * self.factor_aura_velocidad
        )

    def actualizar(self, delta_tiempo: float) -> bool:
        """Avanza el globo; devuelve True cuando alcanza la salida."""
        if delta_tiempo < 0:
            raise ValueError("El delta time no puede ser negativo.")
        if self.terminado or self.destruido:
            return self.terminado

        self.danio_reciente = max(0.0, self.danio_reciente - delta_tiempo)
        tiempo_restante = delta_tiempo
        if self.ralentizacion_restante > 0:
            tiempo_lento = min(tiempo_restante, self.ralentizacion_restante)
            self._avanzar(
                tiempo_lento,
                self.velocidad * self.factor_velocidad * self.factor_aura_velocidad,
            )
            self.ralentizacion_restante -= tiempo_lento
            tiempo_restante -= tiempo_lento
            if self.ralentizacion_restante <= 0:
                self.ralentizacion_restante = 0.0
                self.factor_velocidad = 1.0
        if tiempo_restante > 0 and not self.terminado:
            self._avanzar(
                tiempo_restante,
                self.velocidad * self.factor_aura_velocidad,
            )
        return self.terminado

    def aplicar_ralentizacion(self, fraccion: float, duracion: float) -> None:
        """Aplica o renueva una ralentización sin acumular multiplicadores."""
        if not 0 < fraccion < 1:
            raise ValueError("La fracción de ralentización debe estar entre 0 y 1.")
        if duracion <= 0:
            raise ValueError("La duración de ralentización debe ser positiva.")
        self.factor_velocidad = min(self.factor_velocidad, 1 - fraccion)
        self.ralentizacion_restante = max(self.ralentizacion_restante, duracion)

    def continuar_desde(self, origen: "Globo") -> None:
        """Copia posición y progreso para que un globo dividido siga su recorrido."""
        self.posicion = origen.posicion.copy()
        self._indice_waypoint = origen._indice_waypoint
        self.progreso_ruta = origen.progreso_ruta

    def actualizar_habilidad(self, delta_tiempo: float) -> list[str]:
        """Devuelve los tipos invocados por una habilidad propia, si existe."""
        return []

    def _avanzar(self, delta_tiempo: float, velocidad: float) -> None:
        """Mueve el globo por los waypoints a la velocidad indicada."""
        tiempo_restante = delta_tiempo
        while tiempo_restante > 0 and not self.terminado:
            objetivo = self._trayectoria[self._indice_waypoint]
            desplazamiento = objetivo - self.posicion
            distancia = desplazamiento.length()
            if distancia == 0:
                self._indice_waypoint += 1
            else:
                tiempo_hasta_objetivo = distancia / velocidad
                if tiempo_restante >= tiempo_hasta_objetivo:
                    self.posicion = objetivo.copy()
                    self.progreso_ruta += distancia
                    tiempo_restante -= tiempo_hasta_objetivo
                    self._indice_waypoint += 1
                else:
                    avance = velocidad * tiempo_restante
                    self.posicion += desplazamiento.normalize() * avance
                    self.progreso_ruta += avance
                    tiempo_restante = 0

            if self._indice_waypoint >= len(self._trayectoria):
                self.terminado = True

    def recibir_danio(self, cantidad: int) -> bool:
        """Aplica daño y retorna True solo la primera vez que se destruye."""
        if cantidad <= 0:
            raise ValueError("El daño debe ser un valor positivo.")
        if self.terminado or self.destruido:
            return False

        self.resistencia -= cantidad
        self.danio_reciente = 0.22
        if self.resistencia <= 0:
            self.resistencia = 0
            self.destruido = True
            return True
        return False

    def dibujar(self, superficie: pygame.Surface) -> None:
        rectangulo = self.sprite.get_rect(
            center=(round(self.posicion.x), round(self.posicion.y))
        )
        superficie.blit(self.sprite, rectangulo)
        if self.es_jefe and self.danio_reciente > 0:
            pygame.draw.circle(
                superficie,
                (255, 215, 80),
                rectangulo.center,
                self.radio_colision + 5,
                width=3,
            )


class GloboCaos(Globo):
    """Jefe que genera refuerzos periódicos mientras sigue en la partida."""

    INTERVALO_INVOCACION = 8.0

    def __init__(
        self,
        trayectoria: tuple[tuple[int, int], ...],
        recursos: dict[str, pygame.Surface],
    ):
        super().__init__("caos_nacional", trayectoria, recursos)
        self.temporizador_invocacion = 0.0

    @property
    def es_jefe(self) -> bool:
        return True

    def actualizar_habilidad(self, delta_tiempo: float) -> list[str]:
        if self.destruido or self.terminado:
            return []
        self.temporizador_invocacion += delta_tiempo
        invocados = []
        while self.temporizador_invocacion >= self.INTERVALO_INVOCACION:
            self.temporizador_invocacion -= self.INTERVALO_INVOCACION
            invocados.extend(("guerrillero", "guerrillero", "eln"))
        return invocados


def crear_globo(
    tipo: str,
    trayectoria: tuple[tuple[int, int], ...],
    recursos: dict[str, pygame.Surface],
) -> Globo:
    """Crea el subtipo especial del jefe y los enemigos comunes."""
    if tipo == "caos_nacional":
        return GloboCaos(trayectoria, recursos)
    return Globo(tipo, trayectoria, recursos)
