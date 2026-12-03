"""Almacenamiento local y clasificación de puntajes por nivel."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)
CAMPOS_REGISTRO = (
    "nombre",
    "puntaje",
    "nivel",
    "fecha",
    "globos_destruidos",
    "oleadas_completadas",
    "vidas_restantes",
)


class GestorPuntajes:
    """Guarda resultados válidos e idempotentes en JSON."""

    def __init__(self, ruta: Path):
        self.ruta = ruta

    def cargar(self) -> list[dict[str, Any]]:
        try:
            with self.ruta.open(encoding="utf-8") as archivo:
                contenido = json.load(archivo)
        except FileNotFoundError:
            return []
        except (OSError, json.JSONDecodeError) as error:
            logger.warning("No se pudieron leer los puntajes %s: %s", self.ruta, error)
            return []

        if isinstance(contenido, dict):
            contenido = contenido.get("resultados", [])
        if not isinstance(contenido, list):
            logger.warning("Formato inválido en %s; se inicia una clasificación vacía.", self.ruta)
            return []
        return [
            registro
            for elemento in contenido
            if (registro := self._normalizar(elemento)) is not None
        ]

    def registrar(self, registro: dict[str, Any]) -> bool:
        normalizado = self._normalizar(registro)
        if normalizado is None:
            raise ValueError("El registro de puntaje tiene campos inválidos.")

        existentes = self.cargar()
        if any(
            elemento["id_partida"] == normalizado["id_partida"]
            for elemento in existentes
        ):
            return False

        existentes.append(normalizado)
        existentes.sort(key=self._clave_orden)
        temporal = self.ruta.with_suffix(self.ruta.suffix + ".tmp")
        try:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            with temporal.open("w", encoding="utf-8") as archivo:
                json.dump(existentes, archivo, ensure_ascii=False, indent=2)
                archivo.write("\n")
            os.replace(temporal, self.ruta)
        except OSError as error:
            logger.error("No se pudieron guardar los puntajes %s: %s", self.ruta, error)
            return False
        return True

    def mejores(self, nivel: int) -> list[dict[str, Any]]:
        if not 1 <= nivel <= 4:
            raise ValueError("El nivel debe estar entre 1 y 4.")
        resultados = [
            registro for registro in self.cargar() if registro["nivel"] == nivel
        ]
        return sorted(resultados, key=self._clave_orden)[:10]

    def contiene(self, id_partida: str) -> bool:
        return any(
            registro["id_partida"] == id_partida for registro in self.cargar()
        )

    @staticmethod
    def _clave_orden(registro: dict[str, Any]) -> tuple[int, str, str]:
        return (
            -registro["puntaje"],
            registro["fecha"],
            registro["nombre"].casefold(),
        )

    @staticmethod
    def _normalizar(elemento: Any) -> dict[str, Any] | None:
        if not isinstance(elemento, dict):
            return None
        nombre = elemento.get("nombre")
        if not isinstance(nombre, str) or not nombre.strip():
            return None
        nombre = nombre.strip()[:24]
        nivel = elemento.get("nivel")
        if not isinstance(nivel, int) or isinstance(nivel, bool) or not 1 <= nivel <= 4:
            return None
        enteros = (
            "puntaje",
            "globos_destruidos",
            "oleadas_completadas",
            "vidas_restantes",
        )
        if any(
            not isinstance(elemento.get(campo), int)
            or isinstance(elemento.get(campo), bool)
            or elemento[campo] < 0
            for campo in enteros
        ):
            return None
        fecha = elemento.get("fecha")
        if not isinstance(fecha, str) or not fecha:
            return None

        id_partida = elemento.get("id_partida")
        if not isinstance(id_partida, str) or not id_partida:
            identidad_legacy = "|".join(
                str(elemento[campo]) for campo in CAMPOS_REGISTRO
            )
            id_partida = "legacy-" + hashlib.sha256(
                identidad_legacy.encode("utf-8")
            ).hexdigest()

        return {
            "id_partida": id_partida,
            "nombre": nombre,
            "puntaje": elemento["puntaje"],
            "nivel": nivel,
            "fecha": fecha,
            "globos_destruidos": elemento["globos_destruidos"],
            "oleadas_completadas": elemento["oleadas_completadas"],
            "vidas_restantes": elemento["vidas_restantes"],
        }
