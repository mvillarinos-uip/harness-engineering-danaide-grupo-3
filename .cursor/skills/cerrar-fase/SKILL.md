---
name: cerrar-fase
description: Cierra la fase en curso. Verifica que cada criterio R<n> del spec tenga su test y que los tests pasen, marca la casilla en specs/backlog.md, arma el PR con la tabla de trazabilidad y propone el replanning. Usar cuando el equipo dice "cerrá la fase", "armá el PR" o "terminamos MDA-n".
disable-model-invocation: true
---

# Cerrar fase

Lleva una fase terminada hasta el PR. **No mergea**: el merge lo hace una persona del grupo después
de revisar.

> Ajustada al repo del grupo: `verificar_cierre.py` corre `pytest tests -q` con el mismo Python que
> lo ejecuta, por eso se lo llama con el Python del entorno virtual (`.venv`). Si cambia el comando o
> la carpeta de tests, se ajustan `COMANDO_TESTS` y `CARPETA_TESTS` al principio de ese archivo.

## Pasos

1. **Fase.** Sacar la historia `MDA-n` del nombre de la rama y buscar su spec en
   `specs/*/spec.md`. Si no hay spec, frenar: sin spec no hay fase que cerrar.
2. **Verificación.** Ejecutar `.venv/Scripts/python .cursor/skills/cerrar-fase/verificar_cierre.py`
   (en Linux o macOS, `.venv/bin/python`). Este comando identifica la fase y el spec, corre los
   tests, comprueba un test aprobado por cada criterio y recién entonces marca la casilla del
   backlog. No marques la casilla por otra vía. Si la casilla ya estaba tachada a mano, el
   verificador frena aunque los tests pasen: avisarlo, no destacharla ni forzarlo.
3. **Si dice «NO SE CIERRA».** Mostrar su salida: qué criterios tienen test y cuáles no, o por qué
   no corrieron los tests. Para los criterios sin test, proponer el nombre de cada test
   (`test_r<n>_<qué verifica>`) sin escribirlos: se escriben solo con OK explícito, y después se
   vuelve al paso 2. **Terminar ahí:** no marcar la casilla y no preparar ni abrir un PR de cierre,
   aunque pidan anotar los faltantes en el PR. Una excepción necesita cambiar primero el proceso con
   el equipo; una respuesta ambigua no autoriza a cerrar.
4. **Backlog.** La casilla la marca el verificador solo cuando todos los controles pasaron. Verificar
   el diff antes de seguir. La correspondencia por nombre no prueba que un test sea correcto: el
   revisor debe leerlo y compararlo con el criterio. Los tests se vinculan por número de criterio, no
   por fase: con más de una fase, un `test_r1_...` de la anterior cuenta para el `R1` de la nueva. Si
   los ids se repiten entre specs, comprobar a mano que el test aprobado es de la fase que se cierra.
   El gate de trazabilidad del CI, en cambio, usa la tabla de `tasks.md` del paso 5 cuando existe.
5. **PR.** Escribir el cuerpo del PR, con las secciones del PR de MDA-1:
   - historia y link al spec, plan y tareas;
   - la tabla de trazabilidad: una fila por criterio y cada test como `` `archivo.py::test_r<n>_...` ``
     (ruta desde `tests/`, varios separados por `<br>`, sin números de línea). La misma tabla, con ese
     formato, va al final de `tasks.md`, en la sección «Trazabilidad criterio → test»: es la que lee
     el gate de trazabilidad;
   - decisiones del plan y cambios al spec: lo que el código descubrió y el spec no decía, y qué se
     hizo (reintentar, replanear o escalar);
   - validación: qué se corrió y qué **no** se verificó;
   - qué tiene que mirar quien revisa, y que lo revise otra persona del equipo.

   El PR va **contra el main del fork**, no contra el repo de la cursada. Con `gh` disponible, sacar
   el fork de `git remote get-url origin` y usar
   `gh pr create --repo <usuario>/<fork> --base main --title "MDA-n: <título>" --body-file <archivo>`.
   Sin `--repo`, con un remoto `upstream`, `gh` puede apuntar al repo de la cursada. Si no hay `gh`,
   mostrar el cuerpo para pegarlo y recordar que en la web la *base repository* es el fork.
6. **Replanning.** Releer las fases que siguen en el backlog y proponer cambios de orden o de tamaño,
   con una línea de por qué. No cambiar el backlog sin OK del equipo.
