// Nettvisning av hyttemodellen. Modellen lages av blender/bygg.py --web.
// Koordinater: Blender (x, y, z) blir (x, z, -y) her. Høyde 0 er gulvet i stua.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const BREDDEGRAD = 59.19, LENGDEGRAD = 10.83;
const tall = (x, d = 1) => x.toFixed(d).replace(".", ",");

// ---------- scene ----------
const lerret = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ canvas: lerret, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NoToneMapping;        // flate, lyse farger som i en illustrasjon

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf4f1e8);      // varmt papir
// Varmt sollys og kjølig himmellys gir lune flater og blålige skygger.
scene.add(new THREE.HemisphereLight(0xdfe9f5, 0xe9dcc4, 1.75));
const sol = new THREE.DirectionalLight(0xffe3b8, 2.2);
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
  akso: { sted: [-38, 34, 40], mot: [2.5, -1.5, -3.6], akso: 21 },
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
const FASTE = ["terreng", "hytte", "vegetasjon", "eiendom", "dagens"];
let varianter = [];

function klargjor(navn, rot) {
  rot.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = navn !== "terreng";
    o.receiveShadow = true;
    for (const m of [].concat(o.material)) {
      m.side = THREE.DoubleSide;
      if (/glass/i.test(m.name)) { m.metalness = 0.2; m.roughness = 0.15; }
      if (/sokkel/i.test(m.name)) { m.vertexColors = false; m.color.set(0xb9b7ae); }      // ren betonggrå sokkel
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
  byggVegetasjon(meta.vegetasjon);
  return meta;
}

// Vegetasjon som bilder: fotograferte trekroner som alltid vender mot kameraet,
// og skogkulisser langs kanten av landbiten.
const kroner = [], kulisser = [];
function byggVegetasjon(v) {
  if (!v) return;
  const bilder = new THREE.TextureLoader();
  const materialer = {};
  const materiale = (navn) => materialer[navn] ??= (() => {
    const t = bilder.load(`modell/veg/ill_${navn}.png`);
    t.colorSpace = THREE.SRGBColorSpace;
    return new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5, side: THREE.DoubleSide });
  })();
  const plate = (k) => {
    const g = new THREE.PlaneGeometry(k.bredde, k.hoyde);
    g.translate((0.5 - k.anker) * k.bredde, k.hoyde / 2, 0);      // origo der stammen går inn
    const m = new THREE.Mesh(g, materiale(k.bilde));
    m.position.set(k.x, k.z, -k.y);
    if (k.speil) m.scale.x = -1;
    grupper.vegetasjon.add(m);
    return m;
  };
  for (const k of v.kroner) { const m = plate(k); m.castShadow = true; kroner.push(m); }
  for (const k of v.kulisser) {
    const m = plate(k);
    m.rotation.y = Math.atan2(k.nx, -k.ny);
    kulisser.push({ m, n: new THREE.Vector3(k.nx, 0, -k.ny) });
  }
}
const _v = new THREE.Vector3();
function vendVegetasjon() {
  const p = kamera.position;
  // Sett rett ovenfra blir fotoplatene bare streker, så da skjules kronene.
  const ovenfra = kamera !== orto && Math.atan2(p.y - styring.target.y, Math.hypot(p.x - styring.target.x, p.z - styring.target.z)) > 1.1;
  for (const m of kroner) {
    m.visible = !ovenfra;
    m.rotation.y = Math.atan2(p.x - m.position.x, p.z - m.position.z);
  }
  for (const m of figurer) m.rotation.y = Math.atan2(p.x - m.position.x, p.z - m.position.z);
  // Kulisser som står mellom kameraet og hytta skjules.
  for (const { m, n } of kulisser) m.visible = _v.subVectors(p, m.position).dot(n) > 0 && kamera !== orto;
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

// ---------- figurer og målestokk ----------
// Svarte silhuetter gir målestokk. De står på terrenget eller på plattingen som vises.
const figurer = [];
const FIGURSTEDER = [[-3.6, 1.2, 1.78], [-4.4, 1.7, 1.66], [-10.5, 5.5, 1.75], [11.5, 2.0, 1.72], [7.2, 5.0, 1.2]];   // x, y i modellen, høyde
function figurbilde() {
  const c = document.createElement("canvas"); c.width = 96; c.height = 256;
  const k = c.getContext("2d"); k.fillStyle = "#1b1b1b";
  k.beginPath(); k.ellipse(48, 22, 15, 18, 0, 0, 7); k.fill();                    // hode
  k.beginPath(); k.moveTo(24, 50); k.quadraticCurveTo(48, 38, 72, 50); k.lineTo(76, 132); k.lineTo(63, 134);
  k.lineTo(60, 250); k.lineTo(49, 250); k.lineTo(48, 150); k.lineTo(45, 250); k.lineTo(34, 250); k.lineTo(33, 134); k.lineTo(20, 132); k.closePath(); k.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function byggFigurer() {
  const mat = new THREE.MeshBasicMaterial({ map: figurbilde(), alphaTest: 0.5, side: THREE.DoubleSide });
  grupper.figurer = new THREE.Group();
  for (const [x, y, h] of FIGURSTEDER) {
    const g = new THREE.PlaneGeometry(h * 0.375, h); g.translate(0, h / 2, 0);
    const m = new THREE.Mesh(g, mat); m.position.set(x, 0, -y); m.castShadow = true;
    figurer.push(m); grupper.figurer.add(m);
  }
  scene.add(grupper.figurer);
}
const straale = new THREE.Raycaster();
function plasserFigurer() {
  const flater = [grupper.terreng, grupper[valgt]];
  for (const m of figurer) {
    straale.set(new THREE.Vector3(m.position.x, 30, m.position.z), new THREE.Vector3(0, -1, 0));
    const treff = straale.intersectObjects(flater, true)[0];
    if (treff) m.position.y = treff.point.y;
  }
}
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
  plasserFigurer();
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
  if (meta.terreng !== "laser") {
    document.getElementById("varsel").textContent =
      "Første utkast. Terrenget og høydene er antatt, så høyde over terreng og rekkverk er ikke til å stole på ennå.";
  }
}

// ---------- snitt ----------
const snitt = { retning: "av", pos: 3.6, rettPaa: false };
const plan = new THREE.Plane();
function oppdaterSnitt() {
  if (snitt.retning === "av") {
    renderer.clippingPlanes = [];
    slaaAvRettPaa();
    return;
  }
  // Tvers: kutter på tvers av hytta, og fjerner alt mot pipegavlen. Langs: fjerner alt mot glassveggen.
  if (snitt.retning === "tvers") plan.set(new THREE.Vector3(0, 0, -1), -snitt.pos);
  else plan.set(new THREE.Vector3(1, 0, 0), -snitt.pos);
  renderer.clippingPlanes = [plan];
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
const solvalg = { dag: 172, time: 18.5 };     // lav kveldssol gir lange, myke skygger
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
  sol.intensity = s.hoyde > 0 ? 0.8 + 1.5 * Math.min(1, s.hoyde / 25) : 0;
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
      <label><input type="checkbox" data-g="vegetasjon"> Trær og lyng</label>
      <label><input type="checkbox" data-g="terreng"> Terreng</label>
      <label><input type="checkbox" data-g="koter"> Høydekurver (25 cm)</label>
      <label><input type="checkbox" data-g="figurer"> Personer</label>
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
  renderer.setSize(b, h, false);
  persp.aspect = b / h;
  // Flytter bildet til høyre for panelet på brede skjermer.
  for (const k of [persp, akso]) { if (b > 820) k.setViewOffset(b + 344, h, 0, 0, b, h); else k.clearViewOffset(); }
  persp.updateProjectionMatrix();
  const halv = 5.2;
  Object.assign(orto, { left: -halv * b / h, right: halv * b / h, top: halv, bottom: -halv });
  orto.updateProjectionMatrix();
  const ha = (akso.userData.halv || 21) * (b < 820 ? 1.5 : 1);
  const bredde = (b > 820 ? b + 344 : b) / h;
  Object.assign(akso, { left: -ha * bredde, right: ha * bredde, top: ha, bottom: -ha });
  akso.updateProjectionMatrix();
}
window.addEventListener("resize", tilpass);

lastModell().then((meta) => {
  lagKort(meta);
  byggKoter();
  byggFigurer();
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
  renderer.setAnimationLoop(() => { styring.update(); vendVegetasjon(); renderer.render(scene, kamera); });
}).catch((feil) => {
  document.getElementById("laster").textContent = "Klarte ikke å laste modellen: " + feil.message;
  console.error(feil);
});

// For testing og feilsøking i konsollen.
if (new URLSearchParams(location.search).has("ren")) document.body.classList.add("ren");   // uten paneler, til småbilder
window.hytta = { zoom: (z) => { akso.zoom = z; akso.updateProjectionMatrix(); }, velg, settUtsyn, snitt, oppdaterSnitt, seRettPaa, grupper, scene };
