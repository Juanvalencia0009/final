# Prompts por fases
Copia cada párrafo en Copilot después de comprobar la fase anterior.

## 1. Entorno y menú
Lee GDD.md. Verifica el intérprete y dependencias. Ejecuta main.py. Refactoriza el prototipo a Juego y Pantalla; crea botones clicables Jugar, Ayuda, Puntajes, Créditos y Salir, y selección de nivel con bloqueo. Conserva los recursos existentes. Prueba navegación y cierre.

## 2. Caminos y oleadas
Implementa Nivel, Globo y Oleada. Usa el mapa cafetal real, traza puntos sobre el centro del camino y define zonas válidas de colocación. Configura cinco oleadas iniciales. Globos siguen waypoints con delta time. Añade modo depuración para revisar rutas. Prueba salida y descuento de vidas.

## 3. Defensores y física
Implementa Defensor y Proyectil con los tres tipos del GDD. Ataque automático, alcance, cadencia y colisión mediante sensores Pymunk 7.x. Gestiona cuerpos y formas sin modificar el espacio durante callbacks inseguros. Prueba que el daño se aplique una sola vez por impacto según el tipo y que los globos no se desvíen.

## 4. Economía y enemigos
Implementa compra, venta, mejoras, recompensas, seis globos y sus habilidades. Añade HUD, pausa y x2. Prueba fondos insuficientes, colocaciones inválidas, división de globos, límites de invocación y condiciones de victoria/derrota.

## 5. Mapas y progresión
Traza rutas sobre los cuatro PNG, configura 5/8/10/12 oleadas, desbloqueos y jefe. No asumas rutas de bocetos anteriores. Valida caminos y zonas de construcción con modo depuración. En selva usa la ruta superior inicialmente. Prueba que cada nivel pueda terminar.

## 6. Acabado y registros
Añade efectos exclusivamente visuales, menús completos, puntajes por nivel, progreso y preferencias gráficas JSON, créditos, ayuda, victoria y derrota. No implementes audio: queda reservado exclusivamente a la FASE 7. Revisa recortes de sprites. Ejecuta pruebas de lógica y una partida manual por nivel; documenta errores y balance. Actualiza README, GDD e informe de pruebas si cambian decisiones.

## 7. Audio (pendiente)
Solo en esta fase se podrán implementar música, efectos sonoros y controles de audio. No adelantar este trabajo en fases anteriores.
