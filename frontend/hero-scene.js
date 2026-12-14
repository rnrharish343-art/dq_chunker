import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

const canvas = document.querySelector("#hero-canvas");
const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");

if (canvas) {
  try {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 40);
    camera.position.z = 5.4;

    const renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: "low-power",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setClearColor(0x000000, 0);

    const orbitGroup = new THREE.Group();
    scene.add(orbitGroup);

    scene.add(new THREE.AmbientLight(0xb9f6e1, 1.7));
    const keyLight = new THREE.PointLight(0x8be4c6, 14, 12);
    keyLight.position.set(-2.2, 2.5, 3.2);
    scene.add(keyLight);

    const coreMaterial = new THREE.MeshStandardMaterial({
      color: 0x66c9a8,
      metalness: 0.62,
      roughness: 0.22,
      emissive: 0x174d45,
      emissiveIntensity: 0.5,
    });
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.68, 1), coreMaterial);
    orbitGroup.add(core);

    const wire = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.88, 1),
      new THREE.MeshBasicMaterial({
        color: 0xaaf8dc,
        wireframe: true,
        transparent: true,
        opacity: 0.34,
      }),
    );
    orbitGroup.add(wire);

    const ringMaterial = new THREE.MeshBasicMaterial({
      color: 0x8bdac5,
      transparent: true,
      opacity: 0.32,
    });
    const ringA = new THREE.Mesh(new THREE.TorusGeometry(1.42, 0.006, 6, 100), ringMaterial);
    ringA.rotation.x = 0.85;
    ringA.rotation.y = 0.36;
    orbitGroup.add(ringA);

    const ringB = new THREE.Mesh(
      new THREE.TorusGeometry(1.16, 0.005, 6, 100),
      new THREE.MeshBasicMaterial({ color: 0x9c8bff, transparent: true, opacity: 0.42 }),
    );
    ringB.rotation.x = 1.2;
    ringB.rotation.y = -0.7;
    orbitGroup.add(ringB);

    const nodeGeometry = new THREE.SphereGeometry(0.045, 10, 8);
    const nodeMaterial = new THREE.MeshBasicMaterial({ color: 0xb5ffe6 });
    for (let index = 0; index < 5; index += 1) {
      const angle = (index / 5) * Math.PI * 2;
      const node = new THREE.Mesh(nodeGeometry, nodeMaterial);
      node.position.set(Math.cos(angle) * 1.42, Math.sin(angle) * 0.68, Math.sin(angle) * 0.4);
      orbitGroup.add(node);
    }

    const resizeScene = () => {
      const bounds = canvas.getBoundingClientRect();
      if (!bounds.width || !bounds.height) return;
      camera.aspect = bounds.width / bounds.height;
      camera.updateProjectionMatrix();
      renderer.setSize(bounds.width, bounds.height, false);
      renderer.render(scene, camera);
    };

    const renderFrame = () => renderer.render(scene, camera);
    const resizeObserver = new ResizeObserver(resizeScene);
    resizeObserver.observe(canvas);
    resizeScene();

    const gsap = window.gsap;
    if (gsap && !motionPreference.matches) {
      const rotation = gsap.to(orbitGroup.rotation, {
        y: Math.PI * 2,
        x: 0.18,
        duration: 32,
        repeat: -1,
        ease: "none",
        paused: true,
        onUpdate: renderFrame,
      });
      const visibilityObserver = new IntersectionObserver(([entry]) => {
        if (entry.isIntersecting) rotation.play();
        else rotation.pause();
        renderFrame();
      });
      visibilityObserver.observe(canvas);

      motionPreference.addEventListener("change", (event) => {
        if (event.matches) rotation.pause();
        else if (canvas.getBoundingClientRect().width) rotation.play();
        renderFrame();
      });
    }
  } catch (error) {
    console.warn("The 3D hero visual could not be initialized.", error);
  }
}
