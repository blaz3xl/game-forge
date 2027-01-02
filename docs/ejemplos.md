# Ejemplos: del dibujo al modelo que se mueve

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/portada.webp" width="720" alt="Una chica de anime corriendo, una casa vieja girando y un hombre andando: los tres pasan de pintados a gris y vuelven a pintados"></p>

**Game Forge es un plugin para Claude Code que hace el arte de tu juego: cuentas qué quieres, das el sí a sus dibujos, lo ves moverse en gris y te llega pintado.**

[Instalar](../README.es.md#instalar) · [In English](examples.md)

| Qué puedes pedir | |
|---|---|
| [Un juego entero](#un-juego-entero-bellum-online) | fantasía oscura: criaturas, gente y lugares |
| [Mejorar un juego que ya tienes](#mejorar-un-juego-que-ya-tienes) | la protagonista y su isla, sin cambiar de estilo |
| [Una persona de anime](#una-persona-de-anime) | al estilo de los años 90 |
| [El mismo juego en 2D](#el-mismo-juego-en-2d) | fotogramas dibujados sobre un movimiento ya hecho |
| [Una casa vieja](#una-casa-vieja) | fantasía oscura, de día y de noche |
| [Un hombre realista](#un-hombre-realista) | piel, músculo y lino, con espada |
| [Que sea bonito y pese poco](#que-sea-bonito-y-pese-poco) | niebla, pelo y mucha gente |

El camino es siempre el mismo: **láminas → en gris y moviéndose → pintado**, y tú dices que sí o que no en cada paso.

> **Cómo leer esta página.** Solo un ejemplo salió de una sola frase: [el juego que ya existía](#mejorar-un-juego-que-ya-tienes). Los demás los hicimos paso a paso, con correcciones, mientras escribíamos el plugin: enseñan hasta dónde llega, no lo que sale a la primera.
>
> Cinco ejemplos llevan al lado **el mismo encargo sin el plugin**, hecho una sola vez y enseñado tal cual salió. Donde el plugin no gana, lo decimos.

---

## Un juego entero: Bellum Online

[Bellum Online](https://www.bellumonline.com) es el juego para el que se hizo el plugin. Con él estamos rehaciendo todo lo que se ve, por este mismo camino.

**Los goblins**, del gris a la pintura, y después corriendo y golpeando:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-goblins.webp" width="720" alt="Un goblin en gris que se va pintando y después corre y da golpes"></p>

Son seis, y cada uno tiene su oficio. Salen de un solo archivo con piezas que se cambian: así sus imágenes ocupan en la tarjeta gráfica 20,8 MB, cuando antes eran 90.

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-seis.webp" width="720" alt="Los seis goblins en fila, de día: cada uno con su ropa, su arma y su tamaño"></p>

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-noche.webp" width="720" alt="Diez goblins salen corriendo de la oscuridad hacia las luces de un pueblo"></p>

**Las bestias.** Se esculpen en gris, se pintan encima y salen al campo:

<table>
<tr><th width="50%">Un caballo</th><th width="50%">Un jabalí</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-caballo.webp" alt="Un caballo que pasa de gris a pintado y después galopa por un prado"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-jabali.webp" alt="Un jabalí de crin erizada andando por un prado"></td>
</tr>
</table>

El jabalí es gratis para tu juego: está en [Modelos de Bellum](https://github.com/blaz3xl/bellum-models).

Un cuervo y una araña, antes a la izquierda y ahora a la derecha:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-cuervo.webp" width="720" alt="El cuervo de antes, liso y con un ojo blanco, y el de ahora, con plumas esculpidas"></p>

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-aranas.webp" width="720" alt="La araña de antes, lisa y de colmillos blancos, y la de ahora, con patas nudosas y pelos"></p>

**Los muertos**, con la misma cámara y la misma luz. Cambian los dos de los lados; el del centro todavía es el de antes:

<table>
<tr><th width="50%">Antes</th><th width="50%">Con el plugin</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-muertos-antes.webp" alt="Un necrófago y un zombi hinchado hechos de formas lisas, con ojos redondos"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-muertos-ahora.webp" alt="Los mismos dos, ahora con costillas, tendones, arrugas y ropa mojada"></td>
</tr>
</table>

**La gente.** Hay 196 caras para los vecinos, sin un archivo para cada una. Todas parten de la misma cabeza, con unos 50 números y una pintura propios:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-vecinos.webp" width="720" alt="Una posadera barre su puerta, un mozo carga una cesta y un sepulturero cava"></p>

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-caras.webp" width="720" alt="Veinticuatro vecinos de cerca, cada uno con su cara, su edad y su pelo"></p>

Las demás razas son la misma persona con otras medidas y su propia cabeza pintada. Aquí, los enanos:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-enanos.webp" width="720" alt="Un enano con la barba trenzada y una enana con trenzas, de frente y de lado"></p>

**Los lugares.** Estas dos son pruebas de concepto: aún no están en el juego. Lo que cambia no son los muros, sino la luz y las cosas que cuentan quién estuvo allí.

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-cripta.webp" width="720" alt="Una cripta a oscuras, antes y después: velas sobre un ataúd y entre las tumbas"></p>

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-brezal.webp" width="720" alt="Una herrería de noche, antes y después: piedra mojada, faroles y herramientas"></p>

Todo esto llevó muchas rondas y correcciones. No sale así de una sola frase.

Películas para descargar, con subtítulos en español y en inglés: [los goblins](https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-diario-goblins.mp4) · [las bestias](https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-diario-bestias.mp4) · [los vecinos](https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-diario-vecinos.mp4) · [la cripta](https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-concepto-cripta.mp4) · [Brezal de noche](https://raw.githubusercontent.com/blaz3xl/game-forge/media/bellum-concepto-brezal.mp4)

---

## Mejorar un juego que ya tienes

El encargo, palabra por palabra:

> quiero que mejores mi juego con su estilo artístico, los personajes y el mundo

El juego es pequeño, hecho con three.js: Hana reparte cartas por una isla. Lo hizo un agente que no conocía el plugin. A cada pregunta se le contestó «sí, como tú propongas».

<table>
<tr><th width="50%">El juego como estaba</th><th width="50%">Con el plugin</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-antes.webp" alt="Una isla verde y vacía: una muñeca de formas simples, árboles en forma de cono y dos casas que son cajas"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-despues.webp" alt="La misma isla con la misma cámara: caminos de arena, flores, árboles de copa redonda, casas con tejas y buzón, y Hana con bufanda y bolsa"></td>
</tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-cerca-antes.webp" alt="Hana de cerca como estaba: una bola de pelo, un vestido liso y dos palos por piernas"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-cerca-despues.webp" alt="Hana de cerca con el plugin, corriendo por el camino con bufanda, cinturón y botas"></td>
</tr>
</table>

**La misma frase sin el plugin**, en las mismas condiciones:

<table>
<tr>
<td width="50%"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/sin-mejora-1.webp" alt="La isla mejorada sin el plugin: casas de colores distintos, cartel de madera, valla, hierba, y Hana con gorra y bolsa"></td>
<td width="50%"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/sin-mejora-2.webp" alt="La misma isla sin el plugin, con Hana corriendo por el camino"></td>
</tr>
</table>

Tardó 6 minutos y salió muy bien. Su mundo está más vivo: hierba, valla, un cartel y casas distintas. Con el plugin ganan el cuerpo de Hana y sus movimientos. En un juego sencillo y con una sola frase, el plugin **no gana con claridad**. Se nota cuando hace falta un estilo difícil, como en los ejemplos que siguen, o mantener el mismo en muchas cosas.

**Los pasos**

<table>
<tr><th width="50%">1. Lámina</th><th width="50%">2. En gris, con movimientos ya hechos</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-lamina.webp" alt="Lámina de Hana de frente, de lado y de espaldas: pelo rosa, bufanda amarilla, vestido azul y bolsa de cuero"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/mejora-gris.webp" alt="El modelo de Hana en gris, corriendo, andando y quieta"></td>
</tr>
</table>

Tardó **7 minutos**. Hana: 18.955 triángulos y 1.344 KB, con sus seis movimientos dentro. La casa: 9.472 triángulos y 352 KB.

Con más cuidado en la cara, el pelo y la ropa se llega a esta otra Hana. Su código viene dentro del plugin como ejemplo para empezar:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hana-3d.webp" width="720" alt="A la izquierda, el dibujo de Hana; a la derecha, su modelo girando, andando y corriendo"></p>

A la izquierda, su lámina; lo demás es el modelo: 22.599 triángulos y 1.476 KB. [Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/hana-3d.mp4)

---

## Una persona de anime

Se pidió la misma persona en tres estilos, para elegir con los ojos:

<table>
<tr><th width="33%">Anime de hoy</th><th width="33%">Años 90 (elegida)</th><th width="33%">Película de dibujos</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-a.webp" alt="Lámina en anime actual: línea fina y brillos suaves en el pelo"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-b.webp" alt="Lámina en anime de los años 90: tinta negra, sombras duras y pelo en picos"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-c.webp" alt="Lámina con aspecto de película de dibujos: colores apagados y formas sencillas"></td>
</tr>
</table>

Cómo se describió la elegida, palabra por palabra (al pintor se le escribe en inglés):

> An original character, nobody's known one: a young adult woman of about twenty five, courier of an island: short indigo hair in clear pointed locks with a longer one on each side of the face, bright blue eyes, a cream sleeveless high-collar top under an open short coral jacket with wide cuffs, a belt with a letter satchel at the hip, dark indigo trousers tucked into brown boots, fingerless gloves. Practical clothes, nothing revealing.
>
> THE STYLE: hand-drawn Japanese television anime of the nineties: six and a half to seven heads tall, firm black ink outlines of changing thickness, cel paint with two flat tones and hard shadows, angular hair in large spikes, sharp chin, eyes tall with strong upper lash line and two white lights, slightly muted film colours.

<table>
<tr><th width="50%">En gris y moviéndose</th><th width="50%">Pintada</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-gris.webp" alt="La chica en gris: quieta, andando, corriendo y dando un golpe, vista de lado y de tres cuartos"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-pintada.webp" alt="La misma chica con sus colores y los mismos cuatro movimientos"></td>
</tr>
</table>

29.750 triángulos y 1.498 KB, con sus cuatro movimientos. [Vídeo en gris](https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-gris.mp4) · [Vídeo pintada](https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-pintada.mp4)

El mismo encargo, a un agente que no usó el plugin:

<table>
<tr><th width="50%">Sin el plugin, a la primera</th><th width="50%">Con el plugin, tras varias rondas</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/sin-chica.webp" alt="La chica hecha sin el plugin, con los mismos cuatro movimientos: ropa lisa y gestos rígidos"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-pintada.webp" alt="La chica hecha con el plugin, con los mismos cuatro movimientos"></td>
</tr>
<tr><td>5 minutos · 17.408 triángulos · movimientos sacados de fórmulas</td><td>29.750 triángulos · movimientos ya hechos, de un banco libre</td></tr>
</table>

La diferencia se ve al moverse: el cuerpo echa el peso, la ropa hace pliegues y el golpe sale de las piernas.

<details><summary>Además de las vistas, se pintan posturas y manos: así el modelo sabe cómo se dobla todo</summary>
<table><tr>
<td width="50%"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-posturas.webp" alt="Lámina de posturas: brazos en alto, en cruz, a la cintura e inclinada"></td>
<td width="50%"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/chica-manos.webp" alt="Lámina de manos con guantes sin dedos: abiertas, en puño y agarrando un mango"></td>
</tr></table>
</details>

---

## El mismo juego en 2D

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-juego.webp" width="720" alt="Hana corre y salta en un juego visto de lado, con mar, casa, árboles y cartas que recoger"></p>

[Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-juego.mp4)

El modelo 3D hace solo de maniquí: pone la postura de cada momento, con una carrera y un salto ya hechos. Encima **se dibuja** a Hana como en su lámina.

<table>
<tr><th width="50%">1. Cómo se verá el juego</th><th width="50%">2. En gris y moviéndose</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-imagen.webp" alt="Imagen pintada de una pantalla del juego en 2D, aprobada antes de hacer nada"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-gris.webp" alt="Hana en gris, vista de lado: quieta, corriendo y saltando"></td>
</tr>
</table>

Son 20 dibujos para estar quieta, correr y saltar. Todos sus fotogramas pesan 506 KB, y el fondo, pintado en capas, 358 KB. Se juega con teclas o con los dedos. El salto aún se puede mejorar.

<details><summary>El encargo de esa primera imagen, palabra por palabra</summary>

> Use your image generation tool. Paint ONE picture, wide 16:9: a screenshot of a finished 2D SIDE-SCROLLING game, seen exactly from the side, no perspective on what one walks upon.
>
> STYLE, the same as the attached pictures: bright anime drawing, firm dark outline, flat tones with one hard-edged shadow, clear cheerful colours: leaf green grass, cream walls, orange red roof tiles, turquoise sea, light blue sky, sand coloured path. The first attached picture is Hana, the heroine, a young island courier: short tousled pink hair in large pointed locks, yellow scarf, blue dress with a flared skirt, brown letter satchel, white socks, brown boots. The second shows the island, its cream house with red tiles, round leafy trees, fence, mailbox and path, as they are in the game today.
>
> WHAT IS SEEN, from far to near, as separate layers: sky with a few large clouds; the turquoise sea with two small islets; low green hills with round trees; the play layer: a grassy path along a cliff edge with one step up and one floating wooden platform, the cream house with its red roof and mailbox at the right, a fence; in front, a few blurred leaves of grass at the lower edge. Hana runs to the right in the play layer, whole, a quarter of the height of the picture, skirt and scarf blown back, the satchel bouncing, a happy determined face; three white letters float above the path to be collected.
>
> On screen only a small counter at the top left, a white envelope and the figures 1 / 5. No other text, no logo. Give only the picture.

</details>

**Comparado.** A la izquierda, el mismo juego sin el plugin, a la primera; a la derecha, con él, tras varias rondas:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-comparado.webp" width="960" alt="Dos juegos de Hana a la vez: a la izquierda, formas sencillas dibujadas con código; a la derecha, personaje y fondo pintados"></p>

Sin el plugin tardó 5 minutos, todo dibujado con código y sin imágenes. Se juega bien y su isla es más larga. Con el plugin, Hana y el fondo están pintados, y ella corre como en su lámina. No es una comparación igualada: uno tuvo un pintor y correcciones, y el otro no. [Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-comparado.mp4)

---

## Una casa vieja

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-pintada.webp" width="720" alt="Una casa vieja de madera, cal y piedra con musgo en el tejado, girando entera"></p>

[Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-pintada.mp4) · [En gris, descargar](https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-gris.mp4)

Lo que se pidió de sus materiales, palabra por palabra (en inglés, para el pintor):

> base of rough heavy fieldstone with stones standing out at the corners; timber frame of thick dark crooked old beams; dirty cracked lime plaster, stained by rain, mouldy and dark near the ground; a sagging roof of weathered dark wooden shingles and broken slates with thickness, ragged eaves, patches of dull moss; blackened stone chimney with soot; heavy plank door with rusty iron straps; small leaded windows with old plank shutters, one slightly hanging. Poor, old, heavy, damp.

Después se corrigió: recta y sólida, vieja solo por su materia. [Abajo verás por qué](#lo-que-salió-mal-y-cómo-se-arregló).

<table>
<tr><th width="50%">1. Lámina</th><th width="50%">2. Cómo sería en barro</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-lamina.webp" alt="Lámina pintada de la casa: frente, lado, espalda y tres cuartos"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-barro.webp" alt="La misma lámina como si fuera barro gris esculpido, con cada teja y cada piedra"></td>
</tr>
<tr><th>3. El modelo, en gris</th><th>4. Dentro de un juego, de noche</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-gris.webp" alt="El modelo de la casa en gris, girando"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-noche-despues.webp" alt="La casa de noche, alumbrada por un farol y un brasero"></td>
</tr>
</table>

Y en el juego, al lado de la casa que había antes:

<table>
<tr><th width="50%">La que había</th><th width="50%">Con el plugin</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-dia-antes.webp" alt="La casa anterior del juego, de día, con tejado de pizarra y buhardilla"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-dia-despues.webp" alt="La casa nueva en el mismo sitio y con la misma luz, con tejas de madera y musgo"></td>
</tr>
</table>

Unos 12.000 triángulos de cerca y 2.000 de lejos, 4 dibujos por imagen. Color y relieve pesan 2,4 MB. La primera llevó una noche, casi toda buscando el camino. La segunda, con la misma madera y la misma cal, unos 10 minutos.

El mismo encargo, a un agente que no usó el plugin. Aquí la comparación no es de igual a igual: la suya es la primera que hizo, y la nuestra pasó por varias correcciones.

<table>
<tr><th width="50%">Sin el plugin, a la primera</th><th width="50%">Con el plugin, tras varias rondas</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/sin-casa.webp" alt="Casa de entramado de madera con base de piedra y musgo plano en el tejado, girando entera"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/casa-pintada.webp" alt="La casa hecha con el plugin, girando entera"></td>
</tr>
<tr><td>3 minutos · 46.602 triángulos · casi nada que descargar: sus dibujos se hacen al abrir</td><td>12.000 triángulos de cerca y 2.000 de lejos · 2,4 MB de color y relieve</td></tr>
</table>

Salió bien: la forma convence, con su madera y su base de piedra. Lo que añade el plugin se ve de cerca (la madera gastada, la cal que se cae, los herrajes) y en el peso: cuatro veces menos triángulos, y otra versión para verla de lejos.

---

## Un hombre realista

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-pintado.webp" width="720" alt="Un hombre con calzones de lino, de frente y de espaldas: anda y después da un tajo con la espada"></p>

[Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-pintado.mp4)

El encargo, palabra por palabra:

> the base body of the human man, with the face of the knight of the cover: an athletic fighter of about thirty-five, broad shoulders, narrow waist, long strong legs, weathered skin with old scars, black hair combed back in loose locks; only worn linen drawers to the middle of the thigh tied with a cord, barefoot. Everything else in the game is worn over him, piece by piece

<table>
<tr><th width="50%">1. Lámina</th><th width="50%">2. En gris y moviéndose</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-lamina.webp" alt="Lámina del hombre de frente, de lado y de espaldas"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-gris.webp" alt="El hombre en gris, andando, de frente y de espaldas"></td>
</tr>
</table>

El detalle no está en los triángulos. Estas tres imágenes son el mismo modelo, con los mismos triángulos:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-capas.webp" width="900" alt="El torso tres veces: la forma lisa, la forma con el relieve esculpido y con la pintura"></p>

Forma lisa → relieve → pintura. El relieve sale de una imagen: el pintor esculpe sobre una foto de nuestro modelo gris, y el plugin mide en ella las alturas.

<table>
<tr><th width="50%">Las manos, primero en lámina</th><th width="50%">El modelo, de cerca</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-manos.webp" alt="Lámina de manos agarrando una espada y un palo, desde varios lados"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-cerca.webp" alt="El modelo de cerca: la cara, la mano suelta y la mano cerrada sobre la espada"></td>
</tr>
</table>

21.989 triángulos de cerca, 7.996 a media distancia y 2.495 de lejos. [Vídeo en gris](https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-gris.mp4)

El mismo encargo, a un agente que no usó el plugin:

<table>
<tr><th width="50%">Sin el plugin, a la primera</th><th width="50%">Con el plugin, tras varias rondas</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/sin-hombre.webp" alt="El hombre hecho sin el plugin, andando y dando un tajo: cuerpo liso, pelo a cordones y cara de máscara"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/hombre-pintado.webp" alt="El hombre hecho con el plugin, andando y dando un tajo"></td>
</tr>
<tr><td>10 minutos · 137.170 triángulos · movimientos hechos a mano</td><td>21.989 triángulos · movimientos ya hechos, de un banco libre</td></tr>
</table>

El de la izquierda está bien para diez minutos. Lo que le falta es lo que más cuesta: la cara, el pelo y el peso al moverse. Y tiene seis veces más triángulos.

---

## Que sea bonito y pese poco

La idea es siempre la misma: unos pocos números, y que la tarjeta gráfica haga el resto.

**Niebla que se aparta.** Una sola malla y una imagen que dice dónde sube y dónde se hunde. Una lista corta apunta quién la mueve: pasos, golpes, saltos.

<table>
<tr><th width="33%">Quieta</th><th width="33%">Tras una explosión a la derecha</th><th width="33%">Después, al saltar</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/niebla-1.webp" alt="Niebla baja sobre la hierba alrededor de una persona"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/niebla-2.webp" alt="La misma niebla, abierta a la derecha por una explosión"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/niebla-3.webp" alt="La niebla, movida alrededor de la persona que salta"></td>
</tr>
</table>

**Pelo que no se descarga.** Crece de una tabla de números y se mueve con el viento. A la izquierda, pelo modelado; a la derecha, el que dibuja la tarjeta:

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/pelo.webp" width="720" alt="La misma mujer dos veces, girando la cabeza: a la izquierda, mechones modelados; a la derecha, pelo fino que la acompaña"></p>

[Descargar el vídeo](https://raw.githubusercontent.com/blaz3xl/game-forge/media/pelo.mp4), con viento hacia la mitad. Cuando sopla fuerte, algún mechón se cuela bajo la barbilla: eso está por arreglar.

| Lo que trabaja la tarjeta por imagen | Pelo modelado | Pelo de la tarjeta |
|---|---|---|
| Una cabeza de cerca, pelo largo | 0,52 ms | 1,91 ms |
| 10 personas a media distancia | 0,95 ms | 1,38 ms |
| 25 personas | 1,30 ms | 1,73 ms |

No es gratis: se ve mejor y cuesta algo más, sobre todo de cerca. A 60 imágenes por segundo hay 16,7 ms para todo.

**Mucha gente a la vez.** Quienes llevan lo mismo se dibujan de una vez, y los de lejos repiten un movimiento grabado. Lo primero es lo que más ahorra.

| Gente alrededor | Procesador, antes | Procesador, después |
|---|---|---|
| 25 | 6,1 ms | 3,8 ms |
| 100 | 11,4 ms | 6,0 ms |

Todo esto se midió en un solo juego y un solo ordenador, con buena tarjeta. En un móvil no se ha medido. El coste de la niebla tampoco lo tenemos apuntado. Para la hierba, el plugin trae la receta, pero aún no tenemos un ejemplo propio que enseñarte.

---

## Las ventanas en las que eliges

Nada sigue adelante sin tu sí. Cada paso llega en una ventana con tres respuestas: **Aceptar**, **Otra vez** y **Hablarlo en el chat**.

<table>
<tr><th width="50%">Elegir entre dos</th><th width="50%">Pedir un cambio</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/ventana-elegir.webp" alt="Ventana con dos versiones del barro de la casa y un botón Aceptar este debajo de cada una"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/ventana-otra-vez.webp" alt="Ventana con la lámina de la casa y una caja que pregunta qué cambiarías, con la respuesta: el tejado más oscuro"></td>
</tr>
<tr><th>Girar el modelo antes de pintarlo</th><th>En una pantalla estrecha</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/ventana-girar.webp" alt="Ventana con Hana en gris y moviéndose, con botones de movimiento, luz y vista"></td>
<td align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/ventana-telefono.webp" width="220" alt="La misma ventana en una pantalla estrecha, con los tres botones abajo"></td>
</tr>
</table>

---

## Lo que salió mal, y cómo se arregló

**La casa torcida.** Copiamos las curvas del dibujo y parecía deforme, con las ventanas cayéndose. Ahora un edificio se hace recto, y la edad la cuentan el musgo, las grietas y los cantos gastados.

<table>
<tr><th width="50%">Rechazada</th><th width="50%">Aceptada</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-casa.webp" alt="La casa rechazada: el tejado ondulado y las contraventanas torcidas"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-casa-buena.webp" alt="La casa aceptada: el tejado recto, con musgo y tejas gastadas"></td>
</tr>
</table>

**Músculos dibujados a rayas.** El primer relieve salía de una fórmula y dejaba líneas en la espalda. Primero se quitaron. Después, el relieve pasó a salir de imágenes esculpidas.

<table>
<tr><th width="50%">Con rayas</th><th width="50%">Sin ellas</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-espalda.webp" alt="La espalda del hombre con líneas oscuras que parecen pintadas"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-espalda-arreglada.webp" alt="La misma espalda sin las líneas"></td>
</tr>
</table>

**Una chica sin lámina.** Hecha directamente con código, parecía una muñeca. Desde entonces nada se modela sin un dibujo aceptado.

<table>
<tr><th width="50%">Sin lámina</th><th width="50%">Con lámina</th></tr>
<tr>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-sin-lamina.webp" alt="Figura de anime simple, con hombros de bola y ropa lisa"></td>
<td><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/fallo-con-lamina.webp" alt="Figura de anime con chaqueta, pliegues, guantes y pelo en picos"></td>
</tr>
</table>

**El 2D fotografiado.** Al sacar los fotogramas del modelo 3D, Hana dejaba de parecer anime. Ahora se dibuja cada postura.

<p align="center"><img src="https://raw.githubusercontent.com/blaz3xl/game-forge/media/2d-foto-dibujo.webp" width="720" alt="Hana corriendo dos veces: a la izquierda fotografiada del modelo 3D, a la derecha dibujada"></p>

A la izquierda, fotografiada; a la derecha, dibujada sobre el mismo movimiento.

## Lo que aún no hemos probado

- **Estilos que solo tienen guía**, sin un ejemplo terminado: dibujo animado, pintado a mano, pocas caras y pixel art.
- **2.5D** dentro de un juego.
- **Efectos y sonidos**: el plugin los hace, pero esta página aún no enseña ninguno.
- **Otros motores**: todos estos ejemplos son de juegos de navegador. Los archivos son `.glb`, y deberían servir en otros.
- **Windows y macOS**: se ha probado en Linux.

¿Pruebas algo de esto? [Cuéntanos cómo te fue](https://github.com/blaz3xl/game-forge/issues).

## Pruébalo

```
/plugin marketplace add blaz3xl/game-forge
/plugin install game-forge@game-forge
```

Y en la carpeta de tu juego, dile: *«quiero que mejores mi juego con su estilo artístico, los personajes y el mundo»*.

<sub>La casa, el hombre y todo lo del primer apartado son de [Bellum Online](https://www.bellumonline.com). Aquí van solo sus imágenes: el plugin no lleva sus modelos.</sub>
