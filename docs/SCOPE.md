# Neiva Economic Lab — Alcance Fase 1

## 1. Pregunta central
¿Qué factores estructurales explican las brechas de desempleo, informalidad e ingresos laborales en Neiva frente a ciudades intermedias comparables, y cómo se vinculan con la baja productividad de sus micronegocios?

## 2. Módulos de Fase 1
1. **Mercado Laboral y Simulador Crítico ("Oráculo Laboral") — Fuente: GEIH (DANE)**
   - Replicación exacta de tasas oficiales (desempleo, informalidad, ocupación e ingresos) para Neiva.
   - Modelo econométrico (regresiones logísticas y cuantiles) para estimar probabilidades condicionales e intervalos de confianza según perfil demográfico (sin hoja de vida ni recolección de datos personales).
2. **Tejido Empresarial y Productividad — Fuente: EMICRON (DANE)**
   - Análisis de digitalización, informalidad multidimensional (IMIE) y productividad por persona ocupada en Neiva frente a ciudades pares.

## 3. Ciudades de comparación (Dominio 24 ciudades DANE)
- **Neiva** (ciudad foco)
- **Ibagué** (vecina directa, perfil urbano y de servicios similar)
- **Armenia** (escala poblacional similar, dinámicas de desempleo comparables)
- **Popayán** (capital intermedia del sur, peso alto del sector público y servicios)
- **Villavicencio** (capital intermedia de enlace regional)
- **Valledupar** (escala similar, alta informalidad estructural)

## 4. Reglas de rigor (No negociables)
- Todo indicador debe usar los factores de expansión y el diseño muestral oficial del DANE.
- Evaluar el coeficiente de variación (CVE) antes de publicar cualquier cruce desagregado.
- Cero afirmaciones de causalidad sobre cortes transversales.
- Bitácora transparente de uso de IA y verificación manual de fuentes (`docs/ai_log.md`).

## 5. Fuera de alcance en Fase 1
- Encuestas propias en campo (evaluar únicamente tras publicar y validar la Fase 1).
- Carga de hojas de vida con datos personales identificables (Ley 1581 de 2012).
- Infraestructura cloud paga o backend pesado (el MVP del observatorio será estático con agregados precalculados).