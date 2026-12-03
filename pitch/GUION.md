# Guion — Equipo 11

Raúl Antonio Arellano González, Steven Izquierdo Mendoza y Yanek Cardenas Celis.

Cinco minutos de pitch, luego tres de demo, luego cuatro de preguntas. Las láminas están en `pitch/index.html`. Flecha derecha avanza. La tecla N muestra las notas en la lámina; déjenla apagada frente al panel.

Antes de pasar al frente, en la carpeta del proyecto:

```bash
python3 demo.py pitch
```

Tarda unos 4 segundos en cargar. Déjenlo cargando durante la lámina 1 si no lo abrieron antes. No cierren esa terminal.

No lean el guion. Las frases de abajo son lo que hay que decir, no un texto para recitar palabra por palabra.

## Orden de las láminas

| Lámina | Quién habla | Tema |
| --- | --- | --- |
| 1 | Raúl | El problema |
| 2 | Steven | El producto |
| 3 | Yanek | Búsqueda exacta |
| 4 | Steven | Por qué AVL |
| 5 | Raúl | El grafo |
| 6 | Yanek | La gráfica |
| 7 | Steven, Yanek y Raúl | Lo que no afirmamos |
| 8 | Raúl | Cierre y demo |

Cada persona tiene abajo, en un solo bloque, todo lo que le toca: sus láminas, su parte de la demo y el módulo que debe defender.

---

## Raúl

### Lámina 1 — El problema

Correos publica 159,591 asentamientos. El sistema de hoy, para cada pregunta, empieza en la primera fila y lee hasta el final. La respuesta es correcta. Lo que vieron los inversionistas es que es un escaneo. No cambiamos el catálogo. Quitamos el escaneo.

### Lámina 5 — El grafo

Un municipio se conecta a cada zona de tres dígitos donde tiene asentamientos. Esa arista pesa 1. Las zonas se conectan sobre la línea de numeración, y el peso es el hueco entre prefijos. BFS cuenta entregas. Dijkstra suma los huecos, así que un bloque de códigos vacío cuesta más que un salto. A dos saltos de Mérida hay 15 municipios, entre ellos Kanasín, Conkal y Hunucmá. De Mérida a Umán se comparte la zona 973, costo 2. Eso no son kilómetros.

### Lámina 7 — Lo que no afirmamos (tu parte)

Raúl: cuando se repiten los mismos nombres, la caché pegó 88 por ciento y esas consultas fueron unas cuatro veces más rápidas. Delante de la tabla hash no ayuda, porque esa consulta ya es O(1).

### Lámina 8 — Cierre

Cuatro segundos para indexar el país. Después, la consulta es la estructura.

Luego Steven se sienta al teclado.

### Tu parte de la demo

- **`range 97000 97299`.** Explicas: el AVL solo camina los códigos que caen dentro de la ventana.
- **`near Mérida Yucatán 2`.** Explicas: quince municipios. Dos saltos son nuestras zonas, y después quién más reparte en esas zonas.
- **`route Mérida Yucatán Umán Yucatán`.** Explicas: costo 2, por la zona 973.

### Lo que debes defender en preguntas

El grafo: qué es una arista, BFS contra Dijkstra, y por qué no es un mapa. También la pila y la cola de `history.py`, por si preguntan por undo o por lotes.

---

## Steven

### Lámina 2 — El producto

No escribimos un ciclo más rápido. Cada pregunta tiene una forma, y la estructura es esa forma. Un código exacto es una tabla hash. Un rango de códigos es un árbol AVL. El inicio de un nombre es un trie. Después hay un heap para saber qué municipios tienen más asentamientos, un grafo para ver quién está cerca en la numeración postal, y una pila para deshacer la consulta.

### Lámina 4 — Por qué AVL

El archivo ya viene ordenado por código postal. Un BST simple, insertado en ese orden, se vuelve una lista: con 8,000 llaves la altura es 8,000 y tardó 0.61 segundos en construirse. El AVL, con las mismas llaves, tiene altura 13 y tardó 0.022 segundos. En el catálogo real el AVL mide 15, que es el logaritmo de 32 mil códigos. Si las llaves llegaran revueltas, el BST simple bastaría. Este archivo no llega revuelto. Por eso el producto usa el AVL.

### Lámina 7 — Lo que no afirmamos (tu parte)

Steven: no le ganamos a C en las constantes.

### Tu parte de la demo

Tú operas toda la demo. Además explicas:

- **`top 5`.** Gana Hermosillo. Eso es el municipio con más nombres en el catálogo, no el de más población. El heap se queda con k ganadores, no ordena el país.
- **`undo`.** La pila guarda preguntas. El catálogo no cambia, así que no hay una fila que deshacer. Solo se regresa la pantalla.

### Lo que debes defender en preguntas

El AVL y los tres sorts. Por qué el archivo ordenado destruye al BST, y por qué insertion a 8,000 filas tarda un segundo y merge un centésimo. También heap y top-K.

### Si les entregan un archivo sorpresa

`python3 surprise.py archivo.txt`. Lean la primera fila que sí se quedó. Si el municipio cayó en la columna del nombre, cambien los números de `DEFAULT_COLUMNS` en `meridasearch/loader.py` y corran el comando otra vez. No reescriban los índices.

---

## Yanek

### Lámina 3 — Búsqueda exacta

Cuarenta búsquedas exactas sobre todo el país. Nuestra tabla: 0.13 milisegundos. El escaneo: 194 milisegundos. Unas mil quinientas veces. El hash es nuestro, FNV-1a, con encadenamiento separado. Hay 31,856 códigos distintos y la cadena más larga tiene 3. El diccionario de Python sigue siendo más rápido que el nuestro, unas cinco veces, porque está escrito en C. Eso lo decimos antes de que lo pregunten. Lo que había que vencer es el escaneo.

### Lámina 6 — La gráfica

La barra gris crece con el archivo. La terracota no. La azul es el diccionario de CPython: el techo, no el rival. En los rangos pasa lo mismo: el AVL es unas 320 veces el escaneo. Los prefijos son 11 veces en el archivo completo. Con mil filas el trie todavía no le gana al escaneo. Lo medimos y no lo escondemos.

### Lámina 7 — Lo que no afirmamos (tu parte)

Yanek: la distancia postal no es un mapa.

### Tu parte de la demo

- **`lookup 97000`.** Son ocho asentamientos, entre ellos Mérida Centro. La tabla devuelve todo el cubo, no una sola fila. Un código es muchas colonias.
- **`auto francisco`.** Salen en orden de diccionario. Los acentos se quitan antes de guardar, así que la llave son las letras.

### Lo que debes defender en preguntas

La tabla hash: encadenamiento, la cadena de longitud 3, y por qué el dict de Python es más rápido sin que eso nos quite el resultado. También el trie, el LRU y los números del benchmark.

---

## Preguntas (4 minutos)

Cada quien responde sobre su módulo. Si la pregunta es de otro, la respuesta corta es "lo vemos en la demo" y la contesta quien lo defiende. Guía completa en `DEFENSE_GUIDE.md`.
