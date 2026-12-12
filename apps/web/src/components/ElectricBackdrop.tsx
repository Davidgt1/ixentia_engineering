import { useEffect, useRef } from "react";

type Point = { x: number; y: number };
type Trace = { points: Point[]; lengths: number[]; total: number };
type Pulse = { trace: Trace; distance: number; speed: number; color: string; tail: number };
type Flash = { point: Point; life: number; color: string };
type Arc = { from: Point; to: Point; life: number };

const CELL = 34;
const PULSE_COLORS = ["#00A8FF", "#32D5F5", "#32D5F5", "#20D6A0"];
const PHASES = [
  { color: "#00A8FF", offset: 0 },
  { color: "#32D5F5", offset: (2 * Math.PI) / 3 },
  { color: "#20D6A0", offset: (4 * Math.PI) / 3 },
];

function randomGenerator(seed: number) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

function buildTraces(width: number, height: number): Trace[] {
  const random = randomGenerator(2407);
  const columns = Math.ceil(width / CELL);
  const rows = Math.ceil(height / CELL);
  const directions = [
    { x: 1, y: 0 },
    { x: 1, y: 1 },
    { x: 0, y: 1 },
    { x: -1, y: 1 },
    { x: -1, y: 0 },
    { x: -1, y: -1 },
    { x: 0, y: -1 },
    { x: 1, y: -1 },
  ];
  const count = Math.round((columns * rows) / 22);
  const traces: Trace[] = [];
  for (let index = 0; index < count; index += 1) {
    let column = Math.floor(random() * columns);
    let row = Math.floor(random() * rows);
    let heading = Math.floor(random() * 4) * 2;
    const points: Point[] = [{ x: column * CELL, y: row * CELL }];
    const steps = 3 + Math.floor(random() * 7);
    for (let step = 0; step < steps; step += 1) {
      const turn = random();
      if (turn < 0.3) {
        heading = (heading + (random() < 0.5 ? 1 : 7)) % 8;
      }
      const direction = directions[heading] ?? { x: 1, y: 0 };
      const run = 1 + Math.floor(random() * 4);
      column += direction.x * run;
      row += direction.y * run;
      points.push({ x: column * CELL, y: row * CELL });
    }
    const lengths = points.slice(1).map((point, i) => {
      const previous = points[i] ?? point;
      return Math.hypot(point.x - previous.x, point.y - previous.y);
    });
    traces.push({ points, lengths, total: lengths.reduce((sum, value) => sum + value, 0) });
  }
  return traces;
}

function pointAt(trace: Trace, distance: number): Point {
  let remaining = Math.max(0, Math.min(distance, trace.total));
  for (let i = 0; i < trace.lengths.length; i += 1) {
    const length = trace.lengths[i] ?? 0;
    const start = trace.points[i];
    const end = trace.points[i + 1];
    if (!start || !end) {
      break;
    }
    if (remaining <= length) {
      const ratio = length === 0 ? 0 : remaining / length;
      return { x: start.x + (end.x - start.x) * ratio, y: start.y + (end.y - start.y) * ratio };
    }
    remaining -= length;
  }
  return trace.points[trace.points.length - 1] ?? { x: 0, y: 0 };
}

export function ElectricBackdrop() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext("2d");
    if (!canvas || !context) {
      return;
    }
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let width = 0;
    let height = 0;
    let traces: Trace[] = [];
    let pulses: Pulse[] = [];
    let flashes: Flash[] = [];
    let arcs: Arc[] = [];
    let nextArc = 0;
    let frameId = 0;
    let last = performance.now();

    const spawn = (): Pulse | null => {
      const trace = traces[Math.floor(Math.random() * traces.length)];
      if (!trace) {
        return null;
      }
      return {
        trace,
        distance: 0,
        speed: 90 + Math.random() * 160,
        color: PULSE_COLORS[Math.floor(Math.random() * PULSE_COLORS.length)] ?? "#00A8FF",
        tail: 50 + Math.random() * 70,
      };
    };

    const resize = () => {
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.floor(width * ratio);
      canvas.height = Math.floor(height * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      traces = buildTraces(width, height);
      const target = Math.max(10, Math.round(traces.length / 2));
      pulses = Array.from({ length: target }, spawn).filter((item): item is Pulse => item !== null);
      pulses.forEach((pulse) => {
        pulse.distance = Math.random() * pulse.trace.total;
      });
      flashes = [];
      arcs = [];
    };

    const drawTraces = () => {
      context.lineWidth = 1;
      context.strokeStyle = "rgba(40, 100, 150, 0.6)";
      context.beginPath();
      traces.forEach((trace) => {
        trace.points.forEach((point, i) => (i === 0 ? context.moveTo(point.x, point.y) : context.lineTo(point.x, point.y)));
      });
      context.stroke();
      context.fillStyle = "#07111F";
      context.strokeStyle = "rgba(50, 120, 170, 0.6)";
      traces.forEach((trace) => {
        [trace.points[0], trace.points[trace.points.length - 1]].forEach((point) => {
          if (!point) {
            return;
          }
          context.beginPath();
          context.arc(point.x, point.y, 2.6, 0, Math.PI * 2);
          context.fill();
          context.stroke();
        });
      });
    };

    const drawWaves = (time: number) => {
      const baseline = height * 0.82;
      const amplitude = Math.min(46, height * 0.05);
      const wavelength = Math.max(320, width / 3);
      PHASES.forEach((phase) => {
        context.beginPath();
        for (let x = 0; x <= width; x += 6) {
          const angle = (x / wavelength) * Math.PI * 2 - time * 0.0012 + phase.offset;
          const y = baseline + Math.sin(angle) * amplitude;
          if (x === 0) {
            context.moveTo(x, y);
          } else {
            context.lineTo(x, y);
          }
        }
        context.strokeStyle = phase.color;
        context.globalAlpha = 0.38;
        context.lineWidth = 1.8;
        context.stroke();
      });
      context.globalAlpha = 1;
    };

    const drawPulse = (pulse: Pulse) => {
      const head = pointAt(pulse.trace, pulse.distance);
      const segments = 10;
      for (let i = segments; i > 0; i -= 1) {
        const from = pointAt(pulse.trace, pulse.distance - (pulse.tail * i) / segments);
        const to = pointAt(pulse.trace, pulse.distance - (pulse.tail * (i - 1)) / segments);
        context.globalAlpha = (1 - i / segments) * 0.9;
        context.strokeStyle = pulse.color;
        context.lineWidth = 2;
        context.beginPath();
        context.moveTo(from.x, from.y);
        context.lineTo(to.x, to.y);
        context.stroke();
      }
      context.globalAlpha = 1;
      context.shadowColor = pulse.color;
      context.shadowBlur = 12;
      context.fillStyle = "#E6F8FF";
      context.beginPath();
      context.arc(head.x, head.y, 1.8, 0, Math.PI * 2);
      context.fill();
      context.shadowBlur = 0;
    };

    const drawFlash = (flash: Flash) => {
      context.globalAlpha = flash.life;
      context.shadowColor = flash.color;
      context.shadowBlur = 18;
      context.strokeStyle = flash.color;
      context.lineWidth = 1.5;
      context.beginPath();
      context.arc(flash.point.x, flash.point.y, 3 + (1 - flash.life) * 9, 0, Math.PI * 2);
      context.stroke();
      context.shadowBlur = 0;
      context.globalAlpha = 1;
    };

    const spawnArc = () => {
      const pads = traces.flatMap((trace) => [trace.points[0], trace.points[trace.points.length - 1]]).filter(
        (point): point is Point => point !== undefined,
      );
      const from = pads[Math.floor(Math.random() * pads.length)];
      if (!from) {
        return;
      }
      const near = pads.filter((point) => {
        const gap = Math.hypot(point.x - from.x, point.y - from.y);
        return gap > 60 && gap < 220;
      });
      const to = near[Math.floor(Math.random() * near.length)];
      if (to) {
        arcs.push({ from, to, life: 1 });
      }
    };

    const drawArc = (arc: Arc) => {
      const steps = 9;
      const dx = arc.to.x - arc.from.x;
      const dy = arc.to.y - arc.from.y;
      const length = Math.hypot(dx, dy) || 1;
      const normal = { x: -dy / length, y: dx / length };
      context.beginPath();
      context.moveTo(arc.from.x, arc.from.y);
      for (let i = 1; i < steps; i += 1) {
        const ratio = i / steps;
        const jitter = (Math.random() - 0.5) * 26 * Math.sin(ratio * Math.PI);
        context.lineTo(arc.from.x + dx * ratio + normal.x * jitter, arc.from.y + dy * ratio + normal.y * jitter);
      }
      context.lineTo(arc.to.x, arc.to.y);
      context.globalAlpha = Math.min(1, arc.life * 1.4);
      context.shadowColor = "#32D5F5";
      context.shadowBlur = 16;
      context.strokeStyle = "#BFF4FF";
      context.lineWidth = 1.4;
      context.stroke();
      context.shadowBlur = 0;
      context.globalAlpha = 1;
    };

    const render = (time: number) => {
      const delta = Math.min(0.05, (time - last) / 1000);
      last = time;
      context.clearRect(0, 0, width, height);
      drawTraces();
      drawWaves(time);
      pulses.forEach((pulse, index) => {
        pulse.distance += pulse.speed * delta;
        if (pulse.distance - pulse.tail > pulse.trace.total) {
          const end = pulse.trace.points[pulse.trace.points.length - 1];
          if (end) {
            flashes.push({ point: end, life: 1, color: pulse.color });
          }
          const next = spawn();
          if (next) {
            pulses[index] = next;
          }
          return;
        }
        drawPulse(pulse);
      });
      flashes = flashes.filter((flash) => {
        flash.life -= delta * 1.6;
        if (flash.life <= 0) {
          return false;
        }
        drawFlash(flash);
        return true;
      });
      if (!reduceMotion && time > nextArc) {
        spawnArc();
        nextArc = time + 1600 + Math.random() * 2200;
      }
      arcs = arcs.filter((arc) => {
        arc.life -= delta * 3;
        if (arc.life <= 0) {
          return false;
        }
        drawArc(arc);
        return true;
      });
    };

    const loop = (time: number) => {
      render(time);
      frameId = requestAnimationFrame(loop);
    };

    resize();
    if (reduceMotion) {
      render(performance.now());
    } else {
      frameId = requestAnimationFrame(loop);
    }

    const observer = new ResizeObserver(() => {
      resize();
      if (reduceMotion) {
        render(performance.now());
      }
    });
    observer.observe(canvas);

    return () => {
      cancelAnimationFrame(frameId);
      observer.disconnect();
    };
  }, []);

  return <canvas ref={canvasRef} aria-hidden="true" className="pointer-events-none absolute inset-0 h-full w-full" />;
}
