from dataclasses import dataclass
from typing import Protocol

import pygame

from src.configuracion import (
    CALIDADES,
    VALORES_PREDETERMINADOS,
)
from src.puntajes import GestorPuntajes


BLANCO = (255, 255, 255)
VERDE = (27, 73, 52)
VERDE_HOVER = (42, 105, 70)
AMARILLO = (255, 207, 63)
GRIS = (105, 105, 105)

@dataclass
class Boton:
    rect: pygame.Rect
    texto: str
    habilitado: bool = True

    def dibujar(self, superficie: pygame.Surface, fuente: pygame.font.Font) -> None:
        sobre = self.rect.collidepoint(pygame.mouse.get_pos())
        color = (
            GRIS
            if not self.habilitado
            else VERDE_HOVER
            if sobre
            else VERDE
        )
        pygame.draw.rect(superficie, color, self.rect, border_radius=12)
        pygame.draw.rect(superficie, AMARILLO, self.rect, width=2, border_radius=12)
        etiqueta = fuente.render(self.texto, True, BLANCO)
        superficie.blit(etiqueta, etiqueta.get_rect(center=self.rect.center))

    def recibe_clic(self, evento: pygame.event.Event) -> bool:
        return (
            evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == 1
            and self.habilitado
            and self.rect.collidepoint(evento.pos)
        )


class Pantalla(Protocol):
    def manejar_evento(self, evento: pygame.event.Event) -> None: ...

    def dibujar(self, superficie: pygame.Surface) -> None: ...

    def actualizar(self, delta_tiempo: float, /) -> None: ...


class PantallaBase:
    def __init__(self, juego):
        self.juego = juego
        self.fuente = pygame.font.Font(None, 32)
        self.fuente_titulo = pygame.font.Font(None, 54)

    def actualizar(self, delta_tiempo: float) -> None:
        if delta_tiempo < 0:
            raise ValueError("El delta time no puede ser negativo.")

    def dibujar_fondo_menu(self, superficie: pygame.Surface) -> None:
        superficie.blit(self.juego.recursos["fondo_menu"], (0, 0))

    def dibujar_boton(self, superficie: pygame.Surface, boton: Boton) -> None:
        boton.dibujar(superficie, self.fuente)


class MenuPrincipal(PantallaBase):
    def __init__(self, juego):
        super().__init__(juego)
        self.botones = {
            "jugar": Boton(pygame.Rect(520, 348, 240, 44), "Jugar"),
            "ayuda": Boton(pygame.Rect(520, 398, 240, 44), "Ayuda"),
            "puntajes": Boton(pygame.Rect(520, 448, 240, 44), "Puntajes"),
            "creditos": Boton(pygame.Rect(520, 498, 240, 44), "Créditos"),
            "configuracion": Boton(
                pygame.Rect(520, 548, 240, 44), "Configuración"
            ),
            "salir": Boton(pygame.Rect(520, 598, 240, 44), "Salir"),
        }
        self.logo = pygame.transform.smoothscale(
            self.juego.recursos["logo"], (310, 207)
        )

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            self.juego.ejecutando = False
            return
        for nombre, boton in self.botones.items():
            if not boton.recibe_clic(evento):
                continue
            if nombre == "jugar":
                self.juego.cambiar_pantalla(SeleccionNivel(self.juego))
            elif nombre == "salir":
                self.juego.ejecutando = False
            elif nombre == "ayuda":
                self.juego.cambiar_pantalla(PantallaAyuda(self.juego))
            elif nombre == "puntajes":
                self.juego.cambiar_pantalla(PantallaPuntajes(self.juego))
            elif nombre == "creditos":
                self.juego.cambiar_pantalla(PantallaCreditos(self.juego))
            elif nombre == "configuracion":
                self.juego.cambiar_pantalla(
                    ConfiguracionGraficas(self.juego)
                )
            else:
                raise ValueError(f"Opción de menú desconocida: {nombre}")
            break

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        panel = pygame.Surface((380, 360), pygame.SRCALPHA)
        panel.fill((8, 24, 19, 190))
        superficie.blit(panel, (450, 330))
        superficie.blit(self.logo, (485, 78))
        for boton in self.botones.values():
            self.dibujar_boton(superficie, boton)


class PantallaInformativa(PantallaBase):
    CONTENIDO = {
        "Ayuda": (
            "Selecciona las opciones con el mouse.",
            "En el menú, Jugar abre la selección de niveles.",
            "Solo se pueden elegir niveles desbloqueados.",
            "Coloca defensores lejos del camino y mejora sus habilidades.",
            "ESPACIO inicia la oleada; U mejora y V vende.",
            "F3 activa depuración. Pausa y x2 están disponibles en combate.",
        ),
        "Puntajes": (
            "Aún no hay puntajes guardados.",
            "Los resultados estarán disponibles al completar niveles.",
        ),
        "Créditos": (
            "Colombia TD — Mucho discurso, pocos globos.",
            "Videojuego universitario de parodia política ficticia.",
            "Inspirado en el género tower defense.",
            "",
            "Arte conceptual del proyecto; ver GDD.md para más detalles.",
            "No es un producto oficial ni atribuye hechos reales.",
        ),
    }

    def __init__(self, juego, titulo: str):
        super().__init__(juego)
        self.titulo = titulo
        self.boton_volver = Boton(pygame.Rect(500, 590, 280, 58), "Volver al menú")

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
        elif self.boton_volver.recibe_clic(evento):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        panel = pygame.Surface((860, 570), pygame.SRCALPHA)
        panel.fill((8, 24, 19, 225))
        superficie.blit(panel, (210, 70))
        titulo = self.fuente_titulo.render(self.titulo, True, AMARILLO)
        superficie.blit(titulo, titulo.get_rect(center=(640, 145)))
        for indice, linea in enumerate(self.CONTENIDO[self.titulo]):
            texto = self.fuente.render(linea, True, BLANCO)
            superficie.blit(texto, texto.get_rect(center=(640, 230 + indice * 48)))
        self.dibujar_boton(superficie, self.boton_volver)


def _dibujar_texto_ajustado(
    superficie: pygame.Surface,
    texto: str,
    fuente: pygame.font.Font,
    color: tuple[int, int, int],
    posicion: tuple[int, int],
    ancho_maximo: int,
    alto_linea: int = 29,
) -> int:
    """Dibuja texto con ajuste por palabras y devuelve la siguiente coordenada Y."""
    x, y = posicion
    linea = ""
    for palabra in texto.split():
        candidata = f"{linea} {palabra}".strip()
        if linea and fuente.size(candidata)[0] > ancho_maximo:
            superficie.blit(fuente.render(linea, True, color), (x, y))
            y += alto_linea
            linea = palabra
        else:
            linea = candidata
    if linea:
        superficie.blit(fuente.render(linea, True, color), (x, y))
        y += alto_linea
    return y


class PantallaAyuda(PantallaInformativa):
    """Ayuda dividida en páginas breves con sprites de referencia."""

    PAGINAS = (
        (
            "OBJETIVO Y CONTROLES",
            (
                "Detén los globos colocando defensores cerca de la ruta. Si las vidas llegan a cero, pierdes; elimina todas las oleadas para ganar.",
                "Elige un defensor con 1, 2 o 3 y haz clic en una zona permitida del mapa. La huella base debe caber; el alcance puede cruzar caminos.",
                "Clic izquierdo sobre un defensor lo inspecciona. U mejora; V inicia la venta y Enter la confirma. Clic derecho cancela o deselecciona.",
                "Espacio inicia una oleada. Escape pausa o reanuda. Usa el botón de velocidad para x1/x2; F3 muestra datos de depuración y F11 alterna pantalla.",
                "Empiezas cada nivel con 20 vidas y 500 monedas. Destruir globos da monedas; completar una oleada entrega 100 monedas adicionales.",
            ),
        ),
        (
            "DEFENSORES Y EVOLUCIONES",
            (
                "Abelardo (150): El abogado → El millonario → Modo Tigre. Sus ataques causan 2/4/6 de daño; el rugido final causa 5 a enemigos cercanos cada 8 s.",
                "Petro (250): El orador → Discurso presidencial → Discurso infinito. Sus ondas dañan en área; el nivel final ralentiza 40% por 3 s.",
                "Uribe (350): El madrugador → Motosierra doble → Motosierra legendaria. Su mejora final permite que cada proyectil atraviese hasta tres globos.",
                "Mejorar cuesta monedas y eleva daño, alcance o cadencia. Vender devuelve el 70% de la inversión acumulada.",
            ),
        ),
        (
            "LOS SEIS GLOBOS",
            (
                "Guerrillero: básico, 2 de vida y 1 vida perdida al escapar.",
                "ELN: rápido, 3 de vida y 1 vida perdida al escapar.",
                "Colombia: 8 de vida; al destruirse se divide en dos guerrilleros.",
                "Ana Lucía: 6 de vida; acelera 25% a los globos cercanos, sin acumular auras.",
                "Corrupto Premium: resistente, 20 de vida.",
                "Caos Nacional: jefe de 500 de vida; invoca refuerzos y solo aparece en el último nivel.",
            ),
        ),
        (
            "CAMPAÑA Y RESULTADOS",
            (
                "El cafetal: 5 oleadas. La selva del chicharrón: 8. Bogotá sin salida: 10. El Capitolio Inflable: 12.",
                "Los niveles se desbloquean en orden al completar el anterior. Cada nivel reinicia vidas, monedas, defensores y puntaje.",
                "La derrota ocurre si los globos reducen tus vidas a cero. La victoria exige resolver todas las oleadas del nivel; para la campaña hay que vencer al jefe final.",
                "Las partidas con depuración activa no guardan progreso oficial ni puntajes. F3 muestra la ruta, máscara, huella y coordenadas.",
            ),
        ),
    )

    def __init__(self, juego):
        super().__init__(juego, "Ayuda")
        self.pagina = 0
        self.fuente_linea = pygame.font.Font(None, 27)
        self.boton_anterior = Boton(pygame.Rect(330, 625, 190, 48), "Anterior")
        self.boton_siguiente = Boton(pygame.Rect(760, 625, 190, 48), "Siguiente")
        self.boton_volver.rect = pygame.Rect(530, 625, 220, 48)

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
                return
            if evento.key in (pygame.K_RIGHT, pygame.K_PAGEDOWN):
                self.pagina = min(len(self.PAGINAS) - 1, self.pagina + 1)
            elif evento.key in (pygame.K_LEFT, pygame.K_PAGEUP):
                self.pagina = max(0, self.pagina - 1)
        if self.boton_anterior.recibe_clic(evento):
            self.pagina = max(0, self.pagina - 1)
        elif self.boton_siguiente.recibe_clic(evento):
            self.pagina = min(len(self.PAGINAS) - 1, self.pagina + 1)
        elif self.boton_volver.recibe_clic(evento):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        pygame.draw.rect(
            superficie,
            (8, 24, 19, 235),
            (100, 46, 1080, 632),
            border_radius=18,
        )
        pygame.draw.rect(
            superficie,
            AMARILLO,
            (100, 46, 1080, 632),
            width=3,
            border_radius=18,
        )
        titulo, lineas = self.PAGINAS[self.pagina]
        texto_titulo = self.fuente_titulo.render(titulo, True, AMARILLO)
        superficie.blit(texto_titulo, texto_titulo.get_rect(center=(640, 105)))
        self._dibujar_pagina(superficie, lineas)
        indicador = self.fuente.render(
            f"{self.pagina + 1} / {len(self.PAGINAS)}", True, BLANCO
        )
        superficie.blit(indicador, indicador.get_rect(center=(640, 605)))
        self.boton_anterior.habilitado = self.pagina > 0
        self.boton_siguiente.habilitado = self.pagina < len(self.PAGINAS) - 1
        self.dibujar_boton(superficie, self.boton_anterior)
        self.dibujar_boton(superficie, self.boton_siguiente)
        self.dibujar_boton(superficie, self.boton_volver)

    def _dibujar_pagina(
        self, superficie: pygame.Surface, lineas: tuple[str, ...]
    ) -> None:
        if self.pagina == 1:
            claves = (
                "icono_defensor_abelardo",
                "icono_defensor_petro",
                "icono_defensor_uribe",
            )
            y = 190
            for clave, linea in zip(claves, lineas):
                superficie.blit(self.juego.recursos[clave], (150, y - 10))
                y = _dibujar_texto_ajustado(
                    superficie,
                    linea,
                    self.fuente_linea,
                    BLANCO,
                    (225, y),
                    850,
                ) + 13
            return
        if self.pagina == 2:
            claves = (
                "sprite_globo_guerrillero",
                "sprite_globo_eln",
                "sprite_globo_colombia",
                "sprite_globo_ana_lucia",
                "sprite_globo_corrupto",
                "sprite_globo_caos",
            )
            posiciones = (
                (145, 190), (500, 190), (855, 190),
                (145, 390), (500, 390), (855, 390),
            )
            for indice, (clave, posicion) in enumerate(zip(claves, posiciones)):
                caja = pygame.Rect(posicion[0], posicion[1], 320, 150)
                pygame.draw.rect(
                    superficie, (20, 54, 41), caja, border_radius=12
                )
                pygame.draw.rect(
                    superficie,
                    (80, 135, 101),
                    caja,
                    width=2,
                    border_radius=12,
                )
                superficie.blit(
                    self.juego.recursos[clave], (caja.x + 12, caja.y + 12)
                )
                _dibujar_texto_ajustado(
                    superficie,
                    lineas[indice],
                    self.fuente_linea,
                    BLANCO,
                    (caja.x + 76, caja.y + 18),
                    232,
                    25,
                )
            return
        y = 195
        for linea in lineas:
            y = _dibujar_texto_ajustado(
                superficie,
                linea,
                self.fuente_linea,
                BLANCO,
                (155, y),
                970,
                34,
            ) + 16


class PantallaPuntajes(PantallaInformativa):
    """Tabla de los diez mejores resultados del nivel seleccionado."""

    def __init__(self, juego):
        super().__init__(juego, "Puntajes")
        self.gestor = GestorPuntajes(juego.raiz / "data" / "puntajes.json")
        self.nivel = 1
        self.resultados = self.gestor.mejores(self.nivel)
        self.fuente_tabla = pygame.font.Font(None, 27)
        self.pestanas = [
            Boton(
                pygame.Rect(260 + indice * 190, 152, 170, 42),
                f"Nivel {indice + 1}",
            )
            for indice in range(4)
        ]
        self.boton_volver.rect = pygame.Rect(510, 630, 260, 48)

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
                return
            if pygame.K_1 <= evento.key <= pygame.K_4:
                self.nivel = evento.key - pygame.K_0
                self.resultados = self.gestor.mejores(self.nivel)
        for indice, pestana in enumerate(self.pestanas, start=1):
            if pestana.recibe_clic(evento):
                self.nivel = indice
                self.resultados = self.gestor.mejores(self.nivel)
                return
        if self.boton_volver.recibe_clic(evento):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        pygame.draw.rect(
            superficie,
            (8, 24, 19, 235),
            (130, 48, 1020, 630),
            border_radius=18,
        )
        pygame.draw.rect(
            superficie,
            AMARILLO,
            (130, 48, 1020, 630),
            width=3,
            border_radius=18,
        )
        titulo = self.fuente_titulo.render("MEJORES PUNTAJES", True, AMARILLO)
        superficie.blit(titulo, titulo.get_rect(center=(640, 103)))
        for indice, pestana in enumerate(self.pestanas, start=1):
            pestana.habilitado = indice != self.nivel
            self.dibujar_boton(superficie, pestana)
        columnas = (
            ("#", 190),
            ("Jugador", 275),
            ("Puntaje", 650),
            ("Nivel", 790),
            ("Fecha", 930),
        )
        for nombre, x in columnas:
            etiqueta = self.fuente_tabla.render(nombre, True, AMARILLO)
            superficie.blit(etiqueta, (x, 218))

        if not self.resultados:
            texto = self.fuente.render(
                "Aún no hay resultados para este nivel.",
                True,
                BLANCO,
            )
            superficie.blit(texto, texto.get_rect(center=(640, 365)))
        for posicion, registro in enumerate(self.resultados, start=1):
            y = 252 + (posicion - 1) * 34
            fila = pygame.Rect(170, y - 3, 940, 31)
            pygame.draw.rect(
                superficie,
                (86, 66, 27) if posicion == 1 else (35, 57, 46),
                fila,
                border_radius=6,
            )
            color = (
                (255, 225, 105)
                if posicion == 1
                else (220, 230, 230)
                if posicion <= 3
                else BLANCO
            )
            valores = (
                (str(posicion), 190),
                (registro["nombre"][:22], 275),
                (str(registro["puntaje"]), 650),
                (str(registro["nivel"]), 790),
                (registro["fecha"][:10], 930),
            )
            for valor, x in valores:
                texto = self.fuente_tabla.render(valor, True, color)
                superficie.blit(texto, (x, y))
        self.dibujar_boton(superficie, self.boton_volver)


class PantallaCreditos(PantallaInformativa):
    """Reconoce herramientas, inspiración conceptual y límites de la parodia."""

    LINEAS = (
        "Colombia TD — Mucho discurso, pocos globos",
        "Integrantes: [Nombre integrante 1] · [Nombre integrante 2] · [Nombre integrante 3]",
        "Herramientas: Visual Studio Code y GitHub Copilot. Los gráficos originales del proyecto se crearon con apoyo de IA generativa (ChatGPT/OpenAI).",
        "Python: Python Software Foundation, PSF License Version 2.",
        "Pygame Community Edition: pygame-community contributors, LGPL-2.1-or-later.",
        "Pymunk: Victor Blomqvist, MIT License.",
        "No se identifican recursos gráficos de terceros catalogados en assets/. Verificar procedencia y licencia antes de incorporar o redistribuir recursos externos.",
        "Inspiración conceptual: Bloons TD, de Ninja Kiwi; no se reutilizan sus personajes, código ni recursos gráficos.",
        "Obra ficticia de humor y parodia política; sin afiliación oficial con las personas representadas.",
    )

    def __init__(self, juego):
        super().__init__(juego, "Créditos")
        self.boton_volver.rect = pygame.Rect(500, 630, 280, 48)
        self.logo = pygame.transform.smoothscale(
            juego.recursos["logo"], (230, 153)
        )
        self.fuente_creditos = pygame.font.Font(None, 25)

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        pygame.draw.rect(
            superficie,
            (8, 24, 19, 235),
            (110, 45, 1060, 635),
            border_radius=18,
        )
        pygame.draw.rect(
            superficie,
            AMARILLO,
            (110, 45, 1060, 635),
            width=3,
            border_radius=18,
        )
        titulo = self.fuente_titulo.render("CRÉDITOS", True, AMARILLO)
        superficie.blit(titulo, titulo.get_rect(center=(640, 93)))
        superficie.blit(self.logo, (155, 140))
        y = 150
        for indice, linea in enumerate(self.LINEAS):
            color = AMARILLO if indice in (0, 7) else BLANCO
            y = _dibujar_texto_ajustado(
                superficie,
                linea,
                self.fuente_creditos,
                color,
                (420, y),
                690,
                29,
            ) + 13
        self.dibujar_boton(superficie, self.boton_volver)


class ConfiguracionGraficas(PantallaBase):
    """Preferencias visuales persistentes; no ofrece controles de audio."""

    def __init__(self, juego):
        super().__init__(juego)
        self.botones = {
            "pantalla": Boton(pygame.Rect(400, 230, 480, 54), ""),
            "particulas": Boton(pygame.Rect(400, 300, 480, 54), ""),
            "calidad": Boton(pygame.Rect(400, 370, 480, 54), ""),
            "restaurar": Boton(
                pygame.Rect(400, 460, 220, 54), "Predeterminados"
            ),
            "volver": Boton(
                pygame.Rect(660, 460, 220, 54), "Volver al menú"
            ),
        }
        self.mensaje = ""
        self._actualizar_etiquetas()

    def _actualizar_etiquetas(self) -> None:
        ajustes = self.juego.configuracion_grafica
        modo = "Pantalla completa" if self.juego.pantalla_completa else "Ventana"
        particulas = "Activadas" if ajustes["particulas"] else "Desactivadas"
        calidad = ajustes["calidad_efectos"].capitalize()
        self.botones["pantalla"].texto = f"Modo de pantalla: {modo}"
        self.botones["particulas"].texto = f"Partículas: {particulas}"
        self.botones["calidad"].texto = f"Calidad de efectos: {calidad}"

    def _guardar(self) -> None:
        if self.juego.guardar_configuracion_grafica():
            self.mensaje = "Preferencias guardadas."
        else:
            self.mensaje = "No se pudieron guardar las preferencias."

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
            return
        if self.botones["pantalla"].recibe_clic(evento):
            self.juego._alternar_pantalla_completa()
        elif self.botones["particulas"].recibe_clic(evento):
            ajustes = self.juego.configuracion_grafica
            ajustes["particulas"] = not ajustes["particulas"]
            self._guardar()
        elif self.botones["calidad"].recibe_clic(evento):
            ajustes = self.juego.configuracion_grafica
            indice = CALIDADES.index(ajustes["calidad_efectos"])
            ajustes["calidad_efectos"] = CALIDADES[
                (indice + 1) % len(CALIDADES)
            ]
            self._guardar()
        elif self.botones["restaurar"].recibe_clic(evento):
            self.juego.configuracion_grafica = VALORES_PREDETERMINADOS.copy()
            if self.juego.pantalla_completa:
                self.juego._alternar_pantalla_completa()
            else:
                self._guardar()
            self.mensaje = "Valores predeterminados restaurados."
        elif self.botones["volver"].recibe_clic(evento):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
        self._actualizar_etiquetas()

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.dibujar_fondo_menu(superficie)
        pygame.draw.rect(
            superficie,
            (8, 24, 19, 235),
            (210, 78, 860, 565),
            border_radius=18,
        )
        pygame.draw.rect(
            superficie,
            AMARILLO,
            (210, 78, 860, 565),
            width=3,
            border_radius=18,
        )
        titulo = self.fuente_titulo.render(
            "CONFIGURACIÓN GRÁFICA", True, AMARILLO
        )
        superficie.blit(titulo, titulo.get_rect(center=(640, 145)))
        for nombre in ("pantalla", "particulas", "calidad"):
            self.dibujar_boton(superficie, self.botones[nombre])
        self.dibujar_boton(superficie, self.botones["restaurar"])
        self.dibujar_boton(superficie, self.botones["volver"])
        if self.mensaje:
            texto = self.fuente.render(self.mensaje, True, BLANCO)
            superficie.blit(texto, texto.get_rect(center=(640, 560)))


class SeleccionNivel(PantallaBase):
    def __init__(self, juego):
        super().__init__(juego)
        self.nivel_seleccionado = 1
        self.mensaje = ""
        self.configuraciones = juego.configuraciones_niveles
        posiciones = ((30, 106), (650, 106), (30, 370), (650, 370))
        self.botones_nivel = [
            Boton(
                pygame.Rect(x, y, 600, 242),
                "",
                habilitado=self._nivel_disponible(indice + 1),
            )
            for indice, (x, y) in enumerate(posiciones)
        ]
        self.boton_jugar = Boton(
            pygame.Rect(430, 632, 420, 56), "Jugar nivel 1"
        )
        self.boton_volver = Boton(
            pygame.Rect(975, 632, 270, 56), "Volver al menú"
        )
        self.fuente_detalle = pygame.font.Font(None, 27)
        self.fuente_estado = pygame.font.Font(None, 22)

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.juego.cambiar_pantalla(MenuPrincipal(self.juego))
                return
            if evento.key == pygame.K_F3:
                self.juego.modo_depuracion = not self.juego.modo_depuracion
                if not self.juego.modo_depuracion:
                    self.juego.desbloqueo_temporal = False
                self._actualizar_desbloqueos()
                return
            if evento.key == pygame.K_F4 and self.juego.modo_depuracion:
                self.juego.desbloqueo_temporal = (
                    not self.juego.desbloqueo_temporal
                )
                self._actualizar_desbloqueos()
                self.mensaje = (
                    "Desbloqueo temporal activo."
                    if self.juego.desbloqueo_temporal
                    else "Desbloqueo temporal desactivado."
                )
                return
            if pygame.K_1 <= evento.key <= pygame.K_4:
                self._seleccionar_nivel(evento.key - pygame.K_0 - 1)
                return
            if evento.key == pygame.K_RETURN:
                self._abrir_nivel()
                return

        for indice, boton in enumerate(self.botones_nivel, start=1):
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and boton.rect.collidepoint(evento.pos):
                self._seleccionar_nivel(indice - 1)
                return
        if self.boton_jugar.recibe_clic(evento):
            self._abrir_nivel()
        elif self.boton_volver.recibe_clic(evento):
            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))

    def _nivel_disponible(self, nivel: int) -> bool:
        return nivel <= self.juego.progreso or (
            self.juego.modo_depuracion and self.juego.desbloqueo_temporal
        )

    def _actualizar_desbloqueos(self) -> None:
        for nivel, boton in enumerate(self.botones_nivel, start=1):
            boton.habilitado = self._nivel_disponible(nivel)
        self.boton_jugar.habilitado = self._nivel_disponible(
            self.nivel_seleccionado
        )

    def _seleccionar_nivel(self, indice: int) -> None:
        if not 0 <= indice < len(self.configuraciones):
            return
        nivel = indice + 1
        if not self._nivel_disponible(nivel):
            self.mensaje = "Nivel bloqueado: completa el anterior."
            return
        self.nivel_seleccionado = nivel
        self.boton_jugar.texto = f"Jugar nivel {nivel}"
        self.boton_jugar.habilitado = True
        self.mensaje = ""

    def _abrir_nivel(self) -> None:
        if self._nivel_disponible(self.nivel_seleccionado):
            from src.partida import Partida

            self.juego.cambiar_pantalla(
                Partida(self.juego, self.nivel_seleccionado)
            )

    def dibujar(self, superficie: pygame.Surface) -> None:
        superficie.fill((14, 33, 27))
        titulo = self.fuente_titulo.render("Campaña Colombia TD", True, AMARILLO)
        superficie.blit(titulo, titulo.get_rect(center=(640, 52)))

        for indice, (boton, configuracion) in enumerate(
            zip(self.botones_nivel, self.configuraciones), start=1
        ):
            rect = boton.rect
            color = (255, 207, 63) if indice == self.nivel_seleccionado else (90, 125, 103)
            pygame.draw.rect(superficie, (28, 57, 43), rect, border_radius=12)
            pygame.draw.rect(superficie, color, rect, width=3, border_radius=12)
            miniatura = self.juego.recursos[f"miniatura_mapa_{indice}"]
            superficie.blit(miniatura, (rect.x + 14, rect.y + 29))
            lineas = (
                (configuracion["nombre"], AMARILLO),
                (f'Dificultad: {configuracion["dificultad"]}', BLANCO),
                (f'{len(configuracion["oleadas"])} oleadas', BLANCO),
            )
            for linea, (texto, color_texto) in enumerate(lineas):
                etiqueta = self.fuente_detalle.render(texto, True, color_texto)
                superficie.blit(etiqueta, (rect.x + 285, rect.y + 55 + linea * 38))
            if not self._nivel_disponible(indice):
                velo = pygame.Surface(miniatura.get_size(), pygame.SRCALPHA)
                velo.fill((0, 0, 0, 180))
                superficie.blit(velo, (rect.x + 14, rect.y + 29))
                cx, cy = rect.x + 139, rect.y + 121
                pygame.draw.arc(
                    superficie, BLANCO, (cx - 14, cy - 22, 28, 30), 0, 3.14, 4
                )
                pygame.draw.rect(
                    superficie, BLANCO, (cx - 19, cy - 2, 38, 29), border_radius=4
                )
                bloqueado = self.fuente_detalle.render(
                    "BLOQUEADO", True, (255, 170, 150)
                )
                superficie.blit(
                    bloqueado,
                    bloqueado.get_rect(center=(rect.x + 430, rect.y + 174)),
                )
            else:
                progreso = self.fuente_estado.render(
                    "DESBLOQUEADO", True, (120, 235, 155)
                )
                superficie.blit(progreso, (rect.x + 285, rect.y + 174))

        self._actualizar_desbloqueos()
        self.dibujar_boton(superficie, self.boton_jugar)
        self.dibujar_boton(superficie, self.boton_volver)
        estado = (
            f"Progreso guardado: nivel {self.juego.progreso}."
            if not self.juego.desbloqueo_temporal
            else "Pruebas: desbloqueo temporal; no se guardará."
        )
        texto_estado = self.fuente_estado.render(estado, True, BLANCO)
        superficie.blit(texto_estado, (32, 650))
        if self.juego.modo_depuracion:
            depuracion = self.fuente_estado.render(
                "F3: salir debug | F4: desbloqueo temporal",
                True,
                (110, 220, 255),
            )
            superficie.blit(depuracion, (32, 680))
