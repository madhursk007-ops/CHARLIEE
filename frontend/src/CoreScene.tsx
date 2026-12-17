import { useEffect, useRef } from "react";
import * as THREE from "three";

export default function CoreScene() {
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = host.current;
    if (!root) return;\n    // The mobile chat-first view does not display the 3D core; skip WebGL setup.\n    if (window.matchMedia("(max-width: 600px)").matches) return;
    let frame = 0;
    let disposed = false;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
    camera.position.set(0, 0, 8.4);
    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.7));
    renderer.setSize(root.clientWidth || 320, root.clientHeight || 320);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.25;
    root.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0x8adfff, 1.7));
    const key = new THREE.PointLight(0x8beaff, 42, 20);
    key.position.set(3, 3, 5);
    scene.add(key);
    const violet = new THREE.PointLight(0x9274ff, 30, 16);
    violet.position.set(-4, -2, -3);
    scene.add(violet);

    const coreGroup = new THREE.Group();
    scene.add(coreGroup);
    const shell = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.05, 5),
      new THREE.MeshPhysicalMaterial({
        color: 0x37bce5, metalness: 0.72, roughness: 0.16,
        transmission: 0.12, thickness: 1.4, clearcoat: 1,
        clearcoatRoughness: 0.08, emissive: 0x073c65, emissiveIntensity: 0.7,
      }),
    );
    coreGroup.add(shell);

    const inner = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.72, 4),
      new THREE.MeshPhysicalMaterial({
        color: 0x9df6ff, metalness: 0.3, roughness: 0.1,
        emissive: 0x26b9ed, emissiveIntensity: 1.3,
        transparent: true, opacity: 0.48, wireframe: true,
      }),
    );
    coreGroup.add(inner);

    const ringMaterial = new THREE.MeshBasicMaterial({ color: 0x8cecff, transparent: true, opacity: 0.72 });
    const rings = [0, 1, 2].map((index) => {
      const ring = new THREE.Mesh(new THREE.TorusGeometry(index === 1 ? 1.75 : 1.48, 0.008, 8, 220), ringMaterial.clone());
      ring.rotation.set(index * 0.82 + 0.45, index * 0.55, index * 0.9);
      coreGroup.add(ring);
      return ring;
    });
    const orbitDots = new THREE.Group();
    for (let i = 0; i < 36; i += 1) {
      const dot = new THREE.Mesh(
        new THREE.SphereGeometry(i % 6 === 0 ? 0.035 : 0.014, 10, 10),
        new THREE.MeshBasicMaterial({ color: i % 3 === 0 ? 0xc8fbff : 0x6cbbff, transparent: true, opacity: 0.9 }),
      );
      const angle = (i / 36) * Math.PI * 2;
      dot.position.set(Math.cos(angle) * (1.95 + (i % 4) * 0.08), Math.sin(angle * 2) * 0.25, Math.sin(angle) * 1.95);
      orbitDots.add(dot);
    }
    coreGroup.add(orbitDots);

    const particleCount = 650;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i += 1) {
      const radius = 2.2 + Math.random() * 1.65;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      positions[i * 3] = radius * Math.sin(phi) * Math.cos(theta);
      positions[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta);
      positions[i * 3 + 2] = radius * Math.cos(phi);
    }
    const particleGeometry = new THREE.BufferGeometry();
    particleGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const particles = new THREE.Points(particleGeometry, new THREE.PointsMaterial({ color: 0x8bdfff, size: 0.018, transparent: true, opacity: 0.68, sizeAttenuation: true }));
    scene.add(particles);

    const resize = () => {
      if (!root || disposed) return;
      const width = Math.max(root.clientWidth, 1);
      const height = Math.max(root.clientHeight, 1);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    const observer = new ResizeObserver(resize);
    observer.observe(root);
    resize();

    const clock = new THREE.Clock();
    const animate = () => {
      if (disposed) return;
      frame = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();
      coreGroup.rotation.y = t * 0.16;
      coreGroup.rotation.x = Math.sin(t * 0.22) * 0.12;
      shell.rotation.y = -t * 0.16;
      inner.rotation.x = t * 0.22;
      inner.rotation.y = -t * 0.3;
      rings[0].rotation.z += 0.0018;
      rings[1].rotation.x += 0.0011;
      rings[2].rotation.y -= 0.0014;
      orbitDots.rotation.y = -t * 0.1;
      particles.rotation.y = t * 0.012;
      const pulse = 1 + Math.sin(t * 1.35) * 0.018;
      coreGroup.scale.setScalar(pulse);
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      disposed = true;
      cancelAnimationFrame(frame);
      observer.disconnect();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.Points) {
          object.geometry.dispose();
          const material = object.material;
          if (Array.isArray(material)) material.forEach((item) => item.dispose());
          else material.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return <div className="core-scene" ref={host} role="img" aria-label="Animated three-dimensional CHARLIEE intelligence core" />;
}
