# Colombia TD — GDD 2.1
**Proyecto universitario | Parodia política ficticia | Python, Pygame y Pymunk**
FASES 1–6 implementadas; el audio queda pendiente y reservado exclusivamente a la FASE 7. Equipo y fecha de entrega: pendientes.

## 2. Título
Colombia TD. Eslogan: Mucho discurso, pocos globos.

## 3. Resumen y objetivos
Tower Defense 2D de vista superior, un jugador, 1280×720. Colocar defensores fijos que atacan automáticamente, administrar monedas, conservar vidas y superar cuatro niveles y al jefe final. Estilo de caricatura política colombiana. Inspiración: Bloons TD, sin copiar sus recursos.

## 4. Navegación
Intro → Menú → Jugar → Selección de nivel → Partida → Victoria/Derrota → menú o siguiente nivel. Menú también incluye Ayuda, Puntajes, Créditos y Salir. Los resultados ofrecen volver a jugar o al menú; una victoria desbloquea el nivel siguiente. Pausa permite continuar o volver a la selección.

## 5. Narrativa
En una Colombia ficticia, el aire caliente de las discusiones se transforma en globos. Tres caricaturas políticas cooperan para detener la invasión. Tras vencer al Caos Nacional, una discusión sobre el mérito genera otro globo. Todo es ficción humorística; no se atribuyen delitos ni declaraciones reales a las personas representadas.

## 6. Mecánicas
Cada nivel empieza con 500 monedas, 20 vidas, sin defensores y puntaje cero. La colocación usa una máscara binaria independiente para cada mapa y una huella circular física de 18 px; toda la huella debe quedar en zona permitida y separada de otros defensores. El alcance de ataque y el rectángulo visual del sprite no limitan la colocación. Los ataques priorizan el globo más avanzado dentro del alcance. Cada globo destruido entrega su recompensa; completar una oleada concede 100 monedas. La venta devuelve el 70% de la inversión acumulada, redondeada hacia abajo. La partida permite velocidad x1/x2, pausa y ventana redimensionable con pantalla completa (F11). Se pierde al llegar a cero vidas y se gana al completar todas las oleadas del nivel actual con vidas restantes.

### Defensores y evoluciones implementadas
El primer nivel de cada personaje es el costo de compra; los niveles posteriores muestran el costo adicional de mejora.
| Defensor | Nivel | Evolución | Costo (monedas) | Daño | Alcance px | Ataques/s | Ataque y efecto |
|---|---:|---|---:|---:|---:|---:|---|
| Abelardo | 1 | El abogado | 150 | 2 | 140 | 1 | Billete individual |
| Abelardo | 2 | El millonario | 200 | 4 | 160 | 1.5 | Fajo de dinero individual |
| Abelardo | 3 | Modo Tigre | 400 | 6 | 190 | 2 | Fajo; rugido automático |
| Petro | 1 | El orador | 250 | 1 | 170 | 0.8 | Onda sonora, área de 58 px |
| Petro | 2 | Discurso presidencial | 300 | 2 | 200 | 1 | Onda expansiva, área de 58 px |
| Petro | 3 | Discurso infinito | 500 | 3 | 230 | 1.5 | Área de 58 px; ralentiza 40% por 3 s |
| Uribe | 1 | El madrugador | 350 | 1 | 120 | 3 | Motosierra individual |
| Uribe | 2 | Motosierra doble | 350 | 2 | 140 | 4 | Motosierra mejorada |
| Uribe | 3 | Motosierra legendaria | 600 | 3 | 160 | 5 | Cada proyectil atraviesa hasta 3 globos distintos |

El rugido de Modo Tigre se recarga cada 8 s cuando hay globos dentro de su alcance y causa 5 de daño a cada uno. Los impactos de Petro en nivel 3 renuevan la duración de la ralentización sin acumular multiplicadores.

### Enemigos definitivos
| Globo | Vida | Velocidad px/s | Monedas | Vidas perdidas | Especial |
|---|---:|---:|---:|---:|---|
| Guerrillero | 2 | 65 | 10 | 1 | Básico |
| ELN | 3 | 110 | 15 | 1 | Rápido; aparece en grupos |
| Colombia | 8 | 45 | 25 | 2 | Al destruirse genera dos guerrilleros que conservan posición y progreso |
| Ana Lucía | 6 | 70 | 30 | 2 | Acelera 25% a otros globos en 100 px; las auras no se acumulan |
| Corrupto Premium | 20 | 40 | 60 | 3 | Resistente |
| Caos Nacional | 500 | 22 | 500 | 20 | Jefe; invoca dos guerrilleros y un ELN cada 8 s, solo en la última oleada del nivel 4 |

El aura de Ana Lucía desaparece al salir del radio o destruirse su emisor. El jefe deja de invocar al ser destruido; su derrota y la resolución de todos los enemigos de la oleada 12 son necesarias para ganar la campaña.
Puntaje = 10×globos destruidos + 100×oleadas completadas + 50×vidas restantes. Clasificación por nivel, con nombre, fecha y puntaje; 10 mejores por nivel.

## 7. Controles
Clic izquierdo: seleccionar un defensor colocado o colocar el defensor elegido. Clic derecho: cancelar colocación o deseleccionar. 1/2/3: elegir defensor. Espacio: iniciar oleada. U: mejorar al seleccionado. V: solicitar su venta; Enter confirma y Escape cancela. Escape también deselecciona o pausa. El botón de velocidad alterna x1/x2. Cada mapa limita la colocación a su máscara y huella física, además de excluir bordes y otros defensores. F3 muestra las máscaras, rutas, huellas, alcances y coordenadas. F11 alterna ventana y pantalla completa con conservación de la proporción. En depuración, Mayús+F1–F12 elige una oleada; Ctrl+1–6 genera un tipo de enemigo, Ctrl+B genera el jefe y + añade monedas de prueba. En selección de nivel, F3 y F4 activan desbloqueos temporales. Estas herramientas no guardan progreso oficial.

## 8. Niveles
| Nivel | Mapa | Dificultad | Oleadas | Enemigos introducidos |
|---|---|---|---:|---|
| 1 | El cafetal | Fácil | 5 | guerrillero; Colombia al final |
| 2 | La selva del chicharrón | Media | 8 | anteriores y ELN |
| 3 | Bogotá sin salida | Difícil | 10 | anteriores, Ana Lucía y Corrupto Premium |
| 4 | El Capitolio Inflable | Experta | 12 | todos; Caos Nacional en la 12 |

Las 35 oleadas y waypoints están en cuatro configuraciones JSON independientes de `niveles/`. Cada JSON referencia una máscara PNG independiente de 960×720 en `assets/mascaras/`; blanco puro permite colocar y negro prohíbe. El modo F3 muestra la máscara, el camino, la huella, el alcance y las coordenadas. `tools/editor_mascaras.py` permite editar la máscara y probar huellas en coordenadas originales. El desbloqueo es secuencial y se conserva en `data/progreso.json`. La selección muestra miniaturas, dificultad y número de oleadas. Las partidas de depuración no desbloquean niveles permanentemente.

## 9. Arte
Recursos PNG originales del proyecto: 3 defensores, 6 globos, 4 mapas, recortes de proyectiles/efectos, logo y fondo del menú. Las imágenes se precargan y escalan una vez. Los mapas se usan a 960×720; las miniaturas de selección conservan su proporción. No existen spritesheets de animación todavía.

## 10. Estado del audio
El audio no forma parte de las FASES 1–6. No hay música, efectos sonoros, controles de volumen ni sistema de audio implementados. Todo el trabajo relacionado con audio queda reservado exclusivamente a la FASE 7; el juego actual funciona sin audio.

## 11. UI
Mapa 960×720 a la izquierda; panel de 320 px a la derecha. HUD con vidas, monedas, oleada y puntaje; tienda, panel del defensor seleccionado con nivel, daño, alcance, cadencia, estado de habilidad y costo de mejora; venta con confirmación; pausa, velocidad x1/x2 e inicio de oleada. La selección de campaña presenta miniatura, nombre, dificultad y oleadas, con candado en niveles bloqueados. El jefe tiene barra de vida, alerta de aparición y efecto visual al recibir daño. Las pantallas incluyen menú con fondo y logotipo originales, selección de nivel, ayuda paginada con sprites, tabla de los diez mejores puntajes por nivel, créditos, configuración gráfica, pausa y resultados. Los resultados solicitan el nombre del jugador en partidas válidas; la victoria final muestra el logo y un mensaje especial.

## 12. Arquitectura y persistencia
POO: `Juego` administra recursos, eventos y pantallas; `Nivel` carga mapa, trayectoria y máscara; `Oleada` genera enemigos; `Defensor`, `Globo` y `Proyectil` implementan combate; `GestorPuntajes` valida y ordena resultados. `src/efectos.py` mantiene efectos visuales temporales con límites de cantidad y calidad. Las estadísticas de enemigos, mejoras, mapas y oleadas se centralizan en configuraciones.

Pygame dibuja y recibe eventos; Pymunk gestiona colisiones con sensores y cuerpos cinemáticos, paso fijo de 1/120 s y retiros seguros después de cada paso. Los sensores no desvían globos del camino. La pausa congela oleadas, ataques, habilidades, invocaciones y estados temporales.

`data/progreso.json` conserva el nivel desbloqueado; `data/puntajes.json` registra nombre, puntaje, nivel, fecha, globos destruidos, oleadas y vidas. El puntaje usa 10 puntos por globo, 100 por oleada completada y 50 por vida restante. La tabla muestra los diez mejores resultados del nivel y la identificación de partida evita registrar el mismo resultado dos veces. Las partidas con depuración quedan excluidas. `data/configuracion.json` guarda solo pantalla completa, partículas y calidad de efectos. Los archivos persistentes se escriben de forma atómica; datos ausentes o dañados usan valores iniciales y se notifican mediante el registro. Rutas relativas a `main.py`.

Estructura principal: `assets/` contiene mapas, máscaras, sprites y recursos visuales; `data/` contiene estado persistente; `niveles/` contiene configuraciones JSON por nivel; `src/` contiene los módulos de juego; `tools/` contiene editores de máscaras y trayectorias; `tests/` contiene pruebas automatizadas.

## 13. Cronograma
Plan propuesto de ocho semanas: diseño (1), motor (2), defensores (3), física y enemigos (4), economía y niveles (5–6), acabado visual, persistencia, documentación y pruebas (7), audio exclusivamente en FASE 7 y entrega final (8). Las FASES 1–6 constituyen el alcance actual; el audio no se implementa en esta entrega. Fechas reales pendientes.

## 14. Créditos
Integrantes pendientes; los marcadores de posición pueden reemplazarse en `PantallaCreditos.LINEAS`. Tecnologías: Python (Python Software Foundation License Version 2), Pygame Community Edition (LGPL-2.1-or-later) y Pymunk (MIT, Victor Blomqvist). Herramientas: Visual Studio Code y GitHub Copilot. Los gráficos propios se desarrollaron con apoyo de inteligencia artificial generativa. Inspiración conceptual: Bloons TD, de Ninja Kiwi; no se reutilizan sus personajes, código ni recursos gráficos. No se identifican recursos gráficos externos catalogados en `assets/`; verificar y añadir autoría/licencia antes de incorporar recursos externos. Colombia TD es una obra ficticia de humor y parodia política, sin afiliación oficial con las personas representadas.

Referencias: https://docs.python.org/3/ ; https://www.pygame.org/docs/ ; https://www.pymunk.org/en/latest/ .
