import json
import logging
import os
from pathlib import Path
from typing import Any

import pygame

from src.configuracion import (
    cargar_configuracion,
    guardar_configuracion,
)
from src.pantallas import MenuPrincipal, Pantalla


ANCHO = 1280
ALTO = 720
TITULO = "Colombia TD — Mucho discurso, pocos globos"
ROOT = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)


def cargar_nivel_desbloqueado(ruta: Path) -> int:
    try:
        with ruta.open(encoding="utf-8") as archivo:
            progreso = json.load(archivo)
    except FileNotFoundError:
        logger.warning("No existe %s; se desbloquea el nivel 1.", ruta)
        return 1
    except (OSError, json.JSONDecodeError) as error:
        logger.warning("No se pudo leer %s: %s. Se desbloquea el nivel 1.", ruta, error)
        return 1

    nivel = progreso.get("nivel_desbloqueado") if isinstance(progreso, dict) else None
    if not isinstance(nivel, int) or isinstance(nivel, bool) or not 1 <= nivel <= 4:
        logger.warning("Progreso inválido en %s; se desbloquea el nivel 1.", ruta)
        return 1
    return nivel


def guardar_nivel_desbloqueado(ruta: Path, nivel: int) -> bool:
    """Guarda el progreso de forma atómica y conserva el archivo ante errores."""
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with temporal.open("w", encoding="utf-8") as archivo:
            json.dump({"nivel_desbloqueado": nivel}, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
        os.replace(temporal, ruta)
    except OSError as error:
        logger.error("No se pudo guardar el progreso en %s: %s", ruta, error)
        return False
    return True


class Juego:
    def __init__(
        self,
        raiz: Path = ROOT,
        persistir_progreso: bool = True,
        persistir_configuracion: bool | None = None,
    ):
        pygame.init()
        self.raiz = raiz
        self.persistir_configuracion = (
            persistir_progreso
            if persistir_configuracion is None
            else persistir_configuracion
        )
        self.ruta_configuracion = self.raiz / "data" / "configuracion.json"
        self.configuracion_grafica = cargar_configuracion(
            self.ruta_configuracion
        )
        self.pantalla_completa = self.configuracion_grafica[
            "pantalla_completa"
        ]
        modo_ventana = (
            pygame.FULLSCREEN
            if self.pantalla_completa
            else pygame.RESIZABLE
        )
        tamano_ventana = (0, 0) if self.pantalla_completa else (ANCHO, ALTO)
        self.ventana = pygame.display.set_mode(tamano_ventana, modo_ventana)
        self.pantalla = pygame.Surface((ANCHO, ALTO))
        self.capa_transicion = pygame.Surface(
            (ANCHO, ALTO), pygame.SRCALPHA
        )
        self.transicion_restante = 0.0
        pygame.display.set_caption(TITULO)
        self.reloj = pygame.time.Clock()
        self.ejecutando = True
        self.persistir_progreso = persistir_progreso
        self.modo_depuracion = False
        self.desbloqueo_temporal = False
        self.ruta_progreso = self.raiz / "data" / "progreso.json"
        self.progreso = cargar_nivel_desbloqueado(
            self.ruta_progreso
        )
        self.recursos = self._cargar_recursos()
        self.configuraciones_niveles = self._cargar_configuraciones_niveles()
        self.pantalla_actual: Pantalla = MenuPrincipal(self)

    def _cargar_recursos(self) -> dict[str, pygame.Surface]:
        rutas = {
            "fondo_menu": Path("assets/interfaz/menu.png"),
            "logo": Path("assets/logo/colombia_td.png"),
            "mapa_cafetal": Path("assets/mapas/cafetal.png"),
            "mapa_selva": Path("assets/mapas/selva.png"),
            "mapa_bogota": Path("assets/mapas/bogota.png"),
            "mapa_capitolio": Path("assets/mapas/capitolio.png"),
            "globo_guerrillero": Path("assets/globos/guerrillero.png"),
            "globo_colombia": Path("assets/globos/colombia.png"),
            "globo_eln": Path("assets/globos/eln.png"),
            "globo_ana_lucia": Path("assets/globos/ana_lucia.png"),
            "globo_corrupto": Path("assets/globos/corrupto.png"),
            "globo_caos": Path("assets/globos/caos.png"),
            "personaje_abelardo": Path("assets/personajes/abelardo.png"),
            "personaje_petro": Path("assets/personajes/petro.png"),
            "personaje_uribe": Path("assets/personajes/uribe.png"),
            "proyectil_billete": Path("assets/proyectiles/billete.png"),
            "proyectil_fajo": Path("assets/proyectiles/fajo_dinero.png"),
            "proyectil_onda": Path("assets/proyectiles/onda_sonora.png"),
            "proyectil_onda_expansiva": Path(
                "assets/proyectiles/onda_expansiva.png"
            ),
            "proyectil_motosierra": Path("assets/proyectiles/motosierra.png"),
            "proyectil_motosierra_mejorada": Path(
                "assets/proyectiles/motosierra_mejorada.png"
            ),
            "efecto_explosion_original": Path("assets/efectos/explosion.png"),
            "efecto_globo_original": Path(
                "assets/efectos/globo_explotando.png"
            ),
            "efecto_moneda_original": Path("assets/efectos/moneda.png"),
            "efecto_rugido_original": Path("assets/efectos/rugido_tigre.png"),
        }
        recursos = {
            nombre: pygame.image.load(str(self.raiz / ruta)).convert_alpha()
            for nombre, ruta in rutas.items()
        }
        escalas = {
            "sprite_globo_guerrillero": ("globo_guerrillero", (42, 42)),
            "sprite_globo_colombia": ("globo_colombia", (46, 46)),
            "sprite_globo_eln": ("globo_eln", (42, 42)),
            "sprite_globo_ana_lucia": ("globo_ana_lucia", (44, 44)),
            "sprite_globo_corrupto": ("globo_corrupto", (48, 48)),
            "sprite_globo_caos": ("globo_caos", (82, 82)),
            "sprite_defensor_abelardo": ("personaje_abelardo", (72, 72)),
            "sprite_defensor_petro": ("personaje_petro", (72, 72)),
            "sprite_defensor_uribe": ("personaje_uribe", (72, 72)),
            "icono_defensor_abelardo": ("personaje_abelardo", (48, 48)),
            "icono_defensor_petro": ("personaje_petro", (48, 48)),
            "icono_defensor_uribe": ("personaje_uribe", (48, 48)),
            "sprite_proyectil_billete": ("proyectil_billete", (32, 32)),
            "sprite_proyectil_fajo": ("proyectil_fajo", (34, 34)),
            "sprite_proyectil_onda": ("proyectil_onda", (40, 40)),
            "sprite_proyectil_onda_expansiva": (
                "proyectil_onda_expansiva",
                (42, 42),
            ),
            "sprite_proyectil_motosierra": ("proyectil_motosierra", (34, 34)),
            "sprite_proyectil_motosierra_mejorada": (
                "proyectil_motosierra_mejorada",
                (38, 38),
            ),
            "efecto_explosion": ("efecto_explosion_original", (58, 58)),
            "efecto_globo": ("efecto_globo_original", (64, 64)),
            "efecto_moneda": ("efecto_moneda_original", (34, 34)),
            "efecto_rugido": ("efecto_rugido_original", (92, 92)),
        }
        for nombre, (origen, tamano) in escalas.items():
            recursos[nombre] = pygame.transform.smoothscale(
                recursos[origen], tamano
            )
        for nivel in range(1, 5):
            nombre = ("cafetal", "selva", "bogota", "capitolio")[nivel - 1]
            recursos[f"miniatura_mapa_{nivel}"] = pygame.transform.smoothscale(
                recursos[f"mapa_{nombre}"], (250, 184)
            )
        recursos["logo_resultado"] = pygame.transform.smoothscale(
            recursos["logo"], (220, 147)
        )
        return recursos

    def _cargar_configuraciones_niveles(self) -> list[dict[str, Any]]:
        configuraciones = []
        for identificador in range(1, 5):
            ruta = self.raiz / "niveles" / f"nivel_{identificador}.json"
            with ruta.open(encoding="utf-8") as archivo:
                configuracion = json.load(archivo)
            if (
                not isinstance(configuracion, dict)
                or configuracion.get("id") != identificador
                or not isinstance(configuracion.get("oleadas"), list)
            ):
                raise ValueError(f"Configuración de nivel inválida: {ruta}")
            configuraciones.append(configuracion)
        return configuraciones

    def guardar_progreso(self, nivel_desbloqueado: int) -> bool:
        """Persiste el mejor nivel desbloqueado sin guardar pruebas de depuración."""
        nivel = max(self.progreso, min(4, nivel_desbloqueado))
        if not self.persistir_progreso:
            self.progreso = nivel
            return True
        if not guardar_nivel_desbloqueado(self.ruta_progreso, nivel):
            return False
        self.progreso = nivel
        return True

    def cambiar_pantalla(self, pantalla: Pantalla) -> None:
        self.pantalla_actual = pantalla
        self.transicion_restante = 0.18

    def guardar_configuracion_grafica(self) -> bool:
        if not self.persistir_configuracion:
            return True
        return guardar_configuracion(
            self.ruta_configuracion, self.configuracion_grafica
        )

    def procesar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.QUIT:
            self.ejecutando = False
            return
        if evento.type == pygame.VIDEORESIZE and not self.pantalla_completa:
            ancho = max(640, evento.w)
            alto = max(360, evento.h)
            self.ventana = pygame.display.set_mode(
                (ancho, alto), pygame.RESIZABLE
            )
            return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_F11:
            self._alternar_pantalla_completa()
            return
        if evento.type in (
            pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
        ):
            atributos = evento.dict.copy()
            atributos["pos"] = self.posicion_a_logica(evento.pos)
            evento = pygame.event.Event(evento.type, atributos)
        self.pantalla_actual.manejar_evento(evento)

    def rectangulo_logico_en_ventana(self) -> pygame.Rect:
        """Devuelve el área donde se presenta el lienzo lógico 1280×720."""
        return self._rectangulo_contenido(
            pygame.display.get_surface().get_size()
        )

    @staticmethod
    def _rectangulo_contenido(
        tamano_ventana: tuple[int, int],
    ) -> pygame.Rect:
        ancho_ventana, alto_ventana = tamano_ventana
        escala = min(ancho_ventana / ANCHO, alto_ventana / ALTO)
        ancho = round(ANCHO * escala)
        alto = round(ALTO * escala)
        return pygame.Rect(
            (ancho_ventana - ancho) // 2,
            (alto_ventana - alto) // 2,
            ancho,
            alto,
        )

    def posicion_a_logica(
        self,
        posicion: tuple[int, int],
        tamano_ventana: tuple[int, int] | None = None,
    ) -> tuple[int, int]:
        """Convierte ratón/pantalla a coordenadas lógicas, descontando bandas."""
        if tamano_ventana is None:
            display = pygame.display.get_surface()
            tamano_ventana = display.get_size()
        contenido = self._rectangulo_contenido(tamano_ventana)
        x, y = posicion
        if not (
            contenido.left <= x < contenido.right
            and contenido.top <= y < contenido.bottom
        ):
            return (-1, -1)
        return (
            min(
                ANCHO - 1,
                round((x - contenido.left) * ANCHO / contenido.width),
            ),
            min(
                ALTO - 1,
                round((y - contenido.top) * ALTO / contenido.height),
            ),
        )

    def _alternar_pantalla_completa(self) -> None:
        if self.pantalla_completa:
            self.ventana = pygame.display.set_mode(
                (ANCHO, ALTO), pygame.RESIZABLE
            )
            self.pantalla_completa = False
        else:
            self.ventana = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.pantalla_completa = True
        self.configuracion_grafica["pantalla_completa"] = (
            self.pantalla_completa
        )
        self.guardar_configuracion_grafica()

    def dibujar(self) -> None:
        self.pantalla.fill((0, 0, 0))
        self.pantalla_actual.dibujar(self.pantalla)
        if self.transicion_restante > 0:
            opacidad = round(190 * self.transicion_restante / 0.18)
            self.capa_transicion.fill((0, 0, 0, opacidad))
            self.pantalla.blit(self.capa_transicion, (0, 0))
        self.ventana = pygame.display.get_surface()
        self.ventana.fill((0, 0, 0))
        destino = self.rectangulo_logico_en_ventana()
        if destino.size == self.pantalla.get_size():
            self.ventana.blit(self.pantalla, destino)
        else:
            lienzo = pygame.transform.smoothscale(
                self.pantalla, destino.size
            )
            self.ventana.blit(lienzo, destino)
        pygame.display.flip()

    def ejecutar(self) -> None:
        try:
            while self.ejecutando:
                for evento in pygame.event.get():
                    self.procesar_evento(evento)
                delta_tiempo = self.reloj.tick(60) / 1000.0
                self.pantalla_actual.actualizar(min(delta_tiempo, 0.1))
                self.transicion_restante = max(
                    0.0, self.transicion_restante - delta_tiempo
                )
                self.dibujar()
        finally:
            pygame.quit()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    Juego().ejecutar()


if __name__ == "__main__":
    main()
