from pathlib import Path
from datetime import datetime
from uuid import uuid4

import pygame
import pymunk

from src.defensor import (
    CONFIGURACIONES_DEFENSOR,
    DEFENSORES,
    Defensor,
)
from src.efectos import (
    ConfetiVisual,
    EfectoImpacto,
    EfectoTemporal,
    Explosion,
    TextoFlotante,
)
from src.globo import Globo, TIPOS_GLOBO
from src.nivel import Nivel
from src.oleada import Oleada
from src.pantallas import AMARILLO, BLANCO, Boton, PantallaBase
from src.proyectil import (
    COLISION_GLOBO,
    COLISION_PROYECTIL,
    Proyectil,
)
from src.puntajes import GestorPuntajes


class Partida(PantallaBase):
    """Gestiona el nivel, las defensas, la física y el HUD de combate."""

    ANCHO_MAPA = 960
    RADIO_HUELLA_DEFENSOR = Defensor.RADIO_HUELLA_DEFENSOR
    RADIO_SELECCION_DEFENSOR = Defensor.RADIO_SELECCION
    PASO_FISICA = 1 / 120

    def __init__(self, juego, identificador_nivel: int = 1):
        if not 1 <= identificador_nivel <= 4:
            raise ValueError(f"Nivel fuera de rango: {identificador_nivel}")
        super().__init__(juego)
        configuracion = juego.configuraciones_niveles[identificador_nivel - 1]
        mapa = Path(configuracion["mapa"]).stem
        ruta_configuracion = (
            juego.raiz / "niveles" / f"nivel_{identificador_nivel}.json"
        )
        self.nivel = Nivel.cargar(
            ruta_configuracion, juego.recursos[f"mapa_{mapa}"]
        )
        self.identificador_nivel = identificador_nivel
        self.id_partida = uuid4().hex
        self.vidas = self.nivel.vidas_iniciales
        self.monedas = self.nivel.monedas_iniciales
        self.globos_destruidos = 0
        self.oleadas_completadas = 0
        self.oleada = self._crear_oleada(1)
        self.pausada = False
        self.modo_depuracion = juego.modo_depuracion
        self._prueba_individual = False
        self._partida_debug = juego.modo_depuracion
        self.alerta_jefe_restante = 0.0
        self.mensaje = "ESPACIO: iniciar oleada. 1-3: seleccionar defensor."
        self.fuente_pequena = pygame.font.Font(None, 24)
        self.fuente_tarjeta = pygame.font.Font(None, 21)
        self.fuente_estado = pygame.font.Font(None, 18)
        self.defensores: list[Defensor] = []
        self.proyectiles: list[Proyectil] = []
        self.efectos: list[EfectoTemporal] = []
        self.defensor_seleccionado: str | None = None
        self.defensor_inspeccionado: Defensor | None = None
        self.previsualizacion: Defensor | None = None
        self.defensor_venta_pendiente: Defensor | None = None
        self.confirmando_venta = False
        self.multiplicador_velocidad = 1

        self._espacio = pymunk.Space()
        self._espacio.gravity = (0, 0)
        self._cuerpos_globo: dict[Globo, tuple[pymunk.Body, pymunk.Shape]] = {}
        self._globos_por_forma: dict[int, Globo] = {}
        self._cuerpos_proyectil: dict[
            Proyectil, tuple[pymunk.Body, pymunk.Shape]
        ] = {}
        self._proyectiles_por_forma: dict[int, Proyectil] = {}
        self._impactos: list[tuple[Proyectil, Globo]] = []
        self._globos_por_retirar: set[Globo] = set()
        self._proyectiles_por_retirar: set[Proyectil] = set()
        self._acumulador_fisica = 0.0
        self._espacio.on_collision(
            COLISION_GLOBO,
            COLISION_PROYECTIL,
            begin=self._registrar_impacto,
        )

        self.botones_tienda = {
            tipo: Boton(
                pygame.Rect(978, 192 + indice * 48, 282, 44),
                "",
            )
            for indice, tipo in enumerate(DEFENSORES)
        }
        self.boton_iniciar = Boton(
            pygame.Rect(978, 542, 282, 36), "Iniciar oleada 1"
        )
        self.boton_pausa = Boton(pygame.Rect(978, 582, 282, 36), "Pausar")
        self.boton_velocidad = Boton(
            pygame.Rect(978, 622, 282, 36), "Velocidad: x1"
        )
        self.boton_mejorar = Boton(
            pygame.Rect(978, 455, 282, 36), "Mejorar"
        )
        self.boton_vender = Boton(
            pygame.Rect(978, 495, 282, 36), "Vender"
        )
        self.boton_menu_pausa = Boton(
            pygame.Rect(978, 622, 282, 36), "Volver a niveles"
        )
        self.boton_confirmar_venta = Boton(
            pygame.Rect(440, 390, 180, 52), "Confirmar venta"
        )
        self.boton_cancelar_venta = Boton(
            pygame.Rect(660, 390, 180, 52), "Cancelar"
        )

    @property
    def puntaje(self) -> int:
        return 10 * self.globos_destruidos + 100 * self.oleadas_completadas + 50 * max(
            self.vidas, 0
        )

    def _crear_oleada(self, numero: int) -> Oleada:
        return Oleada(
            numero,
            self.nivel.oleadas[numero - 1],
            self.nivel,
            self.juego.recursos,
        )

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if self.confirmando_venta:
            self._manejar_confirmacion_venta(evento)
            return

        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                if self.defensor_inspeccionado is not None:
                    self.defensor_inspeccionado = None
                    self.mensaje = "Defensor deseleccionado."
                elif self.defensor_seleccionado is not None:
                    self._cancelar_seleccion()
                else:
                    self._alternar_pausa()
            elif evento.key == pygame.K_F3:
                self._alternar_depuracion()
            elif self._manejar_tecla_debug(evento):
                return
            elif evento.key == pygame.K_SPACE:
                self._iniciar_oleada()
            elif not self.pausada and evento.key == pygame.K_u:
                self._mejorar_defensor()
            elif not self.pausada and evento.key == pygame.K_v:
                self._solicitar_venta()
            elif not self.pausada and evento.key in (
                pygame.K_1,
                pygame.K_2,
                pygame.K_3,
            ):
                tipos = tuple(DEFENSORES)
                self._seleccionar_defensor(tipos[evento.key - pygame.K_1])
            return

        if evento.type != pygame.MOUSEBUTTONDOWN:
            return
        if evento.button == 3:
            if self.defensor_seleccionado is not None:
                self._cancelar_seleccion()
            elif self.defensor_inspeccionado is not None:
                self.defensor_inspeccionado = None
                self.mensaje = "Defensor deseleccionado."
            return
        if evento.button != 1:
            return

        if self.pausada:
            if self.boton_pausa.recibe_clic(evento):
                self._alternar_pausa()
            elif self.boton_menu_pausa.recibe_clic(evento):
                from src.pantallas import SeleccionNivel

                self._liberar_recursos()
                self.juego.cambiar_pantalla(SeleccionNivel(self.juego))
            return

        for tipo, boton in self.botones_tienda.items():
            if boton.recibe_clic(evento):
                self._seleccionar_defensor(tipo)
                return
        if (
            self.defensor_inspeccionado is not None
            and self.boton_mejorar.recibe_clic(evento)
        ):
            self._mejorar_defensor()
            return
        if (
            self.defensor_inspeccionado is not None
            and self.boton_vender.recibe_clic(evento)
        ):
            self._solicitar_venta()
            return
        if self.boton_iniciar.recibe_clic(evento):
            self._iniciar_oleada()
        elif self.boton_pausa.recibe_clic(evento):
            self._alternar_pausa()
        elif self.boton_velocidad.recibe_clic(evento):
            self.multiplicador_velocidad = (
                2 if self.multiplicador_velocidad == 1 else 1
            )
            self.boton_velocidad.texto = (
                f"Velocidad: x{self.multiplicador_velocidad}"
            )
            self.mensaje = (
                f"Velocidad de partida x{self.multiplicador_velocidad}."
            )
        elif self.defensor_seleccionado is not None and evento.pos[0] < self.ANCHO_MAPA:
            self._intentar_colocar(evento.pos)
        elif evento.pos[0] < self.ANCHO_MAPA:
            self._seleccionar_defensor_colocado(evento.pos)

    def _manejar_tecla_debug(self, evento: pygame.event.Event) -> bool:
        if not self.modo_depuracion or self.pausada:
            return False

        tecla = evento.key
        modificadores = getattr(evento, "mod", 0)
        if modificadores & pygame.KMOD_SHIFT:
            if pygame.K_1 <= tecla <= pygame.K_9:
                self._seleccionar_oleada_prueba(tecla - pygame.K_0)
                return True
            if tecla == pygame.K_0:
                self._seleccionar_oleada_prueba(10)
                return True
            if pygame.K_F1 <= tecla <= pygame.K_F12:
                self._seleccionar_oleada_prueba(tecla - pygame.K_F1 + 1)
                return True

        if modificadores & pygame.KMOD_CTRL:
            if pygame.K_1 <= tecla <= pygame.K_6:
                tipos = tuple(TIPOS_GLOBO)
                self._agregar_enemigo_debug(tipos[tecla - pygame.K_1])
                return True
            if tecla == pygame.K_b:
                self._agregar_enemigo_debug("caos_nacional")
                return True

        if tecla in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            self._partida_debug = True
            self.monedas += 500
            self.mensaje = "Depuración: +500 monedas de prueba."
            return True
        if tecla == pygame.K_c and self.oleada.activa:
            self._partida_debug = True
            self.oleada.completar_en_depuracion()
            self.mensaje = "Oleada completada (depuración)."
            return True
        return False

    def _agregar_enemigo_debug(self, tipo: str) -> None:
        self._partida_debug = True
        self.oleada.agregar_enemigo(tipo)
        if tipo == "caos_nacional":
            self.alerta_jefe_restante = 4.0
        self.mensaje = f"Depuración: generado {tipo.replace('_', ' ')}."

    def actualizar(self, delta_tiempo: float) -> None:
        if delta_tiempo < 0:
            raise ValueError("El delta time no puede ser negativo.")
        if self.pausada or self.vidas <= 0:
            return

        delta_simulacion = delta_tiempo * self.multiplicador_velocidad
        for defensor in self.defensores:
            defensor.actualizar_animacion(delta_simulacion)
        self.alerta_jefe_restante = max(
            0.0, self.alerta_jefe_restante - delta_simulacion
        )
        self._actualizar_aura_ana_lucia()
        escapados = self.oleada.actualizar(delta_simulacion)
        self.vidas -= sum(globo.vidas_perdidas for globo in escapados)
        self._globos_por_retirar.update(escapados)
        if self.vidas <= 0:
            self.vidas = 0
            self._vaciar_eliminaciones()
            self._mostrar_resultado("derrota")
            return

        self._registrar_globos()
        for globo in self.oleada.enemigos[:]:
            invocados = globo.actualizar_habilidad(delta_simulacion)
            for tipo in invocados:
                self.oleada.agregar_enemigo(tipo, globo)
                self._partida_debug = self._partida_debug or self.modo_depuracion

        for defensor in self.defensores:
            objetivos_habilidad = defensor.actualizar_habilidad(
                self.oleada.enemigos, delta_simulacion
            )
            if objetivos_habilidad:
                self.efectos.append(
                    EfectoTemporal(
                        defensor.posicion,
                        self.juego.recursos["efecto_rugido"],
                        0.65,
                    )
                )
                self.mensaje = (
                    f"{defensor.nombre_personaje} usa {defensor.habilidad}."
                )
                for objetivo in objetivos_habilidad:
                    self._aplicar_danio_globo(
                        objetivo, defensor.danio_habilidad
                    )

            objetivo = defensor.atacar_automaticamente(
                self.oleada.enemigos, delta_simulacion
            )
            if objetivo is not None:
                defensor.iniciar_animacion_ataque(objetivo.posicion)
                proyectil = Proyectil(
                    defensor.posicion,
                    objetivo,
                    defensor,
                    self.juego.recursos,
                    self._espacio,
                )
                self.proyectiles.append(proyectil)
                self._cuerpos_proyectil[proyectil] = (
                    proyectil.cuerpo,
                    proyectil.forma,
                )
                self._proyectiles_por_forma[id(proyectil.forma)] = proyectil

        self._acumulador_fisica += delta_simulacion
        while (
            self._acumulador_fisica >= self.PASO_FISICA
            and self.proyectiles
        ):
            self._sincronizar_globos()
            self._espacio.step(self.PASO_FISICA)
            self._procesar_impactos()
            self._actualizar_proyectiles(self.PASO_FISICA)
            self._vaciar_eliminaciones()
            self._acumulador_fisica -= self.PASO_FISICA
        if not self.proyectiles:
            self._acumulador_fisica = 0.0
            self._vaciar_eliminaciones()

        self.efectos = [
            efecto
            for efecto in self.efectos
            if not efecto.actualizar(delta_simulacion)
        ]
        self._actualizar_aura_ana_lucia()
        if self.oleada.completada:
            self._resolver_oleada()

    def _actualizar_aura_ana_lucia(self) -> None:
        emisores = [
            globo
            for globo in self.oleada.enemigos
            if globo.tipo == "ana_lucia"
            and not globo.destruido
            and not globo.terminado
        ]
        for globo in self.oleada.enemigos:
            globo.factor_aura_velocidad = 1.0
            if globo.destruido or globo.terminado:
                continue
            if any(
                globo is not emisor
                and globo.posicion.distance_to(emisor.posicion) <= 100
                for emisor in emisores
            ):
                globo.factor_aura_velocidad = 1.25

    def dibujar(self, superficie: pygame.Surface) -> None:
        self.nivel.dibujar(superficie)
        if self.modo_depuracion:
            self.nivel.dibujar_mascara_debug(superficie)
            for defensor in self.defensores:
                defensor.dibujar_radio_debug(superficie)
                pygame.draw.circle(
                    superficie,
                    (255, 215, 65),
                    (round(defensor.posicion.x), round(defensor.posicion.y)),
                    defensor.radio_huella,
                    width=2,
                )
            for globo in self.oleada.enemigos:
                pygame.draw.circle(
                    superficie,
                    (255, 115, 65),
                    (round(globo.posicion.x), round(globo.posicion.y)),
                    round(globo.radio_colision),
                    width=1,
                )
                if globo.tipo == "ana_lucia":
                    pygame.draw.circle(
                        superficie,
                        (190, 90, 245),
                        (round(globo.posicion.x), round(globo.posicion.y)),
                        100,
                        width=1,
                    )

        if self.defensor_inspeccionado is not None:
            defensor = self.defensor_inspeccionado
            defensor.dibujar_radio_debug(superficie)
            pygame.draw.circle(
                superficie,
                AMARILLO,
                (round(defensor.posicion.x), round(defensor.posicion.y)),
                defensor.radio_huella + 3,
                width=2,
            )

        for defensor in self.defensores:
            defensor.dibujar(superficie)
        for globo in self.oleada.enemigos:
            globo.dibujar(superficie)
            if globo.ralentizacion_restante > 0:
                pygame.draw.circle(
                    superficie,
                    (75, 220, 245),
                    (round(globo.posicion.x), round(globo.posicion.y)),
                    round(globo.radio_colision + 3),
                    width=2,
                )
                estado = self.fuente_estado.render(
                    f"LENTO {globo.ralentizacion_restante:.1f}s",
                    True,
                    (115, 245, 255),
                )
                superficie.blit(
                    estado,
                    estado.get_rect(
                        center=(
                            round(globo.posicion.x),
                            round(globo.posicion.y + globo.radio_colision + 12),
                        )
                    ),
                )
        for proyectil in self.proyectiles:
            proyectil.dibujar(superficie)
            if self.modo_depuracion:
                proyectil.dibujar_sensor(superficie)
        for efecto in self.efectos:
            efecto.dibujar(superficie)

        jefe = next(
            (globo for globo in self.oleada.enemigos if globo.es_jefe),
            None,
        )
        if jefe is not None:
            panel_jefe = pygame.Rect(245, 16, 470, 48)
            pygame.draw.rect(superficie, (30, 20, 24), panel_jefe, border_radius=8)
            pygame.draw.rect(
                superficie, (235, 180, 55), panel_jefe, width=2, border_radius=8
            )
            texto_jefe = self.fuente_estado.render(
                f"CAOS NACIONAL  {jefe.resistencia}/{jefe.resistencia_maxima}",
                True,
                (255, 230, 160),
            )
            superficie.blit(texto_jefe, (panel_jefe.x + 12, panel_jefe.y + 5))
            barra = pygame.Rect(panel_jefe.x + 12, panel_jefe.y + 27, 446, 11)
            pygame.draw.rect(superficie, (70, 35, 40), barra, border_radius=5)
            barra.width = round(
                barra.width * jefe.resistencia / jefe.resistencia_maxima
            )
            pygame.draw.rect(superficie, (225, 58, 52), barra, border_radius=5)
        if self.alerta_jefe_restante > 0:
            alerta = self.fuente_titulo.render(
                "¡LLEGÓ EL CAOS NACIONAL!", True, (255, 230, 105)
            )
            superficie.blit(alerta, alerta.get_rect(center=(480, 92)))

        if self.previsualizacion is not None and not self.pausada:
            posicion = self.juego.posicion_a_logica(pygame.mouse.get_pos())
            if 0 <= posicion[0] < self.ANCHO_MAPA and 0 <= posicion[1] < self.nivel.alto:
                valido, motivo = self.validar_colocacion(
                    posicion, self.previsualizacion, self.nivel
                )
                self.previsualizacion.dibujar_radio(
                    superficie, posicion, valido
                )
                self.previsualizacion.dibujar(
                    superficie, posicion=posicion, vista_previa=True
                )
                pygame.draw.circle(
                    superficie,
                    (70, 255, 120) if valido else (255, 65, 65),
                    (round(posicion[0]), round(posicion[1])),
                    self.previsualizacion.radio_huella,
                    width=2,
                )
            else:
                motivo = "Fuera del mapa."
        else:
            posicion = self.juego.posicion_a_logica(pygame.mouse.get_pos())
            motivo = "Selecciona un defensor para probar la huella."

        pygame.draw.rect(superficie, (18, 35, 29), (960, 0, 320, 720))
        titulo = self.fuente.render(self.nivel.nombre, True, AMARILLO)
        superficie.blit(titulo, (984, 24))
        estadisticas = (
            ("Vidas", self.vidas),
            ("Monedas", self.monedas),
            ("Oleada", f"{self.oleada.numero} / {len(self.nivel.oleadas)}"),
            ("Puntaje", self.puntaje),
        )
        for indice, (etiqueta, valor) in enumerate(estadisticas):
            y = 58 + indice * 27
            texto = self.fuente_estado.render(etiqueta, True, BLANCO)
            numero = self.fuente_estado.render(str(valor), True, AMARILLO)
            superficie.blit(texto, (985, y))
            superficie.blit(numero, (1110, y))

        encabezado = self.fuente_pequena.render(
            "DEFENSORES  (1-3)", True, AMARILLO
        )
        superficie.blit(encabezado, (985, 170))
        for tipo, boton in self.botones_tienda.items():
            configuracion = CONFIGURACIONES_DEFENSOR[tipo]
            inicial = configuracion["niveles"][0]
            boton.habilitado = True
            boton.dibujar(superficie, self.fuente_estado)
            superficie.blit(
                self.juego.recursos[configuracion["icono_key"]],
                (boton.rect.x + 2, boton.rect.y - 2),
            )
            nombre = self.fuente_estado.render(
                configuracion["nombre_personaje"], True, BLANCO
            )
            precio = self.fuente_tarjeta.render(
                f'{inicial["precio_inicial"]} monedas',
                True,
                AMARILLO
                if self.monedas >= inicial["precio_inicial"]
                else (255, 125, 125),
            )
            superficie.blit(nombre, (boton.rect.x + 56, boton.rect.y + 3))
            superficie.blit(precio, (boton.rect.x + 160, boton.rect.y + 9))

        pygame.draw.rect(
            superficie,
            (12, 47, 36),
            (974, 337, 292, 110),
            border_radius=8,
        )
        pygame.draw.rect(
            superficie,
            AMARILLO if self.defensor_inspeccionado else (70, 105, 85),
            (974, 337, 292, 110),
            width=1,
            border_radius=8,
        )
        defensor = self.defensor_inspeccionado
        if defensor is None:
            ayuda = self.fuente_estado.render(
                "Clic en un defensor para ver sus mejoras.",
                True,
                BLANCO,
            )
            superficie.blit(ayuda, (985, 373))
            self.boton_mejorar.habilitado = False
            self.boton_vender.habilitado = False
        else:
            superficie.blit(defensor.icono, (980, 343))
            nombre = self.fuente_estado.render(
                f"{defensor.nombre_personaje}: {defensor.nombre}",
                True,
                AMARILLO,
            )
            nivel = self.fuente_estado.render(
                f"Nivel {defensor.nivel_mejora}",
                True,
                BLANCO,
            )
            superficie.blit(nombre, (1034, 343))
            superficie.blit(nivel, (1034, 363))
            for indice in range(defensor.nivel_maximo):
                color = (
                    AMARILLO
                    if indice < defensor.nivel_mejora
                    else (90, 100, 95)
                )
                pygame.draw.circle(
                    superficie,
                    color,
                    (1208 + indice * 16, 372),
                    5,
                )
            datos = (
                f"Daño {defensor.danio} | Alcance {defensor.alcance} px",
                f"Cadencia {defensor.ataques_por_segundo:g} ataques/s",
                defensor.estado_habilidad,
            )
            for indice, linea in enumerate(datos):
                texto = self.fuente_estado.render(linea, True, BLANCO)
                superficie.blit(texto, (985, 389 + indice * 18))

            costo = defensor.costo_siguiente_mejora
            self.boton_mejorar.texto = (
                "Nivel máximo"
                if costo is None
                else f"Mejorar (U) - {costo} monedas"
            )
            self.boton_mejorar.habilitado = (
                costo is not None and self.monedas >= costo
            )
            reembolso = defensor.inversion_total * 70 // 100
            self.boton_vender.texto = f"Vender (V) +{reembolso}"
            self.boton_vender.habilitado = True
            self.boton_mejorar.dibujar(superficie, self.fuente_estado)
            self.boton_vender.dibujar(superficie, self.fuente_estado)

        self.boton_iniciar.habilitado = not self.oleada.activa
        self.boton_iniciar.texto = (
            "Oleada en curso"
            if self.oleada.activa
            else f"Iniciar oleada {self.oleada.numero}"
        )
        self.boton_pausa.texto = "Continuar" if self.pausada else "Pausar"
        self.boton_iniciar.dibujar(superficie, self.fuente_pequena)
        self.boton_pausa.dibujar(superficie, self.fuente_pequena)
        self.boton_velocidad.texto = f"Velocidad: x{self.multiplicador_velocidad}"
        if self.pausada:
            self.boton_menu_pausa.dibujar(superficie, self.fuente_pequena)
        else:
            self.boton_velocidad.dibujar(superficie, self.fuente_pequena)

        mensaje = self.fuente_estado.render(self.mensaje, True, BLANCO)
        superficie.blit(mensaje, (980, 670))
        if self.modo_depuracion:
            posicion_pantalla = pygame.mouse.get_pos()
            posicion_logica = self.juego.posicion_a_logica(posicion_pantalla)
            coordenada_mapa = (
                posicion_logica
                if 0 <= posicion_logica[0] < self.ANCHO_MAPA
                and 0 <= posicion_logica[1] < self.nivel.alto
                else None
            )
            coordenada_texto = (
                "fuera del mapa"
                if coordenada_mapa is None
                else f"{round(coordenada_mapa[0])}, {round(coordenada_mapa[1])}"
            )
            lineas_debug = (
                f"Pantalla: {posicion_pantalla[0]}, {posicion_pantalla[1]}",
                f"Imagen original: {coordenada_texto}",
                f"Colocación: {'válida' if not motivo else motivo}",
            )
            panel_debug = pygame.Surface((440, 82), pygame.SRCALPHA)
            panel_debug.fill((5, 15, 10, 205))
            superficie.blit(panel_debug, (8, 8))
            for indice, linea in enumerate(lineas_debug):
                texto_debug = self.fuente_estado.render(
                    linea, True, (255, 245, 180)
                )
                superficie.blit(texto_debug, (16, 13 + indice * 21))
            instrucciones = self.fuente_estado.render(
                "F3: depurar | Mayus+F1-F12: oleada | Ctrl+1-6: enemigo | Ctrl+B: jefe | +: monedas",
                True,
                (110, 220, 255),
            )
            superficie.blit(instrucciones, (978, 692))

        if self.pausada:
            velo = pygame.Surface(superficie.get_size(), pygame.SRCALPHA)
            velo.fill((0, 0, 0, 150))
            superficie.blit(velo, (0, 0))
            pausa = self.fuente_titulo.render("PAUSA", True, AMARILLO)
            superficie.blit(pausa, pausa.get_rect(center=(480, 330)))
            self.boton_pausa.dibujar(superficie, self.fuente)
            self.boton_menu_pausa.dibujar(superficie, self.fuente)

        if self.confirmando_venta:
            velo = pygame.Surface(superficie.get_size(), pygame.SRCALPHA)
            velo.fill((0, 0, 0, 180))
            superficie.blit(velo, (0, 0))
            pygame.draw.rect(
                superficie,
                (18, 55, 39),
                (350, 270, 580, 220),
                border_radius=16,
            )
            pygame.draw.rect(
                superficie,
                AMARILLO,
                (350, 270, 580, 220),
                width=3,
                border_radius=16,
            )
            defensor_pendiente = self.defensor_venta_pendiente
            if defensor_pendiente is not None:
                reembolso = defensor_pendiente.inversion_total * 70 // 100
                pregunta = self.fuente.render(
                    f"¿Vender {defensor_pendiente.nombre_personaje}?",
                    True,
                    BLANCO,
                )
                detalle = self.fuente_pequena.render(
                    f"Recibirás {reembolso} monedas (70% de la inversión).",
                    True,
                    AMARILLO,
                )
                superficie.blit(
                    pregunta,
                    pregunta.get_rect(center=(640, 330)),
                )
                superficie.blit(
                    detalle,
                    detalle.get_rect(center=(640, 365)),
                )
            self.boton_confirmar_venta.dibujar(superficie, self.fuente_pequena)
            self.boton_cancelar_venta.dibujar(superficie, self.fuente_pequena)
    def _seleccionar_defensor(self, tipo: str) -> None:
        if self.pausada:
            return
        clase = DEFENSORES[tipo]
        self.defensor_inspeccionado = None
        self.defensor_seleccionado = tipo
        self.previsualizacion = clase((0, 0), self.juego.recursos)
        precio = int(
            CONFIGURACIONES_DEFENSOR[tipo]["niveles"][0]["precio_inicial"]
        )
        if self.monedas < precio:
            nombre = CONFIGURACIONES_DEFENSOR[tipo]["nombre_personaje"]
            self.mensaje = f"Necesitas {precio} monedas para {nombre}."
        else:
            self.mensaje = (
                f"Coloca a {CONFIGURACIONES_DEFENSOR[tipo]['nombre_personaje']}."
            )

    def _intentar_colocar(self, posicion: tuple[int, int]) -> bool:
        if self.defensor_seleccionado is None or self.previsualizacion is None:
            return False
        tipo = self.defensor_seleccionado
        clase = DEFENSORES[tipo]
        valido, motivo = self.validar_colocacion(
            posicion, self.previsualizacion, self.nivel
        )
        if not valido:
            self.mensaje = motivo
            return False

        defensor = clase(posicion, self.juego.recursos)
        self.defensores.append(defensor)
        self.monedas -= defensor.precio_inicial
        self._agregar_efecto(
            EfectoTemporal(
                pygame.Vector2(posicion),
                self.juego.recursos["efecto_moneda"],
                0.55,
                self._calidad_efectos,
            )
        )
        self._agregar_efecto(
            TextoFlotante(
                f"-{defensor.precio_inicial}",
                posicion,
                self.fuente_estado,
                (255, 155, 110),
            )
        )
        self._cancelar_seleccion()
        self.defensor_inspeccionado = defensor
        self.mensaje = f"{defensor.nombre_personaje} colocado."
        return True

    def validar_colocacion(
        self,
        posicion: tuple[float, float],
        defensor: Defensor,
        nivel: Nivel,
    ) -> tuple[bool, str]:
        """Valida fondos, máscara física y separación en vista previa y compra."""
        if self.monedas < defensor.precio_inicial:
            return False, "Monedas insuficientes."
        valido, motivo = nivel.validar_huella(
            posicion, defensor.radio_huella
        )
        if not valido:
            return False, motivo
        centro = pygame.Vector2(posicion)
        for existente in self.defensores:
            separacion = defensor.radio_huella + existente.radio_huella
            if centro.distance_to(existente.posicion) < separacion:
                return False, "Otro defensor ocupa la posición."
        return True, ""

    def _seleccionar_defensor_colocado(
        self, posicion: tuple[float, float]
    ) -> None:
        punto = pygame.Vector2(posicion)
        self.defensor_inspeccionado = next(
            (
                defensor
                for defensor in reversed(self.defensores)
                if defensor.posicion.distance_to(punto)
                <= self.RADIO_SELECCION_DEFENSOR
            ),
            None,
        )
        if self.defensor_inspeccionado is None:
            self.mensaje = "Defensor deseleccionado."
        else:
            self.mensaje = (
                f"{self.defensor_inspeccionado.nombre_personaje} seleccionado."
            )

    def _mejorar_defensor(self) -> bool:
        defensor = self.defensor_inspeccionado
        if defensor is None or defensor not in self.defensores:
            return False
        costo = defensor.costo_siguiente_mejora
        if costo is None:
            self.mensaje = "Nivel máximo."
            return False
        if self.monedas < costo:
            self.mensaje = f"Faltan monedas: la mejora cuesta {costo}."
            return False

        costo_pagado = defensor.mejorar()
        if costo_pagado is None:
            return False
        self.monedas -= costo_pagado
        self._agregar_efecto(
            EfectoTemporal(
                defensor.posicion,
                self.juego.recursos["efecto_moneda"],
                0.65,
                self._calidad_efectos,
            )
        )
        self._agregar_efecto(
            TextoFlotante(
                "¡Mejorado!",
                defensor.posicion,
                self.fuente_estado,
                (130, 255, 165),
            )
        )
        self.mensaje = (
            f"{defensor.nombre_personaje}: {defensor.nombre}."
        )
        return True

    def _solicitar_venta(self) -> None:
        if (
            self.defensor_inspeccionado is None
            or self.defensor_inspeccionado not in self.defensores
        ):
            return
        self.defensor_venta_pendiente = self.defensor_inspeccionado
        self.confirmando_venta = True

    def _manejar_confirmacion_venta(
        self, evento: pygame.event.Event
    ) -> None:
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_RETURN:
                self._confirmar_venta()
            elif evento.key == pygame.K_ESCAPE:
                self._cancelar_venta()
            return
        if evento.type != pygame.MOUSEBUTTONDOWN:
            return
        if evento.button == 3:
            self._cancelar_venta()
        elif self.boton_confirmar_venta.recibe_clic(evento):
            self._confirmar_venta()
        elif self.boton_cancelar_venta.recibe_clic(evento):
            self._cancelar_venta()

    def _confirmar_venta(self) -> bool:
        defensor = self.defensor_venta_pendiente
        if defensor is None or defensor not in self.defensores:
            self._cancelar_venta()
            return False

        reembolso = defensor.inversion_total * 70 // 100
        self.monedas += reembolso
        self.defensores.remove(defensor)
        for proyectil in self.proyectiles[:]:
            if proyectil.defensor_origen is defensor:
                self._proyectiles_por_retirar.add(proyectil)
        self._vaciar_eliminaciones()
        self.defensor_inspeccionado = None
        self._cancelar_venta()
        self.mensaje = (
            f"{defensor.nombre_personaje} vendido por {reembolso} monedas."
        )
        return True

    def _cancelar_venta(self) -> None:
        self.confirmando_venta = False
        self.defensor_venta_pendiente = None

    def _cancelar_seleccion(self) -> None:
        self.defensor_seleccionado = None
        self.previsualizacion = None

    def _iniciar_oleada(self) -> None:
        if self.pausada:
            return
        if self.oleada.iniciar():
            self.mensaje = f"Oleada {self.oleada.numero} en curso."

    def _alternar_pausa(self) -> None:
        self.pausada = not self.pausada
        if self.pausada:
            self._cancelar_seleccion()
            self.mensaje = "Partida en pausa."
        else:
            self.mensaje = "Partida reanudada."

    def _alternar_depuracion(self) -> None:
        self.modo_depuracion = not self.modo_depuracion
        self.juego.modo_depuracion = self.modo_depuracion
        if not self.modo_depuracion:
            self.juego.desbloqueo_temporal = False
        if self.modo_depuracion:
            self.mensaje = "Depuración activa."
        elif self._prueba_individual and not self.oleada.activa:
            siguiente = self.oleadas_completadas + 1
            self._prueba_individual = False
            if siguiente <= len(self.nivel.oleadas):
                self.oleada = self._crear_oleada(siguiente)
            self.mensaje = "Depuración desactivada."

    def _seleccionar_oleada_prueba(self, numero: int) -> None:
        if not 1 <= numero <= len(self.nivel.oleadas):
            self.mensaje = f"Este nivel solo tiene {len(self.nivel.oleadas)} oleadas."
            return
        if self.oleada.activa:
            self.mensaje = "Oleada activa; espera su fin."
            return
        self.oleada = self._crear_oleada(numero)
        self._prueba_individual = True
        self._partida_debug = True
        self.mensaje = f"Prueba individual de la oleada {numero}."

    def _registrar_globos(self) -> None:
        enemigos_activos = set(self.oleada.enemigos)
        for globo in enemigos_activos:
            if globo.destruido or globo.terminado:
                continue
            if globo in self._cuerpos_globo:
                continue
            if globo.es_jefe:
                self.alerta_jefe_restante = 4.0
                self._agregar_efecto(
                    EfectoTemporal(
                        globo.posicion,
                        self.juego.recursos["efecto_rugido"],
                        1.0,
                        self._calidad_efectos,
                    )
                )
                self._agregar_efecto(
                    TextoFlotante(
                        "¡JEFE!",
                        globo.posicion,
                        self.fuente_tarjeta,
                        (255, 220, 80),
                        1.2,
                    )
                )
            cuerpo = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
            cuerpo.position = tuple(globo.posicion)
            forma = pymunk.Circle(cuerpo, globo.radio_colision)
            forma.sensor = True
            forma.collision_type = COLISION_GLOBO
            self._espacio.add(cuerpo, forma)
            self._cuerpos_globo[globo] = (cuerpo, forma)
            self._globos_por_forma[id(forma)] = globo

        self._globos_por_retirar.update(
            globo
            for globo in self._cuerpos_globo
            if globo not in enemigos_activos
            or globo.destruido
            or globo.terminado
        )

    def _sincronizar_globos(self) -> None:
        for globo, (cuerpo, _) in self._cuerpos_globo.items():
            if globo not in self._globos_por_retirar:
                cuerpo.position = tuple(globo.posicion)

    def _registrar_impacto(
        self,
        arbiter: pymunk.Arbiter,
        _espacio: pymunk.Space,
        _datos: object,
    ) -> bool:
        globo: Globo | None = None
        proyectil: Proyectil | None = None
        for forma in arbiter.shapes:
            if forma.collision_type == COLISION_GLOBO:
                globo = self._globos_por_forma.get(id(forma))
            elif forma.collision_type == COLISION_PROYECTIL:
                proyectil = self._proyectiles_por_forma.get(id(forma))
        if globo is not None and proyectil is not None:
            self._impactos.append((proyectil, globo))
        return True

    def _procesar_impactos(self) -> None:
        impactos, self._impactos = self._impactos, []
        for proyectil, globo in impactos:
            if proyectil.impactado or globo not in self.oleada.enemigos:
                continue
            if not proyectil.registrar_impacto(globo):
                continue
            if proyectil.radio_danio_area:
                punto_impacto = proyectil.posicion
                objetivos = [
                    enemigo
                    for enemigo in self.oleada.enemigos[:]
                    if not enemigo.destruido
                    and punto_impacto.distance_to(enemigo.posicion)
                    <= proyectil.radio_danio_area
                ]
            else:
                objetivos = [globo]
            for objetivo in objetivos:
                self._aplicar_danio_globo(
                    objetivo,
                    proyectil.danio,
                    proyectil.fraccion_ralentizacion,
                    proyectil.duracion_ralentizacion,
                )
            if proyectil.impactado:
                self._proyectiles_por_retirar.add(proyectil)

    def _aplicar_danio_globo(
        self,
        globo: Globo,
        danio: int,
        fraccion_ralentizacion: float = 0.0,
        duracion_ralentizacion: float = 0.0,
    ) -> None:
        """Aplica daño y efectos secundarios una sola vez por impacto válido."""
        if globo not in self.oleada.enemigos or globo.destruido:
            return
        if fraccion_ralentizacion:
            globo.aplicar_ralentizacion(
                fraccion_ralentizacion,
                duracion_ralentizacion,
            )
        self._agregar_efecto(EfectoImpacto(globo.posicion))
        if globo.recibir_danio(danio):
            self._destruir_globo(globo)

    def _destruir_globo(self, globo: Globo) -> None:
        if globo not in self.oleada.enemigos or not globo.destruido:
            return
        self._globos_por_retirar.add(globo)
        if globo in self.oleada.enemigos:
            self.oleada.enemigos.remove(globo)
        self.monedas += globo.recompensa
        self.globos_destruidos += 1
        configuracion_visual = self.juego.configuracion_grafica
        calidad = configuracion_visual["calidad_efectos"]
        self._agregar_efecto(
            Explosion(
                globo.posicion,
                self.juego.recursos["efecto_globo"],
                calidad,
                configuracion_visual["particulas"],
            )
        )
        self._agregar_efecto(
            TextoFlotante(
                f"+{globo.recompensa}",
                globo.posicion,
                self.fuente_estado,
            )
        )
        if globo.tipo == "colombia":
            self.oleada.agregar_enemigo("guerrillero", globo)
            self.oleada.agregar_enemigo("guerrillero", globo)

    @property
    def _calidad_efectos(self) -> str:
        return self.juego.configuracion_grafica["calidad_efectos"]

    def _agregar_efecto(self, efecto) -> None:
        limite = {"baja": 45, "media": 85, "alta": 130}.get(
            self._calidad_efectos, 130
        )
        self.efectos.append(efecto)
        if len(self.efectos) > limite:
            del self.efectos[: len(self.efectos) - limite]

    def _actualizar_proyectiles(self, delta_tiempo: float) -> None:
        for proyectil in self.proyectiles:
            if proyectil.actualizar(delta_tiempo):
                self._proyectiles_por_retirar.add(proyectil)

    def _vaciar_eliminaciones(self) -> None:
        for globo in self._globos_por_retirar:
            cuerpos = self._cuerpos_globo.pop(globo, None)
            if cuerpos is not None:
                cuerpo, forma = cuerpos
                self._espacio.remove(cuerpo, forma)
                self._globos_por_forma.pop(id(forma), None)
        self._globos_por_retirar.clear()

        for proyectil in self._proyectiles_por_retirar:
            cuerpos = self._cuerpos_proyectil.pop(proyectil, None)
            if cuerpos is not None:
                cuerpo, forma = cuerpos
                self._espacio.remove(cuerpo, forma)
                self._proyectiles_por_forma.pop(id(forma), None)
            if proyectil in self.proyectiles:
                self.proyectiles.remove(proyectil)
        self._proyectiles_por_retirar.clear()

    def _liberar_recursos(self) -> None:
        """Retira todos los cuerpos y recursos de física al abandonar el nivel."""
        for cuerpo, forma in tuple(self._cuerpos_globo.values()) + tuple(
            self._cuerpos_proyectil.values()
        ):
            if forma in self._espacio.shapes:
                self._espacio.remove(forma)
            if cuerpo in self._espacio.bodies:
                self._espacio.remove(cuerpo)
        self._cuerpos_globo.clear()
        self._globos_por_forma.clear()
        self._cuerpos_proyectil.clear()
        self._proyectiles_por_forma.clear()
        self._impactos.clear()
        self._globos_por_retirar.clear()
        self._proyectiles_por_retirar.clear()
        self.proyectiles.clear()
        self.oleada.enemigos.clear()
        self.efectos.clear()
        self.defensores.clear()

    def _resolver_oleada(self) -> None:
        if self._prueba_individual:
            if self.modo_depuracion:
                numero = self.oleada.numero
                self.oleada = self._crear_oleada(numero)
                self.mensaje = f"Prueba de oleada {numero} terminada."
                return
            self._prueba_individual = False
            siguiente = self.oleadas_completadas + 1
            if siguiente <= len(self.nivel.oleadas):
                self.oleada = self._crear_oleada(siguiente)
            return

        self.oleadas_completadas = self.oleada.numero
        self.monedas += 100
        if self.oleadas_completadas == len(self.nivel.oleadas):
            self._mostrar_resultado("victoria")
            return

        siguiente = self.oleadas_completadas + 1
        self.oleada = self._crear_oleada(siguiente)
        self.mensaje = f"Oleada {self.oleadas_completadas} completada. +100 monedas."

    def _mostrar_resultado(self, resultado: str) -> None:
        depuracion = (
            self._partida_debug
            or self.modo_depuracion
            or self.juego.modo_depuracion
        )
        error_progreso = False
        if resultado == "victoria" and not depuracion:
            if self.identificador_nivel < 4:
                error_progreso = not self.juego.guardar_progreso(
                    self.identificador_nivel + 1
                )
        pantalla_resultado = PantallaResultado(
            self.juego,
            resultado,
            self.puntaje,
            self.vidas,
            self.identificador_nivel,
            self.nivel.nombre,
            self.globos_destruidos,
            self.oleadas_completadas,
            depuracion,
            error_progreso,
            self.id_partida,
        )
        self._liberar_recursos()
        self.juego.cambiar_pantalla(
            pantalla_resultado
        )


class PantallaResultado(PantallaBase):
    """Presenta las estadísticas y acciones disponibles al terminar un nivel."""

    def __init__(
        self,
        juego,
        resultado: str,
        puntaje: int,
        vidas: int,
        identificador_nivel: int,
        nombre_nivel: str = "El cafetal",
        globos_destruidos: int = 0,
        oleadas_superadas: int = 0,
        depuracion: bool = False,
        error_progreso: bool = False,
        id_partida: str | None = None,
    ):
        super().__init__(juego)
        self.resultado = resultado
        self.puntaje = puntaje
        self.vidas = vidas
        self.identificador_nivel = identificador_nivel
        self.nombre_nivel = nombre_nivel
        self.globos_destruidos = globos_destruidos
        self.oleadas_superadas = oleadas_superadas
        self.depuracion = depuracion
        self.error_progreso = error_progreso
        self.id_partida = id_partida or uuid4().hex
        self.gestor_puntajes = GestorPuntajes(
            juego.raiz / "data" / "puntajes.json"
        )
        self.nombre_jugador = ""
        self.puntaje_guardado = depuracion
        self.mensaje_puntaje = (
            "Partida de depuración: resultado excluido de la clasificación."
            if depuracion
            else ""
        )
        self.boton_guardar_puntaje = Boton(
            pygame.Rect(550, 438, 180, 44), "Guardar puntaje"
        )
        self.rect_nombre = pygame.Rect(390, 390, 500, 42)
        self.victoria_final = resultado == "victoria" and identificador_nivel == 4
        ajustes_visuales = juego.configuracion_grafica
        self.confeti = (
            ConfetiVisual(ajustes_visuales["calidad_efectos"])
            if resultado == "victoria"
            and not depuracion
            and ajustes_visuales["particulas"]
            else None
        )
        self.mensaje_final = (
            "Se acabó el aire... hasta la próxima discusión."
            if self.victoria_final
            else ""
        )
        self.fuente_estado = pygame.font.Font(None, 22)
        disponible = (
            resultado == "victoria"
            and identificador_nivel < 4
            and (
                identificador_nivel + 1 <= juego.progreso
                or juego.desbloqueo_temporal
            )
        )
        self.boton_siguiente = Boton(
            pygame.Rect(300, 610, 200, 46),
            "Siguiente nivel",
            habilitado=disponible,
        )
        self.siguiente_disponible = disponible
        self.boton_reintentar = Boton(
            pygame.Rect(540, 610, 200, 46), "Volver a jugar"
        )
        self.boton_menu = Boton(
            pygame.Rect(780, 610, 200, 46), "Menú principal"
        )

    def actualizar(self, delta_tiempo: float) -> None:
        super().actualizar(delta_tiempo)
        if self.confeti is not None and self.confeti.actualizar(delta_tiempo):
            self.confeti = None

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        if not self.puntaje_guardado and not self.depuracion:
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_BACKSPACE:
                    self.nombre_jugador = self.nombre_jugador[:-1]
                elif evento.key == pygame.K_RETURN:
                    self._guardar_puntaje()
                else:
                    caracter = getattr(evento, "unicode", "")
                    if caracter and caracter.isprintable():
                        self.nombre_jugador = (
                            self.nombre_jugador + caracter
                        )[:24]
                return
            if self.boton_guardar_puntaje.recibe_clic(evento):
                self._guardar_puntaje()
                return
            return

        if self.boton_siguiente.recibe_clic(evento):
            from src.pantallas import SeleccionNivel

            if self.depuracion:
                self.juego.cambiar_pantalla(SeleccionNivel(self.juego))
            else:
                self.juego.cambiar_pantalla(
                    Partida(self.juego, self.identificador_nivel + 1)
                )
        elif self.boton_reintentar.recibe_clic(evento):
            self.juego.cambiar_pantalla(
                Partida(self.juego, self.identificador_nivel)
            )
        elif self.boton_menu.recibe_clic(evento):
            from src.pantallas import MenuPrincipal

            self.juego.cambiar_pantalla(MenuPrincipal(self.juego))

    def _guardar_puntaje(self) -> None:
        nombre = self.nombre_jugador.strip()
        if not nombre:
            self.mensaje_puntaje = "Escribe un nombre antes de guardar."
            return
        if self.gestor_puntajes.contiene(self.id_partida):
            self.puntaje_guardado = True
            self.mensaje_puntaje = "Este resultado ya estaba registrado."
            return
        registro = {
            "id_partida": self.id_partida,
            "nombre": nombre,
            "puntaje": self.puntaje,
            "nivel": self.identificador_nivel,
            "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
            "globos_destruidos": self.globos_destruidos,
            "oleadas_completadas": self.oleadas_superadas,
            "vidas_restantes": self.vidas,
        }
        if self.gestor_puntajes.registrar(registro):
            self.puntaje_guardado = True
            self.mensaje_puntaje = "¡Puntaje guardado!"
        else:
            self.mensaje_puntaje = "No se pudo guardar el puntaje."

    def dibujar(self, superficie: pygame.Surface) -> None:
        superficie.blit(self.juego.recursos["fondo_menu"], (0, 0))
        panel = pygame.Surface((840, 650), pygame.SRCALPHA)
        panel.fill((8, 24, 19, 225))
        superficie.blit(panel, (220, 35))
        if self.victoria_final:
            logo = self.juego.recursos["logo_resultado"]
            superficie.blit(logo, logo.get_rect(center=(640, 105)))
            titulo = "¡CAMPAÑA COMPLETADA!"
            color_titulo = AMARILLO
            centro_titulo = 210
            centro_nivel = 250
            y_resumen = 285
        else:
            titulo = "¡Victoria!" if self.resultado == "victoria" else "Derrota"
            color_titulo = AMARILLO if self.resultado == "victoria" else (255, 125, 125)
            centro_titulo = 105
            centro_nivel = 155
            y_resumen = 205
        texto_titulo = self.fuente_titulo.render(titulo, True, color_titulo)
        superficie.blit(
            texto_titulo,
            texto_titulo.get_rect(center=(640, centro_titulo)),
        )
        nombre = self.fuente.render(self.nombre_nivel, True, color_titulo)
        superficie.blit(nombre, nombre.get_rect(center=(640, centro_nivel)))
        resumen = (
            f"Globos destruidos: {self.globos_destruidos}",
            f"Oleadas superadas: {self.oleadas_superadas}",
            f"Vidas restantes: {self.vidas}",
            f"Puntaje: {self.puntaje}",
        )
        for indice, linea in enumerate(resumen):
            texto = self.fuente.render(linea, True, BLANCO)
            superficie.blit(
                texto,
                texto.get_rect(center=(640, y_resumen + indice * 32)),
            )
        if self.victoria_final:
            broma = self.fuente.render(
                self.mensaje_final,
                True,
                AMARILLO,
            )
            superficie.blit(broma, broma.get_rect(center=(640, 430)))
        elif self.depuracion:
            aviso = self.fuente_estado.render(
                "Resultado de prueba: no desbloquea niveles ni guarda puntajes.",
                True,
                (110, 220, 255),
            )
            superficie.blit(aviso, aviso.get_rect(center=(640, 430)))
        if self.error_progreso:
            aviso = self.fuente_estado.render(
                "No se pudo guardar el progreso; revisa data/progreso.json.",
                True,
                (255, 145, 130),
            )
            superficie.blit(aviso, aviso.get_rect(center=(640, 454)))

        if not self.depuracion and not self.puntaje_guardado:
            etiqueta = self.fuente_estado.render(
                "Escribe tu nombre para registrar este resultado (máx. 24 caracteres):",
                True,
                BLANCO,
            )
            y_etiqueta = 462 if self.victoria_final else 342
            self.rect_nombre.y = y_etiqueta + 24
            self.boton_guardar_puntaje.rect.y = self.rect_nombre.bottom + 8
            superficie.blit(
                etiqueta, etiqueta.get_rect(center=(640, y_etiqueta))
            )
            pygame.draw.rect(
                superficie, (8, 27, 21), self.rect_nombre, border_radius=8
            )
            pygame.draw.rect(
                superficie, AMARILLO, self.rect_nombre, width=2, border_radius=8
            )
            texto_nombre = self.fuente.render(
                self.nombre_jugador or "Nombre del jugador",
                True,
                BLANCO if self.nombre_jugador else (150, 165, 155),
            )
            superficie.blit(
                texto_nombre,
                texto_nombre.get_rect(
                    midleft=(self.rect_nombre.x + 12, self.rect_nombre.centery)
                ),
            )
            self.boton_guardar_puntaje.habilitado = bool(
                self.nombre_jugador.strip()
            )
            self.boton_guardar_puntaje.dibujar(
                superficie, self.fuente_estado
            )
            if self.mensaje_puntaje:
                mensaje = self.fuente_estado.render(
                    self.mensaje_puntaje, True, AMARILLO
                )
                superficie.blit(
                    mensaje,
                    mensaje.get_rect(
                        center=(640, self.boton_guardar_puntaje.rect.bottom + 5)
                    ),
                )
        elif self.mensaje_puntaje:
            mensaje = self.fuente_estado.render(
                self.mensaje_puntaje, True, AMARILLO
            )
            superficie.blit(mensaje, mensaje.get_rect(center=(640, 480)))

        acciones_habilitadas = self.puntaje_guardado or self.depuracion
        self.boton_siguiente.habilitado = (
            self.siguiente_disponible and acciones_habilitadas
        )
        self.boton_reintentar.habilitado = acciones_habilitadas
        self.boton_menu.habilitado = acciones_habilitadas
        if self.boton_siguiente.habilitado:
            self.boton_siguiente.dibujar(superficie, self.fuente)
        if not self.boton_siguiente.habilitado:
            self.boton_reintentar.rect.x = 420
            self.boton_menu.rect.x = 660
        else:
            self.boton_reintentar.rect.x = 540
            self.boton_menu.rect.x = 780
        self.boton_reintentar.dibujar(superficie, self.fuente)
        self.boton_menu.dibujar(superficie, self.fuente)
        if self.confeti is not None:
            self.confeti.dibujar(superficie)
