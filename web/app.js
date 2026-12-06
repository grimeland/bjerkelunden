// Nettvisning av hyttemodellen. Modellen lages av blender/bygg.py --web.
// Koordinater: Blender (x, y, z) blir (x, z, -y) her. Høyde 0 er gulvet i stua.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const BREDDEGRAD = 59.19, LENGDEGRAD = 10.83;
const tall = (x, d = 1) => x.toFixed(d).replace(".", ",");

// ---------- scene ----------
const lerret = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ canvas: lerret, antialias: true, stencil: true });   // stencil trengs for lokk på snittflatene
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NoToneMapping;        // flate, lyse farger som i en illustrasjon

const scene = new THREE.Scene();
// Bakgrunn: himmel som følger horisonten i modellen. Under horisonten er det papir,
// ved horisonten et svakt oransje skjær, og over den lys blå himmel.
scene.background = new THREE.Color(0xf7f4ea);
const himmel = new THREE.Mesh(
  new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)),
  new THREE.ShaderMaterial({
    depthTest: false, depthWrite: false,
    uniforms: { frem: { value: new THREE.Vector3() }, opp: { value: new THREE.Vector3() },
                hoyre: { value: new THREE.Vector3() }, vid: { value: new THREE.Vector2(1, 1) } },
    vertexShader: `varying vec2 vS; void main() { vS = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }`,
    fragmentShader: `
      uniform vec3 frem, opp, hoyre; uniform vec2 vid; varying vec2 vS;
      void main() {
        float h = normalize(frem + hoyre * vS.x * vid.x + opp * vS.y * vid.y).y;   // høyde over horisonten
        vec3 papir = vec3(0.969, 0.957, 0.918), glod = vec3(0.976, 0.812, 0.640);
        vec3 lys = vec3(0.820, 0.895, 0.955), blaa = vec3(0.560, 0.745, 0.915);
        vec3 f = mix(papir, glod, smoothstep(-0.16, 0.015, h));
        f = mix(f, lys, smoothstep(0.015, 0.20, h));
        f = mix(f, blaa, smoothstep(0.18, 0.80, h));
        gl_FragColor = vec4(f, 1.0);
        #include <colorspace_fragment>
      }`,
  }));
himmel.frustumCulled = false;
himmel.renderOrder = -1000;
scene.add(himmel);
function oppdaterHimmel(k) {
  const u = himmel.material.uniforms, e = k.matrixWorld.elements;
  u.hoyre.value.set(e[0], e[1], e[2]);
  u.opp.value.set(e[4], e[5], e[6]);
  u.frem.value.set(-e[8], -e[9], -e[10]);
  // Aksonometrien har ingen synsvinkel, så himmelen får en tenkt vidvinkel der.
  const t = k.isPerspectiveCamera ? Math.tan(THREE.MathUtils.degToRad(k.fov / 2)) : 0.9;
  const bh = renderer.domElement.width / renderer.domElement.height;
  u.vid.value.set(t * bh, t);
}
// Varmt sollys og kjølig himmellys gir lune flater og blålige skygger.
scene.add(new THREE.HemisphereLight(0xcfe4ff, 0xf1e2c2, 1.9));     // klar sommerhimmel
const sol = new THREE.DirectionalLight(0xffedc9, 2.6);
sol.shadow.radius = 5;
sol.castShadow = true;
sol.shadow.mapSize.set(2048, 2048);
Object.assign(sol.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 140 });
sol.shadow.bias = -0.0004;
sol.shadow.normalBias = 0.04;
scene.add(sol, sol.target);

const persp = new THREE.PerspectiveCamera(32, 1, 0.5, 400);
const orto = new THREE.OrthographicCamera(-8, 8, 4.5, -4.5, 0.1, 200);
const akso = new THREE.OrthographicCamera(-20, 20, 11, -11, 0.1, 400);   // aksonometri, uten perspektiv
let hoved = akso;         // utsynet man snur på: akso eller persp
let kamera = akso;        // det som tegnes nå: hoved, eller orto når man ser rett på et snitt
const styring = new OrbitControls(akso, lerret);
styring.enableDamping = true;
styring.maxPolarAngle = Math.PI * 0.495;
styring.minDistance = 4;
styring.maxDistance = 120;

let midt = new THREE.Vector3(2.55, 0.3, -3.61);
const UTSYN = {
  akso: { sted: [-38, 34, 40], mot: [2.5, -3.0, -3.6], akso: 22.5 },
  oversikt: { sted: [-24, 17, 19], mot: [1.5, 0.3, -2.9] },
  glassvegg: { sted: [-14, 1.4, 5.5], mot: [0, 0.8, -3.2] },
  bak: { sted: [16, 1.2, 6.5], mot: [5.1, 0.6, -3.6] },
  plan: { sted: [1.55, 46, -2.85], mot: [1.55, 0, -2.86] },
};
function settUtsyn(navn) {
  slaaAvRettPaa();
  const u = UTSYN[navn];
  hoved = kamera = u.akso ? akso : persp;
  styring.object = hoved;
  styring.target.set(...u.mot);
  if (u.akso) {
    akso.position.set(...u.sted);
    akso.userData.halv = u.akso;
    akso.zoom = 1;
    tilpass();
  } else {
    // På smale skjermer trekkes kameraet bakover, så hele hytta får plass.
    const sideforhold = window.innerWidth / window.innerHeight;
    const avstand = sideforhold < 1 ? Math.min(2.6, 1.15 / sideforhold) : 1;
    persp.position.set(...u.sted).sub(styring.target).multiplyScalar(avstand).add(styring.target);
    if (sideforhold < 1) styring.target.y -= 3 * avstand;
  }
  styring.update();
}

// ---------- modell ----------
const grupper = {};
const laster = new GLTFLoader();
const FASTE = ["terreng", "hytte", "inne", "vegetasjon", "eiendom", "dagens"];
let varianter = [];

// Litt uro i fargene, så flatene ikke blir helt jevne. Regnes ut i skyggeleggeren fra posisjonen,
// så det trengs ingen bildefiler.
const STOY = {
  // Bakke: myke flekker i tre størrelser, pluss fint korn.
  bakke: `float n = stoy(vVerden.xz * 0.9) * 0.5 + stoy(vVerden.xz * 4.0) * 0.3 + stoy(vVerden.xz * 17.0) * 0.2;
    diffuseColor.rgb *= 0.88 + 0.24 * n;
    diffuseColor.rgb += (hsh(floor(vVerden.xz * 45.0)) - 0.5) * 0.045;`,
  // Bar: lysere og gulere dusker innimellom, og fint korn som antyder nåler.
  bar: `float n = stoy(vVerden.xz * 1.6 + vVerden.y * 0.7) * 0.6 + stoy(vVerden.xy * 7.0 + vVerden.z * 5.0) * 0.4;
    diffuseColor.rgb = mix(diffuseColor.rgb * 0.78, diffuseColor.rgb * 1.30 + vec3(0.035, 0.045, 0.0), n);
    diffuseColor.rgb *= 0.90 + 0.20 * hsh(floor(vVerden.xy * 38.0) + floor(vVerden.z * 38.0));`,
  // Terrassebord: svake fuger for hver 12,5 cm langs glassveggen, litt ulik tone fra bord til bord,
  // og fine årer på langs. Bare på flater som vender opp.
  dekke: `if (vVerdenN.y > 0.6) {
      float b = vVerden.x / 0.125;
      float nr = floor(b), fuge = abs(fract(b) - 0.5) * 2.0;
      diffuseColor.rgb *= 0.955 + 0.09 * hsh(vec2(nr, floor(vVerden.z / 3.6 + hsh(vec2(nr, 7.0)))));
      diffuseColor.rgb *= 0.965 + 0.07 * stoy(vec2(vVerden.x * 60.0, vVerden.z * 2.5));
      diffuseColor.rgb *= 1.0 - 0.16 * smoothstep(0.90, 0.97, fuge);
    }`,
  // Bark: loddrette striper.
  bark: `float n = stoy(vec2((vVerden.x + vVerden.z) * 26.0, vVerden.y * 2.2));
    diffuseColor.rgb *= 0.84 + 0.30 * n;`,
};
function leggStoy(m, type) {
  m.onBeforeCompile = (sk) => {
    sk.vertexShader = sk.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vVerden;\nvarying vec3 vVerdenN;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvVerden = (modelMatrix * vec4(position, 1.0)).xyz;\nvVerdenN = normalize(mat3(modelMatrix) * normal);");
    sk.fragmentShader = sk.fragmentShader
      .replace("#include <common>", `#include <common>
        varying vec3 vVerden;
        varying vec3 vVerdenN;
        float hsh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float stoy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }`)
      .replace("#include <color_fragment>", "#include <color_fragment>\n" + STOY[type]);
  };
  m.customProgramCacheKey = () => "stoy-" + type;
}

// ---------- lokk på snittflater ----------
// Uten lokk ser man rett inn i hule vegger når snittet er på. Hver lukkede kropp får to usynlige
// kopier som teller for- og baksider i stensilbufferet; der tellingen ikke går opp, ligger snittet,
// og der tegnes et mørkt lokk (samme prinsipp som three.js' clipping_stencil-eksempel).
const LOKK_GRUPPER = /^(hytte|inne|dagens|terreng|var_)/;
const lokkMat = new THREE.MeshBasicMaterial({
  color: 0x4a4744, stencilWrite: true, stencilRef: 0, stencilFunc: THREE.NotEqualStencilFunc,
  stencilFail: THREE.ReplaceStencilOp, stencilZFail: THREE.ReplaceStencilOp, stencilZPass: THREE.ReplaceStencilOp,
});
const lokk = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), lokkMat);
lokk.renderOrder = 1.1;
lokk.visible = false;
scene.add(lokk);
function stensilKopi(mesh, side, op) {
  const m = new THREE.MeshBasicMaterial({
    side, depthWrite: false, depthTest: false, colorWrite: false, stencilWrite: true,
    stencilFunc: THREE.AlwaysStencilFunc, stencilFail: op, stencilZFail: op, stencilZPass: op,
  });
  const k = new THREE.Mesh(mesh.geometry, m);
  k.renderOrder = 1;
  k.matrixAutoUpdate = false;
  k.matrix.copy(mesh.matrix);
  k.userData.stensil = true;
  return k;
}
function leggStensil(navn, rot) {
  if (!LOKK_GRUPPER.test(navn)) return;
  const nye = [];
  rot.traverse((o) => {
    if (!o.isMesh || o.userData.stensil) return;
    if ([].concat(o.material).some((m) => m.transparent)) return;   // glass får ikke lokk
    nye.push([o, stensilKopi(o, THREE.BackSide, THREE.IncrementWrapStencilOp)]);
    nye.push([o, stensilKopi(o, THREE.FrontSide, THREE.DecrementWrapStencilOp)]);
  });
  for (const [o, k] of nye) o.parent.add(k);
}
function oppdaterLokk() {
  const paa = snitt.retning !== "av";
  lokk.visible = paa;
  if (!paa) return;
  const n = plan.normal.clone();
  plan.coplanarPoint(lokk.position);
  lokk.position.addScaledVector(n, 0.003);          // en hårsbredde inn på den siden som beholdes
  lokk.lookAt(lokk.position.clone().add(n));
}

function klargjor(navn, rot) {
  leggStensil(navn, rot);
  rot.traverse((o) => {
    if (!o.isMesh || o.userData.stensil) return;
    o.castShadow = navn !== "terreng";
    o.receiveShadow = true;
    for (const m of [].concat(o.material)) {
      m.side = THREE.DoubleSide;
      if (/glass/i.test(m.name)) { m.metalness = 0.1; m.roughness = 0.1; m.transparent = true; m.opacity = 0.3; m.depthWrite = false; }
      if (/sokkel/i.test(m.name)) { m.vertexColors = false; m.color.set(0xc9c5b8); }
      if (/^bakke/i.test(m.name)) leggStoy(m, "bakke");
      if (/^bar_/i.test(m.name)) leggStoy(m, "bar");
      if (/^stamme_farger|^bark/i.test(m.name)) leggStoy(m, "bark");
      if (/^terrasse/i.test(m.name)) leggStoy(m, "dekke");      // ren betonggrå sokkel
    }
  });
}

async function lastModell() {
  const meta = await (await fetch("modell/modell.json")).json();
  varianter = meta.varianter.map((v) => v.variant);
  await Promise.all(FASTE.concat(varianter).map(async (navn) => {
    const gltf = await laster.loadAsync(`modell/${navn}.glb`);
    klargjor(navn, gltf.scene);
    grupper[navn] = gltf.scene;
    scene.add(gltf.scene);
  }));
  // Akari-lampa lyser inne i hytta. Blender har Z opp, glTF har Y opp.
  if (meta.lampe) {
    const [x, y, z] = meta.lampe;
    const lys = new THREE.PointLight(0xffe9c4, 3.5, 7, 2);
    lys.position.set(x, z, -y);
    lys.castShadow = false;
    grupper.inne.add(lys);
    grupper.inne.traverse((o) => {
      if (o.isMesh) for (const m of [].concat(o.material)) if (/papir_lampe/i.test(m.name)) { m.emissive = new THREE.Color(0xfff1d6); m.emissiveIntensity = 0.45; }
    });
  }
  return meta;
}

// ---------- høydekurver ----------
// Koter hver 25 cm, tegnet fra terrengmodellen. Hver hele meter er litt kraftigere.
function byggKoter() {
  let flate = null;
  grupper.terreng.traverse((o) => { if (o.isMesh && (!flate || o.geometry.attributes.position.count > flate.geometry.attributes.position.count)) flate = o; });
  const g = flate.geometry, pos = g.attributes.position, idx = g.index;
  const tynn = [], tykk = [];
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), n = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  const hent = (v, i) => v.fromBufferAttribute(pos, i).applyMatrix4(flate.matrixWorld);
  const antall = idx ? idx.count : pos.count;
  flate.updateMatrixWorld();
  for (let i = 0; i < antall; i += 3) {
    hent(A, idx ? idx.getX(i) : i); hent(B, idx ? idx.getX(i + 1) : i + 1); hent(C, idx ? idx.getX(i + 2) : i + 2);
    n.crossVectors(e1.subVectors(B, A), e2.subVectors(C, A)).normalize();
    if (Math.abs(n.y) < 0.5) continue;                       // hopper over de loddrette sidene
    const lav = Math.min(A.y, B.y, C.y), hoy = Math.max(A.y, B.y, C.y);
    if (hoy - lav < 1e-6) continue;                          // og den flate bunnen
    for (let k = Math.ceil(lav / 0.25); k * 0.25 <= hoy; k++) {
      const h = k * 0.25, p = [];
      for (const [P, Q] of [[A, B], [B, C], [C, A]]) {
        if ((P.y - h) * (Q.y - h) < 0) { const t = (h - P.y) / (Q.y - P.y); p.push(P.x + (Q.x - P.x) * t, h + 0.015, P.z + (Q.z - P.z) * t); }
      }
      if (p.length === 6) (k % 4 === 0 ? tykk : tynn).push(...p);
    }
  }
  const linjer = (punkter, tetthet) => {
    const lg = new THREE.BufferGeometry();
    lg.setAttribute("position", new THREE.Float32BufferAttribute(punkter, 3));
    return new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x5b5a50, transparent: true, opacity: tetthet }));
  };
  grupper.koter = new THREE.Group();
  grupper.koter.add(linjer(tynn, 0.16), linjer(tykk, 0.38));
  scene.add(grupper.koter);
}

// ---------- målestokk ----------
const straale = new THREE.Raycaster();
function byggMaalestokk() {
  // 5 m, delt i meter, lagt på berget foran hytta.
  const g = new THREE.Group();
  for (let i = 0; i < 5; i++) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(1, 0.05, 0.16), new THREE.MeshBasicMaterial({ color: i % 2 ? 0xffffff : 0x1b1b1b }));
    b.position.set(-12.5 + i + 0.5, 0, 6.5); g.add(b);
  }
  const c = document.createElement("canvas"); c.width = 256; c.height = 96;
  const k = c.getContext("2d"); k.fillStyle = "#1b1b1b"; k.font = "500 56px 'DM Sans', sans-serif"; k.textAlign = "center"; k.fillText("5 m", 128, 68);
  const merke = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false }));
  merke.scale.set(2.4, 0.9, 1); merke.position.set(-10, 0.9, 6.5); g.add(merke);
  straale.set(new THREE.Vector3(-10, 30, 6.5), new THREE.Vector3(0, -1, 0));
  const treff = straale.intersectObject(grupper.terreng, true)[0];
  g.position.y = treff ? treff.point.y + 0.05 : -0.5;
  grupper.maalestokk = g; scene.add(g);
}

// ---------- alternativer ----------
let valgt = "A";
function velg(navn) {
  valgt = navn;
  for (const n of ["dagens"].concat(varianter)) grupper[n].visible = n === navn;
  document.querySelectorAll(".kort").forEach((k) => k.setAttribute("aria-pressed", k.dataset.navn === navn));
}

function lagKort(meta) {
  const boks = document.getElementById("kort");
  const liste = [{ variant: "dagens", tittel: "I dag", ide: "Dagens platting langs glassveggen og trapp ved kjøkkendøra." }]
    .concat(meta.varianter.map((v) => ({ ...v, tittel: `Variant ${v.variant}` })));
  for (const v of liste) {
    const k = document.createElement("button");
    k.className = "kort";
    k.dataset.navn = v.variant;
    const tallrad = v.areal === undefined ? "" : `
      <div class="tall">
        <div><b>${tall(v.areal)} m²</b>dekke</div>
        <div><b>${tall(v.maks_hoyde, 2)} m</b>over terreng</div>
        <div><b>${tall(v.rekkverk)} m</b>rekkverk</div>
      </div>`;
    k.innerHTML = `<img src="bilder/${v.variant}.jpg" alt="" loading="lazy" onerror="this.remove()">
      <div class="inn"><div class="navn">${v.tittel}</div><div class="ide">${v.ide}</div>${tallrad}</div>`;
    k.addEventListener("click", () => velg(v.variant));
    boks.append(k);
  }
}

// ---------- snitt ----------
const snitt = { retning: "av", pos: 3.6, rettPaa: false };
const plan = new THREE.Plane();
function oppdaterSnitt() {
  if (snitt.retning === "av") {
    renderer.clippingPlanes = [];
    oppdaterLokk();
    slaaAvRettPaa();
    return;
  }
  // Tvers: kutter på tvers av hytta, og fjerner alt mot pipegavlen. Langs: fjerner alt mot glassveggen.
  if (snitt.retning === "tvers") plan.set(new THREE.Vector3(0, 0, -1), -snitt.pos);
  else plan.set(new THREE.Vector3(1, 0, 0), -snitt.pos);
  renderer.clippingPlanes = [plan];
  oppdaterLokk();
  if (snitt.rettPaa) seRettPaa();
}
function seRettPaa() {
  kamera = orto;
  styring.object = orto;
  styring.enableRotate = false;
  if (snitt.retning === "tvers") {
    orto.position.set(2.55, 1.0, -snitt.pos + 60);
    styring.target.set(2.55, 1.0, -snitt.pos);
  } else {
    orto.position.set(snitt.pos - 60, 1.0, -3.61);
    styring.target.set(snitt.pos, 1.0, -3.61);
  }
  orto.zoom = 1;
  tilpass();
  styring.update();
}
function slaaAvRettPaa() {
  if (kamera !== orto) return;
  kamera = hoved;
  styring.object = hoved;
  styring.enableRotate = true;
  snitt.rettPaa = false;
  styring.target.copy(midt);
  styring.update();
}

// ---------- sol ----------
const solvalg = { dag: 172, time: 16.5 };     // sommerettermiddag: klart lys og tydelige skygger
function solposisjon(dag, time) {
  // time er norsk sommertid. Forenklet beregning, god nok til å sammenligne skygger.
  const utc = time - 2;
  const g = (2 * Math.PI / 365) * (dag - 1 + (utc - 12) / 24);
  const jevning = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dekl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const timevinkel = ((utc * 60 + jevning + 4 * LENGDEGRAD) / 4 - 180) * Math.PI / 180;
  const b = BREDDEGRAD * Math.PI / 180;
  const zen = Math.acos(Math.sin(b) * Math.sin(dekl) + Math.cos(b) * Math.cos(dekl) * Math.cos(timevinkel));
  const x = (Math.sin(b) * Math.cos(zen) - Math.sin(dekl)) / (Math.cos(b) * Math.sin(zen));
  const theta = Math.acos(Math.max(-1, Math.min(1, x))) * 180 / Math.PI;
  const retning = timevinkel > 0 ? (theta + 180) % 360 : (540 - theta) % 360;
  return { hoyde: 90 - zen * 180 / Math.PI, retning };
}
function oppdaterSol() {
  const s = solposisjon(solvalg.dag, solvalg.time);
  const h = Math.max(s.hoyde, 2) * Math.PI / 180, a = s.retning * Math.PI / 180;
  // Modellens Y-akse er antatt å peke mot nord. Nord er derfor -z her.
  const mot = new THREE.Vector3(Math.sin(a) * Math.cos(h), Math.sin(h), -Math.cos(a) * Math.cos(h));
  sol.target.position.copy(midt);
  sol.position.copy(midt).addScaledVector(mot, 70);
  sol.intensity = s.hoyde > 0 ? 0.9 + 1.9 * Math.min(1, s.hoyde / 25) : 0;
  // Varmere lys når sola står lavt.
  sol.color.setHSL(0.09, 0.9, 0.80 + 0.12 * Math.min(1, Math.max(0, s.hoyde) / 40));
  return s;
}

// ---------- verktøykasse ----------
const flak = document.getElementById("flak");
const valgknapp = (tekst, paa, klikk) => {
  const b = document.createElement("button");
  b.className = "valg"; b.textContent = tekst; b.setAttribute("aria-pressed", paa);
  b.addEventListener("click", klikk);
  return b;
};
const FLAK = {
  snitt() {
    flak.innerHTML = `<h3>Snitt</h3><div class="rad" id="s-retning"></div>
      <input type="range" id="s-pos" step="0.05"><div class="verdi" id="s-verdi"></div>
      <label><input type="checkbox" id="s-rett"> Se rett på snittet</label>
      <p class="merk">Snittet kutter modellen. Tvers går gjennom hytta fra glassveggen til baksiden. Langs følger glassveggen.</p>`;
    const rad = flak.querySelector("#s-retning"), pos = flak.querySelector("#s-pos");
    const verdi = flak.querySelector("#s-verdi"), rett = flak.querySelector("#s-rett");
    const tegn = () => {
      rad.replaceChildren(...[["av", "Av"], ["tvers", "Tvers"], ["langs", "Langs"]].map(([id, t]) =>
        valgknapp(t, snitt.retning === id, () => {
          snitt.retning = id;
          snitt.pos = id === "langs" ? 2.55 : 3.6;
          oppdaterSnitt(); tegn();
        })));
      const av = snitt.retning === "av";
      pos.disabled = rett.disabled = av;
      [pos.min, pos.max] = snitt.retning === "langs" ? [-7, 10] : [-2.5, 8];
      pos.value = snitt.pos;
      rett.checked = snitt.rettPaa;
      verdi.textContent = av ? "Velg retning for å slå på snitt." :
        snitt.retning === "tvers" ? `${tall(snitt.pos, 2)} m fra pipegavlen` : `${tall(snitt.pos, 2)} m fra glassveggen`;
    };
    pos.addEventListener("input", () => { snitt.pos = +pos.value; oppdaterSnitt(); tegn(); });
    rett.addEventListener("change", () => { snitt.rettPaa = rett.checked; rett.checked ? seRettPaa() : slaaAvRettPaa(); });
    tegn();
  },
  sol() {
    flak.innerHTML = `<h3>Sol</h3><div class="rad" id="sol-dag"></div>
      <input type="range" id="sol-time" min="4" max="23" step="0.25"><div class="verdi" id="sol-verdi"></div>
      <p class="merk">Himmelretningen til hytta er ikke lagt inn ennå. Skyggene viser prinsippet, ikke virkeligheten.</p>`;
    const rad = flak.querySelector("#sol-dag"), time = flak.querySelector("#sol-time"), verdi = flak.querySelector("#sol-verdi");
    const tegn = () => {
      rad.replaceChildren(...[[80, "21. mars"], [172, "21. juni"], [264, "21. sept."]].map(([d, t]) =>
        valgknapp(t, solvalg.dag === d, () => { solvalg.dag = d; tegn(); })));
      time.value = solvalg.time;
      const s = oppdaterSol();
      const hh = Math.floor(solvalg.time), mm = String(Math.round((solvalg.time - hh) * 60)).padStart(2, "0");
      verdi.textContent = `Kl. ${hh}.${mm} · sola står ${s.hoyde > 0 ? tall(s.hoyde, 0) + "° over horisonten" : "under horisonten"}`;
    };
    time.addEventListener("input", () => { solvalg.time = +time.value; tegn(); });
    tegn();
  },
  vis() {
    flak.innerHTML = `<h3>Vis</h3>
      <label><input type="checkbox" data-g="inne"> Innsiden</label>
      <label><input type="checkbox" data-g="vegetasjon"> Trær og lyng</label>
      <label><input type="checkbox" data-g="terreng"> Terreng</label>
      <label><input type="checkbox" data-g="koter"> Høydekurver (25 cm)</label>
      <label><input type="checkbox" data-g="eiendom"> Festepunkt (rød ring)</label>
      <label><input type="checkbox" id="v-skygge"> Skygger</label>
      <p class="merk">Eiendommen er et punktfeste (gnr. 63, bnr. 4, fnr. 125). Den røde ringen er kartsymbolet rundt festepunktet. Den er ikke en tomtegrense.</p>`;
    flak.querySelectorAll("[data-g]").forEach((c) => {
      c.checked = grupper[c.dataset.g].visible;
      c.addEventListener("change", () => { grupper[c.dataset.g].visible = c.checked; });
    });
    const sk = flak.querySelector("#v-skygge");
    sk.checked = sol.castShadow;
    sk.addEventListener("change", () => { sol.castShadow = sk.checked; });
  },
  kamera() {
    flak.innerHTML = `<h3>Kamera</h3><div class="rad" id="k-rad"></div>`;
    flak.querySelector("#k-rad").append(...[["akso", "Aksonometri"], ["oversikt", "Perspektiv"], ["glassvegg", "Glassveggen"], ["bak", "Baksiden"], ["plan", "Ovenfra"]]
      .map(([id, t]) => valgknapp(t, false, () => settUtsyn(id))));
  },
};
// Mobil: verktøyene ligger i en meny øverst.
const meny = document.getElementById("meny");
meny.addEventListener("click", () => {
  const paa = document.getElementById("verktoy").classList.toggle("aapen");
  meny.setAttribute("aria-expanded", paa);
});
let aapent = null;
document.querySelectorAll("#knapper button").forEach((b) => b.addEventListener("click", () => {
  aapent = aapent === b.dataset.flak ? null : b.dataset.flak;
  document.querySelectorAll("#knapper button").forEach((x) => x.setAttribute("aria-expanded", x.dataset.flak === aapent));
  flak.hidden = !aapent;
  if (aapent) FLAK[aapent]();
}));

// ---------- kjør ----------
function tilpass() {
  const b = window.innerWidth, h = window.innerHeight;
  const mobil = b <= 820;
  renderer.setSize(b, h, false);
  persp.aspect = b / h;
  // Bred skjerm: bildet flyttes til høyre for panelet. Mobil: det løftes over raden med alternativer.
  const nede = mobil ? Math.min(210, h * 0.3) : 0;
  for (const k of [persp, akso]) {
    if (mobil) k.setViewOffset(b, h + nede, 0, nede, b, h); else k.setViewOffset(b + 344, h, 0, 0, b, h);
  }
  persp.updateProjectionMatrix();
  const halv = 5.2;
  Object.assign(orto, { left: -halv * b / h, right: halv * b / h, top: halv, bottom: -halv });
  orto.updateProjectionMatrix();
  // På mobil vises et utsnitt rundt hytta. Hele landbiten får ikke plass i høydeformat.
  const fullB = mobil ? b : b + 344, fullH = h + nede;
  const ha = mobil ? Math.max(12, 13 / (fullB / fullH)) : (akso.userData.halv || 22.5);
  Object.assign(akso, { left: -ha * fullB / fullH, right: ha * fullB / fullH, top: ha, bottom: -ha });
  akso.updateProjectionMatrix();
}
window.addEventListener("resize", tilpass);

lastModell().then((meta) => {
  lagKort(meta);
  byggKoter();
  byggMaalestokk();
  grupper.eiendom.visible = false;        // kan slås på under Vis
  // Lysere, mer illustrasjonsaktige flater.
  scene.traverse((o) => { if (o.isMesh && o.material && o.material.isMeshStandardMaterial) { o.material.roughness = 1; o.material.metalness = /glass/i.test(o.material.name) ? 0.1 : 0; } });
  velg("A");
  settUtsyn("akso");
  oppdaterSol();
  tilpass();
  document.getElementById("laster").remove();
  window.__klar = true;
  renderer.setAnimationLoop(() => { styring.update(); oppdaterHimmel(kamera); renderer.render(scene, kamera); });
}).catch((feil) => {
  document.getElementById("laster").textContent = "Klarte ikke å laste modellen: " + feil.message;
  console.error(feil);
});

// For testing og feilsøking i konsollen.
if (new URLSearchParams(location.search).has("ren")) document.body.classList.add("ren");   // uten paneler, til småbilder
window.hytta = { zoom: (z) => { akso.zoom = z; akso.updateProjectionMatrix(); }, velg, settUtsyn, snitt, oppdaterSnitt, seRettPaa, grupper, scene };
