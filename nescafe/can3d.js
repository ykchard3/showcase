import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

export function initCan3D({
  mountEl,
  showcaseEl,
  fallbackImgEl,
  autoRotateBtn,
  flipBackBtn,
  resetViewBtn,
}) {
  if (!mountEl) return;

  try {
    const width = mountEl.clientWidth || 420;
    const height = mountEl.clientHeight || 480;

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    mountEl.appendChild(renderer.domElement);

    const scene = new THREE.Scene();

    // Studio reflection environment for realistic metallic aluminium & droplets
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

    const camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 50);
    const DEFAULT_POS = new THREE.Vector3(0.18, 0.36, 4.35);
    camera.position.copy(DEFAULT_POS);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.065;
    controls.enablePan = false;
    controls.minDistance = 2.7;
    controls.maxDistance = 6.2;
    controls.minPolarAngle = 0.25;
    controls.maxPolarAngle = Math.PI - 0.25;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.35;

    // Warm coffee-shop rim lights + cool ice key light
    const ambient = new THREE.AmbientLight(0xffe8d2, 0.45);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff5ec, 2.2);
    keyLight.position.set(3.2, 4.5, 4.5);
    scene.add(keyLight);

    const warmRim = new THREE.DirectionalLight(0xd6985a, 2.0);
    warmRim.position.set(-4.0, 1.5, -2.5);
    scene.add(warmRim);

    const iceRim = new THREE.DirectionalLight(0xcfe4ff, 1.35);
    iceRim.position.set(3.5, -2.0, -3.0);
    scene.add(iceRim);

    const redAccent = new THREE.PointLight(0xd91e24, 1.2, 6);
    redAccent.position.set(-2.0, 1.6, 2.2);
    scene.add(redAccent);

    // Can assembly
    const canGroup = new THREE.Group();
    scene.add(canGroup);

    const texLoader = new THREE.TextureLoader();
    let texturesLoaded = 0;
    const onTexReady = () => {
      texturesLoaded += 1;
      if (texturesLoaded >= 2) {
        showcaseEl?.classList.add("is-3d-ready");
        if (fallbackImgEl) fallbackImgEl.style.opacity = "0";
      }
    };

    const labelTex = texLoader.load("assets/can-label-360.png", onTexReady);
    labelTex.colorSpace = THREE.SRGBColorSpace;
    labelTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
    labelTex.wrapS = THREE.RepeatWrapping;

    const bumpTex = texLoader.load("assets/can-droplets-bump.png", onTexReady);
    bumpTex.wrapS = THREE.RepeatWrapping;

    // 1. Printed cylindrical body (sleek 220ml proportion)
    const R = 0.56;
    const bodyH = 2.12;
    const bodyGeo = new THREE.CylinderGeometry(R, R, bodyH, 80, 1, true);
    const bodyMat = new THREE.MeshPhysicalMaterial({
      map: labelTex,
      bumpMap: bumpTex,
      bumpScale: 0.014,
      metalness: 0.34,
      roughness: 0.30,
      clearcoat: 0.62,
      clearcoatRoughness: 0.16,
      envMapIntensity: 1.15,
    });
    const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
    // CylinderGeometry places u=0.5 at -Z; rotate PI so front label faces +Z
    bodyMesh.rotation.y = Math.PI;
    canGroup.add(bodyMesh);

    // 2. Brushed aluminium top shoulder, rim, lid & bottom heel via LatheGeometry
    const aluMat = new THREE.MeshStandardMaterial({
      color: 0xd9dfe6,
      metalness: 0.92,
      roughness: 0.21,
      envMapIntensity: 1.3,
    });

    // Profile points ordered bottom-to-top / outer-to-inner for outward normals
    const topProfile = [
      new THREE.Vector2(R, 1.058),
      new THREE.Vector2(0.525, 1.125),
      new THREE.Vector2(0.505, 1.198),
      new THREE.Vector2(0.485, 1.215),
      new THREE.Vector2(0.458, 1.192),
      new THREE.Vector2(0.43, 1.142),
      new THREE.Vector2(0.0, 1.142),
    ];
    const topGeo = new THREE.LatheGeometry(topProfile, 72);
    canGroup.add(new THREE.Mesh(topGeo, aluMat));

    const bottomProfile = [
      new THREE.Vector2(0.0, -1.145),
      new THREE.Vector2(0.39, -1.145),
      new THREE.Vector2(0.445, -1.205),
      new THREE.Vector2(0.485, -1.20),
      new THREE.Vector2(0.525, -1.14),
      new THREE.Vector2(R, -1.058),
    ];
    const bottomGeo = new THREE.LatheGeometry(bottomProfile, 72);
    canGroup.add(new THREE.Mesh(bottomGeo, aluMat));

    // 3. Top lid pull-tab & rivet sitting flush on lid (y = 1.142)
    const tabGroup = new THREE.Group();
    tabGroup.position.set(0, 1.152, 0.04);

    const tabShape = new THREE.Shape();
    tabShape.absarc(0, 0.10, 0.085, 0, Math.PI, false);
    tabShape.lineTo(-0.085, -0.14);
    tabShape.absarc(0, -0.14, 0.085, Math.PI, Math.PI * 2, false);
    tabShape.closePath();

    const tabGeo = new THREE.ExtrudeGeometry(tabShape, {
      depth: 0.018,
      bevelEnabled: true,
      bevelThickness: 0.004,
      bevelSize: 0.004,
      bevelSegments: 2,
    });
    tabGeo.rotateX(Math.PI / 2);
    const tabMesh = new THREE.Mesh(tabGeo, aluMat);
    tabGroup.add(tabMesh);

    const rivetGeo = new THREE.CylinderGeometry(0.028, 0.032, 0.025, 24);
    const rivetMesh = new THREE.Mesh(rivetGeo, aluMat);
    rivetMesh.position.set(0, 0.004, -0.02);
    tabGroup.add(rivetMesh);
    canGroup.add(tabGroup);

    // 4. Subtle orbiting roasted coffee beans in 3D space
    const beanMat = new THREE.MeshStandardMaterial({
      color: 0x3b1e0e,
      roughness: 0.35,
      metalness: 0.08,
    });
    const beanCreaseMat = new THREE.MeshStandardMaterial({
      color: 0x150904,
      roughness: 0.8,
    });

    const beans = [];
    const beanPositions = [
      { r: 1.05, y: 0.72, angle: 0.7, speed: 0.4 },
      { r: 1.12, y: -0.58, angle: 2.6, speed: -0.35 },
      { r: 0.98, y: 0.15, angle: 4.3, speed: 0.3 },
    ];

    beanPositions.forEach((cfg, idx) => {
      const bGroup = new THREE.Group();
      const sphere = new THREE.Mesh(new THREE.SphereGeometry(0.095, 20, 16), beanMat);
      sphere.scale.set(1.35, 0.85, 1.0);
      bGroup.add(sphere);

      const crease = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.025, 0.025), beanCreaseMat);
      crease.position.y = 0.072;
      bGroup.add(crease);

      bGroup.rotation.set(idx * 0.7, idx * 1.1, 0.4);
      scene.add(bGroup);
      beans.push({ mesh: bGroup, ...cfg });
    });

    // Camera animation helper for Reset / Flip Back buttons
    let cameraGoal = null;
    const setCameraGoal = (targetPos) => {
      cameraGoal = targetPos.clone();
      controls.autoRotate = false;
      autoRotateBtn?.classList.remove("is-active");
    };

    autoRotateBtn?.addEventListener("click", () => {
      controls.autoRotate = !controls.autoRotate;
      autoRotateBtn.classList.toggle("is-active", controls.autoRotate);
      cameraGoal = null;
    });

    flipBackBtn?.addEventListener("click", () => {
      const isFront = camera.position.z >= 0;
      setCameraGoal(new THREE.Vector3(0.0, 0.25, isFront ? -4.35 : 4.35));
      flipBackBtn.textContent = isFront ? "🔄 Depan" : "🔄 Belakang";
    });

    resetViewBtn?.addEventListener("click", () => {
      setCameraGoal(DEFAULT_POS);
      if (flipBackBtn) flipBackBtn.textContent = "🔄 Belakang";
    });

    controls.addEventListener("start", () => {
      cameraGoal = null;
      if (controls.autoRotate) {
        controls.autoRotate = false;
        autoRotateBtn?.classList.remove("is-active");
      }
    });

    // Responsive resize
    const resize = () => {
      const w = mountEl.clientWidth;
      const h = mountEl.clientHeight;
      if (!w || !h) return;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener("resize", resize);
    if (window.ResizeObserver) {
      new ResizeObserver(resize).observe(mountEl);
    }

    // Animation loop
    const clock = new THREE.Clock();
    const animate = () => {
      requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      // Gentle levitation of the 3D can
      canGroup.position.y = Math.sin(t * 1.6) * 0.045;
      canGroup.rotation.z = Math.sin(t * 0.9) * 0.025;

      // Orbit floating coffee beans
      beans.forEach((b, i) => {
        const a = b.angle + t * b.speed;
        b.mesh.position.set(
          Math.cos(a) * b.r,
          b.y + Math.sin(t * 1.8 + i) * 0.08,
          Math.sin(a) * b.r
        );
        b.mesh.rotation.x += 0.008;
        b.mesh.rotation.y += 0.011;
      });

      if (cameraGoal) {
        camera.position.lerp(cameraGoal, 0.085);
        if (camera.position.distanceTo(cameraGoal) < 0.03) {
          camera.position.copy(cameraGoal);
          cameraGoal = null;
        }
      }

      controls.update();
      renderer.render(scene, camera);
    };
    animate();
  } catch (err) {
    // Keep crisp 2D cutout fallback visible if WebGL is unavailable
    console.warn("3D viewer fallback active:", err);
  }
}
