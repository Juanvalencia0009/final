# Informe de pruebas — FASE 6

## Alcance

Pruebas automatizadas y comprobaciones de renderizado para puntajes, preferencias gráficas, pantallas, máscaras, campaña, combate, efectos visuales y persistencia. No se modificaron las imágenes ni las máscaras del usuario, y no se cambiaron estadísticas, economía, oleadas o progreso.

## Entorno y resultados

- Python 3.14.3, pygame-ce 2.5.8 y SDL 2.32.10.
- `python -m unittest discover -s tests -v`: **63 pruebas aprobadas**.
- `python -m compileall -q main.py src tools tests`: **aprobado**.
- Renderizado de todas las páginas de ayuda y de créditos, puntajes y configuración sobre una superficie Pygame de 1280×720: **aprobado**.
- La prueba de campaña simula una estrategia fija en los cuatro niveles y completa las 35 oleadas, incluido el jefe final, conservando vidas: **aprobada**. Esto verifica esa estrategia concreta, no todas las posibles.
- Las pruebas de máscaras verifican dimensiones, formato RGB binario, puntos permitidos y rechazo de waypoints actuales en los cuatro mapas.
- Puntajes: fórmula, ingreso de nombre, clasificación, deduplicación, archivo dañado y exclusión de partidas de depuración: **aprobado**.
- Configuración gráfica: carga, guardado, restauración de valores y exclusión de claves ajenas a las opciones visuales: **aprobado**.
- La búsqueda de `pygame.mixer`, `mixer.` y llamadas de reproducción en `main.py`, `src/` y `tools/` no encontró coincidencias.

Los mensajes de advertencia por JSON dañado que aparecen durante la suite son esperados: las pruebas escriben deliberadamente archivos inválidos para comprobar el manejo de errores.

## Ajustes realizados durante la verificación

- Se actualizaron puntos fijos obsoletos de las pruebas de colocación y de la estrategia, porque ya no coincidían con las máscaras editadas por el usuario. Las pruebas ahora consultan un waypoint de cada configuración para comprobar el rechazo de la ruta. No se alteró ninguna máscara.
- La prueba del destello de impacto se separó de la comprobación de la explosión: el destello dura 0,18 s y ya había expirado cuando la prueba original avanzaba 0,2 s. Se verifican ambos efectos en el momento adecuado; no fue necesario cambiar el comportamiento del juego.
- Se añadieron pruebas de renderizado para ayuda, créditos y configuración, y una comprobación explícita de que una partida de depuración no se registra.

## Límites pendientes

- La suite usa el controlador SDL `dummy`; no sustituye una revisión visual interactiva en una pantalla real.
- No se midieron los 60 FPS ni se hizo perfilado de rendimiento en hardware real.
- No se hizo una partida manual con teclado y ratón en ventana o pantalla completa. La conversión de coordenadas, el cambio de modo y los flujos principales sí tienen pruebas automatizadas.
- El balance se verificó mediante la estrategia automatizada indicada, pero no se probaron todas las combinaciones de defensores ni todas las estrategias de jugadores.

El audio no se implementó en esta fase y queda reservado exclusivamente para la FASE 7.
