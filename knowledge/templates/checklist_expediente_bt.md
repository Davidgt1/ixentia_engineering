# Checklist del expediente de baja tensión

La usa el agente de QA. Cada punto es una comprobación; si no se ha hecho, se marca "no comprobado", nunca "superado".

## Alcance

- [ ] Uso, superficie útil y ocupación definidos.
- [ ] Pública concurrencia decidida: bares y restaurantes siempre; comercios y consultorios si la ocupación (1 persona por cada 0,8 m²) supera 50 personas (ITC-BT-28, 1).
- [ ] Se ha decidido proyecto o MTD según ITC-BT-04, 3.1.
- [ ] Previsión de cargas coherente con ITC-BT-10.

## Modelo y cálculo

- [ ] Todos los circuitos cuelgan de un cuadro existente.
- [ ] Todos los circuitos tienen potencia, tensión, fases y longitud.
- [ ] Todos los circuitos tienen sección y protección asignadas.
- [ ] Ib ≤ In ≤ Iz e I2 ≤ 1,45 · Iz (UNE-HD 60364-4-43).
- [ ] Poder de corte ≥ Icc máxima y disparo con Icc mínima.
- [ ] Caída de tensión dentro de ITC-BT-19 2.2.2 (3 % alumbrado, 5 % demás usos; 3 % en viviendas). Si se compensa con la derivación individual, la total no supera la suma de ambos límites.
- [ ] Resultado de cálculo procede de una herramienta registrada; un resultado mock no cuenta.

## Seguridad

- [ ] Diferenciales ≤ 30 mA donde corresponde (ITC-BT-24, 3.5).
- [ ] Puesta a tierra justificada (ITC-BT-18, 9).
- [ ] En pública concurrencia, alumbrado de evacuación con 1 lux en recorridos, 5 lux en equipos contra incendios y cuadros, y una hora de autonomía (ITC-BT-28, 3.1.1).

## Expediente

- [ ] Memoria, cálculos, estudio de seguridad y salud, pliego, presupuesto y planos presentes.
- [ ] Unifilar, mediciones, presupuesto y memoria usan los mismos identificadores.
- [ ] Partidas con unidad, cantidad y precio; ninguna sin medición.
- [ ] Entregables en la misma revisión.
- [ ] Sin incidencias altas abiertas.
