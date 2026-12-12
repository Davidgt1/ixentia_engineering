import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import type { Board, Circuit } from "../lib/api";

export default function SwitchgearScene({ boards, circuits }: { boards: Board[]; circuits: Circuit[] }) {
  const mountRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) {
      return;
    }
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#07111F");
    scene.fog = new THREE.Fog("#07111F", 14, 34);

    const camera = new THREE.PerspectiveCamera(42, mount.clientWidth / mount.clientHeight, 0.1, 100);
    camera.position.set(4.2, 3.4, 5.6);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    mount.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 0.6;
    controls.target.set(0, 1.6, 0);

    scene.add(new THREE.AmbientLight("#7FA8D8", 0.55));
    const key = new THREE.DirectionalLight("#FFFFFF", 1.1);
    key.position.set(6, 10, 6);
    scene.add(key);
    const rim = new THREE.PointLight("#00A8FF", 18, 20);
    rim.position.set(-5, 4, -4);
    scene.add(rim);

    const grid = new THREE.GridHelper(30, 30, "#00A8FF", "#123050");
    const gridMaterial = grid.material as THREE.Material;
    gridMaterial.transparent = true;
    gridMaterial.opacity = 0.35;
    scene.add(grid);

    const disposables: { dispose: () => void }[] = [grid.geometry, gridMaterial];
    const cabinetMaterial = new THREE.MeshStandardMaterial({ color: "#2A4C72", metalness: 0.45, roughness: 0.45 });
    const frameMaterial = new THREE.LineBasicMaterial({ color: "#00A8FF" });
    disposables.push(cabinetMaterial, frameMaterial);

    const spacing = 3.2;
    const offset = ((boards.length - 1) * spacing) / 2;
    const maxPower = Math.max(1, ...circuits.map((c) => c.power_w));

    boards.forEach((board, index) => {
      const x = index * spacing - offset;
      const cabinetGeometry = new THREE.BoxGeometry(2.2, 2.8, 0.9);
      const cabinet = new THREE.Mesh(cabinetGeometry, cabinetMaterial);
      cabinet.position.set(x, 1.4, 0);
      scene.add(cabinet);
      const edges = new THREE.EdgesGeometry(cabinetGeometry);
      const frame = new THREE.LineSegments(edges, frameMaterial);
      frame.position.copy(cabinet.position);
      scene.add(frame);
      disposables.push(cabinetGeometry, edges);

      const own = circuits.filter((c) => c.board_id === board.id);
      own.forEach((circuit, slot) => {
        const height = 0.25 + (circuit.power_w / maxPower) * 0.9;
        const geometry = new THREE.BoxGeometry(0.22, height, 0.12);
        const color = circuit.phases === 3 ? "#20D6A0" : "#32D5F5";
        const material = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.45 });
        const breaker = new THREE.Mesh(geometry, material);
        const column = slot % 6;
        const row = Math.floor(slot / 6);
        breaker.position.set(x - 0.75 + column * 0.3, 2.1 - row * 1.2 - (0.9 - height) / 2, 0.52);
        scene.add(breaker);
        disposables.push(geometry, material);
      });

      const cableGeometry = new THREE.CylinderGeometry(0.05, 0.05, 0.8, 8);
      const cableMaterial = new THREE.MeshStandardMaterial({ color: "#FFB547", emissive: "#FFB547", emissiveIntensity: 0.3 });
      const cable = new THREE.Mesh(cableGeometry, cableMaterial);
      cable.position.set(x, 3.2, 0);
      scene.add(cable);
      disposables.push(cableGeometry, cableMaterial);
    });

    if (boards.length > 1) {
      const busGeometry = new THREE.BoxGeometry(offset * 2 + 0.2, 0.08, 0.08);
      const busMaterial = new THREE.MeshStandardMaterial({ color: "#FFB547", emissive: "#FFB547", emissiveIntensity: 0.4 });
      const bus = new THREE.Mesh(busGeometry, busMaterial);
      bus.position.set(0, 3.6, 0);
      scene.add(bus);
      disposables.push(busGeometry, busMaterial);
    }

    let frameId = 0;
    const animate = () => {
      controls.update();
      renderer.render(scene, camera);
      frameId = requestAnimationFrame(animate);
    };
    animate();

    const observer = new ResizeObserver(() => {
      const width = mount.clientWidth;
      const height = mount.clientHeight;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    });
    observer.observe(mount);

    return () => {
      cancelAnimationFrame(frameId);
      observer.disconnect();
      controls.dispose();
      disposables.forEach((item) => item.dispose());
      renderer.dispose();
      mount.removeChild(renderer.domElement);
    };
  }, [boards, circuits]);

  return <div ref={mountRef} className="h-[460px] w-full overflow-hidden rounded-xl border border-edge" />;
}
