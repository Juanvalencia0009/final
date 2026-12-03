"""Editor visual de las máscaras de colocación de Colombia TD."""

from __future__ import annotations

import json
from pathlib import Path

import pygame


RAIZ = Path(__file__).resolve().parents[1]
ARCHIVO_NIVELES = RAIZ / "niveles"
COLOR_PERMITIDO = (255, 255, 255)
COLOR_PROHIBIDO = (0, 0, 0)
MAPAS = (
    ("nivel_1.json", "El cafetal"),
    ("nivel_2.json", "La selva del chicharrón"),
    ("nivel_3.json", "Bogotá sin salida"),
    ("nivel_4.json", "El Capitolio Inflable"),
)


class EditorMascaras:
    """Permite delimitar zonas de colocación usando coordenadas originales."""

    def __init__(self) -> None:
        pygame.init()
        self.ventana = pygame.display.set_mode((1320, 900), pygame.RESIZABLE)
        pygame.display.set_caption("Colombia TD - Editor de máscaras")
        self.fuente = pygame.font.Font(None, 25)
        self.fuente_pequena = pygame.font.Font(None, 20)
        self.indice_mapa = 0
        self.zoom = 1.0
        self.desplazamiento = pygame.Vector2(0, 0)
        self.radio_pincel = 18
        self.pintar_permitido = True
        self.mostrar_overlay = True
        self.probar_huella = False
        self.modo_poligono = False
        self.vertices_poligono: list[tuple[int, int]] = []
        self.pintando = False
        self.desplazando = False
        self.ultimo_punto: tuple[int, int] | None = None
        self.historial: list[pygame.Surface] = []
        self.mensaje = ""
        huella_superficie = pygame.Surface((37, 37), pygame.SRCALPHA)
        pygame.draw.circle(huella_superficie, (255, 255, 255), (18, 18), 18)
        self.huella_prueba = pygame.mask.from_surface(huella_superficie)
        self._cargar_mapa()

    def _cargar_mapa(self) -> None:
        nombre_json, self.nombre_mapa = MAPAS[self.indice_mapa]
        with (ARCHIVO_NIVELES / nombre_json).open(encoding="utf-8") as archivo:
            configuracion = json.load(archivo)
        self.tamano_mapa = (
            configuracion["ancho"],
            configuracion["alto"],
        )
        self.imagen = pygame.image.load(
            str(RAIZ / configuracion["mapa"])
        ).convert()
        self.ruta_mascara = RAIZ / configuracion["mascara"]
        if self.imagen.get_size() != self.tamano_mapa:
            raise ValueError(
                f"{self.nombre_mapa}: imagen {self.imagen.get_size()} no "
                f"coincide con {self.tamano_mapa}"
            )
        if self.ruta_mascara.exists():
            cargada = pygame.image.load(str(self.ruta_mascara)).convert()
            if cargada.get_size() != self.tamano_mapa:
                raise ValueError(
                    f"{self.ruta_mascara} debe medir {self.tamano_mapa}"
                )
            self.mascara = pygame.Surface(self.tamano_mapa, depth=24)
            self.mascara.blit(cargada, (0, 0))
            self._normalizar_mascara()
        else:
            self.mascara = pygame.Surface(self.tamano_mapa, depth=24)
            self.mascara.fill(COLOR_PROHIBIDO)
        self.vertices_poligono = []
        self.historial = []
        self.sucio = False
        self.mensaje = (
            f"{self.nombre_mapa}: {self.ruta_mascara.relative_to(RAIZ)}"
        )
        self._crear_mascaras_colision()

    def _normalizar_mascara(self) -> None:
        """Convierte cada píxel a blanco permitido o negro prohibido."""
        permitidos = pygame.mask.from_threshold(
            self.mascara, COLOR_PERMITIDO, (1, 1, 1, 1)
        )
        normalizada = permitidos.to_surface(
            setcolor=COLOR_PERMITIDO, unsetcolor=COLOR_PROHIBIDO
        )
        self.mascara.blit(normalizada, (0, 0))

    def _crear_mascaras_colision(self) -> None:
        self.mascara_permitida = pygame.mask.from_threshold(
            self.mascara, COLOR_PERMITIDO, (1, 1, 1, 1)
        )
        self.mascara_prohibida = self.mascara_permitida.copy()
        self.mascara_prohibida.invert()
        self.capa_permitida = self.mascara_permitida.to_surface(
            setcolor=(40, 210, 80, 105), unsetcolor=(0, 0, 0, 0)
        )
        self.capa_prohibida = self.mascara_prohibida.to_surface(
            setcolor=(220, 50, 50, 105), unsetcolor=(0, 0, 0, 0)
        )

    def _guardar_historial(self) -> None:
        self.historial.append(self.mascara.copy())
        if len(self.historial) > 30:
            self.historial.pop(0)

    def _mapa_en_pantalla(self) -> pygame.Rect:
        ancho, alto = self.ventana.get_size()
        area = pygame.Rect(20, 72, ancho - 40, alto - 115)
        escala = min(
            area.width / self.tamano_mapa[0],
            area.height / self.tamano_mapa[1],
        ) * self.zoom
        renderizado = (
            round(self.tamano_mapa[0] * escala),
            round(self.tamano_mapa[1] * escala),
        )
        centro_x = area.centerx + round(self.desplazamiento.x)
        centro_y = area.centery + round(self.desplazamiento.y)
        return pygame.Rect(0, 0, *renderizado).move(
            centro_x - renderizado[0] // 2,
            centro_y - renderizado[1] // 2,
        )

    def _a_coordenadas_mapa(
        self, posicion: tuple[int, int]
    ) -> tuple[int, int] | None:
        rectangulo = self._mapa_en_pantalla()
        if not rectangulo.collidepoint(posicion):
            return None
        x = round((posicion[0] - rectangulo.x) * self.tamano_mapa[0] / rectangulo.width)
        y = round((posicion[1] - rectangulo.y) * self.tamano_mapa[1] / rectangulo.height)
        return (
            min(self.tamano_mapa[0] - 1, max(0, x)),
            min(self.tamano_mapa[1] - 1, max(0, y)),
        )

    def _pintar_linea(
        self, inicio: tuple[int, int], fin: tuple[int, int], color: tuple[int, int, int]
    ) -> None:
        radio = max(1, self.radio_pincel)
        pygame.draw.line(self.mascara, color, inicio, fin, radio * 2)
        pygame.draw.circle(self.mascara, color, inicio, radio)
        pygame.draw.circle(self.mascara, color, fin, radio)

    def _finalizar_trazo(self) -> None:
        self.pintando = False
        self.ultimo_punto = None
        self._crear_mascaras_colision()

    def _terminar_poligono(self) -> None:
        if len(self.vertices_poligono) < 3:
            self.mensaje = "Un polígono requiere al menos tres vértices."
            return
        self._guardar_historial()
        color = COLOR_PERMITIDO if self.pintar_permitido else COLOR_PROHIBIDO
        pygame.draw.polygon(self.mascara, color, self.vertices_poligono)
        self.vertices_poligono.clear()
        self.modo_poligono = False
        self.sucio = True
        self._crear_mascaras_colision()
        self.mensaje = "Polígono aplicado."

    def _probar_posicion(self, posicion: tuple[int, int]) -> bool:
        izquierda = posicion[0] - 18
        arriba = posicion[1] - 18
        if (
            izquierda < 0
            or arriba < 0
            or izquierda + self.huella_prueba.get_size()[0] > self.tamano_mapa[0]
            or arriba + self.huella_prueba.get_size()[1] > self.tamano_mapa[1]
        ):
            return False
        return (
            self.mascara_prohibida.overlap_area(
                self.huella_prueba, (izquierda, arriba)
            )
            == 0
            and self.mascara_permitida.overlap_area(
                self.huella_prueba, (izquierda, arriba)
            )
            == self.huella_prueba.count()
        )

    def _manejar_evento(self, evento: pygame.event.Event) -> bool:
        if evento.type == pygame.QUIT:
            return False
        if evento.type == pygame.VIDEORESIZE:
            self.ventana = pygame.display.set_mode(
                (max(800, evento.w), max(600, evento.h)), pygame.RESIZABLE
            )
            return True
        if evento.type == pygame.MOUSEWHEEL:
            if pygame.key.get_mods() & pygame.KMOD_CTRL:
                self.zoom = min(3.0, max(0.35, self.zoom + evento.y * 0.1))
            else:
                self.radio_pincel = min(
                    80, max(2, self.radio_pincel + evento.y * 2)
                )
            return True
        if evento.type == pygame.MOUSEBUTTONDOWN:
            if evento.button == 2:
                self.desplazando = True
                self.ultimo_punto = evento.pos
                return True
            punto = self._a_coordenadas_mapa(evento.pos)
            if punto is None:
                return True
            if self.probar_huella:
                valido = self._probar_posicion(punto)
                self.mensaje = (
                    f"Huella en {punto}: "
                    + ("válida" if valido else "inválida")
                )
            elif self.modo_poligono:
                if evento.button == 1:
                    self.vertices_poligono.append(punto)
                elif evento.button == 3 and self.vertices_poligono:
                    self.vertices_poligono.pop()
            elif evento.button in (1, 3):
                self._guardar_historial()
                self.pintar_permitido = evento.button == 1
                color = (
                    COLOR_PERMITIDO
                    if self.pintar_permitido
                    else COLOR_PROHIBIDO
                )
                self._pintar_linea(punto, punto, color)
                self.pintando = True
                self.ultimo_punto = punto
                self.sucio = True
            return True
        if evento.type == pygame.MOUSEBUTTONUP:
            if evento.button == 2:
                self.desplazando = False
                self.ultimo_punto = None
            elif evento.button in (1, 3) and self.pintando:
                self._finalizar_trazo()
            return True
        if evento.type == pygame.MOUSEMOTION:
            if self.desplazando and self.ultimo_punto is not None:
                self.desplazamiento.x += evento.pos[0] - self.ultimo_punto[0]
                self.desplazamiento.y += evento.pos[1] - self.ultimo_punto[1]
                self.ultimo_punto = evento.pos
            elif self.pintando and self.ultimo_punto is not None:
                punto = self._a_coordenadas_mapa(evento.pos)
                if punto is not None:
                    color = (
                        COLOR_PERMITIDO
                        if self.pintar_permitido
                        else COLOR_PROHIBIDO
                    )
                    self._pintar_linea(self.ultimo_punto, punto, color)
                    self.ultimo_punto = punto
            return True
        if evento.type == pygame.KEYDOWN:
            modificadores = pygame.key.get_mods()
            if evento.key == pygame.K_ESCAPE:
                if self.vertices_poligono:
                    self.vertices_poligono.clear()
                    self.modo_poligono = False
                else:
                    return False
            elif evento.key == pygame.K_s and modificadores & pygame.KMOD_CTRL:
                self.guardar()
            elif evento.key == pygame.K_z and modificadores & pygame.KMOD_CTRL:
                self.deshacer()
            elif evento.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                self.zoom = min(3.0, self.zoom + 0.1)
            elif evento.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.zoom = max(0.35, self.zoom - 0.1)
            elif evento.key == pygame.K_p:
                self.modo_poligono = not self.modo_poligono
                self.vertices_poligono.clear()
                self.mensaje = (
                    "Polígono: clic izquierdo agrega vértices; Enter termina."
                    if self.modo_poligono
                    else "Modo pincel."
                )
            elif evento.key == pygame.K_RETURN and self.modo_poligono:
                self._terminar_poligono()
            elif evento.key == pygame.K_g:
                self.pintar_permitido = True
            elif evento.key == pygame.K_r:
                self.pintar_permitido = False
            elif evento.key == pygame.K_t:
                self.probar_huella = not self.probar_huella
            elif evento.key == pygame.K_F3:
                self.mostrar_overlay = not self.mostrar_overlay
            elif evento.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self._cambiar_mapa(evento.key - pygame.K_1)
            elif evento.key == pygame.K_TAB:
                self._cambiar_mapa((self.indice_mapa + 1) % len(MAPAS))
            return True
        return True

    def _cambiar_mapa(self, indice: int) -> None:
        if self.sucio:
            self.mensaje = "Guarda los cambios con Ctrl+S antes de cambiar de mapa."
            return
        self.indice_mapa = indice
        self.zoom = 1.0
        self.desplazamiento.update(0, 0)
        self._cargar_mapa()

    def deshacer(self) -> None:
        if not self.historial:
            self.mensaje = "No hay cambios que deshacer."
            return
        self.mascara = self.historial.pop()
        self.sucio = True
        self._crear_mascaras_colision()
        self.mensaje = "Último cambio deshecho."

    def guardar(self) -> None:
        self.ruta_mascara.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.mascara, str(self.ruta_mascara))
        self.sucio = False
        self.mensaje = f"Guardada: {self.ruta_mascara.relative_to(RAIZ)}"

    def _dibujar(self) -> None:
        self.ventana.fill((27, 31, 35))
        rectangulo = self._mapa_en_pantalla()
        mapa = pygame.transform.smoothscale(self.imagen, rectangulo.size)
        self.ventana.blit(mapa, rectangulo)
        if self.mostrar_overlay:
            permitida = pygame.transform.scale(
                self.capa_permitida, rectangulo.size
            )
            prohibida = pygame.transform.scale(
                self.capa_prohibida, rectangulo.size
            )
            self.ventana.blit(permitida, rectangulo)
            self.ventana.blit(prohibida, rectangulo)
        if self.vertices_poligono:
            vertices_pantalla = [
                (
                    rectangulo.x + round(x * rectangulo.width / self.tamano_mapa[0]),
                    rectangulo.y + round(y * rectangulo.height / self.tamano_mapa[1]),
                )
                for x, y in self.vertices_poligono
            ]
            if len(vertices_pantalla) > 1:
                pygame.draw.lines(
                    self.ventana, (255, 220, 30), False, vertices_pantalla, 3
                )
            for vertice in vertices_pantalla:
                pygame.draw.circle(self.ventana, (255, 220, 30), vertice, 5)
        raton = pygame.mouse.get_pos()
        punto = self._a_coordenadas_mapa(raton)
        if punto is not None:
            centro = (
                rectangulo.x + round(punto[0] * rectangulo.width / self.tamano_mapa[0]),
                rectangulo.y + round(punto[1] * rectangulo.height / self.tamano_mapa[1]),
            )
            radio = max(
                2, round(self.radio_pincel * rectangulo.width / self.tamano_mapa[0])
            )
            color = (245, 240, 40)
            if self.probar_huella:
                valido = self._probar_posicion(punto)
                color = (30, 240, 80) if valido else (255, 35, 35)
                pygame.draw.circle(
                    self.ventana,
                    color,
                    centro,
                    round(18 * rectangulo.width / self.tamano_mapa[0]),
                    2,
                )
                etiqueta = f"Huella r=18: {'válida' if valido else 'inválida'}"
            else:
                pygame.draw.circle(self.ventana, color, centro, radio, 1)
                etiqueta = f"Imagen: {punto} | pincel: {self.radio_pincel}"
            self._texto(etiqueta, (20, 45), self.fuente_pequena, color)
        estado = "permitir" if self.pintar_permitido else "prohibir"
        lineas = [
            f"{self.nombre_mapa}  |  máscara {'*' if self.sucio else 'guardada'}",
            "Clic izq: permitir | clic der: prohibir | rueda: pincel | Ctrl+rueda: zoom",
            "Botón medio: desplazar | P: polígono | Enter: aplicar | G/R: tipo | T: probar huella",
            "Ctrl+Z: deshacer | Ctrl+S: guardar | 1-4/Tab: mapa | F3: overlay | Esc: salir",
            f"Pintura actual: {estado} | {self.mensaje}",
        ]
        y = self.ventana.get_height() - 105
        for linea in lineas:
            self._texto(linea, (20, y), self.fuente_pequena, (240, 240, 240))
            y += 20
        pygame.display.flip()

    def _texto(
        self,
        texto: str,
        posicion: tuple[int, int],
        fuente: pygame.font.Font,
        color: tuple[int, int, int],
    ) -> None:
        imagen_texto = fuente.render(texto, True, color)
        self.ventana.blit(imagen_texto, posicion)

    def ejecutar(self) -> None:
        reloj = pygame.time.Clock()
        ejecutando = True
        while ejecutando:
            for evento in pygame.event.get():
                ejecutando = self._manejar_evento(evento) and ejecutando
            self._dibujar()
            reloj.tick(60)
        pygame.quit()


if __name__ == "__main__":
    EditorMascaras().ejecutar()
