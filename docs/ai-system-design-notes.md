# Notas de diseño de sistemas de IA

Esta referencia resume los conceptos compartidos para diseñar aplicaciones de IA en producción. Elegir un modelo es una decisión dentro de un sistema mayor. El objetivo es equilibrar costo, latencia, calidad, confiabilidad y control.

## Control de costos y capacidad

| Concepto | Qué resuelve | Decisión de diseño |
|---|---|---|
| Model routing | Tareas de complejidad distinta no siempre necesitan el mismo modelo. | Clasificar o usar reglas para dirigir cada solicitud al modelo de menor costo que cumpla la calidad requerida. Medir calidad por ruta y mantener un modelo de mayor capacidad para los casos difíciles. |
| Prompt caching | Instrucciones y prefijos repetidos pueden reprocesarse en cada solicitud. | Mantener el prefijo estable y separar el contenido variable. El beneficio depende del proveedor, del modelo y de sus reglas de caché. Verificar elegibilidad, latencia y costo observados. |
| Semantic caching | Preguntas equivalentes pueden repetir inferencia. | Buscar respuestas cercanas por significado y reutilizar solo si coinciden permisos, tenant, versión de fuentes y política. Usar umbral conservador, caducidad e invalidación. Una similitud alta no garantiza que las respuestas sean intercambiables. |
| Batch processing | Algunos trabajos admiten más latencia para reducir costo o procesar volúmenes altos. | Encolar trabajos, registrar estado, ofrecer reintentos e informar plazo. Confirmar precio y SLA vigentes del proveedor antes de presupuestar descuentos. |
| Token budgets | Un agente puede prolongar la ejecución con pasos o contexto excesivos. | Limitar tokens de entrada y salida, llamadas, herramientas, duración, concurrencia y presupuesto por tarea. Terminar con un estado explícito cuando se alcance el límite. |

## Confiabilidad y supervisión

| Concepto | Diseño recomendado |
|---|---|
| Fallbacks | Detectar indisponibilidad, timeout o límites del proveedor. Reintentar con backoff y límite. Cambiar de proveedor solo si el modelo alternativo es compatible, está autorizado y satisface las políticas de datos. Evitar duplicar operaciones con efectos externos. |
| Durable execution | Guardar estado, resultados de herramientas y checkpoints. Reanudar desde el último paso confirmado, con idempotencia, timeout, límite de reintentos y cola de fallos. |
| Human in the loop | Permitir que el agente prepare una acción con evidencia y parámetros visibles. Solicitar aprobación humana para operaciones riesgosas, comprobar autorización al ejecutar y registrar aprobador, motivo y resultado. |

## Cómo se aplican al proyecto

En Aula, estos patrones encajan en una secuencia como esta:

```text
Solicitud → límites de usuario y costo → selección de modelo → recuperación autorizada
          → workflow durable → evaluación y guardrails → borrador revisable → aprobación
```

- **Consulta de biblioteca:** buscar material permitido para el usuario y aplicar caché solo dentro del mismo ámbito de acceso.
- **Generación de curso o PDF:** ejecutar en segundo plano, guardar el progreso y permitir reanudarlo sin duplicar artefactos.
- **Presupuesto:** registrar tokens, llamadas, tiempo, modelo y costo por proyecto.
- **Acciones externas:** publicar o distribuir contenido únicamente después de una aprobación explícita.
- **Calidad:** evaluar fidelidad a las fuentes, citas, formato y utilidad pedagógica con un conjunto de casos repetible.

## Medición

Antes de adoptar una optimización, establecer una línea base y comparar por tipo de tarea.

| Área | Métricas útiles |
|---|---|
| Costo | Costo por solicitud y proyecto, tokens, llamadas, costo de caché y gasto por modelo. |
| Velocidad | Latencia mediana y percentil 95, tiempo en cola y duración total del workflow. |
| Calidad | Fidelidad a fuentes, exactitud de citas, tasa de abstención correcta y evaluación humana. |
| Confiabilidad | Tasa de éxito, fallos por herramienta, reintentos, recuperaciones, duplicados y uso del fallback. |
| Seguridad | Rechazos por política, accesos denegados, herramientas invocadas y acciones que requirieron aprobación. |

Las mejoras pueden afectar más de un eje. Por ejemplo, una caché reduce costo y latencia, pero una respuesta caducada puede perjudicar la calidad. El routing puede reducir gasto, pero necesita evaluaciones para asegurar que el modelo pequeño resuelva bien la tarea.

## Relación con el diagrama AWS

El [diagrama de arquitectura](ai-system-design-aws.svg) ubica estos patrones en el AI Gateway, el runtime de agentes, la orquestación durable, las aprobaciones, la observabilidad y FinOps. Estas notas describen principios y opciones de diseño. No implican que estén implementados en el MVP de Aula.
