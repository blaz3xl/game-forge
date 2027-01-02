# Game Forge, una skill 2D y 3D para Claude Code

<p align="center"><a href="docs/ejemplos.md"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/portada.webp" width="720" alt="Una chica de anime corriendo, una casa vieja girando y un hombre andando: pasan de pintados a gris y vuelven a pintados"></a></p>

**Cuenta tu juego. Mira cada paso y di que sí. Ten su arte: láminas de diseño, modelos 3D o sprites 2D, huesos, movimientos, efectos y sonidos, todo en un mismo estilo.**

Lo que hace que un juego parezca de aficionado casi nunca es un modelo malo. Son veinte buenos que no pegan entre sí. Game Forge escribe primero el estilo, saca de él cada encargo, juzga con él cada pieza y se acuerda de lo que rechazaste.

[In English](README.md) · **[Ejemplos, con fotos y vídeos](docs/ejemplos.md)**

> **El plugin de arte oficial de [Bellum Online](https://www.bellumonline.com)**, un MMORPG de fantasía oscura que se juega en el navegador. Se hizo para crear ese juego, y cualquiera puede usarlo para el suyo. Dentro no va nada del arte del juego.

**Hechos con él y gratis para tu juego:** [Modelos de Bellum](https://github.com/blaz3xl/bellum-models), las bestias de Bellum Online, pintadas, con huesos y movimientos (CC BY 4.0).

## Lo que sale

<table>
<tr>
<td width="50%" valign="top"><a href="docs/ejemplos.md#un-juego-entero-bellum-online"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-goblins.webp" alt="Un goblin en gris que se va pintando y después corre y da golpes"></a><br><b>Un juego entero</b>: Bellum Online, con sus bestias, su gente y sus lugares</td>
<td width="50%" valign="top"><a href="docs/ejemplos.md#una-persona-de-anime"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-pintada.webp" alt="Una chica de anime quieta, andando, corriendo y dando un golpe"></a><br><b>Anime en 3D</b>, al estilo de los años 90</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/ejemplos.md#el-mismo-juego-en-2d"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-juego.webp" alt="Hana corre y salta en un juego visto de lado"></a><br><b>Anime en 2D</b>: fotogramas dibujados sobre un movimiento ya hecho</td>
<td width="50%" valign="top"><a href="docs/ejemplos.md#una-casa-vieja"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-pintada.webp" alt="Una casa vieja de madera con musgo en el tejado, girando"></a><br><b>Una casa vieja</b>, teja a teja</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/ejemplos.md#mejorar-un-juego-que-ya-tienes"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-antes.webp" alt="Una isla vacía con árboles en forma de cono y casas que son cajas"></a><br><b>Un juego que ya existía</b>, antes…</td>
<td width="50%" valign="top"><a href="docs/ejemplos.md#mejorar-un-juego-que-ya-tienes"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-despues.webp" alt="La misma isla con caminos, flores y casas con tejas"></a><br>…y después, pedido con una sola frase</td>
</tr>
</table>

**[Todos los ejemplos, paso a paso, al lado de lo que sale sin el plugin](docs/ejemplos.md)**: láminas, modelos en gris, vídeos, lo que pesa cada cosa y lo que salió mal.

## Instalar

En Claude Code:

```
/plugin marketplace add blaz3xl/game-forge
/plugin install game-forge@game-forge
```

Después, en la carpeta de tu juego (o en una vacía):

```
/game-forge:start un herrero que perdió un brazo
```

**Si el juego ya existe**: `/game-forge:improve`, o dile *«quiero que mejores mi juego con su estilo artístico, los personajes y el mundo»*. Lo mira, te cuenta qué se queda y qué cambiaría primero, y te enseña un personaje y un rincón de tu mundo, antes y después, sin tocar nada más. Los nombres de tus archivos, los huesos, los movimientos y las colisiones se quedan, y siempre se puede volver atrás.

**¿Tu juego es 2D?** Sirven las mismas palabras. Sus personajes salen en hojas de fotogramas dibujados sobre movimientos reales, y los fondos en planos que se mueven cada uno a su velocidad; en pixel art solo si tu juego es pixel art. Te escribe los atlas de Phaser y PixiJS (cargarlos ahí aún no se ha probado); en un canvas normal sí.

Una sola cosa, rápido: `/game-forge:make un martillo de guerra con un cuervo`. Sus imágenes, su modelo, su movimiento, y lo giras en 3D y dices qué no te gusta.

O pídelo sin más: *«hazme un jefe para el nivel 3»*, *«ponle huesos a esto»*, *«la barbilla quedó muy puntiaguda»*. Necesita Python 3.9 o posterior con [Pillow](https://pypi.org/project/pillow/) y [numpy](https://numpy.org): `python3 -m pip install pillow numpy`. Nada más: ningún otro programa de 3D.

Solo la skill, sin el plugin: copia `skills/game-forge` en `.claude/skills/` de tu proyecto.

## Cómo va

1. **Mira antes de preguntar.** Lee de tu proyecto el motor, la escala, la cámara, los colores, los modelos y las notas. Te llega un solo mensaje con las pocas preguntas que quedan, cada una con su respuesta ya propuesta.
2. **Primero ves sus láminas**: los dibujos, por todos los lados. No se modela nada antes de tu sí.
3. **Después el modelo en gris, ya moviéndose** con huesos reales, para girarlo en 3D con el ratón. Lo que está mal se ve aquí, cuando arreglarlo cuesta poco.
4. **Y después lo mismo, pintado**, con la luz de tu juego y al tamaño al que se jugará.

Cada una de las tres llega en una ventana con tres botones: **Aceptar**, **Otra vez** (escribes qué cambiarías) y **Hablarlo en el chat**.

### Automático: que no me pregunte cada vez

| Escribe | Qué hace |
|---|---|
| `/game-forge:auto` | **Automático puesto.** No pregunta en cada paso. Lo hace todo seguido y te lo enseña una sola vez, al final, en una ventana. |
| `/game-forge:steps` | **Cada paso.** Te enseña cada cosa: láminas, gris y terminado, y tú dices sí o no. Así viene de fábrica. |

Todas sus ventanas llevan abajo las mismas dos opciones, **Enséñame cada paso** y **Automático**: pulsa una y se guarda en el momento, también para otro día. Aun en automático se para si algo cuesta dinero, hay que descargar algo o entrar en una cuenta. Un juego entero desde cero te enseña además su idea general una vez, al empezar.

**Un juego entero desde cero** empieza además con dos páginas: la idea general (la paleta, una lámina de cada clase, la lista de todo lo que se hará, los huesos, el peso y el trabajo) y una prueba con una o dos piezas terminadas de verdad. Con tu sí a las dos sigue por su cuenta, por tandas, criticando su propio trabajo. Solo para si algo costara dinero o si una pieza no llega a su lámina.

Un *Otra vez* no se pierde: tus palabras se convierten en una regla en `forge/memory.md`, y esa regla va dentro de todos los encargos siguientes. Vuelve otro día y sigue desde ahí: `/game-forge:resume`.

## En el estilo que le digas

Dilo con tus palabras, al empezar o cuando quieras:

```
/game-forge:start un herrero manco, realista, oscuro y gastado
/game-forge:start el mismo herrero en anime: línea fina, colores planos, dos tonos de sombra
```

Conoce el realista, la fantasía oscura, el pintado a mano, el anime, el dibujo animado, el de pocas caras y el pixel art, y puede sacar el estilo de imágenes tuyas o del juego que ya tengas. Si aún no lo tienes claro, pídele la misma cosa en tres estilos y elige con los ojos. Desde ahí todo le obedece: láminas, modelos, luz, efectos y sonidos.

## Quién pinta las láminas

Quien tengas, en este orden:

| | |
|---|---|
| **Codex CLI** | con la sesión de tu plan de ChatGPT |
| **Una herramienta de imágenes conectada a Claude Code** | Higgsfield o cualquier otra; si gasta créditos, pregunta antes |
| **ChatGPT o Gemini en tu propio Chrome o Brave** | solo si dices que sí. Abre un chat temporal en una pestaña propia, envía el encargo, guarda la imagen y cierra la pestaña. ChatGPT no pinta en los chats temporales: con él, solo si además dices que sí a un chat normal, siempre el mismo, que se borra cuando se llena. Codex y el navegador se pueden relevar cuando a uno se le acaba el cupo. O juntos: escribe el encargo y *tú* pulsas enviar y guardas |
| **Tú** | una página con cada encargo y un botón para copiarlo; dejas las imágenes en una carpeta |

Nunca escribe una contraseña, no toca un captcha, no compra nada y no se salta un límite.

**Antes de dejarle usar tu navegador**, dos cosas que también te dirá, una vez por juego:

- Las [condiciones de OpenAI](https://openai.com/policies/row-terms-of-use/) y [las de Google](https://policies.google.com/terms) hablan en contra del uso automático. La cuenta que podrían limitar o cerrar es la tuya.
- Funciona con la depuración remota de tu navegador, que enciendes tú (`chrome://inspect/#remote-debugging`, y lo mismo en Brave y Edge). Mientras está encendida, un programa al que dejes conectarse llega a todo ese navegador. Este se queda en las pestañas que abre él, en esas dos direcciones, y [el código que lo dice](skills/game-forge/scripts/forge/browser.py) es corto. Apágala al terminar.

Probado de verdad el 1 de enero de 2027, en Brave sobre Windows desde WSL: Gemini pintó una lámina de cuatro vistas a partir de un dibujo pequeño, desde el encargo hasta el archivo, sin que nadie tocara nada. ChatGPT abrió el chat temporal y recibió el encargo, y contestó que ahí no pinta; con sus chats normales no se ha probado. En Chrome, Edge, macOS y Windows sin WSL no se ha probado: cuéntame qué tal.

## De dónde salen los huesos

Nunca se inventan. Dentro vienen dos bancos pequeños con licencia CC0, así que la prueba no necesita descargar nada. Para lo demás hay [una tabla con fecha de todas las maneras reales](skills/game-forge/references/bones.md) (en inglés): bancos gratuitos, sitios que ponen los huesos solos, modelos que corren en tu propia tarjeta gráfica, servicios de pago, movimiento a partir de una frase o de un vídeo; con lo que da cada una, su licencia, su precio y si sus movimientos pueden ir en un juego que vendas.

## Qué se le da bien, y qué no

Construye de dos maneras, y elige según tu estilo:

| Tu estilo | Cómo se hace |
|---|---|
| **Plano**: cel, toon, low-poly, anime | directamente. En anime: ojos grandes pintados sobre la cara, pelo en mechones gruesos con punta, una línea oscura y dos tonos de sombra que calcula tu juego. Sale muy bien y rápido |
| **Donde se ve la materia**: realista, pintado, fantasía oscura | primero un **modelo denso** con cada pliegue, costura y golpe; de él, uno **ligero** con el mismo contorno; el relieve del primero se pasa al segundo; y el color sale de ese relieve: gastado en los bordes, oscuro y cálido en los huecos. Donde hay dibujo (cara, pelo, estampados), el pintor pinta encima del propio barro del modelo |

En los dos casos, lo que tiene cuerpo se hace a partir de cuatro láminas (vistas, cabeza, posturas y manos), y lo ves en gris, ya en movimiento, antes de pintarlo; y todo está hecho de piezas con nombre: «la mandíbula un poco más ancha» es un número, y nada más se mueve. Y no se juzga solo a ojo: los tamaños se miden contra un cuerpo de verdad, los contornos al tamaño en que se juegan, y cada movimiento mirando qué atraviesa qué.

Más difícil: las caras realistas descubiertas. Las construye a partir de una lámina grande de la cabeza, que pinta sobre el modelo, y las juzga al tamaño al que se juega. Si no aguantan, lo dice y ofrece partir de un cuerpo base libre.

No ofrece tela que caiga por simulación: los pliegues se modelan a partir de la lámina.

Hace archivos `.glb`, con las medidas de three.js, Babylon.js, PlayCanvas, Godot, Unity, Unreal y Bevy. Los efectos están escritos para three.js; para otros motores explica cómo llevarlos.

Probado en Linux. En Windows y macOS debería funcionar, pero aún no se ha probado: [cuéntamelo](https://github.com/blaz3xl/game-forge/issues) si algo falla.

## Cuando corriges al plugin, y tu privacidad

Si lo que corriges es el propio plugin (algo en él está mal), lo arregla para ti y, una sola vez, al final, te ofrece enviarlo a quien lo hace como propuesta. Primero la lees entera: solo palabras, sin el nombre de tu juego, imágenes, rutas, código ni correos. Sería una incidencia **pública** con tu nombre de GitHub; con tu sí se abre tu navegador con ella ya escrita, y el botón lo pulsas **tú**. Si dices que nunca, se recuerda. Nunca se envía nada solo, y el plugin no recoge datos.

## Licencia

[Apache 2.0](LICENSE): úsala para cualquier juego, también para venderlo. Si la repartes, cambiada o no, el [aviso](NOTICE) va con ella. Hasta la versión 1.1.1 era MIT. Lo que hicieron otros conserva la suya, escrita en [vendor](skills/game-forge/vendor/README.md): three.js (MIT), Archivo (SIL OFL), los huesos de Mesh2Motion (CC0). Lo que hagas con ella es tuyo.
