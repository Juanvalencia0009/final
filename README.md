# Colombia TD

Videojuego universitario de tower defense con Pygame y Pymunk, humor caricaturesco y parodia política ficticia. La campaña incluye cuatro mapas originales, 35 oleadas, seis tipos de globos y el jefe final Caos Nacional.

## Ejecutar

En Windows PowerShell, desde la carpeta `ColombiaTD`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

También se puede usar un Python compatible ya instalado con `python -m venv .venv`. En macOS/Linux, usa `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt` y `.venv/bin/python main.py`.

## Campaña y controles

Jugar abre la selección de niveles. Cada tarjeta muestra el mapa, dificultad y oleadas; inicialmente solo El cafetal está desbloqueado. Completa un nivel para habilitar el siguiente. El progreso se guarda en `data/progreso.json`; una partida nueva comienza con 20 vidas, 500 monedas y sin defensores.

- Clic o teclas `1`, `2`, `3`: seleccionar Abelardo, Petro o Uribe; clic en el mapa para colocarlo.
- Clic izquierdo en un defensor: inspeccionar. `U`: mejorar. `V`: vender y confirmar con Enter.
- Clic derecho cancela o deselecciona. `Escape` cancela, deselecciona o pausa.
- `Espacio`: iniciar oleada. Botón de velocidad: alternar x1/x2.
- `F3`: mostrar máscara permitida/prohibida, waypoints, huellas físicas, alcance y coordenadas.
- `F11`: alternar ventana y pantalla completa; el lienzo mantiene 1280×720 y las coordenadas del ratón se transforman con las bandas de aspecto.

Con depuración activa (`F3`), `F4` en la selección habilita temporalmente los cuatro niveles. En partida, `Mayús+F1`–`Mayús+F12` elige una oleada para probar; `Ctrl+1`–`Ctrl+6` genera cada tipo de enemigo; `Ctrl+B` genera al jefe; `+` añade 500 monedas y `C` completa la oleada activa. Las pruebas no guardan desbloqueos oficiales.

## FASE 6: pantallas y preferencias

- Los resultados de partidas válidas solicitan un nombre y se almacenan en `data/puntajes.json`; la clasificación muestra los diez mejores por nivel. Puntaje: 10 por globo destruido, 100 por oleada y 50 por vida restante. Las sesiones de depuración no se registran.
- `data/configuracion.json` conserva pantalla completa, partículas y calidad de efectos. No contiene opciones de audio.
- Ayuda incluye controles, defensores, evoluciones, enemigos y campaña. Créditos muestra tecnologías, licencias, inspiración y marcadores reemplazables para los integrantes.
- Los efectos incorporados en esta fase son visuales. El audio queda pendiente y reservado exclusivamente para la FASE 7.
- Los archivos JSON dañados se notifican y se sustituyen por valores iniciales en memoria; los guardados se realizan de forma atómica.

Los datos persistentes de la aplicación están en `data/`: `progreso.json`, `puntajes.json` y `configuracion.json`.

## Editar máscaras de colocación

Desde la carpeta del proyecto, ejecuta:

```powershell
python tools\editor_mascaras.py
```

El editor abre el cafetal; elige el mapa con `1`–`4` o `Tab`. Clic izquierdo pinta zona permitida y clic derecho zona prohibida. La rueda cambia el pincel; `Ctrl`+rueda o `+`/`-` acerca y aleja; arrastrar con el botón central desplaza la vista. Pulsa `P`, añade vértices con clic izquierdo y `Enter` para aplicar un polígono; `G`/`R` elige su color. `Ctrl+Z` deshace, `Ctrl+S` guarda el PNG y `T` prueba si cabe una huella circular de radio 18. El editor trabaja sobre las coordenadas originales; nunca modifica los mapas. Las máscaras del juego se guardan en `assets/mascaras/`.

## Editar la trayectoria de los globos

Para ajustar visualmente el recorrido de cualquier mapa, ejecuta desde la raíz:

```powershell
python tools\editor_trayectorias.py
```

El editor muestra el mapa original y sus waypoints numerados. Arrastra un punto
para moverlo, usa `Mayús`+clic sobre el mapa para insertar uno en el segmento
más cercano y clic derecho sobre un waypoint interior para eliminarlo. El inicio
y la salida no se pueden eliminar, pero sí mover por todo el mapa. La rueda
acerca o aleja, el botón central desplaza la vista, `1`–`4` o `Tab` cambia de
mapa, `Ctrl+Z` deshace, `Ctrl+S` guarda y `R` descarta los cambios locales y
recarga el JSON.

El editor trabaja en coordenadas originales y solo modifica
`niveles/nivel_1.json`–`niveles/nivel_4.json`; no cambia las imágenes, las
máscaras ni la configuración de oleadas. Los nuevos recorridos se aplican a
todas las oleadas de ese mapa.

## Pruebas

Desde la carpeta del proyecto:

```powershell
python -m unittest discover -s tests -v
```

Los mapas, trayectorias, rutas de máscara y composiciones de oleadas están en configuraciones separadas `niveles/nivel_1.json`–`nivel_4.json`. Esta entrega no incluye música, efectos sonoros ni sistema de audio; todo el audio está reservado exclusivamente a la FASE 7.
