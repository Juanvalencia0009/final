from src.globo import Globo, TIPOS_GLOBO, crear_globo
from src.nivel import Nivel

import pygame


class Oleada:
    """Genera enemigos a intervalos y actualiza sus recorridos."""

    def __init__(
        self,
        numero: int,
        configuracion: dict,
        nivel: Nivel,
        recursos: dict[str, pygame.Surface],
    ):
        self.numero = numero
        self.intervalo = float(configuracion["intervalo"])
        if self.intervalo <= 0:
            raise ValueError("El intervalo entre globos debe ser positivo.")

        composicion = configuracion["enemigos"]
        self._pendientes: list[str] = []
        for tipo, cantidad in composicion.items():
            if tipo not in TIPOS_GLOBO:
                raise ValueError(f"Tipo de globo no configurado: {tipo}")
            if (
                not isinstance(cantidad, int)
                or isinstance(cantidad, bool)
                or cantidad < 0
            ):
                raise ValueError(f"Cantidad inválida de globos {tipo}: {cantidad}")
            self._pendientes.extend([tipo] * cantidad)
        if not self._pendientes:
            raise ValueError(f"La oleada {numero} no puede estar vacía.")

        self._trayectoria = nivel.trayectoria
        self._recursos = recursos
        self.enemigos: list[Globo] = []
        self._temporizador = 0.0
        self._iniciada = False
        self.completada = False
        self._primer_globo = True

    @property
    def activa(self) -> bool:
        return self._iniciada and not self.completada

    @property
    def globos_pendientes(self) -> int:
        return len(self._pendientes)

    def iniciar(self) -> bool:
        """Inicia una sola vez; una oleada activa no se puede duplicar."""
        if self._iniciada or self.completada:
            return False
        self._iniciada = True
        return True

    def actualizar(self, delta_tiempo: float) -> list[Globo]:
        """Genera y mueve globos; devuelve los que alcanzaron la salida."""
        if delta_tiempo < 0:
            raise ValueError("El delta time no puede ser negativo.")
        if not self.activa:
            return []

        self._temporizador += delta_tiempo
        if self._pendientes and self._primer_globo:
            self._crear_globo()
            self._primer_globo = False
        while self._pendientes and self._temporizador >= self.intervalo:
            self._temporizador -= self.intervalo
            self._crear_globo()

        escapados = []
        for globo in self.enemigos[:]:
            if globo.actualizar(delta_tiempo):
                escapados.append(globo)
                self.enemigos.remove(globo)

        if not self._pendientes and not self.enemigos:
            self.completada = True
        return escapados

    def completar_en_depuracion(self) -> None:
        """Descarta los enemigos solo cuando se usa la herramienta de depuración."""
        if self.activa:
            self._pendientes.clear()
            self.enemigos.clear()
            self.completada = True

    def agregar_enemigo(self, tipo: str, origen: Globo | None = None) -> Globo:
        """Añade una invocación o enemigo de prueba a la oleada activa."""
        if tipo not in TIPOS_GLOBO:
            raise ValueError(f"Tipo de globo no configurado: {tipo}")
        globo = crear_globo(tipo, self._trayectoria, self._recursos)
        if origen is not None:
            globo.continuar_desde(origen)
        self.enemigos.append(globo)
        if not self._iniciada:
            self._iniciada = True
            self._primer_globo = False
        self.completada = False
        return globo

    def _crear_globo(self) -> None:
        tipo = self._pendientes.pop(0)
        self.agregar_enemigo(tipo)
