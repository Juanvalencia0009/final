"""Preferencias gráficas persistentes; no contiene opciones de audio."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)
VALORES_PREDETERMINADOS: dict[str, Any] = {
    "pantalla_completa": False,
    "particulas": True,
    "calidad_efectos": "alta",
}
CALIDADES = ("baja", "media", "alta")


def cargar_configuracion(ruta: Path) -> dict[str, Any]:
    try:
        with ruta.open(encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        return VALORES_PREDETERMINADOS.copy()
    except (OSError, json.JSONDecodeError) as error:
        logger.warning("No se pudo leer la configuración %s: %s", ruta, error)
        return VALORES_PREDETERMINADOS.copy()

    if not isinstance(datos, dict):
        logger.warning("Formato inválido en %s; se usarán valores predeterminados.", ruta)
        return VALORES_PREDETERMINADOS.copy()
    pantalla_completa = datos.get("pantalla_completa", False)
    particulas = datos.get("particulas", True)
    calidad = datos.get("calidad_efectos", "alta")
    return {
        "pantalla_completa": (
            pantalla_completa if isinstance(pantalla_completa, bool) else False
        ),
        "particulas": particulas if isinstance(particulas, bool) else True,
        "calidad_efectos": (
            calidad if calidad in CALIDADES else "alta"
        ),
    }


def guardar_configuracion(ruta: Path, datos: dict[str, Any]) -> bool:
    pantalla_completa = datos.get("pantalla_completa", False)
    particulas = datos.get("particulas", True)
    calidad = datos.get("calidad_efectos")
    configuracion = {
        "pantalla_completa": (
            pantalla_completa if isinstance(pantalla_completa, bool) else False
        ),
        "particulas": particulas if isinstance(particulas, bool) else True,
        "calidad_efectos": (
            calidad
            if calidad in CALIDADES
            else "alta"
        ),
    }
    temporal = ruta.with_suffix(ruta.suffix + ".tmp")
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with temporal.open("w", encoding="utf-8") as archivo:
            json.dump(configuracion, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
        os.replace(temporal, ruta)
    except OSError as error:
        logger.error("No se pudo guardar la configuración %s: %s", ruta, error)
        return False
    return True
