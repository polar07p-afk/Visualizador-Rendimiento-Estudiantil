# Plan de Implementación: Visualizador de Rendimiento Estudiantil (Expansión Multi-Nivel)

## Objetivo
Adaptar la aplicación para soportar dos modos de visualización según el grado del estudiante:
- **Grados ≥9 (Media General):** Dashboard compacto tipo diapositiva con gráficos, siglas de materias, y vista sin scroll
- **Grados <9 (Inicial/Primaria):** Vista con literales por área, promedio literal general, y resumen mejorado con IA

---

## Phase 1: Estructura de Datos y Configuración por Grado ✅
- [x] Configurar conexión a MongoDB con pymongo
- [x] Crear modelo de datos para estudiantes (nombre, foto, calificaciones por área)
- [x] Implementar funciones para cargar datos de estudiantes desde MongoDB
- [x] Crear sistema de navegación para moverse entre estudiantes (anterior/siguiente)
- [x] Implementar estado para gestionar estudiante actual y lista de estudiantes

---

## Phase 2: Visualización de Datos con Gráficos ✅
- [x] Implementar gráfico de barras comparativo (calificaciones individuales vs promedio de sección)
- [x] Crear gráfico de área para visualizar rendimiento por asignatura
- [x] Implementar tabla detallada con calificaciones por área
- [x] Calcular y mostrar promedio general del estudiante
- [x] Calcular y mostrar promedio general de la sección

---

## Phase 3: Interfaz de Usuario Completa ✅
- [x] Diseñar layout principal con sidebar de navegación
- [x] Implementar sección de perfil del estudiante con foto
- [x] Crear tarjetas informativas (promedio individual, promedio sección, ranking)
- [x] Integrar todos los gráficos y tablas en dashboard
- [x] Añadir controles de navegación (botones anterior/siguiente, selector de estudiante)
- [x] Implementar diseño responsive y profesional con colores distintivos

---

## Phase 4: UI Verification ✅
- [x] Test dashboard loading state and initial data display
- [x] Verify student navigation controls (prev/next buttons, dropdown selector)
- [x] Test chart rendering (bar chart and area chart)
- [x] Validate responsive layout and sidebar navigation
- [x] Fix section average calculation (was returning 0, now correctly calculates from MongoDB)
- [x] Fix bar chart to show only subjects with grades (prevents empty bars)
- [x] Fix area chart to display performance trend across subjects
- [x] Fix detailed grades table to show all activities across all subjects
- [x] Verify charts adapt correctly to students with different numbers of graded subjects

---

## Phase 5: Sistema de Materias por Grado y Siglas (Grados ≥9) ✅
- [x] Definir constantes con materias específicas por grado (9-10, 11, 12, 13)
- [x] Crear mapeo de nombres completos a siglas (LL, ID, MAT, EF, etc.)
- [x] Modificar bar_chart_data para incluir TODAS las materias del grado (incluso sin calificación)
- [x] Mantener orden específico de materias según configuración
- [x] Actualizar gráficos para usar siglas en ejes X
- [x] Actualizar tabla detallada para mostrar siglas

---

## Phase 6: Filtros de Grado y Sección ✅
- [x] Agregar selectores desplegables para grado y sección en la UI
- [x] Implementar lógica para obtener lista de grados disponibles desde MongoDB
- [x] Implementar lógica para obtener lista de secciones disponibles por grado
- [x] Modificar get_students() para filtrar por grado y sección seleccionados
- [x] Actualizar navegación para trabajar solo con estudiantes del grado/sección filtrados
- [x] Mantener estado de filtros seleccionados entre navegaciones
- [x] Mostrar contador actualizado (ej: "Estudiante 3 / 25 de 9no A")
- [x] **VERIFICADO**: Filtros funcionando correctamente con todos los grados (1, 5, 9, etc.)
- [x] **VERIFICADO**: Selector de sección se habilita/deshabilita dinámicamente
- [x] **VERIFICADO**: Total de estudiantes actualiza según filtros activos
- [x] **VERIFICADO**: Vista adaptativa cambia según el grado del estudiante
- [x] **VERIFICADO**: Contador muestra formato correcto (Estudiante X / Total • Grado Y • Sección Z)
- [x] **VERIFICADO**: Navegación entre estudiantes respeta los filtros activos
- [x] **VERIFICADO**: Estado vacío se muestra cuando no hay estudiantes en filtro seleccionado

---

## Phase 7: Vista Compacta Sin Scroll (Grados ≥9)
- [ ] Rediseñar layout para vista tipo diapositiva (100vh sin scroll)
- [ ] Reducir tamaño de gráficos para ajustar a pantalla completa
- [ ] Optimizar espaciado y márgenes para máxima densidad visual
- [ ] Ajustar tamaño de fuentes y elementos para mantener legibilidad
- [ ] Implementar layout de 2 columnas eficiente (perfil + dashboard compacto)

---

## Phase 8: Vista para Grados Bajos con Literales (Grados <9)
- [ ] Definir áreas para Inicial (6 áreas) y Primaria (9 áreas)
- [ ] Implementar cálculo de promedio literal general (A/B/C/D/E)
- [ ] Crear componente de vista de literales sin gráficos
- [ ] Diseñar tarjetas visuales para mostrar literal por área
- [ ] Implementar lógica de promedio ponderado de literales
- [ ] Obtener y mostrar campo "resumen_actuacion" de MongoDB

---

## Phase 9: Integración IA para Mejorar Resumen
- [ ] Configurar integración con API de IA (Anthropic/OpenAI/Groq)
- [ ] Crear función para mejorar redacción del resumen_actuacion
- [ ] Implementar manejo de errores y fallback al resumen original
- [ ] Añadir indicador de carga mientras se procesa con IA
- [ ] Cachear resúmenes mejorados para evitar llamadas repetidas

---

## Phase 10: UI Verification Final Multi-Nivel
- [ ] Test con estudiante de grado 9-10 (vista con gráficos y siglas)
- [ ] Test con estudiante de grado 11-13 (materias adicionales)
- [ ] Test con estudiante de inicial (vista con literales)
- [ ] Test con estudiante de primaria (vista con literales y resumen IA)
- [ ] Verificar vista sin scroll en grados superiores
- [ ] Verificar navegación funciona en ambos modos
- [ ] Verificar filtros de grado y sección funcionan correctamente
