# llm-evals

*[English version](README.md)*

**Framework para evaluar LLMs con rigor estadístico.** Defines casos de prueba en YAML, los ejecutas varias veces contra un modelo y obtienes tasas de acierto **con intervalos de confianza**, además de latencia y coste.

```bash
llm-evals run examples/sql_generation.yaml --model claude-haiku-4-5 --repetitions 5
```

## Por qué

"El modelo acertó 5 de 5" dice muy poco: con 5 intentos, la tasa de acierto real podría estar entre un 57 % y un 100 %. Sin intervalos de confianza es fácil concluir que un modelo es mejor que otro cuando la diferencia es solo ruido.

- **Repeticiones:** los LLMs no son deterministas, así que cada caso se ejecuta *k* veces.
- **Intervalos de Wilson** para las tasas de acierto: funcionan bien con muestras pequeñas y con tasas cercanas al 0 % o al 100 %, donde la aproximación normal falla. Intervalo t de Student para la latencia media.
- **Coste:** cada llamada guarda tokens, latencia y coste en dólares, y `--dry-run` estima el coste antes de gastar nada.

## Primer experimento y lo que aprendí

En septiembre de 2026 comparé Haiku 4.5, Sonnet 4.5 y Opus 4.5 sobre la suite de ejemplo (5 preguntas de SQL × 5 repeticiones, n=25 por modelo). Los tres sacaron **25/25**, con el mismo intervalo [86,7 %, 100 %]. Informe completo en [`docs/comparativa_2026-09.html`](docs/comparativa_2026-09.html).

**Conclusión honesta: esta suite no distingue entre modelos.** La única diferencia real es el coste (Opus cuesta unas 13 veces más que Haiku).

Por el camino aparecieron tres trampas clásicas de la evaluación:

1. **Medir la forma en vez de si la respuesta es correcta:** "contiene `JOIN`" también lo cumple un SQL equivocado.
2. **Contar fallos de formato como fallos de capacidad:** Sonnet "falló" 5 veces solo por meter el SQL en un bloque de código Markdown.
3. **Contar errores técnicos como fallos del modelo:** en la primera ejecución Haiku sacó 0/25, pero fue un bug de mi código, no del modelo.

## Roadmap

- [ ] Evaluador que **ejecute el SQL** sobre una base de datos real y compare el resultado con una consulta de referencia
- [ ] Casos más difíciles, para que haya diferencias que medir
- [ ] Comparación pareada entre modelos con el **test de McNemar**
- [ ] Separar los errores técnicos de los fallos del modelo
- [ ] Más proveedores (OpenAI)

## Uso rápido

```bash
pip install -e ".[anthropic]"
cp .env.example .env        # pon tu ANTHROPIC_API_KEY

llm-evals run examples/sql_generation.yaml -m claude-haiku-4-5 -k 5 --dry-run   # estimar coste
llm-evals run examples/sql_generation.yaml -m claude-haiku-4-5 -k 5
llm-evals list
llm-evals show 1
```

Sin API key, puedes usar el cliente simulado: `-m mock:default`.

## Licencia

Todos los derechos reservados. Escríbeme si quieres usarlo.
